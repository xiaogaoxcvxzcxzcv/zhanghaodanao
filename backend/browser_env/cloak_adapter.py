"""CloakBrowser runtime adapter.

This is the concrete browser layer used by BrowserTaskExecutor. Business
modules should still call browser_env service APIs instead of importing this
file directly.
"""

from __future__ import annotations

import hashlib
import os
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse
from urllib.request import urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = PROJECT_ROOT / "runtime" / "cloakbrowser"
DEFAULT_SESSION_DIR = PROJECT_ROOT / "runtime" / "cloakbrowser_sessions"


class CloakBrowserUnavailable(RuntimeError):
    pass


def run_in_worker(func, *args, **kwargs):
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(func, *args, **kwargs).result()


def _ensure_runtime_env() -> None:
    os.environ.setdefault("CLOAKBROWSER_CACHE_DIR", str(DEFAULT_CACHE_DIR))


def _import_cloakbrowser():
    _ensure_runtime_env()
    try:
        import cloakbrowser  # type: ignore
    except Exception as exc:
        raise CloakBrowserUnavailable("CloakBrowser Python 包未安装，请先执行 pip install cloakbrowser") from exc
    return cloakbrowser


def _account_seed(account: dict) -> int:
    raw = f"{account.get('platform')}:{account.get('id')}".encode("utf-8")
    return 10000 + (int(hashlib.sha256(raw).hexdigest()[:10], 16) % 89999)


def _account_debug_port(account: dict) -> int:
    raw = f"debug:{account.get('platform')}:{account.get('id')}".encode("utf-8")
    return 39000 + (int(hashlib.sha256(raw).hexdigest()[:8], 16) % 15000)


def _debug_endpoint(account: dict) -> str:
    return f"http://127.0.0.1:{account.get('last_browser_debug_port') or _account_debug_port(account)}"


def _debug_port_is_open(account: dict) -> bool:
    try:
        with urlopen(f"{_debug_endpoint(account)}/json/version", timeout=1.2) as response:
            return response.status == 200
    except Exception:
        return False


def _profile_dir(account: dict) -> Path:
    profile_dir = Path(account.get("profile_dir") or "")
    if not profile_dir:
        raise CloakBrowserUnavailable("账号缺少 profile_dir")
    profile_dir.mkdir(parents=True, exist_ok=True)
    return profile_dir


def _stable_args(account: dict, remote_debugging: bool = False) -> list[str]:
    args = [
        "--no-sandbox",
        "--no-first-run",
        "--no-default-browser-check",
        f"--fingerprint={_account_seed(account)}",
        "--fingerprint-platform=windows" if platform.system() != "Darwin" else "--fingerprint-platform=macos",
    ]
    if remote_debugging:
        args.append(f"--remote-debugging-port={_account_debug_port(account)}")
    return args


def _cookie_line(cookie: dict) -> str:
    domain = cookie.get("domain") or ""
    include_subdomains = "TRUE" if domain.startswith(".") else "FALSE"
    path = cookie.get("path") or "/"
    secure = "TRUE" if cookie.get("secure") else "FALSE"
    expires = int(cookie.get("expires") or 0)
    if expires < 0:
        expires = 0
    return "\t".join([domain, include_subdomains, path, secure, str(expires), cookie.get("name") or "", cookie.get("value") or ""])


def _domains_for_account(account: dict) -> list[str]:
    from .platforms import get_platform_config

    return (get_platform_config(account.get("platform")) or {}).get("domains") or []


def _filter_cookies(cookies: list[dict], domains: list[str]) -> list[dict]:
    cookies = [cookie for cookie in cookies if cookie.get("name")]
    if not domains:
        return cookies
    return [cookie for cookie in cookies if any(domain in (cookie.get("domain") or "") for domain in domains)]


def _item_id_from_url(url: str) -> str:
    parsed = urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    for marker in ("video", "note", "explore", "discovery", "item"):
        if marker in parts:
            index = parts.index(marker)
            if index + 1 < len(parts):
                return parts[index + 1]
    return url.rstrip("/")


