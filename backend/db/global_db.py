"""
全局数据库 — 管理所有用户账号

表结构：user_accounts
- 每个账号拥有独立的 brain.db（存于 data/accounts/{account_id}/brain.db）
- 使用 Python sqlite3 标准库
"""
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from config import GLOBAL_DB_PATH


def utc_now() -> str:
    """返回当前 UTC 时间 ISO 格式字符串"""
    return datetime.now(timezone.utc).isoformat()


class GlobalDB:
    """全局数据库单例，管理 user_accounts 表"""

    def __init__(self) -> None:
        self.conn: sqlite3.Connection | None = None

    def init(self) -> None:
        """初始化数据库连接并建表"""
        GLOBAL_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(GLOBAL_DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_accounts (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                platform TEXT NOT NULL DEFAULT 'douyin',
                avatar TEXT NOT NULL DEFAULT '',
                db_path TEXT NOT NULL,
                settings TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def close(self) -> None:
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def _db(self) -> sqlite3.Connection:
        """获取数据库连接，未初始化时自动初始化"""
        if not self.conn:
            self.init()
        assert self.conn is not None
        return self.conn

    def _row_to_dict(self, row: sqlite3.Row | None) -> dict | None:
        """将 sqlite3.Row 转为字典，反序列化 settings 字段"""
        if row is None:
            return None
        data = dict(row)
        data["settings"] = json.loads(data.get("settings") or "{}")
        # 附加动态统计字段（从 brain.db 聚合）
        data["ai_worker_count"] = 0
        data["fragment_count"] = 0
        return data

    def create_account(self, data: dict[str, Any]) -> dict:
        """创建新账号"""
        now = utc_now()
        db = self._db()
        db.execute(
            """
            INSERT INTO user_accounts (id, name, description, platform, avatar, db_path, settings, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["id"],
                data["name"],
                data.get("description", ""),
                data.get("platform", "douyin"),
                data.get("avatar", ""),
                data["db_path"],
                json.dumps(data.get("settings", {}), ensure_ascii=False),
                now,
                now,
            ),
        )
        db.commit()
        account = self.get_account(data["id"])
        assert account is not None
        return account

    def restore_account_record(self, data: dict[str, Any]) -> dict:
        """恢复本地已存在但 global.db 缺失的账号索引记录"""
        now = utc_now()
        created_at = data.get("created_at") or now
        updated_at = data.get("updated_at") or created_at
        db = self._db()
        db.execute(
            """
            INSERT OR IGNORE INTO user_accounts
            (id, name, description, platform, avatar, db_path, settings, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["id"],
                data.get("name") or f"历史账号 {data['id'][:8]}",
                data.get("description", ""),
                data.get("platform", "douyin"),
                data.get("avatar", ""),
                data["db_path"],
                json.dumps(data.get("settings", {}), ensure_ascii=False),
                created_at,
                updated_at,
            ),
        )
        db.commit()
        account = self.get_account(data["id"])
        assert account is not None
        return account

    def list_accounts(self) -> list[dict]:
        """列出所有账号（按创建时间倒序）"""
        rows = self._db().execute("SELECT * FROM user_accounts ORDER BY created_at DESC").fetchall()
        return [self._row_to_dict(row) for row in rows if row is not None]

    def get_account(self, account_id: str) -> dict | None:
        """获取单个账号详情"""
        row = self._db().execute("SELECT * FROM user_accounts WHERE id = ?", (account_id,)).fetchone()
        return self._row_to_dict(row)

    def update_account(self, account_id: str, updates: dict[str, Any]) -> dict | None:
        """更新账号信息（仅允许 name / platform / description / avatar / settings）"""
        allowed = {"name", "platform", "description", "avatar", "settings"}
        clean = {k: v for k, v in updates.items() if k in allowed}
        if not clean:
            return self.get_account(account_id)

        if "settings" in clean:
            clean["settings"] = json.dumps(clean["settings"] or {}, ensure_ascii=False)

        clean["updated_at"] = utc_now()
        sets = ", ".join(f"{key} = ?" for key in clean)
        values = list(clean.values()) + [account_id]

        db = self._db()
        cursor = db.execute(f"UPDATE user_accounts SET {sets} WHERE id = ?", values)
        db.commit()
        if cursor.rowcount == 0:
            return None
        return self.get_account(account_id)

    def delete_account(self, account_id: str) -> bool:
        """删除账号记录"""
        db = self._db()
        cursor = db.execute("DELETE FROM user_accounts WHERE id = ?", (account_id,))
        db.commit()
        return cursor.rowcount > 0
