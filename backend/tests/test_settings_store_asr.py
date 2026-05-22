from pathlib import Path

from services.settings_store import AppSettings, SettingsStore


def test_asr_settings_public_dict_masks_key(tmp_path: Path):
    store = SettingsStore(tmp_path / "settings.json")
    settings = store.update(
        {
            "asr_provider": "openai_compatible",
            "asr_api_key": "sk-1234567890",
            "asr_base_url": "https://api.example.com/v1",
            "asr_model": "whisper-1",
            "asr_language": "zh",
            "asr_max_file_mb": 24,
            "comment_limit_default": 100,
            "comment_limit_burst": 300,
            "comment_limit_low_engagement": 30,
        }
    )
    public = settings.public_dict()
    assert public["has_asr_api_key"] is True
    assert public["asr_api_key"] == "sk-1****7890"
    assert public["asr_provider"] == "openai_compatible"
    assert public["comment_limit_burst"] == 300


def test_asr_settings_defaults_are_ready_for_openai_compatible():
    settings = AppSettings()
    assert settings.asr_provider == "openai_compatible"
    assert settings.asr_base_url == "https://api.openai.com/v1"
    assert settings.asr_model == "whisper-1"
    assert settings.asr_language == "zh"
    assert settings.asr_max_file_mb == 24
