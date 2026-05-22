"""Platform defaults for persistent browser account environments."""

PLATFORMS = {
    "douyin": {
        "label": "抖音",
        "home_url": "https://www.douyin.com/",
        "domains": ["douyin.com", "amemv.com", "snssdk.com"],
        "entry_urls": [
            {"id": "front", "label": "抖音前台", "url": "https://www.douyin.com/"},
            {"id": "creator", "label": "抖音创作者后台", "url": "https://creator.douyin.com/"},
        ],
    },
    "xiaohongshu": {
        "label": "小红书",
        "home_url": "https://www.xiaohongshu.com/",
        "domains": ["xiaohongshu.com", "xhscdn.com"],
        "entry_urls": [
            {"id": "front", "label": "小红书前台", "url": "https://www.xiaohongshu.com/"},
            {"id": "creator", "label": "小红书创作服务平台", "url": "https://creator.xiaohongshu.com/"},
        ],
    },
    "wechat_channels": {
        "label": "视频号",
        "home_url": "https://channels.weixin.qq.com/",
        "domains": ["weixin.qq.com", "qq.com"],
        "entry_urls": [
            {"id": "front", "label": "视频号助手", "url": "https://channels.weixin.qq.com/"},
        ],
    },
    "bilibili": {
        "label": "B站",
        "home_url": "https://www.bilibili.com/",
        "domains": ["bilibili.com"],
        "entry_urls": [
            {"id": "front", "label": "B站前台", "url": "https://www.bilibili.com/"},
            {"id": "creator", "label": "B站创作中心", "url": "https://member.bilibili.com/platform/home"},
        ],
    },
    "kuaishou": {
        "label": "快手",
        "home_url": "https://www.kuaishou.com/",
        "domains": ["kuaishou.com"],
        "entry_urls": [
            {"id": "front", "label": "快手前台", "url": "https://www.kuaishou.com/"},
            {"id": "creator", "label": "快手创作者服务平台", "url": "https://cp.kuaishou.com/"},
        ],
    },
}

ALLOWED_PURPOSES = {"collect", "download", "publish", "monitor", "general"}


def list_platform_configs() -> list[dict]:
    return [{"id": key, **value} for key, value in PLATFORMS.items()]


def get_platform_config(platform: str) -> dict | None:
    return PLATFORMS.get(platform)
