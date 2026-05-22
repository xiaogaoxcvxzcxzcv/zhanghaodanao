"""
路径工具函数

所有账号数据存于 data/accounts/{account_id}/ 下
"""
from pathlib import Path

from config import DATA_DIR


def account_data_dir(account_id: str) -> Path:
    """账号数据根目录"""
    return DATA_DIR / "accounts" / account_id


def brain_db_path(account_id: str) -> Path:
    """账号 BrainDB 路径"""
    return account_data_dir(account_id) / "brain.db"


def downloads_dir(account_id: str) -> Path:
    """账号下载目录"""
    return account_data_dir(account_id) / "downloads"


def blogger_dir(account_id: str, blogger_id: str) -> Path:
    """博主数据目录"""
    return downloads_dir(account_id) / "bloggers" / blogger_id


def transcript_path(account_id: str, blogger_id: str, video_id: str) -> Path:
    """视频转录文本路径"""
    return blogger_dir(account_id, blogger_id) / "transcripts" / f"{video_id}.txt"
