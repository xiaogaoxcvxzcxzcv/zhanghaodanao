"""
文本清洗/分词/截断工具
"""
import re


def clean_html(text: str) -> str:
    """去除 HTML 标签，返回纯文本"""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"&#39;", "'", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_title(text: str, max_length: int = 60) -> str:
    """从文本中提取标题（取第一句话或前 max_length 字符）"""
    text = text.strip()
    if not text:
        return ""
    # 按标点分句，取第一句
    match = re.split(r"[。！？\n]", text, maxsplit=1)
    first_sentence = match[0].strip() if match else text
    if len(first_sentence) > max_length:
        return first_sentence[:max_length] + "…"
    return first_sentence


def truncate_smart(text: str, max_chars: int = 8000) -> str:
    """智能截断：超长文保留前 3000 字 + 结尾 1000 字

    适用于 DeepSeek V4 1M 上下文场景，但为避免极端输入做保护截断
    """
    if not text:
        return ""
    if len(text) <= max_chars:
        return text

    head_chars = min(3000, max_chars - 1100)
    tail_chars = min(1000, max_chars - head_chars - 50)
    head = text[:head_chars]
    tail = text[-tail_chars:]
    return f"{head}\n\n…（中间省略 {len(text) - head_chars - tail_chars} 字）…\n\n{tail}"


def normalize_whitespace(text: str) -> str:
    """规范化空白字符：连续空白变单个空格，保留换行"""
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def count_chinese_chars(text: str) -> int:
    """统计中文字符数"""
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fa5")
