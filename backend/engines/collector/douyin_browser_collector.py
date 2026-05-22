from typing import Any
from uuid import uuid4

from browser_env.schemas import BrowserActionRequest
from browser_env import service as browser_env_service


class DouyinBrowserCollectorError(RuntimeError):
    pass


def _int(value: Any) -> int:
    text = str(value or "").replace(",", "").strip().lower()
    multiplier = 1
    if text.endswith("w") or text.endswith("万"):
        multiplier = 10000
        text = text[:-1]
    try:
        return int(float(text) * multiplier)
    except (TypeError, ValueError):
        return 0


def normalize_browser_profile(profile: dict) -> dict:
    return {
        "id": str(uuid4()),
        "name": profile.get("nickname") or profile.get("name") or "Unknown Douyin Creator",
        "platform": "douyin",
        "profile_url": profile.get("url") or profile.get("profile_url") or "",
        "avatar_url": profile.get("avatar") or profile.get("avatar_url") or "",
        "follower_count": _int(profile.get("followers") or profile.get("follower_count")),
        "raw_meta": profile,
    }


def normalize_browser_video(video: dict, blogger_id: str) -> dict:
    source_id = str(video.get("aweme_id") or video.get("platform_item_id") or video.get("id") or "")
    return {
        "id": str(uuid4()),
        "source_id": source_id,
        "blogger_id": blogger_id,
        "platform": "douyin",
        "title": video.get("title") or video.get("caption") or "Untitled video",
        "content": "",
        "source_url": video.get("url") or video.get("share_url") or video.get("web_url") or "",
        "cover_url": video.get("thumbnail") or video.get("cover_url") or "",
        "duration_sec": _int(video.get("duration") or video.get("duration_sec")),
        "like_count": _int(video.get("likes") or video.get("like_count") or video.get("likes_text")),
        "comment_count": _int(video.get("comments") or video.get("comment_count") or video.get("comments_text")),
        "favorite_count": _int(video.get("collects") or video.get("favorite_count") or video.get("collects_text")),
        "share_count": _int(video.get("shares") or video.get("share_count") or video.get("shares_text")),
        "raw_meta": video,
    }


class DouyinBrowserCollector:
    def collect(self, account_id: str, url: str, max_items: int | None = None) -> tuple[dict, list[dict]]:
        req = BrowserActionRequest(
            account_id=account_id,
            platform="douyin",
            action="collect_profile",
            url=url,
            options={},
        )
        result = browser_env_service.run_browser_action(req)
        job = result.get("job") or result
        payload = job.get("result") or result.get("result") or {}
        if job.get("status") not in {"success", "done"} and not payload:
            raise DouyinBrowserCollectorError(job.get("error") or "Douyin browser collection failed")

        profile = payload.get("profile") or {}
        blogger = normalize_browser_profile({**profile, "url": url})
        raw_items = profile.get("videos") or payload.get("observed_items") or payload.get("items") or []
        if max_items:
            raw_items = raw_items[:max_items]
        articles = [normalize_browser_video(item, blogger["id"]) for item in raw_items]
        return blogger, articles
