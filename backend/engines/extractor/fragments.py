import re
from uuid import uuid4

from db.brain_db import compact_words, utc_now


FRAGMENT_LABELS = {
    "hook": "钩子",
    "golden_quote": "金句",
    "pain_point": "痛点",
    "associated_word": "关联词",
    "high_freq_word": "高频词",
    "emotion_trigger": "情绪触发",
    "closing_hook": "结尾钩子",
    "conflict_pattern": "冲突模式",
    "viewpoint": "观点",
    "essence_summary": "精华摘要",
}

# 10种碎片类型对应的提取规则关键词
HOOK_KEYWORDS = ("你有没有", "有没有发现", "你知道吗", "告诉", "发现没", "注意", "其实")
GOLDEN_QUOTE_KEYWORDS = ("不是", "而是", "真正", "一定", "别", "越", "从不", "永远", "才", "就要")
PAIN_POINT_KEYWORDS = ("为什么", "怎么", "如何", "到底", "是不是", "困惑", "迷茫", "焦虑", "纠结", "卡住")
EMOTION_KEYWORDS = ("焦虑", "害怕", "喜欢", "讨厌", "痛", "爽", "难", "累", "开心", "愤怒", "崩溃", "绝望", "感动", "幸福")
CLOSING_HOOK_KEYWORDS = ("先做", "现在就", "试试", "立刻", "马上", "今天", "现在", "动手", "开始")
CONFLICT_KEYWORDS = ("但是", "却", "然而", "可是", "反而", "虽然")
VIEWPOINT_KEYWORDS = ("先", "第一", "步骤", "方法", "做", "应该", "必须", "需要", "关键")


