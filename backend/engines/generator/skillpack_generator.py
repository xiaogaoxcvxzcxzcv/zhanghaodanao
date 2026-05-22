"""
技能包生成器

基于 DeepSeek AI + 提示词模板，从博主文案中提取创作风格DNA
支持5种模板：deep / quick / title / story / evolution
"""
import json
import re
from pathlib import Path
from uuid import uuid4

from db.brain_db import utc_now
from services.deepseek_client import deepseek_client


# 模板类型 → 提示词文件名映射
TEMPLATE_FILE_MAP = {
    "deep": "skillpack_deep.txt",
    "deep_analysis": "skillpack_deep.txt",
    "quick": "skillpack_quick.txt",
    "title": "skillpack_title.txt",
    "story": "skillpack_story.txt",
    "evolution": "skillpack_evolution.txt",
}

# 模板类型 → 中文名
TEMPLATE_NAMES = {
    "deep": "深度版",
    "deep_analysis": "深度版",
    "quick": "快速版",
    "title": "标题大师",
    "story": "故事核",
    "evolution": "进化版",
}

# 提示词文件所在目录
PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


def load_prompt(filename: str) -> str:
    """加载提示词模板文件"""
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"提示词模板文件不存在：{path}")
    return path.read_text(encoding="utf-8")


def _extract_json(text: str) -> dict:
    """从DeepSeek返回的文本中提取JSON，支持纯JSON和Markdown代码块包裹"""
    # 先尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 尝试提取Markdown代码块中的JSON
    code_block_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, flags=re.S)
    if code_block_match:
        try:
            return json.loads(code_block_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 尝试提取最外层的JSON对象
    match = re.search(r"\{.*\}", text, flags=re.S)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError("DeepSeek 没有返回可解析的技能包 JSON。")


class SkillPackGenerator:
    """技能包生成器，支持5种模板类型"""

    def generate(self, brain, blogger_id: str, template_type: str = "deep", model: str | None = None) -> dict:
        """
        生成技能包

        Args:
            brain: BrainDB实例
            blogger_id: 博主ID
            template_type: 模板类型 deep/quick/title/story/evolution
            model: DeepSeek模型名称，默认使用配置中的默认模型

        Returns:
            生成的技能包字典
        """
        # 1. 校验博主存在
        blogger = brain.get_blogger(blogger_id)
        if not blogger:
            raise ValueError("博主不存在")

        # 2. 获取TOP20合格文章全文（不截断！DeepSeek V4 1M上下文放得下）
        articles = [
            article for article in brain.get_qualified_articles(blogger_id, top_k=50)
            if article.get("transcript_status") == "done"
            and len((article.get("content") or "").strip()) >= 30
        ][:20]
        if not articles:
            raise ValueError("该博主没有合格视频文案，请先采集并保留至少一条合格内容。")

        # 3. 拼接20篇完整文案
        article_text = "\n\n---\n\n".join(
            f"【标题】{article['title']}\n【点赞】{article.get('like_count', 0)}\n【正文】\n{article['content']}"
            for article in articles
        )

        # 4. 加载对应模板的提示词
        template_filename = TEMPLATE_FILE_MAP.get(template_type, "skillpack_deep.txt")
        template_name = TEMPLATE_NAMES.get(template_type, template_type)
        prompt_template = load_prompt(template_filename)

        # 5. 替换模板中的占位符
        comment_terms = brain.list_comment_terms(blogger_id=blogger_id, article_id=None)
        comment_terms_text = "\n".join(
            f"- {item['term_type']}:{item['term']} x{item['frequency']} examples={item.get('examples')}"
            for item in comment_terms[:80]
        )
        prompt = prompt_template.replace("{articles}", article_text)
        prompt += f"\n\nComment User Feedback:\n{comment_terms_text or '(no comment insights)'}"

        # 6. 调用DeepSeek生成
        raw = deepseek_client.chat(
            [
                {"role": "system", "content": "你只输出严格JSON，不要Markdown代码块标记，不要解释，不要多余文字。"},
                {"role": "user", "content": prompt},
            ],
            model=model,
            temperature=0.3,
            response_format={"type": "json_object"},
            timeout=180,
        )

        # 7. 解析JSON输出
        data = _extract_json(raw)

        # 8. 组装技能包数据
        now = utc_now()
        style_dimensions = data.get("style_dimensions") or {}
        story_core = data.get("story_core") or {}

        # 爆款标题套路：兼容数组中是字符串或对象的情况
        viral_titles = data.get("viral_titles") or []
        title_patterns = []
        for item in viral_titles:
            if isinstance(item, dict):
                title_patterns.append(item.get("template", str(item)))
            else:
                title_patterns.append(str(item))

        creation_rules = data.get("creation_rules") or data.get("writing_rules") or []

        # 生成摘要
        summary = str(data.get("summary") or "")
        if not summary:
            # 从风格维度自动生成一句话摘要
            lang_dna = style_dimensions.get("language_dna", "")
            emo_engine = style_dimensions.get("emotion_engine", "")
            if lang_dna and emo_engine:
                summary = f"{blogger['name']}的风格核心：{lang_dna[:30]}，{emo_engine[:30]}"
            else:
                summary = f"{blogger['name']}的{template_name}技能包"

        # 组装格式提示词（给创作台使用的完整风格提示）
        format_prompt_parts = [summary]
        if creation_rules:
            format_prompt_parts.append("创作规则：")
            for i, rule in enumerate(creation_rules, 1):
                format_prompt_parts.append(f"{i}. {rule}")
        if title_patterns:
            format_prompt_parts.append("标题模板：")
            for pattern in title_patterns[:5]:
                format_prompt_parts.append(f"- {pattern}")
        format_prompt = "\n".join(format_prompt_parts)

        skillpack = {
            "id": str(uuid4()),
            "blogger_id": blogger_id,
            "name": f"{blogger['name']} · {template_name}技能包",
            "template_type": template_type,
            "summary": summary,
            "content": raw,
            "style_dimensions": style_dimensions,
            "story_core": story_core,
            "title_patterns": title_patterns,
            "writing_rules": creation_rules,
            "format_prompt": format_prompt,
            "source_article_ids": [article["id"] for article in articles],
            "created_at": now,
            "updated_at": now,
        }

        # 进化版额外字段
        if template_type == "evolution":
            evolution_paths = data.get("evolution_paths") or []
            innovation_directions = data.get("innovation_directions") or []
            differentiation = data.get("differentiation") or []
            # 存入story_core的扩展字段
            story_core["evolution_paths"] = evolution_paths
            story_core["innovation_directions"] = innovation_directions
            story_core["differentiation"] = differentiation
            skillpack["story_core"] = story_core

        # 9. 写入数据库
        return brain.insert_skillpack(skillpack)
