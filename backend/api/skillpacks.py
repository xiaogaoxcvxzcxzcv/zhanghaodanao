"""
技能包 API 路由

- POST /accounts/{aid}/bloggers/{bid}/skillpacks/generate → 异步生成技能包
- GET /accounts/{aid}/skillpacks → 技能包列表
- GET /accounts/{aid}/bloggers/{bid}/skillpacks → 博主的技能包列表
- GET /accounts/{aid}/skillpacks/{spid} → 获取单个技能包
- PUT /accounts/{aid}/skillpacks/{spid} → 更新技能包
- DELETE /accounts/{aid}/skillpacks/{spid} → 删除技能包
"""
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from db import db_manager
from engines.generator.skillpack_generator import SkillPackGenerator
from models.common import ok
from services.deepseek_client import DeepSeekError
from services.task_manager import task_manager

router = APIRouter(prefix="/accounts/{account_id}", tags=["skillpacks"])


class GenerateSkillPackRequest(BaseModel):
    """生成技能包请求"""
    template_type: str = Field(default="deep", description="模板类型：deep/quick/title/story/evolution")
    model: str | None = Field(default=None, description="DeepSeek模型名称")


class SkillPackUpdateRequest(BaseModel):
    """更新技能包请求"""
    name: str | None = None
    summary: str | None = None
    format_prompt: str | None = None
    style_dimensions: dict | None = None
    story_core: dict | None = None
    writing_rules: list[str] | None = None
    title_patterns: list[str] | None = None


def _run_generate_skillpack(
    account_id: str,
    blogger_id: str,
    task_id: str,
    payload: GenerateSkillPackRequest,
) -> None:
    """后台任务：生成技能包"""
    try:
        task_manager.update(task_id, "running", "preparing", 15, "正在读取合格视频全文")
        brain = db_manager.get_brain_db(account_id)
        task_manager.update(task_id, "running", "generating", 45, "正在调用 DeepSeek 生成技能包")
        skillpack = SkillPackGenerator().generate(
            brain,
            blogger_id,
            template_type=payload.template_type,
            model=payload.model,
        )
        task_manager.done(task_id, skillpack, "技能包已由 DeepSeek 生成并入库")
    except (ValueError, DeepSeekError) as exc:
        task_manager.fail(task_id, str(exc))
    except Exception as exc:  # noqa: BLE001
        task_manager.fail(task_id, str(exc))


@router.get("/skillpacks")
async def list_account_skillpacks(account_id: str):
    """获取账号下所有技能包"""
    return ok(db_manager.get_brain_db(account_id).list_skillpacks())


@router.get("/bloggers/{blogger_id}/skillpacks")
async def list_blogger_skillpacks(account_id: str, blogger_id: str):
    """获取博主的所有技能包"""
    return ok(db_manager.get_brain_db(account_id).list_skillpacks(blogger_id=blogger_id))


@router.post("/bloggers/{blogger_id}/skillpacks/generate")
async def generate_skillpack(
    account_id: str,
    blogger_id: str,
    payload: GenerateSkillPackRequest,
    background_tasks: BackgroundTasks,
):
    """异步生成技能包（后台任务）"""
    if not db_manager.get_brain_db(account_id).get_blogger(blogger_id):
        raise HTTPException(status_code=404, detail="博主不存在")
    task = task_manager.create("generate_skillpack", "技能包生成任务已创建")
    background_tasks.add_task(_run_generate_skillpack, account_id, blogger_id, task["task_id"], payload)
    return ok(task)


@router.get("/skillpacks/{skillpack_id}")
async def get_skillpack(account_id: str, skillpack_id: str):
    """获取单个技能包详情"""
    skillpack = db_manager.get_brain_db(account_id).get_skillpack(skillpack_id)
    if not skillpack:
        raise HTTPException(status_code=404, detail="技能包不存在")
    return ok(skillpack)


@router.put("/skillpacks/{skillpack_id}")
async def update_skillpack(account_id: str, skillpack_id: str, payload: SkillPackUpdateRequest):
    """更新技能包"""
    import json

    brain = db_manager.get_brain_db(account_id)
    updates = payload.model_dump(exclude_unset=True)

    # 处理JSON字段
    for key in ("style_dimensions", "story_core", "writing_rules", "title_patterns"):
        if key in updates and not isinstance(updates[key], str):
            updates[key] = json.dumps(updates[key], ensure_ascii=False)

    # 只允许更新brain_db支持的字段
    allowed_keys = {"name", "summary", "format_prompt", "style_dimensions", "story_core", "writing_rules", "title_patterns"}
    clean = {k: v for k, v in updates.items() if k in allowed_keys}

    if not clean:
        skillpack = brain.get_skillpack(skillpack_id)
        if not skillpack:
            raise HTTPException(status_code=404, detail="技能包不存在")
        return ok(skillpack)

    skillpack = brain.update_skillpack(skillpack_id, clean)
    if not skillpack:
        raise HTTPException(status_code=404, detail="技能包不存在")
    return ok(skillpack)


@router.delete("/skillpacks/{skillpack_id}")
async def delete_skillpack(account_id: str, skillpack_id: str):
    """删除技能包"""
    deleted = db_manager.get_brain_db(account_id).delete_skillpack(skillpack_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="技能包不存在")
    return ok({"success": True})
