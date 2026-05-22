"""
账号智慧大脑 — 监控任务 API（P1 占位）

未来实现：定时复采博主、定时重新拆解、技能包自动更新等
"""
from fastapi import APIRouter

from models.common import ok

router = APIRouter(prefix="/accounts/{account_id}/monitors", tags=["monitors"])


@router.get("")
async def list_monitors(account_id: str):
    """列出账号下所有监控任务（P1 占位）"""
    return ok([])


@router.post("")
async def create_monitor(account_id: str):
    """创建监控任务（P1 占位）"""
    return ok({"id": "placeholder", "message": "监控任务功能将在后续版本提供"})


@router.get("/{monitor_id}")
async def get_monitor(account_id: str, monitor_id: str):
    """获取监控任务详情（P1 占位）"""
    return ok({"id": monitor_id, "status": "placeholder"})


@router.put("/{monitor_id}")
async def update_monitor(account_id: str, monitor_id: str):
    """更新监控任务（P1 占位）"""
    return ok({"id": monitor_id, "message": "监控任务功能将在后续版本提供"})


@router.delete("/{monitor_id}")
async def delete_monitor(account_id: str, monitor_id: str):
    """删除监控任务（P1 占位）"""
    return ok({"deleted": True})
