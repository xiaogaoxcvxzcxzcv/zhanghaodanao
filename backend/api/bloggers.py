from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from db import db_manager
from engines.collector.douyin import CollectorError, DouyinCollector
from engines.extractor.fragments import FragmentExtractor
from engines.extractor.word_analyzer import WordAnalyzer
from models.common import ok
from services.real_collect_pipeline import RealCollectPipeline
from services.task_manager import task_manager

router = APIRouter(prefix="/accounts/{account_id}/bloggers", tags=["bloggers"])


class CollectBloggerRequest(BaseModel):
    url: str = Field(min_length=3)
    name: str | None = None
    min_likes: int = 1000
    burst_likes: int = 10000


class CollectRealBloggerRequest(BaseModel):
    url: str = Field(min_length=3)
    max_items: int | None = None
    auto_skillpack: bool = True


class BloggerUpdateRequest(BaseModel):
    name: str | None = None
    enabled: bool | None = None


def _run_collect_task(
    account_id: str,
    task_id: str,
    payload: CollectBloggerRequest,
    existing_name: str | None = None,
):
    """异步采集任务：采集博主信息 → 逐个提取视频 → 筛选 → 拆解碎片 → 词共现分析"""
    try:
        # 阶段1：采集博主主页和视频样本
        task_manager.update(task_id, "running", "collecting", 12, "正在采集博主主页和视频样本")
        collected = DouyinCollector().collect_blogger(payload.url, fallback_name=existing_name or payload.name)
        if payload.name:
            collected.blogger["name"] = payload.name.strip()
        brain = db_manager.get_brain_db(account_id)

        # 阶段2：按点赞和爆款规则筛选视频
        task_manager.update(task_id, "running", "filtering", 35, "正在按点赞和爆款规则筛选视频")
        blogger = brain.insert_collected_blogger(
            collected.blogger,
            collected.articles,
            min_likes=payload.min_likes,
            burst_likes=payload.burst_likes,
        )

        # 阶段3：拆解钩子、金句、痛点和观点碎片
        task_manager.update(task_id, "running", "extracting", 60, "正在拆解钩子、金句、痛点和观点碎片")
        extractor = FragmentExtractor()
        fragments_inserted = 0
        for article in brain.get_qualified_articles(blogger["id"], top_k=999):
            fragments = extractor.extract(article)
            fragments_inserted += brain.insert_fragments_batch(fragments)
            brain.mark_article_extracted(article["id"], bool(fragments))

        # 阶段4：词共现分析（jieba分词 + 滑动窗口）
        task_manager.update(task_id, "running", "analyzing", 85, "正在用jieba分析词频和共现图谱")
        analyzer = WordAnalyzer()
        # 收集所有碎片文本做词共现分析
        all_fragments = brain.list_fragments(blogger_id=blogger["id"], limit=10000)
        all_text = " ".join(f["content"] for f in all_fragments)
        word_nodes, co_occurrences = analyzer.analyze_text(all_text)
        # 更新词图谱
        brain.upsert_word_nodes(word_nodes)
        brain.upsert_co_occurrences(co_occurrences)
        # 同时也重建基于 compact_words 的词图谱
        brain.rebuild_word_graph()

        final_blogger = brain.get_blogger(blogger["id"])
        task_manager.done(
            task_id,
            final_blogger,
            f"采集 {len(collected.articles)} 条，拆解 {fragments_inserted} 个碎片，词图谱已更新",
        )
    except CollectorError as exc:
        task_manager.fail(task_id, str(exc))
    except Exception as exc:  # noqa: BLE001 - surfaced to the local task center
        task_manager.fail(task_id, str(exc))


@router.post("/collect")
async def collect_blogger(account_id: str, payload: CollectBloggerRequest, background_tasks: BackgroundTasks):
    """开始采集博主：异步执行采集→筛选→拆解→词共现分析"""
    task = task_manager.create("collect_blogger", "采集任务已创建")
    background_tasks.add_task(_run_collect_task, account_id, task["task_id"], payload)
    return ok(task)


@router.post("/collect-real")
async def collect_real_blogger(account_id: str, payload: CollectRealBloggerRequest, background_tasks: BackgroundTasks):
    pipeline = RealCollectPipeline()
    run = pipeline.create_run(account_id, payload.url)
    background_tasks.add_task(pipeline.run, account_id, run["id"], payload.url, payload.max_items)
    return ok(run)


@router.get("")
async def list_bloggers(account_id: str):
    """列出所有博主"""
    return ok(db_manager.get_brain_db(account_id).list_bloggers())


@router.get("/{blogger_id}")
async def get_blogger(account_id: str, blogger_id: str):
    """获取博主详情"""
    blogger = db_manager.get_brain_db(account_id).get_blogger(blogger_id)
    if not blogger:
        raise HTTPException(status_code=404, detail="博主不存在")
    return ok(blogger)


@router.put("/{blogger_id}")
async def update_blogger(account_id: str, blogger_id: str, payload: BloggerUpdateRequest):
    """更新博主信息"""
    blogger = db_manager.get_brain_db(account_id).update_blogger(
        blogger_id,
        payload.model_dump(exclude_unset=True),
    )
    if not blogger:
        raise HTTPException(status_code=404, detail="博主不存在")
    return ok(blogger)


@router.delete("/{blogger_id}")
async def delete_blogger(account_id: str, blogger_id: str):
    """删除博主及其关联数据"""
    deleted = db_manager.get_brain_db(account_id).delete_blogger(blogger_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="博主不存在")
    return ok({"success": True})


@router.post("/{blogger_id}/recollect")
async def recollect_blogger(account_id: str, blogger_id: str, background_tasks: BackgroundTasks):
    """重新采集博主：基于已有博主信息重新采集"""
    brain = db_manager.get_brain_db(account_id)
    blogger = brain.get_blogger(blogger_id)
    if not blogger:
        raise HTTPException(status_code=404, detail="博主不存在")
    payload = CollectBloggerRequest(
        url=blogger["profile_url"],
        name=blogger["name"],
    )
    task = task_manager.create("recollect_blogger", "复采任务已创建")
    background_tasks.add_task(
        _run_collect_task,
        account_id,
        task["task_id"],
        payload,
        f"{blogger['name']} 复采",
    )
    return ok(task)