class FragmentExtractor:
    """碎片提取器

    按10种碎片类型从文章/视频文案中提取碎片。
    当前使用规则引擎提取，后续可升级为 ContextGem AI 提取。

    碎片类型：
    1. hook(钩子) — 首句或提问式开场
    2. golden_quote(金句) — 对仗/转折/强调句
    3. pain_point(痛点) — 疑问式或描述困境的句子
    4. associated_word(关联词) — 高频关联词组合
    5. high_freq_word(高频词) — 出现最多的词
    6. emotion_trigger(情绪触发) — 包含情绪词汇的句子
    7. closing_hook(结尾钩子) — 最后一句或行动号召句
    8. conflict_pattern(冲突模式) — 包含转折/对比的结构
    9. viewpoint(观点) — 方法论/步骤/主张性句子
    10. essence_summary(精华摘要) — 全文核心概括
    """

    def extract(self, article: dict) -> list[dict]:
        """从文章/视频文案中提取所有10种类型的碎片

        Args:
            article: 包含 id, blogger_id, content, title 等字段的文章字典

        Returns:
            碎片字典列表，每个碎片包含 id, article_id, blogger_id,
            fragment_type, type_label, content, source_title, tags, created_at
        """
        content = article.get("content", "")
        if not content.strip():
            return []

        # 按中文标点分句
        sentences = [s.strip() for s in re.split(r"[。！？!?；;\n]+", content) if s.strip()]
        if not sentences:
            return []

        # 提取高频词组用于标签
        words = compact_words(content)
        top_words = sorted(set(words), key=words.count, reverse=True)[:8]

        # 逐句分析，为每种类型找最佳候选
        first = sentences[0]
        last = sentences[-1]
        longest = max(sentences, key=len)

        # 构建各类型碎片内容
        payloads = {
            "hook": self._extract_hook(sentences, first),
            "golden_quote": self._extract_golden_quote(sentences, longest),
            "pain_point": self._extract_pain_point(sentences, first),
            "associated_word": "、".join(top_words[:6]) if top_words else content[:30],
            "high_freq_word": "、".join(top_words[:4]) if top_words else content[:20],
            "emotion_trigger": self._extract_emotion_trigger(sentences, first),
            "closing_hook": self._extract_closing_hook(sentences, last),
            "conflict_pattern": self._extract_conflict_pattern(content, sentences),
            "viewpoint": self._extract_viewpoint(sentences, longest),
            "essence_summary": self._extract_essence_summary(article, sentences, longest),
        }

        fragments = []
        for fragment_type, label in FRAGMENT_LABELS.items():
            fragment_content = payloads.get(fragment_type, "").strip()
            if not fragment_content:
                continue
            fragments.append({
                "id": str(uuid4()),
                "article_id": article["id"],
                "blogger_id": article["blogger_id"],
                "fragment_type": fragment_type,
                "type_label": label,
                "content": fragment_content,
                "source_title": article.get("title", ""),
                "tags": top_words[:6],
                "created_at": utc_now(),
            })
        return fragments

    def _extract_hook(self, sentences: list[str], fallback: str) -> str:
        """提取钩子：优先找提问式/号召式开场，否则取首句"""
        for s in sentences[:3]:  # 只在前3句找
            if any(kw in s for kw in HOOK_KEYWORDS):
                return s
        return fallback

    def _extract_golden_quote(self, sentences: list[str], fallback: str) -> str:
        """提取金句：对仗/转折/强调句，8~80字优先"""
        candidates = [
            s for s in sentences
            if 8 <= len(s) <= 80 and any(kw in s for kw in GOLDEN_QUOTE_KEYWORDS)
        ]
        return candidates[0] if candidates else fallback[:90]

    def _extract_pain_point(self, sentences: list[str], fallback: str) -> str:
        """提取痛点：疑问式或描述困境的句子"""
        for s in sentences:
            if any(kw in s for kw in PAIN_POINT_KEYWORDS):
                return s
        return fallback

    def _extract_emotion_trigger(self, sentences: list[str], fallback: str) -> str:
        """提取情绪触发：包含情绪词汇的句子"""
        for s in sentences:
            if any(kw in s for kw in EMOTION_KEYWORDS):
                return s
        # 没有明确情绪词时，用感叹句
        exclamatory = [s for s in sentences if s.endswith(("!", "！"))]
        return exclamatory[0] if exclamatory else fallback

    def _extract_closing_hook(self, sentences: list[str], fallback: str) -> str:
        """提取结尾钩子：最后一句或行动号召句"""
        for s in reversed(sentences[-3:]):  # 在最后3句找行动号召
            if any(kw in s for kw in CLOSING_HOOK_KEYWORDS):
                return s
        return fallback

    def _extract_conflict_pattern(self, content: str, sentences: list[str]) -> str:
        """提取冲突模式：包含转折/对比的结构化描述"""
        if "但是" in content and "却" in content:
            return "期待改变 vs 现实阻力；想立刻得到结果 vs 需要稳定步骤。"
        if "但是" in content or "却" in content:
            # 找到包含转折词的句子
            for s in sentences:
                if "但是" in s or "却" in s:
                    return f"转折冲突：{s[:80]}"
            return "期待改变 vs 现实阻力；想立刻得到结果 vs 需要稳定步骤。"
        if "不是" in content and "而是" in content:
            return "常见误区 vs 真正答案。"
        if "然而" in content or "可是" in content:
            return "表面认知 vs 深层真相。"
        return "用户当下困境 vs 可执行解决方案。"

    def _extract_viewpoint(self, sentences: list[str], fallback: str) -> str:
        """提取观点：方法论/步骤/主张性句子"""
        for s in sentences:
            if any(kw in s for kw in VIEWPOINT_KEYWORDS):
                return s
        return fallback

    def _extract_essence_summary(self, article: dict, sentences: list[str], longest: str) -> str:
        """提取精华摘要：全文核心概括"""
        title = article.get("title", "这条内容")
        # 尝试找包含"核心/关键/本质"的句子
        for s in sentences:
            if any(kw in s for kw in ("核心", "关键", "本质", "最重要", "根本")):
                return f"{title} 的核心是：{s[:90]}"
        return f"{title} 的核心是：{longest[:90]}"
