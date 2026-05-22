"""
数据库管理器

- GlobalDB: 全局 user_accounts 表
- BrainDB: 每个账号独立的知识库（8张表）
"""
from pathlib import Path
from datetime import datetime, timezone
from shutil import rmtree
from typing import Dict
from uuid import uuid4

from config import DATA_DIR
from db.brain_db import BrainDB
from db.global_db import GlobalDB
from models.account import AccountCreate
from utils.path_utils import account_data_dir, brain_db_path


class DBManager:
    """数据库管理器单例"""

    def __init__(self) -> None:
        self.global_db = GlobalDB()
        self._brains: Dict[str, BrainDB] = {}

    def init(self) -> None:
        """初始化全局数据库"""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.global_db.init()
        self._recover_orphan_accounts()

    def _recover_orphan_accounts(self) -> None:
        """把仍在磁盘上的 brain.db 账号恢复到 global.db 列表索引"""
        accounts_root = DATA_DIR / "accounts"
        if not accounts_root.exists():
            return

        for account_dir in accounts_root.iterdir():
            if not account_dir.is_dir():
                continue

            brain_path = account_dir / "brain.db"
            if not brain_path.exists():
                continue

            account_id = account_dir.name
            if self.global_db.get_account(account_id):
                continue

            timestamp = datetime.fromtimestamp(brain_path.stat().st_mtime, timezone.utc).isoformat()
            self.global_db.restore_account_record(
                {
                    "id": account_id,
                    "name": f"历史账号 {account_id[:8]}",
                    "description": "从本地 brain.db 自动恢复",
                    "platform": "douyin",
                    "avatar": "",
                    "db_path": str(brain_path),
                    "settings": {"restored_from_brain_db": True},
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
            )

    def close(self) -> None:
        """关闭所有数据库连接"""
        for brain in self._brains.values():
            brain.close()
        self._brains.clear()
        self.global_db.close()

    def get_brain_db(self, account_id: str) -> BrainDB:
        """获取（或创建）账号的 BrainDB 实例"""
        if account_id not in self._brains:
            self._brains[account_id] = BrainDB(account_id)
        return self._brains[account_id]

    def create_account(self, payload: AccountCreate) -> dict:
        """创建新账号（含目录、brain.db、global.db 记录）"""
        account_id = str(uuid4())
        account_dir = account_data_dir(account_id)
        account_dir.mkdir(parents=True, exist_ok=True)

        db_path = brain_db_path(account_id)
        account = self.global_db.create_account(
            {
                "id": account_id,
                "name": payload.name.strip(),
                "platform": payload.platform,
                "description": payload.description or "",
                "db_path": str(db_path),
                "settings": {},
            }
        )

        # 初始化 BrainDB（建8张表）
        self.get_brain_db(account_id)
        return account

    def delete_account(self, account_id: str) -> bool:
        """删除账号（关闭brain.db + 删文件 + 删记录）"""
        existing = self.global_db.get_account(account_id)
        if not existing:
            return False

        brain = self._brains.pop(account_id, None)
        if brain:
            brain.close()

        deleted = self.global_db.delete_account(account_id)
        if deleted:
            path = account_data_dir(account_id)
            if Path(path).exists():
                rmtree(path)
        return deleted


db_manager = DBManager()
