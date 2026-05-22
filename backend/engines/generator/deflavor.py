"""
除AI味引擎

独立模块，调用DeepSeek + deflavor_system.txt提示词
输入原始文案 → 输出除AI味后的文案
"""
from pathlib import Path

from services.deepseek_client import deepseek_client


# 提示词文件所在目录
PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


def load_prompt(filename: str) -> str:
    """加载提示词模板文件"""
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"提示词模板文件不存在：{path}")
    return path.read_text(encoding="utf-8")


class DeflavorEngine:
    """除AI味引擎，独立于CreationGenerator使用"""

    def deflavor(self, content: str, model: str | None = None) -> dict:
        """
        对文案进行除AI味处理

        Args:
            content: 原始文案
            model: DeepSeek模型名称

        Returns:
            包含original/processed/diff的字典
        """
        template = load_prompt("deflavor_system.txt")
        prompt = template.replace("{content}", content)

        raw = deepseek_client.chat(
            [
                {
                    "role": "system",
                    "content": "你是一位资深编辑，只输出处理后的文案，不要解释修改了什么，不要用JSON格式。",
                },
                {"role": "user", "content": prompt},
            ],
            model=model,
            temperature=0.4,
            timeout=90,
        )

        processed = raw.strip()
        if not processed:
            processed = content

        diff = "已完成自然化改写。"
        if processed == content:
            diff = "文案已经很自然，无需大幅修改。"
        else:
            diff = self._describe_diff(content, processed)

        return {
            "original": content,
            "processed": processed,
            "diff": diff,
        }

    def _describe_diff(self, original: str, processed: str) -> str:
        """简要描述修改内容"""
        changes = []
        if len(processed) < len(original) * 0.85:
            changes.append("精简了空洞表达")
        if len(processed) > len(original) * 1.1:
            changes.append("增加了具体细节")
        if "首先" not in processed and "首先" in original:
            changes.append("去掉了机械连接词")
        if "总之" not in processed and "总之" in original:
            changes.append("删除了模板化总结")
        if not changes:
            changes.append("调整了表达方式，更自然口语化")
        return "、".join(changes) + "。"


# 全局单例
deflavor_engine = DeflavorEngine()
