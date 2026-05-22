"""Browser engine registry for the reusable browser environment center."""

import os


DEFAULT_ENGINE_ID = os.getenv("ZHANGHAODANAO_BROWSER_ENGINE", "electron")
PRIMARY_AUTOMATION_ENGINE_ID = "cloakbrowser"


BROWSER_ENGINES = {
    "electron": {
        "id": "electron",
        "label": "Electron Chromium",
        "role": "desktop_login_shell",
        "status": "active",
        "description": "当前用于用户可见扫码登录、账号窗口管理和长期 profile 保存。",
        "notes": [
            "适合用户手动登录、扫码、验证。",
            "当前已经接入 Electron IPC。",
            "不是最终自动化采集执行引擎。",
        ],
    },
    "cloakbrowser": {
        "id": "cloakbrowser",
        "label": "CloakBrowser",
        "role": "primary_automation_engine",
        "status": "active",
        "description": "当前接入的 Playwright/Puppeteer 兼容 Chromium 执行引擎。",
        "source": "https://github.com/CloakHQ/CloakBrowser",
        "manager_source": "https://github.com/CloakHQ/CloakBrowser-Manager",
        "package_names": {
            "python": "cloakbrowser",
            "node": "cloakbrowser",
        },
        "env_vars": [
            "CLOAKBROWSER_BINARY_PATH",
            "CLOAKBROWSER_CACHE_DIR",
            "CLOAKBROWSER_AUTO_UPDATE",
            "CLOAKBROWSER_SKIP_CHECKSUM",
        ],
        "integration_rules": [
            "已经作为 BrowserTaskExecutor 的 adapter 接入，不让业务板块直接依赖 CloakBrowser。",
            "账号、锁、任务、日志、结果回写仍由浏览器环境中心统一管理。",
            "优先使用 persistent context，并绑定浏览器环境中心的 profile_dir。",
            "二进制授权和分发策略上线前必须复核，不直接默认打包第三方 binary。",
        ],
    },
}


def list_engine_configs() -> list[dict]:
    return list(BROWSER_ENGINES.values())


def get_engine_config(engine_id: str) -> dict | None:
    return BROWSER_ENGINES.get(engine_id)
