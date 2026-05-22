import re
from collections import Counter, defaultdict

import jieba


STOP_WORDS = {
    "这个",
    "那个",
    "就是",
    "我们",
    "你们",
    "他们",
    "自己",
    "视频",
    "内容",
    "真的",
    "一个",
    "一点",
    "可以",
    "有没有",
    "能不能",
}

PAIN_WORDS = {
    "焦虑",
    "太难",
    "不会",
    "不知道",
    "困惑",
    "迷茫",
    "卡住",
    "浪费",
    "太贵",
    "太慢",
    "没效果",
    "涨不动",
}

QUESTION_PATTERNS = (
    "怎么",
    "如何",
    "为什么",
    "能不能",
    "是不是",
    "到底",
    "哪里",
    "什么",
    "有没有",
)


class CommentAnalyzer:
    def analyze_terms(self, comments: list[str], limit: int = 80) -> list[dict]:
        clean_comments = [cleaned for comment in comments if (cleaned := self._clean(comment))]
        freq: Counter[str] = Counter()
        examples: dict[tuple[str, str], list[str]] = defaultdict(list)

        for comment in clean_comments:
            for word in self._words(comment):
                freq[word] += 1
                self._push_example(examples, ("high_freq", word), comment)
            for pain in PAIN_WORDS:
                if pain in comment:
                    self._push_example(examples, ("pain_point", pain), comment)
            for pattern in QUESTION_PATTERNS:
                if pattern in comment:
                    self._push_example(examples, ("question_word", pattern), comment)
            if "?" in comment or "？" in comment:
                self._push_example(examples, ("question_word", "疑问"), comment)

        rows: list[dict] = []
        for word, count in freq.most_common(limit):
            rows.append(
                {
                    "term": word,
                    "term_type": "high_freq",
                    "frequency": count,
                    "weight": float(count),
                    "examples": examples.get(("high_freq", word), [])[:3],
                }
            )

        for (term_type, term), sample_comments in examples.items():
            if term_type == "high_freq":
                continue
            rows.append(
                {
                    "term": term,
                    "term_type": term_type,
                    "frequency": len(sample_comments),
                    "weight": float(len(sample_comments) * 2),
                    "examples": sample_comments[:3],
                }
            )

        rows = [row for row in rows if row["examples"]]
        rows.sort(key=lambda item: (item["weight"], item["frequency"], item["term"]), reverse=True)
        return rows[:limit]

    def analyze_comments(
        self,
        article_id: str,
        blogger_id: str,
        comments: list[str] | None = None,
    ) -> list[dict]:
        rows = []
        for term in self.analyze_terms(comments or []):
            if term["term_type"] not in {"pain_point", "question_word"}:
                continue
            rows.append(
                {
                    "article_id": article_id,
                    "blogger_id": blogger_id,
                    "question": term["examples"][0],
                    "pain_point": term["term"],
                    "tags": [term["term"]],
                }
            )
        return rows

    def _clean(self, comment: str) -> str:
        text = re.sub(r"\s+", " ", str(comment or "")).strip()
        text = re.sub(r"[\U00010000-\U0010ffff]", "", text)
        return text if len(text) >= 2 else ""

    def _words(self, comment: str) -> list[str]:
        words = []
        for word in jieba.cut(comment):
            word = word.strip()
            if len(word) < 2 or word in STOP_WORDS or word.isdigit():
                continue
            words.append(word)
        return words

    def _push_example(self, examples: dict[tuple[str, str], list[str]], key: tuple[str, str], comment: str) -> None:
        if comment not in examples[key]:
            examples[key].append(comment)
