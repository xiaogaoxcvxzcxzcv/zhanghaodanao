"""
创作台 API 路由

- POST /accounts/{aid}/creation/generate → SSE流式生成文案
- POST /accounts/{aid}/creation/deflavor → 除AI味
- POST /accounts/{aid}/creation/score → AI评分
- GET /accounts/{aid}/creation/inject-fragments → 获取可注入碎片
"""
import json

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from db import db_manager
from engines.generator.creation import CreationGenerator
from engines.generator.deflavor import deflavor_engine
from engines.knowledge.fragment_injector import FragmentInjector
from models.common import ok
from services.deepseek_client import DeepSeekError

router = APIRouter(prefix="/accounts/{account_id}/creation", tags=["creation"])


class GenerateContentRequest(BaseModel):
    """生成文案请求"""
    skillpack_id: str = Field(description="技能包ID")
    topic: str = Field(min_length=1, description="创作主题")
    model: str | None = Field(default=None, description="DeepSeek模型名称")
    inject_fragments: bool = Field(default=True, description="是否注入碎片")
    content_type: str = Field(default="随笔", description="文案类型：随笔/故事/教程")
    length: str = Field(default="500", description="目标字数")
    fragment_types: list[str] | None = Field(default=None, description="注入碎片类型列表")


class DeflavorRequest(BaseModel):
    """除AI味请求"""
    content: str = Field(min_length=1, description="原始文案")
    model: str | None = None


class ScoreRequest(BaseModel):
    """AI评分请求"""
    content: str = Field(min_length=1, description="待评分文案")
    skillpack_id: str | None = None
    model: str | None = None


@router.post("/generate")
async def generate_content(account_id: str, payload: GenerateContentRequest):
    """SSE流式生成文案"""
    def event_stream():
        try:
            generator = CreationGenerator()
            for event in generator.stream_content(
                db_manager.get_brain_db(account_id),
                payload.skillpack_id,
                payload.topic,
                model=payload.model,
                content_type=payload.content_type,
                length=payload.length,
                fragment_types=payload.fragment_types,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except (ValueError, DeepSeekError) as exc:
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/deflavor")
async def deflavor(account_id: str, payload: DeflavorRequest):
    """除AI味处理"""
    try:
        return ok(deflavor_engine.deflavor(payload.content, model=payload.model))
    except DeepSeekError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/score")
async def score(account_id: str, payload: ScoreRequest):
    """AI评分"""
    try:
        skillpack = None
        if payload.skillpack_id:
            skillpack = db_manager.get_brain_db(account_id).get_skillpack(payload.skillpack_id)
        return ok(CreationGenerator().score(payload.content, skillpack=skillpack, model=payload.model))
    except DeepSeekError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/inject-fragments")
async def inject_fragments(
    account_id: str,
    topic: str = Query(default=""),
    types: str | None = Query(default=None, description="逗号分隔的碎片类型"),
    blogger_id: str | None = Query(default=None, description="博主ID"),
):
    """获取可注入碎片"""
    injector = FragmentInjector()

    fragment_types = types.split(",") if types else None

    # 键名映射：内部用 snake_case (hook/golden_quote/pain_point)，
    # 前端期望 camelCase 复数 (hooks/quotes/pain_points)
    _KEY_MAP = {
        "hook": "hooks",
        "golden_quote": "quotes",
        "pain_point": "pain_points",
        "emotion_trigger": "emotion_triggers",
        "closing_hook": "closing_hooks",
        "conflict_pattern": "conflict_patterns",
        "viewpoint": "viewpoints",
        "essence_summary": "essence_summaries",
        "associated_word": "associated_words",
    }

    raw = (
        injector.inject_for_blogger(
            account_id=account_id,
            blogger_id=blogger_id,
            topic=topic,
            types=fragment_types,
        )
        if blogger_id
        else injector.inject(account_id=account_id, topic=topic, types=fragment_types)
    )

    mapped = {_KEY_MAP.get(k, k): v for k, v in raw.items()}
    return ok(mapped)