def _extract_items(page, platform: str) -> list[dict]:
    script = """
    (platform) => {
      const clean = (value) => String(value || '').replace(/\\s+/g, ' ').trim();
      const anchors = Array.from(document.querySelectorAll('a[href]'));
      const isWanted = (href) => {
        if (!href) return false;
        if (platform === 'douyin') return href.includes('/video/') || href.includes('/note/');
        if (platform === 'xiaohongshu') return href.includes('/explore/') || href.includes('/discovery/item/');
        return href.includes('/video/') || href.includes('/note/') || href.includes('/explore/');
      };
      const seen = new Set();
      return anchors
        .map((a) => {
          const href = a.href || a.getAttribute('href') || '';
          if (!isWanted(href) || seen.has(href)) return null;
          seen.add(href);
          const img = a.querySelector('img');
          const title = clean(a.getAttribute('title') || a.getAttribute('aria-label') || a.innerText || img?.getAttribute('alt') || '');
          return {
            url: href,
            title,
            caption: title,
            published_at: '',
          };
        })
        .filter(Boolean)
        .slice(0, 30);
    }
    """
    rows = page.evaluate(script, platform) or []
    items = []
    for row in rows:
        url = row.get("url") or ""
        if not url:
            continue
        items.append(
            {
                "platform_item_id": _item_id_from_url(url),
                "url": url,
                "title": row.get("title") or "",
                "caption": row.get("caption") or row.get("title") or "",
                "published_at": row.get("published_at") or "",
            }
        )
    return items


