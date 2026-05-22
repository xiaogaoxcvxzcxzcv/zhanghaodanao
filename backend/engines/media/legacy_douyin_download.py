import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import unquote, urlparse

import httpx

from browser_env.schemas import BrowserActionRequest
from browser_env import service as browser_env_service
from utils.path_utils import account_data_dir


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ffmpeg_path() -> Optional[str]:
    found = shutil.which("ffmpeg")
    if found:
        return found
    candidates = sorted((Path.home() / "tools").glob("ffmpeg-*essentials_build/bin/ffmpeg.exe"))
    return str(candidates[-1]) if candidates else None


def _ffprobe_path() -> Optional[str]:
    found = shutil.which("ffprobe")
    if found:
        return found
    candidates = sorted((Path.home() / "tools").glob("ffmpeg-*essentials_build/bin/ffprobe.exe"))
    return str(candidates[-1]) if candidates else None


def _safe_path_part(value: str, max_len: int = 80) -> str:
    text = re.sub(r"[\\/:*?\"<>|\r\n\t]+", "_", str(value or "")).strip(" ._")
    text = re.sub(r"\s+", " ", text)
    return (text[:max_len].strip(" ._") or "untitled")


def _video_media_dir_for_account(account_id: str, blogger_id: str, article_id: str) -> Path:
    return account_data_dir(account_id) / "media" / blogger_id / article_id


def _run_ffmpeg(args: list[str]) -> None:
    ffmpeg = _ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("ffmpeg was not found in PATH")
    completed = subprocess.run([ffmpeg, *args], capture_output=True, text=True, timeout=180)
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "ffmpeg failed"
        raise RuntimeError(detail[-800:])


def _video_codec(path: Path) -> str:
    ffprobe = _ffprobe_path()
    if not ffprobe or not path.exists():
        return ""
    completed = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name",
            "-of",
            "default=nw=1:nk=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if completed.returncode != 0:
        return ""
    return completed.stdout.strip().lower()


def _ensure_browser_preview(media_path: Path) -> Optional[Path]:
    if not media_path.exists() or media_path.suffix.lower() not in {".mp4", ".mov", ".m4v", ".mkv", ".webm"}:
        return None
    if _video_codec(media_path) == "h264":
        return media_path
    preview_path = media_path.with_name("preview_h264.mp4")
    if preview_path.exists() and preview_path.stat().st_size > 0:
        return preview_path
    _run_ffmpeg(
        [
            "-y",
            "-i",
            str(media_path),
            "-map",
            "0:v:0",
            "-map",
            "0:a?",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            str(preview_path),
        ]
    )
    return preview_path if preview_path.exists() else None


def _browser_cookie_file(account_id: Optional[str]) -> Optional[Path]:
    fallback = Path.home() / ".zhanghaodanao" / "douyin_cookies.txt"
    if not account_id:
        return fallback if fallback.exists() else None
    cookie_file = browser_env_service.BROWSER_COOKIES_DIR / f"douyin_{account_id}.txt"
    if cookie_file.exists():
        return cookie_file
    return fallback if fallback.exists() else None


def _refresh_browser_cookies(account_id: Optional[str]) -> Optional[Path]:
    if not account_id:
        return _browser_cookie_file(account_id)
    try:
        exported = browser_env_service.request_export_cookies(account_id).get("exported") or {}
    except Exception:
        return _browser_cookie_file(account_id)
    cookie_path = Path(str(exported.get("path") or ""))
    if exported.get("count", 0) > 0 and cookie_path.exists():
        return cookie_path
    return _browser_cookie_file(account_id)


def _existing_media_file(media_dir: Path) -> Optional[Path]:
    for pattern in ("*.mp4", "*.mkv", "*.webm", "*.mov", "*.m4a", "*.mp3"):
        found = sorted(media_dir.glob(pattern))
        if found:
            return found[0]
    return None


def _browser_video_sample(url: str, account_id: Optional[str]) -> dict:
    if not account_id or not url:
        return {}
    try:
        account = browser_env_service.get_account(account_id)
        req = BrowserActionRequest(
            account_id=account_id,
            platform=account.get("platform") or "douyin",
            action="extract_video_sample",
            url=url,
            options={"source_module": "douyin_bloggers", "account_id": account_id},
        )
        result = browser_env_service.run_browser_action(req)
    except Exception:
        return {}
    video = ((result.get("job") or {}).get("result") or {}).get("video") or {}
    return video if isinstance(video, dict) else {}


def _media_extension_from_response(url: str, content_type: str) -> str:
    suffix = Path(unquote(urlparse(url).path)).suffix.lower()
    if suffix in {".mp4", ".mkv", ".webm", ".mov", ".m4a", ".mp3", ".aac", ".ts", ".m3u8"}:
        return suffix
    ctype = (content_type or "").split(";", 1)[0].strip().lower()
    mapping = {
        "video/mp4": ".mp4",
        "video/webm": ".webm",
        "video/quicktime": ".mov",
        "audio/mp4": ".m4a",
        "audio/mpeg": ".mp3",
        "audio/aac": ".aac",
        "application/vnd.apple.mpegurl": ".m3u8",
        "application/x-mpegurl": ".m3u8",
        "application/mpegurl": ".m3u8",
    }
    return mapping.get(ctype, ".mp4")


