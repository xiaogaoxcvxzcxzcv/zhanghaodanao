"""
账号智慧大脑 — 配置常量
"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
GLOBAL_DB_PATH = DATA_DIR / "global.db"

HOST = "127.0.0.1"
PORT = 18082

# DeepSeek AI 配置
DEEPSEEK_API_KEY = ""
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-pro"