def _extract_profile(page, platform: str) -> dict:
    script = """
    (platform) => {
      const clean = (value) => String(value || '').replace(/\\s+/g, ' ').trim();
      const multiline = (value) => String(value || '').replace(/\\n{3,}/g, '\\n\\n').trim();
      const text = (selector) => {
        const el = document.querySelector(selector);
        return clean(el?.innerText || el?.textContent || '');
      };
      const meta = (name) => {
        const el = document.querySelector(`meta[property="${name}"], meta[name="${name}"]`);
        return clean(el?.getAttribute('content') || '');
      };
      const image = (selectors) => {
        for (const selector of selectors) {
          const el = document.querySelector(selector);
          const value = el?.currentSrc || el?.src || el?.getAttribute('src') || el?.getAttribute('data-src') || '';
          if (/^https?:\\/\\//.test(value)) return value;
        }
        return '';
      };
      const title = clean(document.title || '');
      const body = multiline(document.body?.innerText || '');
      const stripSite = (value) => clean(value)
        .replace(/[-_｜|]?\\s*抖音.*$/i, '')
        .replace(/的抖音主页.*$/i, '')
        .replace(/ - 小红书.*$/i, '');
      const looksLikeMetric = (value) => /^[0-9]+(?:\\.[0-9]+)?万?$/.test(clean(value).replace(/\\s/g, ''));
      const badTitleLines = new Set(['置顶', '共创', '刚刚看过', '抖音视频', '作品', '推荐', '喜欢', '合集', '短剧', '搜索 Ta 的作品', '日期筛选']);
      const usableVideoTitle = (value) => {
        const line = clean(value);
        if (!line || badTitleLines.has(line)) return false;
        if (looksLikeMetric(line)) return false;
        if (line.length < 6 && !line.includes('#')) return false;
        if (/^(点赞|评论|收藏|转发|发布时间|抖音号：|IP属地：)/.test(line)) return false;
        return /[\\u4e00-\\u9fffA-Za-z#]/.test(line);
      };
      const pickVideoTitle = (value) => {
        const lines = String(value || '').split(/\\n+/).map(clean).filter(Boolean).filter(usableVideoTitle);
        if (!lines.length) {
          const single = clean(value);
          return usableVideoTitle(single) ? single.slice(0, 160) : '';
        }
        lines.sort((a, b) => ((b.includes('#') ? 1 : 0) - (a.includes('#') ? 1 : 0)) || b.length - a.length);
        return lines[0].slice(0, 160);
      };
      const firstUrl = (value) => {
        if (!value) return '';
        if (typeof value === 'string') return value;
        if (Array.isArray(value)) {
          for (const item of value) {
            const url = firstUrl(item);
            if (url) return url;
          }
        }
        if (typeof value === 'object') {
          for (const key of ['url_list', 'urlList', 'uri', 'url']) {
            const url = firstUrl(value[key]);
            if (url) return url;
          }
        }
        return '';
      };
      const visibleProfileName = (bodyText) => {
        const lines = String(bodyText || '').split(/\\n+/).map(clean).filter(Boolean);
        const idx = lines.findIndex((line) => line.startsWith('抖音号：'));
        if (idx <= 0) return '';
        const skip = new Set(['关注', '粉丝', '获赞', '投稿', '搜索', '私信', '通知']);
        for (let i = idx - 1; i >= 0; i -= 1) {
          const line = lines[i];
          if (skip.has(line) || looksLikeMetric(line) || line.startsWith('读屏') || line === '充钻石') continue;
          if (line.length > 1 && line.length <= 40) return line;
        }
        return '';
      };
      const visibleSignature = (bodyText) => {
        const lines = String(bodyText || '').split(/\\n+/).map(clean).filter(Boolean);
        const idx = lines.findIndex((line) => line.startsWith('抖音号：'));
        if (idx < 0) return '';
        for (const line of lines.slice(idx + 1, idx + 12)) {
          if (['更多', '分享主页', '私信', '已关注', '关注', '作品', '推荐', '喜欢', '合集', '短剧'].includes(line)) break;
          if (line === '男' || line === '女' || line.startsWith('IP属地：') || line.includes('IP属地') || line.includes('省·') || line.includes('市·')) continue;
          if (/^[\\u4e00-\\u9fff·]+$/.test(line) && line.length <= 8) continue;
          if (/^[\\u4e00-\\u9fff]{2,4}[·省市区县][\\u4e00-\\u9fff·]{1,8}$/.test(line)) continue;
          if (/^[\\u4e00-\\u9fff·]{2,10}$/.test(line) && !/[，。,.!！?？:：|｜~]/.test(line)) continue;
          if (line.length >= 6) return line;
        }
        return '';
      };
      const fromState = () => {
        const scripts = Array.from(document.querySelectorAll('script'));
        const candidates = [];
        for (const script of scripts) {
          const id = script.id || '';
          const raw = script.textContent || '';
          if (!raw) continue;
          if (id === 'RENDER_DATA' || id === 'SIGI_STATE') {
            candidates.push(raw, decodeURIComponent(raw));
          } else if (raw.includes('aweme_id') || raw.includes('nickname') || raw.includes('signature')) {
            const match = raw.match(/\\{[\\s\\S]*\\}/);
            if (match) candidates.push(match[0]);
          }
        }
        const found = { videos: [] };
        const seen = new Set();
        const walk = (value) => {
          if (!value || typeof value !== 'object') return;
          if (Array.isArray(value)) {
            value.forEach(walk);
            return;
          }
          const nickname = value.nickname || value.name || value.user_name;
          const signature = value.signature || value.desc || value.description;
          const avatar = value.avatar_medium || value.avatar_thumb || value.avatar_larger || value.avatar;
          if (nickname && !found.name) found.name = stripSite(String(nickname));
          if (signature && !found.description && String(signature).length < 300) found.description = clean(String(signature));
          if (avatar && !found.avatar) found.avatar = firstUrl(avatar);
          const awemeId = value.aweme_id || value.awemeId;
          const desc = pickVideoTitle(value.desc || value.description || '');
          if (awemeId && desc && !seen.has(String(awemeId))) {
            seen.add(String(awemeId));
            found.videos.push({
              title: clean(String(desc)).slice(0, 160),
              url: 'https://www.douyin.com/video/' + awemeId,
              transcript: clean(String(desc)),
              opening_hook: clean(String(desc)).slice(0, 80),
              thumbnail: firstUrl(value.cover || value.video || value.images),
              likes: Number(value.digg_count || value.diggCount || 0),
              comments: Number(value.comment_count || value.commentCount || 0),
              collects: Number(value.collect_count || value.collectCount || 0),
              shares: Number(value.share_count || value.shareCount || 0),
              visual_notes: '从浏览器环境主页渲染数据自动采集；可进入详情后继续深度提取。'
            });
          }
          Object.values(value).forEach(walk);
        };
        for (const raw of candidates) {
          try {
            walk(JSON.parse(raw));
          } catch (_) {}
        }
        found.videos = found.videos.slice(0, 30);
        return found;
      };
      const state = fromState();
      const videos = [...(state.videos || [])];
      const seenHrefs = new Set(videos.map((item) => item.url).filter(Boolean));
      for (const anchor of Array.from(document.querySelectorAll('a[href]'))) {
        const href = anchor.href || '';
        if (!href || seenHrefs.has(href)) continue;
        if (!/douyin\\.com\\/(video|note)\\//.test(href) && !/[?&]modal_id=/.test(href)) continue;
        const card = anchor.closest('[data-e2e], li, div') || anchor;
        const cardText = card && (card.innerText || card.textContent || '');
        const titleText = pickVideoTitle(cardText) || pickVideoTitle(anchor.innerText || anchor.textContent || '');
        if (!titleText) continue;
        seenHrefs.add(href);
        videos.push({
          title: titleText.slice(0, 160),
          url: href,
          transcript: titleText,
          opening_hook: titleText.slice(0, 80),
          visual_notes: '从浏览器环境主页视频卡片自动采集；可进入详情后继续深度提取。',
          comment_notes: '',
          duration: '',
          likes: 0,
          comments: 0,
          collects: 0,
          shares: 0
        });
        if (videos.length >= 30) break;
      }
      let name = '';
      let description = '';
      let avatar = '';
      if (platform === 'douyin') {
        name = visibleProfileName(body) || text('[data-e2e="user-title"]') || text('[data-e2e="user-nickname"]') || text('h1') || state.name || stripSite(meta('og:title') || title);
        description = visibleSignature(body) || text('[data-e2e="user-desc"]') || state.description || meta('description') || meta('og:description');
        avatar = state.avatar || image(['[data-e2e="user-avatar"] img', 'img[alt*="头像"]', '[class*="avatar"] img']);
      } else if (platform === 'xiaohongshu') {
        name = text('.user-name') || text('[class*="user-name"]') || text('h1') || stripSite(meta('og:title') || title);
        description = text('.user-desc') || text('[class*="user-desc"]') || meta('description') || meta('og:description');
        avatar = meta('og:image') || image(['[class*="avatar"] img', 'img[alt*="头像"]', 'img']);
      } else {
        name = text('h1') || stripSite(meta('og:title') || title);
        description = meta('description') || meta('og:description');
        avatar = meta('og:image') || image(['img']);
      }
      return {
        profile_url: location.href,
        name: stripSite(name),
        description,
        avatar,
        videos,
        body_preview: body.slice(0, 3000),
      };
    }
    """
    profile = page.evaluate(script, platform) or {}
    if not profile.get("videos"):
        profile["videos"] = _extract_items(page, platform)
    profile["source"] = "browser_env_cloakbrowser_collect_profile"
    return profile


