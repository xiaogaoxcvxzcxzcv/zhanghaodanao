import hashlib
from uuid import uuid4

from browser_env.schemas import BrowserActionRequest
from browser_env import service as browser_env_service


class DouyinCommentCollectorError(RuntimeError):
    pass


def stable_comment_id(article_id: str, author_name: str, content: str) -> str:
    return hashlib.sha1(f"{article_id}|{author_name}|{content}".encode("utf-8")).hexdigest()


class DouyinCommentCollector:
    def collect(self, account_id: str, article: dict, limit: int = 100, sort_mode: str = "hot") -> list[dict]:
        result = browser_env_service.run_browser_action(
            BrowserActionRequest(
                account_id=account_id,
                platform="douyin",
                action="extract_video_comments",
                url=article["source_url"],
                options={"limit": limit, "sort_mode": sort_mode},
            )
        )
        job = result.get("job") or result
        if job.get("status") not in {"success", "done"} and not job.get("result"):
            raise DouyinCommentCollectorError(job.get("error") or "Douyin comment collection failed")

        payload = job.get("result") or result.get("result") or {}
        raw_comments = payload.get("comments") or []
        rows = []
        for raw in raw_comments:
            content = str(raw.get("content") or "").strip()
            if not content:
                continue
            author = str(raw.get("author_name") or "")
            platform_id = raw.get("platform_comment_id") or stable_comment_id(article["id"], author, content)
            rows.append(
                {
                    "id": str(uuid4()),
                    "article_id": article["id"],
                    "blogger_id": article["blogger_id"],
                    "platform_comment_id": platform_id,
                    "parent_comment_id": raw.get("parent_comment_id") or "",
                    "author_name": author,
                    "content": content,
                    "like_count": int(raw.get("like_count") or 0),
                    "reply_count": int(raw.get("reply_count") or 0),
                    "created_at_platform": raw.get("created_at_platform") or "",
                    "raw_meta": raw.get("raw") or raw,
                }
            )
        return rows