def _download_direct_media(url: str, media_dir: Path, title: str, referer: Optional[str] = None) -> tuple[Path, dict]:
    media_dir.mkdir(parents=True, exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
        "Accept": "*/*",
    }
    if referer:
        headers["Referer"] = referer
    with httpx.stream("GET", url, headers=headers, follow_redirects=True, timeout=120) as response:
        response.raise_for_status()
        final_url = str(response.url)
        content_type = response.headers.get("content-type", "")
        if final_url.lower().endswith(".m3u8") or "mpegurl" in content_type.lower():
            out = media_dir / "video.mp4"
            _run_ffmpeg(["-y", "-i", final_url, "-c", "copy", str(out)])
            return out, {"download_method": "ffmpeg", "final_url": final_url, "content_type": content_type}
        ext = _media_extension_from_response(final_url, content_type)
        out = media_dir / f"{_safe_path_part(title, 40)}{ext}"
        with out.open("wb") as handle:
            for chunk in response.iter_bytes():
                if chunk:
                    handle.write(chunk)
        return out, {"download_method": "httpx", "final_url": final_url, "content_type": content_type}


def _normalize_ydl_info(info: dict) -> dict:
    return {
        "id": info.get("id"),
        "title": info.get("title"),
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "webpage_url": info.get("webpage_url"),
        "extractor": info.get("extractor"),
        "ext": info.get("ext"),
    }


def _download_video_media(data: dict, video: dict, account_id: Optional[str] = None, overwrite: bool = False) -> dict:
    url = (video.get("url") or video.get("source_url") or "").strip()
    media_url = (video.get("media_url") or video.get("download_url") or "").strip()
    if not media_url and account_id and url.startswith("http"):
        sampled = _browser_video_sample(url, account_id)
        if sampled:
            media_url = (sampled.get("media_url") or "").strip()
            media_urls = sampled.get("media_urls") or []
            if not media_url and media_urls:
                media_url = str(media_urls[0]).strip()
            if media_url:
                video["media_url"] = media_url
            if media_urls:
                video["media_urls"] = media_urls
            for key in ("thumbnail", "duration", "title", "transcript", "opening_hook", "visual_notes", "comment_notes"):
                if sampled.get(key) and not video.get(key):
                    video[key] = sampled.get(key)
    if not media_url and not url.startswith("http"):
        return {"success": False, "video_id": video.get("id"), "title": video.get("title"), "error": "Missing video URL"}

    media_dir = _video_media_dir_for_account(account_id or "default", data["id"], video["id"])
    media_dir.mkdir(parents=True, exist_ok=True)
    existing = _existing_media_file(media_dir)
    if existing and not overwrite:
        preview_path = None
        try:
            preview_path = _ensure_browser_preview(existing)
        except Exception:
            preview_path = None
        return {
            "success": True,
            "skipped": True,
            "video_id": video.get("id"),
            "title": video.get("title"),
            "media_dir": str(media_dir),
            "media_path": str(existing),
            "preview_path": str(preview_path) if preview_path else "",
        }

    try:
        if media_url:
            media_path, media_meta = _download_direct_media(
                media_url,
                media_dir,
                video.get("title") or video.get("id") or "video",
                referer=url or media_url,
            )
            item = {
                "title": video.get("title"),
                "url": url or media_url,
                "media_url": media_url,
                "downloaded_file": str(media_path),
                "download_method": media_meta.get("download_method", "httpx"),
                "final_url": media_meta.get("final_url") or media_url,
                "content_type": media_meta.get("content_type") or "",
                "downloaded_at": _now(),
            }
        else:
            try:
                import yt_dlp
            except Exception as exc:
                raise RuntimeError("yt-dlp is required to download this video") from exc

            cookie_file = _refresh_browser_cookies(account_id)
            outtmpl = str(media_dir / "%(title).80s_%(id)s.%(ext)s")
            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
                "noplaylist": True,
                "outtmpl": outtmpl,
                "windowsfilenames": True,
                "restrictfilenames": False,
                "merge_output_format": "mp4",
                "format": "bv*+ba/b",
                "socket_timeout": 25,
                "retries": 1,
                "fragment_retries": 1,
                "extractor_retries": 1,
            }
            if cookie_file:
                ydl_opts["cookiefile"] = str(cookie_file)

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                prepared = ydl.prepare_filename(info)
            media_path = Path(prepared)
            if not media_path.exists():
                media_path = _existing_media_file(media_dir) or media_path
            item = _normalize_ydl_info(info or {})
    except Exception as exc:
        message = str(exc)
        return {
            "success": False,
            "video_id": video.get("id"),
            "title": video.get("title"),
            "media_dir": str(media_dir),
            "error": message[:500],
        }

    metadata = {
        "video_id": video.get("id"),
        "title": video.get("title"),
        "url": url,
        "media_url": media_url,
        "downloaded_file": str(media_path),
        "yt_dlp": item,
        "downloaded_at": _now(),
    }
    preview_path = None
    try:
        preview_path = _ensure_browser_preview(media_path)
    except Exception:
        preview_path = None
    if preview_path and preview_path != media_path:
        metadata["preview_file"] = str(preview_path)
    (media_dir / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "success": True,
        "video_id": video.get("id"),
        "title": video.get("title"),
        "media_dir": str(media_dir),
        "media_path": str(media_path),
        "preview_path": str(preview_path) if preview_path else "",
    }