def _extract_video_sample(page, platform: str, captured_media_urls: Optional[list[str]] = None) -> dict:
    script = """
    (networkUrls) => {
      const clean = (value) => String(value || '').replace(/\\s+/g, ' ').trim();
      const meta = (name) => {
        const el = document.querySelector(`meta[property="${name}"], meta[name="${name}"]`);
        return clean(el?.getAttribute('content') || '');
      };
      const pick = (selectors) => {
        for (const selector of selectors) {
          const el = document.querySelector(selector);
          const value = clean(el?.innerText || el?.textContent || '');
          if (value) return value;
        }
        return '';
      };
      const uniq = (items) => Array.from(new Set((items || []).filter(Boolean)));
      const mediaCandidates = () => {
        const resources = performance.getEntriesByType('resource')
          .map((entry) => entry?.name || '')
          .filter(Boolean);
        const videoEl = document.querySelector('video');
        const videoSrc = clean(videoEl?.currentSrc || videoEl?.src || videoEl?.querySelector('source')?.src || '');
        const sources = Array.from(document.querySelectorAll('video source'))
          .map((el) => clean(el?.src || el?.getAttribute('src') || ''))
          .filter(Boolean);
        const all = uniq([videoSrc, ...sources, ...(networkUrls || []), ...resources]);
        const videoFirst = all.filter((url) => /douyinvod\\.com/i.test(url) && /media-video|video/i.test(url));
        const playable = all.filter((url) => /douyinvod\\.com/i.test(url) && /(media-|play|video|audio)/i.test(url));
        const fallback = all.filter((url) => /douyinvod\\.com/i.test(url));
        return uniq([...videoFirst, ...playable, ...fallback]).slice(0, 12);
      };
      const body = clean(document.body?.innerText || '');
      const title = meta('og:title') || pick(['[data-e2e="video-desc"]', 'h1', '.video-info-title', '.title']) || clean(document.title || '');
      const description = meta('description') || meta('og:description') || pick(['[data-e2e="video-desc"]']);
      const metric = (labels) => {
        for (const label of labels) {
          const patterns = [
            new RegExp('([0-9.]+\\\\s*万?)\\\\s*' + label),
            new RegExp(label + '\\\\s*([0-9.]+\\\\s*万?)')
          ];
          for (const pattern of patterns) {
            const match = body.match(pattern);
            if (match) return match[1].replace(/\\s/g, '');
          }
        }
        return '';
      };
      return {
        title,
        url: location.href,
        transcript: description,
        opening_hook: description ? description.slice(0, 80) : '',
        visual_notes: '通过浏览器环境账号打开视频页提取。可进入详情后继续深度提取。',
        comment_notes: body.slice(0, 1200),
        duration: '',
        likes_text: metric(['赞', '获赞', '点赞']),
        comments_text: metric(['评论']),
        collects_text: metric(['收藏']),
        shares_text: metric(['分享', '转发']),
        thumbnail: meta('og:image'),
        media_url: mediaCandidates()[0] || '',
        media_urls: mediaCandidates(),
        body_preview: body.slice(0, 2000),
      };
    }
    """
    video = page.evaluate(script, captured_media_urls or []) or {}
    video["source"] = f"browser_env_cloakbrowser_{platform or 'general'}_extract_video"
    return video


