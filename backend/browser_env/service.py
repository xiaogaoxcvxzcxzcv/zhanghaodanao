"""Core storage and task contract for persistent account browsers."""

import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import DATA_DIR

from .engines import DEFAULT_ENGINE_ID, PRIMARY_AUTOMATION_ENGINE_ID, list_engine_configs
from .platforms import ALLOWED_PURPOSES, get_platform_config, list_platform_configs
from .schemas import (
    BrowserAccountCreate,
    BrowserAccountUpdate,
    BrowserActionRequest,
    BrowserJobResultSubmit,
    BrowserJobStatusUpdate,
    BrowserOpenRequest,
    BrowserStatusUpdate,
)
from .logs import append_job_log, read_job_logs

BASE_DIR = Path(os.getenv("ZHANGHAODANAO_HOME") or (DATA_DIR / "browser_env"))
BROWSER_ACCOUNTS_DIR = BASE_DIR / "browser_accounts"
BROWSER_PROFILES_DIR = BASE_DIR / "browser_profiles"
BROWSER_COOKIES_DIR = BASE_DIR / "browser_cookies"
BROWSER_JOBS_DIR = BASE_DIR / "browser_jobs"
BROWSER_MONITORS_DIR = BASE_DIR / "browser_monitors"
BROWSER_DOWNLOADS_DIR = BASE_DIR / "browser_downloads"

TERMINAL_JOB_STATUSES = {"success", "failed", "cancelled"}


class BrowserEnvError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class BrowserEnvNotFoundError(BrowserEnvError):
    def __init__(self, message: str):
        super().__init__(message, status_code=404)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_dirs() -> None:
    for path in (
        BROWSER_ACCOUNTS_DIR,
        BROWSER_PROFILES_DIR,
        BROWSER_COOKIES_DIR,
        BROWSER_JOBS_DIR,
        BROWSER_MONITORS_DIR,
        BROWSER_DOWNLOADS_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)


def _account_path(account_id: str) -> Path:
    return BROWSER_ACCOUNTS_DIR / f"{account_id}.json"


def _job_path(job_id: str) -> Path:
    return BROWSER_JOBS_DIR / f"{job_id}.json"


def _monitor_path(job_id: str) -> Path:
    return BROWSER_MONITORS_DIR / f"{job_id}.json"


def _download_path(job_id: str) -> Path:
    return BROWSER_DOWNLOADS_DIR / f"{job_id}.json"


def _read_json(path: Path) -> Optional[dict]:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict) -> None:
    _ensure_dirs()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_account(account: dict) -> None:
    _write_json(_account_path(account["id"]), account)


def _write_job(job: dict) -> None:
    _write_json(_job_path(job["id"]), job)


def _write_monitor(row: dict) -> None:
    _write_json(_monitor_path(row["id"]), row)


def _write_download(row: dict) -> None:
    _write_json(_download_path(row["id"]), row)


def _read_download(job_id: str) -> Optional[dict]:
    return _read_json(_download_path(job_id))


def _update_monitor(job_id: str, patch: dict) -> None:
    row = _read_json(_monitor_path(job_id))
    if not row:
        return
    row.update(patch)
    row["updated_at"] = _now()
    _write_monitor(row)


def _update_download(job_id: str, patch: dict) -> None:
    row = _read_download(job_id)
    if not row:
        return
    row.update(patch)
    row["updated_at"] = _now()
    _write_download(row)


def _profile_key(platform: str, account_id: str) -> str:
    return f"zhanghaodanao:{platform}:{account_id}"


def _profile_dir(platform: str, account_id: str) -> Path:
    return BROWSER_PROFILES_DIR / platform / account_id


def _cookie_file(platform: str, account_id: str) -> Path:
    return BROWSER_COOKIES_DIR / f"{platform}_{account_id}.txt"


def _validate_platform(platform: str) -> dict:
    config = get_platform_config(platform)
    if not config:
        raise BrowserEnvError("暂不支持的平台")
    return config


def _normalize_purpose(purpose: list[str]) -> list[str]:
    values = [item for item in purpose if item in ALLOWED_PURPOSES]
    return values or ["general"]


def _electron_open_payload(account: dict, url: Optional[str] = None, focus: bool = True) -> dict:
    platform_cfg = _validate_platform(account["platform"])
    target_url = url or account.get("home_url") or platform_cfg["home_url"]
    return {
        "accountId": account["id"],
        "platform": account["platform"],
        "profileKey": account["profile_key"],
        "profileDir": account["profile_dir"],
        "url": target_url,
        "title": account.get("display_name") or platform_cfg["label"],
        "focus": focus,
        "domains": platform_cfg["domains"],
    }


