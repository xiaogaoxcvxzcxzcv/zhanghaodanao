import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from config import DATA_DIR, DEEPSEEK_BASE_URL, DEFAULT_MODEL


SETTINGS_PATH = DATA_DIR / "settings.json"


@dataclass
class AppSettings:
    deepseek_api_key: str = ""
    deepseek_base_url: str = DEEPSEEK_BASE_URL
    default_model: str = DEFAULT_MODEL
    collect_min_likes: int = 1000
    collect_burst_likes: int = 10000
    asr_provider: str = "openai_compatible"
    asr_api_key: str = ""
    asr_base_url: str = "https://api.openai.com/v1"
    asr_model: str = "whisper-1"
    asr_language: str = "zh"
    asr_max_file_mb: int = 24
    comment_limit_default: int = 100
    comment_limit_burst: int = 300
    comment_limit_low_engagement: int = 30

    def public_dict(self) -> dict[str, Any]:
        return {
            "deepseek_api_key": mask_secret(self.deepseek_api_key),
            "has_deepseek_api_key": bool(self.deepseek_api_key.strip()),
            "deepseek_base_url": self.deepseek_base_url,
            "default_model": self.default_model,
            "collect_min_likes": self.collect_min_likes,
            "collect_burst_likes": self.collect_burst_likes,
            "asr_provider": self.asr_provider,
            "asr_api_key": mask_secret(self.asr_api_key),
            "has_asr_api_key": bool(self.asr_api_key.strip()),
            "asr_base_url": self.asr_base_url,
            "asr_model": self.asr_model,
            "asr_language": self.asr_language,
            "asr_max_file_mb": self.asr_max_file_mb,
            "comment_limit_default": self.comment_limit_default,
            "comment_limit_burst": self.comment_limit_burst,
            "comment_limit_low_engagement": self.comment_limit_low_engagement,
        }


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "****"
    return f"{value[:4]}****{value[-4:]}"


class SettingsStore:
    def __init__(self, path: Path = SETTINGS_PATH) -> None:
        self.path = path

    def get(self) -> AppSettings:
        if not self.path.exists():
            return AppSettings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return AppSettings()
        return AppSettings(
            deepseek_api_key=str(data.get("deepseek_api_key") or ""),
            deepseek_base_url=str(data.get("deepseek_base_url") or DEEPSEEK_BASE_URL),
            default_model=str(data.get("default_model") or DEFAULT_MODEL),
            collect_min_likes=int(data.get("collect_min_likes") or 1000),
            collect_burst_likes=int(data.get("collect_burst_likes") or 10000),
            asr_provider=str(data.get("asr_provider") or "openai_compatible"),
            asr_api_key=str(data.get("asr_api_key") or ""),
            asr_base_url=str(data.get("asr_base_url") or "https://api.openai.com/v1"),
            asr_model=str(data.get("asr_model") or "whisper-1"),
            asr_language=str(data.get("asr_language") or "zh"),
            asr_max_file_mb=int(data.get("asr_max_file_mb") or 24),
            comment_limit_default=int(data.get("comment_limit_default") or 100),
            comment_limit_burst=int(data.get("comment_limit_burst") or 300),
            comment_limit_low_engagement=int(data.get("comment_limit_low_engagement") or 30),
        )

    def update(self, updates: dict[str, Any]) -> AppSettings:
        current = self.get()
        data = {
            "deepseek_api_key": current.deepseek_api_key,
            "deepseek_base_url": current.deepseek_base_url,
            "default_model": current.default_model,
            "collect_min_likes": current.collect_min_likes,
            "collect_burst_likes": current.collect_burst_likes,
            "asr_provider": current.asr_provider,
            "asr_api_key": current.asr_api_key,
            "asr_base_url": current.asr_base_url,
            "asr_model": current.asr_model,
            "asr_language": current.asr_language,
            "asr_max_file_mb": current.asr_max_file_mb,
            "comment_limit_default": current.comment_limit_default,
            "comment_limit_burst": current.comment_limit_burst,
            "comment_limit_low_engagement": current.comment_limit_low_engagement,
        }
        for key in data:
            if key in updates and updates[key] is not None:
                data[key] = updates[key]
        data["collect_min_likes"] = max(0, int(data["collect_min_likes"]))
        data["collect_burst_likes"] = max(data["collect_min_likes"], int(data["collect_burst_likes"]))
        data["asr_max_file_mb"] = max(1, min(int(data["asr_max_file_mb"]), 100))
        data["comment_limit_default"] = max(1, min(int(data["comment_limit_default"]), 1000))
        data["comment_limit_burst"] = max(
            data["comment_limit_default"],
            min(int(data["comment_limit_burst"]), 3000),
        )
        data["comment_limit_low_engagement"] = max(
            1,
            min(int(data["comment_limit_low_engagement"]), data["comment_limit_default"]),
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return self.get()


settings_store = SettingsStore()
