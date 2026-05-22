from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from models.common import ok
from services.deepseek_client import DeepSeekError, deepseek_client
from services.settings_store import settings_store

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsUpdateRequest(BaseModel):
    deepseek_api_key: str | None = None
    deepseek_base_url: str | None = None
    default_model: str | None = None
    collect_min_likes: int | None = None
    collect_burst_likes: int | None = None
    asr_provider: str | None = None
    asr_api_key: str | None = None
    asr_base_url: str | None = None
    asr_model: str | None = None
    asr_language: str | None = None
    asr_max_file_mb: int | None = None
    comment_limit_default: int | None = None
    comment_limit_burst: int | None = None
    comment_limit_low_engagement: int | None = None


@router.get("")
async def get_settings():
    return ok(settings_store.get().public_dict())


@router.put("")
async def update_settings(payload: SettingsUpdateRequest):
    settings = settings_store.update(payload.model_dump(exclude_unset=True))
    return ok(settings.public_dict())


@router.post("/test-ai")
async def test_ai():
    try:
        return ok(deepseek_client.test_connection())
    except DeepSeekError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/test-asr")
async def test_asr():
    from engines.transcription.service import transcription_service

    try:
        return ok(transcription_service.test_connection())
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