def list_platforms() -> list[dict]:
    return list_platform_configs()


def list_browser_engines() -> dict:
    from . import cloak_adapter

    return {
        "default_engine_id": DEFAULT_ENGINE_ID,
        "primary_automation_engine_id": PRIMARY_AUTOMATION_ENGINE_ID,
        "engines": list_engine_configs(),
        "cloakbrowser_runtime": cloak_adapter.binary_info(),
    }


def install_cloakbrowser_runtime() -> dict:
    from . import cloak_adapter

    try:
        return cloak_adapter.ensure_installed()
    except Exception as exc:
        raise BrowserEnvError(f"CloakBrowser 安装失败: {exc}") from exc


def get_render_runtime() -> dict:
    from . import cloak_adapter

    try:
        info = cloak_adapter.ensure_installed()
    except Exception as exc:
        raise BrowserEnvError(f"CloakBrowser 渲染运行时不可用: {exc}") from exc
    render_profile_dir = cloak_adapter.DEFAULT_SESSION_DIR / "render_profile"
    render_profile_dir.mkdir(parents=True, exist_ok=True)
    return {
        "success": True,
        "engine": "cloakbrowser",
        "browser_executable": info.get("binary_path"),
        "profile_dir": str(render_profile_dir),
        "cache_dir": info.get("runtime_cache_dir") or info.get("cache_dir"),
        "version": info.get("version"),
        "platform": info.get("platform"),
        "remotion_config": {
            "browser_executable": info.get("binary_path"),
        },
    }


def get_account(account_id: str) -> dict:
    account = _read_json(_account_path(account_id))
    if not account:
        raise BrowserEnvNotFoundError("浏览器账号不存在")
    return account


def list_accounts() -> list[dict]:
    _ensure_dirs()
    rows = []
    for file in sorted(BROWSER_ACCOUNTS_DIR.glob("*.json")):
        try:
            rows.append(json.loads(file.read_text(encoding="utf-8")))
        except Exception:
            continue
    rows.sort(key=lambda item: item.get("updated_at") or item.get("created_at") or "", reverse=True)
    return rows


def create_account(req: BrowserAccountCreate) -> dict:
    platform_cfg = _validate_platform(req.platform)
    account_id = str(uuid.uuid4())
    now = _now()
    profile_dir = _profile_dir(req.platform, account_id)
    profile_dir.mkdir(parents=True, exist_ok=True)
    account = {
        "id": account_id,
        "platform": req.platform,
        "platform_label": platform_cfg["label"],
        "display_name": req.display_name or f"{platform_cfg['label']}账号-待登录",
        "purpose": _normalize_purpose(req.purpose),
        "profile_key": _profile_key(req.platform, account_id),
        "profile_dir": str(profile_dir),
        "browser_engine": DEFAULT_ENGINE_ID,
        "automation_engine": PRIMARY_AUTOMATION_ENGINE_ID,
        "home_url": req.home_url or platform_cfg["home_url"],
        "cookie_file": str(_cookie_file(req.platform, account_id)),
        "login_status": "unknown",
        "session_status": "closed",
        "keep_open": req.keep_open,
        "notes": req.notes or "",
        "last_opened_at": None,
        "last_checked_at": None,
        "last_used_at": None,
        "created_at": now,
        "updated_at": now,
    }
    _write_account(account)
    return account


def update_account(account_id: str, req: BrowserAccountUpdate) -> dict:
    account = get_account(account_id)
    patch = req.model_dump(exclude_none=True)
    if "purpose" in patch:
        patch["purpose"] = _normalize_purpose(patch["purpose"])
    account.update(patch)
    account["updated_at"] = _now()
    _write_account(account)
    return account


def delete_account(account_id: str, delete_profile: bool = False) -> dict:
    account = get_account(account_id)
    _account_path(account_id).unlink()
    if delete_profile:
        profile_dir = Path(account.get("profile_dir") or "")
        try:
            profile_dir.resolve().relative_to(BROWSER_PROFILES_DIR.resolve())
        except Exception as exc:
            raise BrowserEnvError("浏览器档案目录不安全，已取消删除") from exc
        if profile_dir.exists():
            shutil.rmtree(profile_dir)
    return {"success": True}


