import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any
from uuid import uuid4


class CollectorError(RuntimeError):
    pass


@dataclass
class CollectedPayload:
    blogger: dict[str, Any]
    articles: list[dict[str, Any]]


def _fetch(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.douyin.com/",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return response.read().decode(charset, errors="ignore")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")[:300]
        raise CollectorError(f"抖音页面请求失败：HTTP {exc.code} {body}") from exc
    except urllib.error.URLError as exc:
        raise CollectorError(f"抖音页面连接失败：{exc.reason}") from exc


def _json_loads_relaxed(text: str) -> Any:
    text = html.unescape(text)
    text = urllib.parse.unquote(text)
    return json.loads(text)


def _extract_state_json(page: str) -> list[Any]:
    candidates: list[str] = []
    patterns = [
        r'<script[^>]+id="RENDER_DATA"[^>]*>(.*?)</script>',
        r'<script[^>]+id="SIGI_STATE"[^>]*>(.*?)</script>',
        r'<script[^>]+id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>',
        r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*</script>",
    ]
    for pattern in patterns:
        candidates.extend(re.findall(pattern, page, flags=re.S))
    parsed = []
    for candidate in candidates:
        try:
            parsed.append(_json_loads_relaxed(candidate.strip()))
        except (json.JSONDecodeError, ValueError):
            continue
    return parsed


def _walk(obj: Any):
    yield obj
    if isinstance(obj, dict):
        for value in obj.values():
            yield from _walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk(value)


def _metric(value: Any) -> int:
    if isinstance(value, bool) or value is None:
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        text = value.strip().lower().replace(",", "")
        multiplier = 1
        if text.endswith("w") or text.endswith("万"):
            multiplier = 10000
            text = text[:-1]
        elif text.endswith("k"):
            multiplier = 1000
            text = text[:-1]
        try:
            return int(float(text) * multiplier)
        except ValueError:
            return 0
    return 0


def _first_text(*values: Any) -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return html.unescape(value.strip())
    return ""


class DouyinCollector:
    def collect_blogger(self, url: str, fallback_name: str | None = None) -> CollectedPayload:
        page = _fetch(url)
        states = _extract_state_json(page)
        if not states:
            raise CollectorError("没有从抖音页面解析到可用数据，可能需要登录 Cookie 或页面被反爬拦截。")

        blogger = self._extract_blogger(states, url, fallback_name)
        articles = self._extract_articles(states, blogger["id"], url)
        if not articles:
            raise CollectorError("已打开抖音页面，但没有解析到视频文案列表；请确认链接是公开主页且当前网络可访问。")
        return CollectedPayload(blogger=blogger, articles=articles)

    def _extract_blogger(self, states: list[Any], url: str, fallback_name: str | None) -> dict[str, Any]:
        best_user: dict[str, Any] = {}
        for node in _walk(states):
            if not isinstance(node, dict):
                continue
            nickname = _first_text(
                node.get("nickname"),
                node.get("nick_name"),
                node.get("name"),
                node.get("user_name"),
                node.get("sec_uid"),
            )
            if nickname and any(key in node for key in ("uid", "sec_uid", "unique_id", "follower_count", "avatar_thumb")):
                best_user = node
                break

        uid = _first_text(best_user.get("uid"), best_user.get("sec_uid"), best_user.get("unique_id")) or str(uuid4())
        avatar = ""
        avatar_node = best_user.get("avatar_thumb") or best_user.get("avatar_medium") or best_user.get("avatar_larger")
        if isinstance(avatar_node, dict):
            urls = avatar_node.get("url_list") or []
            avatar = urls[0] if urls else ""
        elif isinstance(avatar_node, str):
            avatar = avatar_node

        return {
            "id": str(uuid4()),
            "source_uid": uid,
            "name": _first_text(best_user.get("nickname"), best_user.get("name"), fallback_name) or "抖音对标博主",
            "platform": "douyin",
            "profile_url": url,
            "avatar_url": avatar,
            "follower_count": _metric(best_user.get("follower_count") or best_user.get("followerCount")),
        }

    def _extract_articles(self, states: list[Any], blogger_id: str, profile_url: str) -> list[dict[str, Any]]:
        articles: dict[str, dict[str, Any]] = {}
        for node in _walk(states):
            if not isinstance(node, dict):
                continue
            desc = _first_text(node.get("desc"), node.get("description"), node.get("title"), node.get("caption"))
            aweme_id = _first_text(node.get("aweme_id"), node.get("awemeId"), node.get("id"), node.get("item_id"))
            if not desc or not aweme_id:
                continue
            stats = node.get("statistics") or node.get("stats") or {}
            if not isinstance(stats, dict):
                stats = {}
            video = node.get("video") if isinstance(node.get("video"), dict) else {}
            cover = ""
            if isinstance(video, dict):
                cover_node = video.get("cover") or video.get("origin_cover") or video.get("dynamic_cover")
                if isinstance(cover_node, dict):
                    urls = cover_node.get("url_list") or []
                    cover = urls[0] if urls else ""
            source_url = f"https://www.douyin.com/video/{aweme_id}"
            articles[aweme_id] = {
                "id": str(uuid4()),
                "source_id": aweme_id,
                "blogger_id": blogger_id,
                "title": desc[:60],
                "content": desc,
                "source_url": source_url,
                "cover_url": cover,
                "duration_sec": max(0, _metric(video.get("duration")) // 1000) if isinstance(video, dict) else 0,
                "like_count": _metric(stats.get("digg_count") or stats.get("like_count")),
                "comment_count": _metric(stats.get("comment_count")),
                "favorite_count": _metric(stats.get("collect_count") or stats.get("favorite_count")),
                "share_count": _metric(stats.get("share_count")),
            }
        if not articles and "/video/" in profile_url:
            title = re.search(r"<title[^>]*>(.*?)</title>", _fetch(profile_url), flags=re.S)
            content = html.unescape(title.group(1)).strip() if title else ""
            if content:
                articles[str(uuid4())] = {
                    "id": str(uuid4()),
                    "blogger_id": blogger_id,
                    "title": content[:60],
                    "content": content,
                    "source_url": profile_url,
                    "cover_url": "",
                    "duration_sec": 0,
                    "like_count": 0,
                    "comment_count": 0,
                    "favorite_count": 0,
                    "share_count": 0,
                }
        return list(articles.values())
