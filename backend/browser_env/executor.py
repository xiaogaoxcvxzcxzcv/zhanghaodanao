"""Lightweight browser task executor and monitor/download task planner."""

from typing import Optional

from .locks import acquire_account_lock, release_account_lock
from .logs import append_job_log

LOGIN_REQUIRED_STATUSES = {"logged_out", "needs_login", "expired"}
SUPPORTED_ACTIONS = {
    "open_account_browser",
    "open_url",
    "open_creator_home",
    "collect_profile",
    "extract_video_sample",
    "extract_video_comments",
    "check_login",
    "export_cookies",
    "check_creator_updates",
    "download_new_items",
    "download_item",
}


def _item_identity(item: dict) -> str:
    return str(
        item.get("platform_item_id")
        or item.get("item_id")
        or item.get("id")
        or item.get("aweme_id")
        or item.get("note_id")
        or item.get("url")
        or ""
    ).strip()


def _normalize_item(item: dict) -> dict:
    identity = _item_identity(item)
    return {
        "platform_item_id": identity,
        "url": item.get("url") or item.get("share_url") or item.get("web_url") or "",
        "title": item.get("title") or item.get("desc") or item.get("caption") or "",
        "caption": item.get("caption") or item.get("desc") or item.get("title") or "",
        "tags": item.get("tags") or [],
        "published_at": item.get("published_at") or item.get("create_time") or "",
        "raw": item,
    }


def _mark_job(service, job: dict, status: str, result: Optional[dict] = None, error: Optional[str] = None, message: Optional[str] = None) -> dict:
    job["status"] = status
    job["updated_at"] = service._now()
    if result is not None:
        job["result"] = result
    if error is not None:
        job["error"] = error
    if message is not None:
        job["message"] = message
    if status in service.TERMINAL_JOB_STATUSES or status in {"needs_login", "needs_verify"}:
        job["finished_at"] = service._now()
    service._write_job(job)
    append_job_log(job["id"], message or f"任务状态更新为 {status}", "error" if error else "info", {"status": status})
    return job


def _desktop_pending_result(job: dict, account: dict, action_hint: str) -> dict:
    return {
        "requires_desktop_browser": True,
        "action_hint": action_hint,
        "browser_command": job.get("browser_command"),
        "account_id": account["id"],
        "platform": account["platform"],
    }


def _cloak_result(service, job: dict, account: dict, action: str) -> dict:
    from . import cloak_adapter

    url = job.get("url") or account.get("home_url")
    if action in {"open_account_browser", "open_url", "open_creator_home"}:
        return cloak_adapter.open_account_browser(account, url, True)
    if action in {"check_login", "collect_profile", "extract_video_sample", "extract_video_comments"}:
        return cloak_adapter.run_in_worker(cloak_adapter.run_with_context, account, url, False, action)
    if action == "export_cookies":
        return cloak_adapter.run_in_worker(cloak_adapter.export_cookies, account, url)
    raise service.BrowserEnvError(f"CloakBrowser 暂不支持动作: {action}")


def _complete_check_creator_updates(service, job: dict, account: dict, submitted_result: dict) -> dict:
    observed_items = submitted_result.get("observed_items") or submitted_result.get("items") or []
    last_seen = set(str(item) for item in (job.get("options") or {}).get("last_seen_item_ids", []))
    normalized = [_normalize_item(item) for item in observed_items if _item_identity(item)]
    new_items = [item for item in normalized if item["platform_item_id"] not in last_seen]
    auto_download = (job.get("options") or {}).get("auto_download", True)

    if auto_download:
        for item in new_items:
            child = service.create_download_job_for_item(job, account, item)
            item["download_job_id"] = child["id"]

    result = {
        "has_updates": bool(new_items),
        "new_items": new_items,
        "latest_seen_item_ids": [item["platform_item_id"] for item in normalized],
        "source_module": (job.get("options") or {}).get("source_module") or job.get("source_module") or "",
    }
    completed = _mark_job(service, job, "success", result=result, message="博主更新检查完成")
    service._update_monitor(
        job["id"],
        {
            "status": "success",
            "result": result,
            "last_seen_item_ids": result["latest_seen_item_ids"],
        },
    )
    return completed


