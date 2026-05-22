"""
账号 CRUD 路由

- POST   /accounts          创建账号（UUID+目录+brain.db+global.db）
- GET    /accounts          列表
- GET    /accounts/{aid}    详情
- PUT    /accounts/{aid}    更新
- DELETE /accounts/{aid}    删除（关闭brain.db+删文件+删记录）
- GET    /accounts/{aid}/stats 统计
"""
from fastapi import APIRouter, HTTPException

from db import db_manager
from models.account import AccountCreate, AccountResponse, AccountUpdate
from models.common import ok

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.post("")
async def create_account(payload: AccountCreate):
    """创建新账号"""
    account = db_manager.create_account(payload)
    return ok(AccountResponse(**account).model_dump())


@router.get("")
async def list_accounts():
    """列出所有账号"""
    accounts = [AccountResponse(**item).model_dump() for item in db_manager.global_db.list_accounts()]
    return ok(accounts)


@router.get("/{account_id}")
async def get_account(account_id: str):
    """获取账号详情"""
    account = db_manager.global_db.get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="账号不存在")
    return ok(AccountResponse(**account).model_dump())


@router.put("/{account_id}")
async def update_account(account_id: str, payload: AccountUpdate):
    """更新账号信息"""
    account = db_manager.global_db.update_account(
        account_id,
        payload.model_dump(exclude_unset=True),
    )
    if not account:
        raise HTTPException(status_code=404, detail="账号不存在")
    return ok(AccountResponse(**account).model_dump())


@router.delete("/{account_id}")
async def delete_account(account_id: str):
    """删除账号（含数据目录）"""
    deleted = db_manager.delete_account(account_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="账号不存在")
    return ok({"success": True})


@router.get("/{account_id}/stats")
async def get_account_stats(account_id: str):
    """获取账号统计信息"""
    if not db_manager.global_db.get_account(account_id):
        raise HTTPException(status_code=404, detail="账号不存在")
    brain = db_manager.get_brain_db(account_id)
    return ok(brain.get_stats())
