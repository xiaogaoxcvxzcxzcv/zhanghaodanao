"""
创作台引擎

支持SSE流式生成文案、除AI味、AI评分
"""
import json
import re
from pathlib import Path
from typing import Generator

from services.deepseek_client import deepseek_client


# 提示词文件所在目录
PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


def parse_json_object(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if not match:
            raise
        return json.loads(match.group(0))


def load_prompt(filename: str) -> str:
    """加载提示词模板文件"""
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"提示词模板文件不存在：{path}")
    return path.read_text(encoding="utf-8")


def format_fragments(fragments: list[dict]) -> str:
    """将碎片列表格式化为可注入的文本"""
    if not fragments:
        return "（无注入碎片）"
    grouped: dict[str, list[str]] = {}
    for frag in fragments:
        frag_type = frag.get("fragment_type", "other")
        content = frag.get("content", "")
        if frag_type not in grouped:
            grouped[frag_type] = []
        grouped[frag_type].append(content)

    parts = []
    type_labels = {
        "hook": "钩子",
        "golden_quote": "金句",
        "pain_point": "痛点",
        "viewpoint": "观点",
        "emotion_trigger": "情绪触发",
        "closing_hook": "结尾钩子",
        "conflict_pattern": "冲突模式",
    }
    for frag_type, contents in grouped.items():
        label = type_labels.get(frag_type, frag_type)
        parts.append(f"【{label}】")
        for content in contents:
            parts.append(f"  - {content}")
    return "\n".join(parts)


def format_comment_terms(terms: list[dict]) -> str:
    if not terms:
        return "(no comment insights)"

    labels = {
        "high_freq": "高频词",
        "pain_point": "痛点",
        "question_word": "问题",
    }
    lines = []
    for term in terms[:30]:
        term_type = str(term.get("term_type") or "comment")
        label = labels.get(term_type, term_type)
        lines.append(f"[{label}] {term.get('term', '')} x{term.get('frequency', 0)}")
        examples = term.get("examples") or []
        if isinstance(examples, str):
            try:
                examples = json.loads(examples)
            except json.JSONDecodeError:
                examples = [examples]
        for example in examples[:2]:
            lines.append(f"  - {example}")
    return "\n".join(lines)


def build_creation_messages(
    skillpack: dict,
    topic: str,
    fragments: list[dict] | None = None,
    content_type: str = "随笔",
    length: str = "500",
    comment_terms: list[dict] | None = None,
) -> list[dict[str, str]]:
    """
    组装创作台的消息列表

    Args:
        skillpack: 技能包数据
        topic: 创作主题
        fragments: 注入碎片列表
        content_type: 文案类型（随笔/故事/教程）
        length: 目标字数

    Returns:
        消息列表，用于传给DeepSeek
    """
    # 加载创作台系统提示词模板
    template = load_prompt("creation_system.txt")

    # 格式化技能包字段
    style_dimensions = json.dumps(skillpack.get("style_dimensions") or {}, ensure_ascii=False, indent=2)
    story_core = json.dumps(skillpack.get("story_core") or {}, ensure_ascii=False, indent=2)
    creation_rules = "\n".join(
        f"{i}. {rule}" for i, rule in enumerate(skillpack.get("writing_rules") or [], 1)
    )
    fragments_text = format_fragments(fragments or [])
    comment_terms_text = format_comment_terms(comment_terms or [])

    # 替换模板占位符
    system_prompt = template.format(
        style_dimensions=style_dimensions,
        story_core=story_core,
        creation_rules=creation_rules,
        fragments=fragments_text,
        comment_terms=comment_terms_text,
        topic=topic,
        content_type=content_type,
        length=length,
    )

    user_prompt = f'请围绕主题「{topic}」创作一篇{content_type}文案，约{length}字。'

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