def request_open_account(account_id: str, req: BrowserOpenRequest) -> dict:
    account = get_account(account_id)
    from . import cloak_adapter

    try:
        opened = cloak_adapter.open_account_browser(account, req.url, req.focus)
    except Exception as exc:
        raise BrowserEnvError(f"CloakBrowser 打开失败: {exc}") from exc
    now = _now()
    account["session_status"] = "ready" if opened.get("success") else "error"
    account["last_opened_at"] = now
    account["last_used_at"] = now
    account["browser_engine"] = "cloakbrowser"
    account["last_browser_pid"] = opened.get("pid")
    account["last_browser_debug_port"] = opened.get("debug_port")
    account["updated_at"] = now
    _write_account(account)
    return {
        "success": bool(opened.get("success")),
        "account": account,
        "engine": "cloakbrowser",
        "opened": opened,
        "electron": _electron_open_payload(account, req.url, req.focus),
        "message": "已通过 CloakBrowser 打开账号浏览器",
    }


def update_account_status(account_id: str, req: BrowserStatusUpdate) -> dict:
    account = get_account(account_id)
    patch = req.model_dump(exclude_none=True)
    account.update(patch)
    if req.login_status is not None:
        account["last_checked_at"] = _now()
    account["last_used_at"] = _now()
    account["updated_at"] = _now()
    _write_account(account)
    return account


def request_export_cookies(account_id: str) -> dict:
    account = get_account(account_id)
    from . import cloak_adapter

    try:
        exported = cloak_adapter.run_in_worker(cloak_adapter.export_cookies, account, account.get("home_url"))
    except Exception as exc:
        raise BrowserEnvError(f"CloakBrowser 导出 Cookie 失败: {exc}") from exc
    account["login_status"] = "logged_in" if exported.get("count", 0) > 0 else "needs_login"
    account["session_status"] = "ready"
    account["last_checked_at"] = _now()
    account["last_used_at"] = _now()
    account["updated_at"] = _now()
    _write_account(account)
    payload = _electron_open_payload(account, account.get("home_url"), False)
    payload["cookieFile"] = account.get("cookie_file")
    return {
        "success": bool(exported.get("success")),
        "account": account,
        "engine": "cloakbrowser",
        "exported": exported,
        "electron": payload,
        "message": "已通过 CloakBrowser 导出 Cookie",
    }


def run_browser_action(req: BrowserActionRequest) -> dict:
    account = get_account(req.account_id)
    if req.platform != account.get("platform"):
        raise BrowserEnvError("任务平台和账号平台不一致")

    now = _now()
    job_id = str(uuid.uuid4())
    job = {
        "id": job_id,
        "account_id": req.account_id,
        "platform": req.platform,
        "action": req.action,
        "url": req.url,
        "options": req.options,
        "status": "queued",
        "result": None,
        "error": None,
        "message": "",
        "source_module": req.options.get("source_module", ""),
        "creator_id": req.options.get("creator_id", ""),
        "auto_download": req.options.get("auto_download", True),
        "parent_job_id": req.options.get("parent_job_id"),
        "browser_command": _electron_open_payload(account, req.url, True),
        "created_at": now,
        "updated_at": now,
        "finished_at": None,
    }
    _write_job(job)
    append_job_log(job_id, "浏览器动作已登记", data={"action": req.action, "source_module": job["source_module"]})
    if req.action == "check_creator_updates":
        _write_monitor(
            {
                "id": job_id,
                "job_id": job_id,
                "account_id": req.account_id,
                "platform": req.platform,
                "creator_id": req.options.get("creator_id", ""),
                "url": req.url,
                "source_module": req.options.get("source_module", ""),
                "last_seen_item_ids": req.options.get("last_seen_item_ids", []),
                "auto_download": req.options.get("auto_download", True),
                "status": "queued",
                "created_at": now,
                "updated_at": now,
            }
        )

    from .executor import execute_job

    job = execute_job(job_id)
    return {
        "job_id": job_id,
        "status": job.get("status", "queued"),
        "job": job,
        "message": job.get("message") or "浏览器动作已登记",
    }


def get_browser_job(job_id: str) -> dict:
    job = _read_json(_job_path(job_id))
    if not job:
        raise BrowserEnvNotFoundError("浏览器任务不存在")
    return job


