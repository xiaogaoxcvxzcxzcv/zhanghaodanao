from dataclasses import dataclass
from pathlib import Path

from utils.path_utils import account_data_dir


class DouyinDownloadError(RuntimeError):
    pass


@dataclass
class DownloadResult:
    media_path: Path
    media_dir: Path
    skipped: bool = False
    raw: dict | None = None


def article_media_dir(account_id: str, blogger_id: str, article_id: str) -> Path:
    return account_data_dir(account_id) / "media" / blogger_id / article_id


class DouyinDownloader:
    def download(self, account_id: str, blogger: dict, article: dict, overwrite: bool = False) -> DownloadResult:
        media_dir = article_media_dir(account_id, blogger["id"], article["id"])
        media_dir.mkdir(parents=True, exist_ok=True)
        existing = next(
            (path for path in media_dir.iterdir() if path.suffix.lower() in {".mp4", ".m4a", ".mp3", ".mkv", ".webm", ".mov"}),
            None,
        )
        if existing and not overwrite:
            return DownloadResult(media_path=existing, media_dir=media_dir, skipped=True, raw={"skipped": True})

        from engines.media import legacy_douyin_download

        legacy_article = {
            **article,
            "url": article.get("source_url") or article.get("url") or "",
            "title": article.get("title") or article.get("source_id") or article["id"],
        }
        data = {"id": blogger["id"], "name": blogger.get("name") or blogger["id"], "videos": [legacy_article]}
        result = legacy_douyin_download._download_video_media(
            data,
            legacy_article,
            account_id=account_id,
            overwrite=overwrite,
        )
        if not result.get("success"):
            raise DouyinDownloadError(result.get("error") or "Douyin video download failed")
        media_path = Path(result["media_path"])
        return DownloadResult(
            media_path=media_path,
            media_dir=Path(result.get("media_dir") or media_dir),
            skipped=bool(result.get("skipped")),
            raw=result,
        )
