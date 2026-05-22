"""
知识引擎 — 搜索引擎封装

封装 SeekDB 语义搜索/混合搜索/全文搜索
"""
from db import db_manager


class SearchEngine:
    """搜索引擎

    当前基于 SQLite 全文匹配，后续可升级为向量检索
    """

    def search(
        self,
        account_id: str,
        query: str,
        top_k: int = 20,
        fragment_type: str | None = None,
        blogger_id: str | None = None,
    ) -> list[dict]:
        """搜索碎片

        Args:
            account_id: 账号ID
            query: 搜索关键词
            top_k: 返回条数上限
            fragment_type: 碎片类型过滤
            blogger_id: 博主过滤

        Returns:
            搜索结果列表（带 score 字段）
        """
        brain = db_manager.get_brain_db(account_id)
        return brain.search_fragments(
            query,
            top_k=top_k,
            fragment_type=fragment_type,
        )

    def hybrid_search(
        self,
        account_id: str,
        query: str,
        top_k: int = 20,
        fragment_type: str | None = None,
        blogger_id: str | None = None,
    ) -> list[dict]:
        """混合搜索（语义+全文+结构化）

        Args:
            account_id: 账号ID
            query: 搜索关键词
            top_k: 返回条数上限
            fragment_type: 碎片类型过滤
            blogger_id: 博主过滤

        Returns:
            搜索结果列表
        """
        brain = db_manager.get_brain_db(account_id)
        return brain.hybrid_search_fragments(
            query,
            top_k=top_k,
            fragment_type=fragment_type,
            blogger_id=blogger_id,
        )

    def search_by_topic(
        self,
        account_id: str,
        topic: str,
        types: list[str] | None = None,
        top_k: int = 5,
    ) -> dict[str, list[dict]]:
        """按主题搜索多种类型碎片

        Args:
            account_id: 账号ID
            topic: 主题关键词
            types: 碎片类型列表，默认 ["hook", "golden_quote", "pain_point"]
            top_k: 每种类型返回条数

        Returns:
            按类型分组的搜索结果字典
        """
        if types is None:
            types = ["hook", "golden_quote", "pain_point"]
        brain = db_manager.get_brain_db(account_id)
        result: dict[str, list[dict]] = {}
        for fragment_type in types:
            result[fragment_type] = brain.search_fragments(
                topic,
                top_k=top_k,
                fragment_type=fragment_type,
            )
        return result


search_engine = SearchEngine()