class CreationGenerator:
    """创作台生成器，支持SSE流式生成、除AI味、AI评分"""

    def stream_content(
        self,
        brain,
        skillpack_id: str,
        topic: str,
        model: str | None = None,
        content_type: str = "随笔",
        length: str = "500",
        fragment_types: list[str] | None = None,
    ) -> Generator[dict, None, None]:
        """
        SSE流式生成文案

        Args:
            brain: BrainDB实例
            skillpack_id: 技能包ID
            topic: 创作主题
            model: DeepSeek模型名称
            content_type: 文案类型
            length: 目标字数
            fragment_types: 需要注入的碎片类型列表

        Yields:
            事件字典，type为fragment_search/content/done/error
        """
        # 1. 获取技能包
        skillpack = brain.get_skillpack(skillpack_id)
        if not skillpack:
            raise ValueError("技能包不存在")

        # 2. 搜索注入碎片
        fragments: list[dict] = []
        if fragment_types:
            for ftype in fragment_types:
                frags = brain.search_fragments(query=topic, top_k=3, fragment_type=ftype)
                fragments.extend(frags)
        else:
            # 默认注入：钩子、金句、痛点
            injected = brain.inject_fragments(topic)
            for group_key in ("hooks", "quotes", "pain_points"):
                fragments.extend(injected.get(group_key, []))

        # 3. 发送碎片搜索结果事件
        yield {
            "type": "fragment_search",
            "fragments_found": len(fragments),
            "injected_fragments": {
                "hooks": [f for f in fragments if f.get("fragment_type") == "hook"],
                "quotes": [f for f in fragments if f.get("fragment_type") == "golden_quote"],
                "pain_points": [f for f in fragments if f.get("fragment_type") == "pain_point"],
            },
        }

        # 4. 组装消息
        comment_terms = brain.list_comment_terms(skillpack["blogger_id"], None)
        messages = build_creation_messages(
            skillpack,
            topic,
            fragments,
            content_type=content_type,
            length=length,
            comment_terms=comment_terms,
        )

        # 5. 调用DeepSeek流式生成
        total = 0
        for chunk in deepseek_client.stream_chat(messages, model=model, temperature=0.75):
            total += len(chunk)
            yield {"type": "content", "chunk": chunk}

        yield {"type": "done", "total_chars": total}

    def deflavor(self, content: str, model: str | None = None) -> dict:
        """
        除AI味处理

        Args:
            content: 原始文案
            model: DeepSeek模型名称

        Returns:
            包含original/processed/diff的字典
        """
        # 加载除AI味提示词
        template = load_prompt("deflavor_system.txt")
        prompt = template.replace("{content}", content)

        raw = deepseek_client.chat(
            [
                {"role": "system", "content": "你是一位资深编辑，只输出处理后的文案，不要解释修改了什么。"},
                {"role": "user", "content": prompt},
            ],
            model=model,
            temperature=0.4,
            timeout=90,
        )

        # 尝试从返回中提取JSON（兼容纯文本返回）
        processed = content
        diff = "已完成自然化改写。"
        try:
            data = parse_json_object(raw)
            processed = str(data.get("processed") or raw)
            diff = str(data.get("diff") or diff)
        except json.JSONDecodeError:
            # 如果不是JSON，就把整个返回当作处理后的文案
            processed = raw.strip()
            if processed and processed != content:
                diff = "已减少AI味表达，增加自然口语化表达。"
            else:
                diff = "文案已经很自然，无需大幅修改。"

        return {
            "original": content,
            "processed": processed,
            "diff": diff,
        }

    def score(self, content: str, skillpack: dict | None = None, model: str | None = None) -> dict:
        """
        AI评分

        Args:
            content: 待评分文案
            skillpack: 技能包数据（可选，用于风格贴合度评分）
            model: DeepSeek模型名称

        Returns:
            包含score和dimensions的字典
        """
        prompt = f"""请按内容质量给下面文案评分。只返回JSON：
{{
  "score": 0-100,
  "dimensions": {{
    "结构": 0-25,
    "行动感": 0-25,
    "人味": 0-25,
    "风格贴合": 0-25
  }}
}}

技能包参考：
{json.dumps(skillpack or {}, ensure_ascii=False)}

文案：
{content}"""
        raw = deepseek_client.chat(
            [
                {"role": "system", "content": "你是内容质检官，只输出严格JSON。"},
                {"role": "user", "content": prompt},
            ],
            model=model,
            temperature=0.2,
            response_format={"type": "json_object"},
        )
        data = parse_json_object(raw)
        return {
            "score": int(data.get("score") or 0),
            "dimensions": data.get("dimensions") or {},
        }