def list_browser_jobs(limit: int = 50, account_id: Optional[str] = None) -> list[dict]:
    _ensure_dirs()
    rows = []
    for file in sorted(BROWSER_JOBS_DIR.glob("*.json")):
        try:
            job = json.loads(file.read_text(encoding="utf-8"))
        except Exception:
            continue
        if account_id and job.get("account_id") != account_id:
            continue
        rows.append(job)
    rows.sort(key=lambda item: item.get("updated_at") or item.get("created_at") or "", reverse=True)
    return rows[: max(1, min(limit, 200))]


def update_browser_job_status(job_id: str, req: BrowserJobStatusUpdate) -> dict:
    job = get_browser_job(job_id)
    patch = req.model_dump(exclude_none=True)
    job.update(patch)
    job["updated_at"] = _now()
    if req.status in TERMINAL_JOB_STATUSES:
        job["finished_at"] = _now()
    _write_job(job)
    append_job_log(job_id, req.message or f"任务状态更新为 {req.status}", "error" if req.error else "info", patch)
    return job


def complete_browser_job(job_id: str, req: BrowserJobResultSubmit) -> dict:
    from .executor import complete_job_with_result

    job = complete_job_with_result(
        job_id,
        submitted_result=req.result,
        status=req.status,
        error=req.error,
        message=req.message,
    )
    if job.get("action") == "check_creator_updates":
        _update_monitor(
            job_id,
            {
                "status": job.get("status"),
                "result": job.get("result"),
                "error": job.get("error"),
                "last_seen_item_ids": (job.get("result") or {}).get("latest_seen_item_ids", []),
            },
        )
    if job.get("action") == "download_item":
        result = job.get("result") or {}
        _update_download(
            job_id,
            {
                "status": job.get("status"),
                "media_path": result.get("media_path") or result.get("file_path") or "",
                "result": result,
                "error": job.get("error"),
            },
        )
    return job


def execute_browser_job(job_id: str) -> dict:
    from .executor import execute_job

    return execute_job(job_id)


def get_browser_job_logs(job_id: str, limit: int = 200) -> list[dict]:
    get_browser_job(job_id)
    return read_job_logs(job_id, limit=limit)


def create_download_job_for_item(parent_job: dict, account: dict, item: dict) -> dict:
    now = _now()
    job_id = str(uuid.uuid4())
    item_url = item.get("url") or parent_job.get("url")
    options = {
        "item": item,
        "source_module": parent_job.get("source_module") or (parent_job.get("options") or {}).get("source_module", ""),
        "creator_id": parent_job.get("creator_id") or (parent_job.get("options") or {}).get("creator_id", ""),
        "parent_job_id": parent_job["id"],
    }
    job = {
        "id": job_id,
        "account_id": account["id"],
        "platform": account["platform"],
        "action": "download_item",
        "url": item_url,
        "options": options,
        "status": "queued",
        "result": None,
        "error": None,
        "message": "由更新检查自动创建下载任务",
        "source_module": options["source_module"],
        "creator_id": options["creator_id"],
        "auto_download": False,
        "parent_job_id": parent_job["id"],
        "browser_command": _electron_open_payload(account, item_url, True),
        "created_at": now,
        "updated_at": now,
        "finished_at": None,
    }
    _write_job(job)
    _write_download(
        {
            "id": job_id,
            "job_id": job_id,
            "parent_job_id": parent_job["id"],
            "account_id": account["id"],
            "platform": account["platform"],
            "creator_id": options["creator_id"],
            "source_module": options["source_module"],
            "item": item,
            "status": "queued",
            "media_path": "",
            "created_at": now,
            "updated_at": now,
        }
    )
    append_job_log(job_id, "由更新检查自动创建下载任务", data={"parent_job_id": parent_job["id"], "item": item})
    return job


def retry_browser_job(job_id: str) -> dict:
    job = get_browser_job(job_id)
    account = get_account(job.get("account_id"))
    now = _now()
    new_job = {
        **job,
        "id": str(uuid.uuid4()),
        "status": "queued",
        "result": None,
        "error": None,
        "message": "由失败任务重试创建",
        "browser_command": _electron_open_payload(account, job.get("url"), True),
        "created_at": now,
        "updated_at": now,
        "finished_at": None,
        "retry_of": job_id,
    }
    _write_job(new_job)
    append_job_log(new_job["id"], "由失败任务重试创建", data={"retry_of": job_id})
    from .executor import execute_job

    new_job = execute_job(new_job["id"])
    return {"job_id": new_job["id"], "status": new_job.get("status", "queued"), "job": new_job}
