"""
数据库初始化与迁移

负责：
1. GlobalDB 的 user_accounts 表初始化
2. BrainDB 的8个 Collection 初始化（通过 pyseekdb）
3. 版本迁移预留
"""
from config import DATA_DIR, GLOBAL_DB_PATH
from db.global_db import GlobalDB
from db.brain_db import BrainDB


def init_global_db() -> GlobalDB:
    """初始化全局数据库（user_accounts 表）"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = GlobalDB()
    db.init()
    return db


def init_brain_db(account_id: str) -> BrainDB:
    """初始化某个账号的 BrainDB（含8个 Collection）"""
    return BrainDB(account_id)


def run_migrations() -> None:
    """
    数据库迁移入口
    未来版本升级时在此添加迁移逻辑
    """
    # 预留：v0.1 → v0.2 迁移等
    pass