def execute_job(job_id: str) -> dict:
    from . import service

    job = service.get_browser_job(job_id)
    account = service.get_account(job.get("account_id"))
    action = job.get("action")
    if action not in SUPPORTED_ACTIONS:
        return _mark_job(service, job, "failed", error=f"暂不支持的浏览器动作: {action}", message="任务执行失败")

    acquired, current_lock = acquire_account_lock(account["id"], job["id"])
    if not acquired:
        job["status"] = "queued"
        job["message"] = f"账号正在被任务 {current_lock.get('locked_by')} 使用，等待执行"
        job["updated_at"] = service._now()
        service._write_job(job)
        append_job_log(job["id"], "账号锁被占用，任务保持排队", "warning", current_lock)
        return job

    final_job = job
    should_release = True
    try:
        _mark_job(service, job, "running", message="任务开始执行")

        if account.get("login_status") in LOGIN_REQUIRED_STATUSES and action not in {"open_account_browser", "check_login"}:
            result = _desktop_pending_result(job, account, "open_for_login")
            final_job = _mark_job(service, job, "needs_login", result=result, message="账号需要登录后才能继续")
            return final_job

        if action == "open_account_browser":
            result = _cloak_result(service, job, account, action)
            final_job = _mark_job(service, job, "success", result=result, message="已通过 CloakBrowser 打开账号浏览器")
            return final_job

        if action in {"open_url", "open_creator_home", "check_login", "export_cookies", "collect_profile", "extract_video_sample", "extract_video_comments"}:
            result = _cloak_result(service, job, account, action)
            if action == "check_login" and result.get("cookie_count", 0) <= 0:
                final_job = _mark_job(service, job, "needs_login", result=result, message="账号需要登录")
                return final_job
            if action == "collect_profile" and not result.get("profile"):
                final_job = _mark_job(service, job, "failed", result=result, error="未采集到博主资料", message="主页采集失败")
                return final_job
            if action == "extract_video_sample" and not result.get("video"):
                final_job = _mark_job(service, job, "failed", result=result, error="未提取到视频信息", message="视频提取失败")
                return final_job
            final_job = _mark_job(service, job, "success", result=result, message="CloakBrowser 动作执行完成")
            return final_job

        if action == "check_creator_updates":
            observed_items = (job.get("options") or {}).get("observed_items")
            if observed_items is not None:
                final_job = _complete_check_creator_updates(service, job, account, {"observed_items": observed_items})
                return final_job
            from . import cloak_adapter

            result = cloak_adapter.run_in_worker(cloak_adapter.run_with_context, account, job.get("url"), False, "check_creator_updates")
            final_job = _complete_check_creator_updates(service, job, account, {"observed_items": result.get("observed_items", [])})
            return final_job

        if action == "download_new_items":
            items = (job.get("options") or {}).get("items") or []
            downloads = [service.create_download_job_for_item(job, account, _normalize_item(item)) for item in items if _item_identity(item)]
            final_job = _mark_job(
                service,
                job,
                "success",
                result={"download_job_ids": [item["id"] for item in downloads], "count": len(downloads)},
                message="新增作品下载任务已排队",
            )
            return final_job

        if action == "download_item":
            result = _desktop_pending_result(job, account, "download_item")
            result["download_request"] = (job.get("options") or {}).get("item") or job.get("options") or {}
            final_job = _mark_job(service, job, "running", result=result, message="等待下载执行器处理作品")
            should_release = False
            return final_job

        final_job = _mark_job(service, job, "failed", error=f"未实现的动作: {action}", message="任务执行失败")
        return final_job
    except Exception as exc:
        final_job = _mark_job(service, job, "failed", error=str(exc), message="CloakBrowser 执行失败")
        return final_job
    finally:
        if should_release or final_job.get("status") != "running":
            release_account_lock(account["id"], job["id"])


def complete_job_with_result(job_id: str, submitted_result: dict, status: str = "success", error: Optional[str] = None, message: Optional[str] = None) -> dict:
    from . import service

    job = service.get_browser_job(job_id)
    account = service.get_account(job.get("account_id"))
    if error or status == "failed":
        completed = _mark_job(service, job, "failed", result=submitted_result, error=error or "桌面端执行失败", message=message or "任务执行失败")
        release_account_lock(account["id"], job["id"])
        return completed
    if job.get("action") == "check_creator_updates":
        completed = _complete_check_creator_updates(service, job, account, submitted_result)
        release_account_lock(account["id"], job["id"])
        return completed
    completed = _mark_job(service, job, status, result=submitted_result, message=message or "任务结果已提交")
    release_account_lock(account["id"], job["id"])
    return completed
