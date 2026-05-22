"""
知识引擎 — 碎片智能注入

创作时按需检索相关碎片（钩子/金句/痛点），组装注入上下文
"""
from db import db_manager


# 默认注入碎片类型（按重要性排序）
DEFAULT_INJECT_TYPES = ["hook", "golden_quote", "pain_point"]

# 每种类型默认注入条数
DEFAULT_INJECT_COUNT = 3


class FragmentInjector:
    """碎片智能注入器

    在创作文案时，根据主题自动检索相关碎片并按类型分组返回。
    """

    def inject(
        self,
        account_id: str,
        topic: str,
        types: list[str] | None = None,
        top_k: int = DEFAULT_INJECT_COUNT,
    ) -> dict[str, list[dict]]:
        """按主题注入碎片

        Args:
            account_id: 账号ID
            topic: 创作主题
            types: 碎片类型列表，默认 hook + golden_quote + pain_point
            top_k: 每种类型返回条数

        Returns:
            按类型分组的碎片字典，如：
            {
                "hook": [{id, content, score, ...}, ...],
                "golden_quote": [...],
                "pain_point": [...]
            }
        """
        if types is None:
            types = DEFAULT_INJECT_TYPES

        brain = db_manager.get_brain_db(account_id)
        result: dict[str, list[dict]] = {}

        for fragment_type in types:
            fragments = brain.search_fragments(
                topic,
                top_k=top_k,
                fragment_type=fragment_type,
            )
            result[fragment_type] = fragments

        return result

    def inject_for_blogger(
        self,
        account_id: str,
        blogger_id: str,
        topic: str,
        types: list[str] | None = None,
        top_k: int = DEFAULT_INJECT_COUNT,
    ) -> dict[str, list[dict]]:
        """按博主和主题注入碎片

        限定在某个博主的碎片范围内搜索

        Args:
            account_id: 账号ID
            blogger_id: 博主ID
            topic: 创作主题
            types: 碎片类型列表
            top_k: 每种类型返回条数

        Returns:
            按类型分组的碎片字典
        """
        if types is None:
            types = DEFAULT_INJECT_TYPES

        brain = db_manager.get_brain_db(account_id)
        result: dict[str, list[dict]] = {}

        for fragment_type in types:
            fragments = brain.hybrid_search_fragments(
                topic,
                top_k=top_k,
                fragment_type=fragment_type,
                blogger_id=blogger_id,
            )
            result[fragment_type] = fragments

        return result

    def format_injected_text(self, injected: dict[str, list[dict]]) -> str:
        """将注入碎片格式化为文本，用于拼接到 AI 提示词

        Args:
            injected: inject() 返回的碎片字典

        Returns:
            格式化的碎片文本
        """
        parts: list[str] = []
        type_labels = {
            "hook": "钩子",
            "golden_quote": "金句",
            "pain_point": "痛点",
            "associated_word": "关联词",
            "emotion_trigger": "情感触发",
            "closing_hook": "结尾钩子",
            "conflict_pattern": "冲突模式",
            "viewpoint": "观点",
        }

        for fragment_type, fragments in injected.items():
            if not fragments:
                continue
            label = type_labels.get(fragment_type, fragment_type)
            items = "\n".join(f"- {f['content']}" for f in fragments)
            parts.append(f"【{label}】\n{items}")

        return "\n\n".join(parts)


fragment_injector = FragmentInjector()