def _extract_video_comments(page, limit: int = 100) -> list[dict]:
    script = """
    (limit) => {
      const clean = (value) => String(value || '').replace(/\\s+/g, ' ').trim();
      const rows = [];
      const seen = new Set();
      const selectors = [
        '[data-e2e*="comment"]',
        '[class*="comment"]',
        '[id*="comment"]',
        'li',
        'div'
      ];
      const nodes = Array.from(document.querySelectorAll(selectors.join(',')));
      for (const node of nodes) {
        const text = clean(node.innerText || node.textContent || '');
        if (!text || text.length < 2 || text.length > 500) continue;
        if (/^(like|reply|share|comment|展开|收起|点赞|回复|分享)$/.test(text.toLowerCase())) continue;
        if (seen.has(text)) continue;
        seen.add(text);
        rows.push({
          platform_comment_id: node.getAttribute('data-id') || node.id || '',
          parent_comment_id: '',
          author_name: '',
          content: text,
          like_count: 0,
          reply_count: 0,
          created_at_platform: '',
          raw: { text }
        });
        if (rows.length >= limit) break;
      }
      return rows;
    }
    """
    return page.evaluate(script, max(1, min(int(limit or 100), 1000))) or []


def _attach_media_capture(page) -> list[str]:
    captured: list[str] = []
    seen: set[str] = set()

    def remember(url: str) -> None:
        if not url or url in seen:
            return
        if "douyinvod.com" not in url and "douyin.com/aweme" not in url:
            return
        seen.add(url)
        captured.append(url)

    try:
        page.on("request", lambda request: remember(request.url))
        page.on("response", lambda response: remember(response.url))
    except Exception:
        pass
    return captured


def _prepare_page_for_action(page, action: str) -> None:
    if action not in {"collect_profile", "check_creator_updates", "extract_video_sample", "extract_video_comments"}:
        return
    try:
        page.wait_for_timeout(2500)
        page.evaluate("window.scrollTo(0, Math.min(document.body.scrollHeight, 1800))")
        page.wait_for_timeout(1800)
        if action in {"extract_video_sample", "extract_video_comments"}:
            try:
                video = page.locator("video").first
                if video.count():
                    video.click(timeout=1200)
                    page.evaluate(
                        """
                        () => Promise.all(Array.from(document.querySelectorAll('video')).map((video) => {
                          video.muted = true;
                          return video.play().catch(() => null);
                        }))
                        """
                    )
                    page.wait_for_timeout(3500)
            except Exception:
                pass
        if action == "extract_video_comments":
            page.evaluate("window.scrollTo(0, Math.min(document.body.scrollHeight, 2600))")
            page.wait_for_timeout(1800)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(600)
    except Exception:
        return


