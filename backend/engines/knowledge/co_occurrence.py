"""
知识引擎 — 共现关系分析 + 盲区发现

借鉴 InfraNodus 思路：两高频词聚类间无共现连线 = 间隙（盲区）
"""
from db import db_manager


class CoOccurrenceAnalyzer:
    """共现关系分析器

    功能：
    1. get_graph(word, depth) — 获取某词的共现图谱
    2. find_blind_spots(top_k) — 发现高频词之间的空缺连接
    """

    def get_graph(
        self,
        account_id: str,
        word: str | None = None,
        depth: int = 2,
        limit: int = 80,
    ) -> dict:
        """获取词共现图谱

        Args:
            account_id: 账号ID
            word: 中心词（可选），如果提供则返回该词的邻居子图
            depth: 扩展深度（当前仅支持 depth=1/2）
            limit: 返回边数上限

        Returns:
            {nodes: [...], edges: [...]}
        """
        brain = db_manager.get_brain_db(account_id)
        graph = brain.co_occurrence_graph(word=word, limit=limit)

        if depth >= 2 and word:
            # 二度扩展：获取一阶邻居的邻居
            node_words = {n["word"] for n in graph["nodes"]}
            for node_word in list(node_words)[:10]:
                sub_graph = brain.co_occurrence_graph(word=node_word, limit=20)
                # 合并节点和边
                existing_edges = {(e["word_a"], e["word_b"]) for e in graph["edges"]}
                for edge in sub_graph["edges"]:
                    pair = (edge["word_a"], edge["word_b"])
                    if pair not in existing_edges and (pair[1], pair[0]) not in existing_edges:
                        graph["edges"].append(edge)
                        existing_edges.add(pair)
                for node in sub_graph["nodes"]:
                    if node["word"] not in node_words:
                        graph["nodes"].append(node)
                        node_words.add(node["word"])

        return graph

    def find_blind_spots(
        self,
        account_id: str,
        top_k: int = 6,
        min_frequency: int = 2,
    ) -> list[dict]:
        """发现词共现盲区

        原理：取高频词 TOP N，检查两两之间是否有共现连线。
        如果两个高频词之间没有共现记录，说明它们属于不同聚类，
        将它们放在同一个选题里可能形成新角度。

        Args:
            account_id: 账号ID
            top_k: 检查的高频词数量
            min_frequency: 最低词频阈值

        Returns:
            盲区列表，每个包含 {word_a, word_b, gap_score, suggestion}
        """
        brain = db_manager.get_brain_db(account_id)
        return brain.blind_spots(limit=top_k)

    def get_top_words(
        self,
        account_id: str,
        limit: int = 30,
        blogger_id: str | None = None,
    ) -> list[dict]:
        """获取高频词排行

        Args:
            account_id: 账号ID
            limit: 返回条数上限
            blogger_id: 按博主过滤（当前暂不支持）

        Returns:
            词节点列表
        """
        brain = db_manager.get_brain_db(account_id)
        return brain.top_words(limit=limit)


co_occurrence_analyzer = CoOccurrenceAnalyzer()
