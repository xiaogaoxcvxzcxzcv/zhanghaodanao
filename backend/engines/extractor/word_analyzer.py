"""
词共现分析器

使用 jieba 分词 → 词频统计 → 滑动窗口(5句)共现分析
返回词节点列表和共现边列表
"""
import jieba
import jieba.posseg as pseg


# 停用词集合：常见虚词、代词、连词等
STOP_WORDS = {
    "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有",
    "看", "好", "自己", "这", "他", "她", "它", "吗", "吧", "啊", "呢", "那",
    "被", "从", "把", "对", "让", "用", "为", "所以", "因为", "但是", "如果",
    "虽然", "然后", "或者", "而且", "以及", "还是", "已经", "可以", "这个",
    "那个", "什么", "怎么", "如何", "为什么", "一些", "这些", "那些", "可能",
    "应该", "需要", "不是", "就是", "只是", "还是", "比较", "非常", "真的",
    "其实", "所以", "而且", "或者", "很多", "时候", "内容", "用户", "视频",
    "我们", "你们", "他们", "大家", "自己", "今天", "明天", "昨天",
    "做", "得", "地", "给", "跟", "比", "等", "过", "更", "最",
}


class WordAnalyzer:
    """词频与共现分析器

    流程：
    1. jieba 分词，过滤停用词和单字
    2. 词频统计取 TOP200
    3. 滑动窗口5句，统计词对共现次数
    4. strength = co_count / min(freq_a, freq_b)
    """

    def analyze_text(self, text: str) -> tuple[list[dict], list[dict]]:
        """对文本进行分词、词频统计和共现分析

        Args:
            text: 待分析的文本内容

        Returns:
            (word_nodes, co_occurrences) 元组
            word_nodes: [{word, frequency, weight}, ...]
            co_occurrences: [{word_a, word_b, count, strength}, ...]
        """
        if not text or not text.strip():
            return [], []

        # 1. jieba 分词，过滤停用词和单字
        sentences = self._split_sentences(text)
        sentence_words: list[list[str]] = []
        for sentence in sentences:
            words = self._tokenize(sentence)
            sentence_words.append(words)

        # 合并所有词用于词频统计
        all_words: list[str] = []
        for words in sentence_words:
            all_words.extend(words)

        if not all_words:
            return [], []

        # 2. 词频统计取 TOP200
        freq: dict[str, int] = {}
        for word in all_words:
            freq[word] = freq.get(word, 0) + 1

        sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        top_words = dict(sorted_words[:200])
        top_word_set = set(top_words.keys())

        # 构建词节点列表
        word_nodes: list[dict] = []
        for word, count in sorted_words[:200]:
            word_nodes.append({
                "word": word,
                "frequency": count,
                "weight": float(count),
            })

        # 3. 滑动窗口5句，统计词对共现次数
        co: dict[tuple[str, str], int] = {}
        window_size = 5
        for i in range(len(sentence_words)):
            window_start = max(0, i - window_size // 2)
            window_end = min(len(sentence_words), i + window_size // 2 + 1)
            window_words: list[str] = []
            for j in range(window_start, window_end):
                window_words.extend(sentence_words[j])

            # 只保留 TOP200 中的词
            filtered = [w for w in window_words if w in top_word_set]
            unique = list(dict.fromkeys(filtered))  # 去重保持顺序
            for a_idx in range(len(unique)):
                for b_idx in range(a_idx + 1, len(unique)):
                    pair = tuple(sorted((unique[a_idx], unique[b_idx])))
                    co[pair] = co.get(pair, 0) + 1

        # 4. strength = co_count / min(freq_a, freq_b)
        co_occurrences: list[dict] = []
        for (word_a, word_b), count in sorted(co.items(), key=lambda x: x[1], reverse=True):
            min_freq = min(freq.get(word_a, 1), freq.get(word_b, 1))
            strength = count / max(1, min_freq)
            co_occurrences.append({
                "word_a": word_a,
                "word_b": word_b,
                "count": count,
                "strength": round(strength, 4),
            })

        return word_nodes, co_occurrences

    def _split_sentences(self, text: str) -> list[str]:
        """将文本拆分为句子列表"""
        import re
        sentences = [s.strip() for s in re.split(r"[。！？!?；;\n]+", text) if s.strip()]
        if not sentences:
            # 如果没有标点分割，把整个文本当作一个句子
            sentences = [text.strip()]
        return sentences

    def _tokenize(self, sentence: str) -> list[str]:
        """对单句进行 jieba 分词，过滤停用词和单字

        保留名词(n)、动词(v)、形容词(a)等实词
        """
        words: list[str] = []
        for word, flag in pseg.cut(sentence):
            word = word.strip()
            # 过滤条件：长度≥2、不在停用词中、不是纯数字
            if len(word) < 2:
                continue
            if word in STOP_WORDS:
                continue
            if word.isdigit():
                continue
            # 保留实词类型
            if flag.startswith(("n", "v", "a", "eng", "i", "l")):
                words.append(word)
            elif any("\u4e00" <= ch <= "\u9fa5" for ch in word):
                # 含中文的词，即使词性不明确也保留
                words.append(word)
        return words