def binary_info() -> dict:
    try:
        cloakbrowser = _import_cloakbrowser()
        info = cloakbrowser.binary_info()
        info["cache_dir"] = str(DEFAULT_CACHE_DIR)
        info["runtime_cache_dir"] = str(DEFAULT_CACHE_DIR)
        info["available"] = True
        return info
    except Exception as exc:
        return {
            "available": False,
            "installed": False,
            "error": str(exc),
            "cache_dir": str(DEFAULT_CACHE_DIR),
            "runtime_cache_dir": str(DEFAULT_CACHE_DIR),
        }


def ensure_installed() -> dict:
    cloakbrowser = _import_cloakbrowser()
    path = cloakbrowser.ensure_binary()
    info = cloakbrowser.binary_info()
    info.update({"available": True, "installed": Path(path).exists(), "binary_path": path, "runtime_cache_dir": str(DEFAULT_CACHE_DIR)})
    return info


def open_account_browser(account: dict, url: Optional[str] = None, focus: bool = True) -> dict:
    cloakbrowser = _import_cloakbrowser()
    binary = cloakbrowser.ensure_binary()
    profile_dir = _profile_dir(account)
    target_url = url or account.get("home_url") or "about:blank"
    if _debug_port_is_open(account):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.connect_over_cdp(_debug_endpoint(account))
            try:
                context = browser.contexts[0] if browser.contexts else browser.new_context()
                page = context.pages[0] if context.pages else context.new_page()
                if target_url and target_url != "about:blank" and page.url != target_url:
                    page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
                if focus:
                    page.bring_to_front()
                return {
                    "success": True,
                    "engine": "cloakbrowser",
                    "connection": "cdp_existing_browser",
                    "reused": True,
                    "pid": account.get("last_browser_pid"),
                    "binary_path": binary,
                    "profile_dir": str(profile_dir),
                    "debug_port": _account_debug_port(account),
                    "fingerprint_seed": _account_seed(account),
                    "url": page.url,
                    "focused": focus,
                }
            finally:
                browser.close()
    args = [
        binary,
        f"--user-data-dir={profile_dir}",
        * _stable_args(account, remote_debugging=True),
        "--new-window",
        target_url,
    ]
    proc = subprocess.Popen(args, cwd=str(PROJECT_ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {
        "success": True,
        "engine": "cloakbrowser",
        "pid": proc.pid,
        "binary_path": binary,
        "profile_dir": str(profile_dir),
        "debug_port": _account_debug_port(account),
        "fingerprint_seed": _account_seed(account),
        "url": target_url,
        "focused": focus,
    }


def _with_existing_context(account: dict, url: Optional[str], action: str) -> Optional[dict]:
    if not _debug_port_is_open(account):
        return None

    from playwright.sync_api import sync_playwright

    profile_dir = _profile_dir(account)
    target_url = url or account.get("home_url") or "about:blank"
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(_debug_endpoint(account))
        try:
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = context.pages[0] if context.pages else context.new_page()
            captured_media_urls = _attach_media_capture(page) if action == "extract_video_sample" else []
            if target_url and target_url != "about:blank":
                page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
            _prepare_page_for_action(page, action)
            title = page.title()
            cookies = _filter_cookies(context.cookies(), _domains_for_account(account))
            result = {
                "success": True,
                "engine": "cloakbrowser",
                "connection": "cdp_existing_browser",
                "action": action,
                "url": page.url,
                "title": title,
                "cookie_count": len(cookies),
                "profile_dir": str(profile_dir),
                "fingerprint_seed": _account_seed(account),
            }
            if action == "check_creator_updates":
                result["observed_items"] = _extract_items(page, account.get("platform") or "")
            if action == "collect_profile":
                result["profile"] = _extract_profile(page, account.get("platform") or "")
            if action == "extract_video_sample":
                result["video"] = _extract_video_sample(page, account.get("platform") or "", captured_media_urls)
            if action == "extract_video_comments":
                limit = int((account.get("options") or {}).get("comment_limit") or 100)
                result["comments"] = _extract_video_comments(page, limit)
            if action == "export_cookies":
                result["cookies"] = cookies
            return result
        finally:
            browser.close()


def run_with_context(account: dict, url: Optional[str] = None, headless: bool = False, action: str = "open_url") -> dict:
    cloakbrowser = _import_cloakbrowser()
    profile_dir = _profile_dir(account)
    target_url = url or account.get("home_url") or "about:blank"
    existing = _with_existing_context(account, target_url, action)
    if existing is not None:
        return existing
    context = None
    try:
        context = cloakbrowser.launch_persistent_context(
            profile_dir,
            headless=headless,
            stealth_args=False,
            args=_stable_args(account),
            viewport=None,
            humanize=True,
        )
        page = context.pages[0] if context.pages else context.new_page()
        captured_media_urls = _attach_media_capture(page) if action == "extract_video_sample" else []
        page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
        _prepare_page_for_action(page, action)
        title = page.title()
        cookies = _filter_cookies(context.cookies(), _domains_for_account(account))
        result = {
            "success": True,
            "engine": "cloakbrowser",
            "action": action,
            "url": page.url,
            "title": title,
            "cookie_count": len(cookies),
            "profile_dir": str(profile_dir),
            "fingerprint_seed": _account_seed(account),
        }
        if action == "check_creator_updates":
            result["observed_items"] = _extract_items(page, account.get("platform") or "")
        if action == "collect_profile":
            result["profile"] = _extract_profile(page, account.get("platform") or "")
        if action == "extract_video_sample":
            result["video"] = _extract_video_sample(page, account.get("platform") or "", captured_media_urls)
        if action == "extract_video_comments":
            limit = int((account.get("options") or {}).get("comment_limit") or 100)
            result["comments"] = _extract_video_comments(page, limit)
        return result
    finally:
        if context is not None:
            context.close()


def export_cookies(account: dict, url: Optional[str] = None) -> dict:
    cloakbrowser = _import_cloakbrowser()
    profile_dir = _profile_dir(account)
    target_url = url or account.get("home_url") or "about:blank"
    existing = _with_existing_context(account, target_url, "export_cookies")
    if existing is not None:
        cookies = existing.get("cookies") or []
        cookie_file = Path(account.get("cookie_file") or (DEFAULT_SESSION_DIR / f"{account['id']}.cookies.txt"))
        cookie_file.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# Netscape HTTP Cookie File",
            "# Generated by Zhanghaodanao CloakBrowser adapter. Do not share this file.",
            *[_cookie_line(cookie) for cookie in cookies],
            "",
        ]
        cookie_file.write_text("\n".join(lines), encoding="utf-8")
        return {
            "success": True,
            "engine": "cloakbrowser",
            "connection": "cdp_existing_browser",
            "path": str(cookie_file),
            "count": len(cookies),
            "url": existing.get("url") or target_url,
            "profile_dir": str(profile_dir),
        }
    context = None
    try:
        context = cloakbrowser.launch_persistent_context(
            profile_dir,
            headless=False,
            stealth_args=False,
            args=_stable_args(account),
            viewport=None,
            humanize=True,
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
        cookies = _filter_cookies(context.cookies(), _domains_for_account(account))
        cookie_file = Path(account.get("cookie_file") or (DEFAULT_SESSION_DIR / f"{account['id']}.cookies.txt"))
        cookie_file.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# Netscape HTTP Cookie File",
            "# Generated by Zhanghaodanao CloakBrowser adapter. Do not share this file.",
            *[_cookie_line(cookie) for cookie in cookies],
            "",
        ]
        cookie_file.write_text("\n".join(lines), encoding="utf-8")
        return {
            "success": True,
            "engine": "cloakbrowser",
            "path": str(cookie_file),
            "count": len(cookies),
            "url": page.url,
            "profile_dir": str(profile_dir),
        }
    finally:
        if context is not None:
            context.close()
