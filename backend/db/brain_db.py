"""
BrainDB — 每个账号的独立知识库

表结构（8个）：
1. bloggers — AI员工（对标博主）
2. articles — 文章/视频
3. fragments — 碎片（钩子/金句/痛点等）
4. skillpacks — 技能包
5. word_nodes — 词频节点
6. co_occurrences — 词共现关系
7. filter_rules — 筛选规则
8. monitor_tasks — 监控任务

使用 Python sqlite3 标准库
"""
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from utils.path_utils import brain_db_path


FRAGMENT_TYPES = [
    ("hook", "钩子"),
    ("golden_quote", "金句"),
    ("pain_point", "痛点"),
    ("associated_word", "关联词"),
    ("high_freq_word", "高频词"),
    ("emotion_trigger", "情绪触发"),
    ("closing_hook", "结尾钩子"),
    ("conflict_pattern", "冲突模式"),
    ("viewpoint", "观点"),
    ("essence_summary", "精华摘要"),
]

STOP_WORDS = {
    "一个", "一种", "不是", "这个", "那个", "我们", "你们", "他们",
    "自己", "因为", "所以", "但是", "如果", "其实", "很多", "今天",
    "时候", "内容", "用户", "视频",
}


def utc_now() -> str:
    """返回当前 UTC 时间 ISO 格式字符串"""
    return datetime.now(timezone.utc).isoformat()


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    """将 sqlite3.Row 转为字典，自动反序列化 JSON 字段和布尔字段"""
    if row is None:
        return None
    data = dict(row)
    for key in ("enabled", "is_filtered", "is_burst", "is_extracted"):
        if key in data:
            data[key] = bool(data[key])
    for key in (
        "settings", "source_article_ids", "style_dimensions",
        "story_core", "title_patterns", "writing_rules", "tags",
        "raw_meta", "stats", "examples",
    ):
        if key in data and isinstance(data[key], str):
            try:
                data[key] = json.loads(data[key])
            except json.JSONDecodeError:
                pass
    return data


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict]:
    """批量将 sqlite3.Row 转为字典"""
    return [row_to_dict(row) for row in rows if row is not None]


def compact_words(text: str) -> list[str]:
    """从文本中提取紧凑词组（2~10字中文/英文/数字）"""
    words: list[str] = []
    for match in re.findall(r"[\u4e00-\u9fa5A-Za-z0-9]{2,10}", text):
        word = match.strip().lower()
        if len(word) < 2 or word in STOP_WORDS:
            continue
        words.append(word)
    return words


def make_sample_articles(blogger_name: str, url: str) -> list[dict]:
    """生成样本文章（采集引擎接入前的占位数据）"""
    themes = [
        ("焦虑不是敌人", "你有没有发现，越想立刻变好，越容易把自己逼到墙角。真正有用的改变，不是喊口号，而是把目标拆到今天能完成的一步。"),
        ("普通人做内容的第一步", "很多人卡在开头，是因为总想一次写出爆款。先写清楚一个具体痛点，再给一个能立刻行动的方法，内容就有了抓手。"),
        ("为什么你总觉得没素材", "素材不是等来的，是用问题筛出来的。评论区里的抱怨、点赞最高的共鸣、同行反复讲的案例，都是可以入库的燃料。"),
        ("把经验变成方法", "真正能复用的经验，都不是一句我懂了，而是一套可重复执行的顺序。先判断场景，再选择动作，最后复盘结果。"),
        ("内容要有人的温度", "机器味最重的文案，通常只会罗列观点。把一个具体的人、一个真实犹豫、一个小转折放进去，读者才会停下来。"),
        ("选题不是灵感游戏", "好选题往往藏在两个词之间：一个是用户正在痛的词，一个是你能给出新答案的词。连接起来，角度就出来了。"),
        ("别急着追热点", "热点只是流量入口，不是内容本体。先问它和你的账号有什么关系，再决定要不要写，否则只是在替别人热闹。"),
        ("让标题先完成筛选", "标题不是把内容说完，而是让对的人意识到这篇和自己有关。强冲突、强场景、强收益，至少占一个。"),
        ("稳定输出的秘密", "持续创作靠的不是自律神话，而是素材库、模板和复盘节奏。系统越稳，人的压力越小。"),
        ("从模仿到自己的风格", "模仿不是复制句子，而是拆结构。看他怎么开头，怎么制造冲突，怎么落到行动建议，再长出自己的表达。"),
        ("内容的最后一公里", "很多文案前面都不错，输在结尾没有动作。结尾要么让人收藏，要么让人评论，要么让人马上试一次。"),
        ("账号越做越清晰", "一开始别怕窄。你越能持续回答同一类人的同一类问题，账号在用户心里的位置就越清楚。"),
    ]
    articles = []
    for index, (title, content) in enumerate(themes, start=1):
        like_count = 320 + index * 730
        comment_count = 18 + index * 17
        full = (
            f"{content}\n\n"
            f"我会把它拆成三个动作：先收集一句真实抱怨，再写出一个具体场景，最后给出一个今天就能完成的小步骤。"
            f"这也是{blogger_name}这类账号最值得学习的地方：不把用户晾在空洞道理里，而是把复杂问题讲成能照着做的路径。"
        )
        articles.append(
            {
                "id": str(uuid4()),
                "blogger_id": "",
                "title": f"{title}｜样本 {index}",
                "content": full,
                "source_url": f"{url.rstrip('/')}/video/{index}",
                "like_count": like_count,
                "comment_count": comment_count,
                "favorite_count": 40 + index * 23,
                "share_count": 9 + index * 8,
                "cover_url": "",
                "duration_sec": 38 + index * 4,
            }
        )
    return articles


def extract_fragments(article: dict) -> list[dict]:
    """从文章中提取碎片（占位逻辑，后续接入 AI 拆解引擎）"""
    content = article["content"]
    sentences = [s.strip() for s in re.split(r"[。！？\n]+", content) if s.strip()]
    words = compact_words(content)
    top_words = sorted(set(words), key=words.count, reverse=True)[:5]
    first = sentences[0] if sentences else content[:80]
    last = sentences[-1] if sentences else content[-80:]
    midpoint = sentences[len(sentences) // 2] if sentences else content[:80]

    payloads = {
        "hook": f"{first}",
        "golden_quote": "系统越稳，人的压力越小。",
        "pain_point": "卡在空白光标前，不是不努力，而是没有可调用的素材和结构。",
        "associated_word": "、".join(top_words[:5]) or "内容、选题、焦虑",
        "high_freq_word": "、".join(top_words[:3]) or "创作、用户、素材",
        "emotion_trigger": "把复杂问题讲成能照着做的路径，会让读者感觉被接住。",
        "closing_hook": f"{last}",
        "conflict_pattern": "想快速变好 vs 缺少稳定系统；追热点 vs 账号定位清晰。",
        "viewpoint": f"{midpoint}",
        "essence_summary": f"{article['title']} 的核心是：用具体场景承接痛点，再给出可执行动作。",
    }

    return [
        {
            "id": str(uuid4()),
            "article_id": article["id"],
            "blogger_id": article["blogger_id"],
            "fragment_type": key,
            "type_label": label,
            "content": payloads[key],
            "source_title": article["title"],
            "tags": json.dumps(top_words[:5], ensure_ascii=False),
            "created_at": utc_now(),
        }
        for key, label in FRAGMENT_TYPES
    ]


class BrainDB:
    """
    账号知识库

    每个账号独立的 SQLite 数据库，包含8张表
    """

    def __init__(self, account_id: str) -> None:
        self.account_id = account_id
        self.path = brain_db_path(account_id)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self) -> None:
        """初始化8张表"""
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS bloggers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                platform TEXT NOT NULL,
                profile_url TEXT NOT NULL,
                avatar_url TEXT,
                follower_count INTEGER NOT NULL DEFAULT 0,
                video_count INTEGER NOT NULL DEFAULT 0,
                fragment_count INTEGER NOT NULL DEFAULT 0,
                skillpack_count INTEGER NOT NULL DEFAULT 0,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS articles (
                id TEXT PRIMARY KEY,
                blogger_id TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL DEFAULT '',
                source_url TEXT,
                cover_url TEXT,
                duration_sec INTEGER NOT NULL DEFAULT 0,
                like_count INTEGER NOT NULL DEFAULT 0,
                comment_count INTEGER NOT NULL DEFAULT 0,
                favorite_count INTEGER NOT NULL DEFAULT 0,
                share_count INTEGER NOT NULL DEFAULT 0,
                is_filtered INTEGER NOT NULL DEFAULT 0,
                filter_reason TEXT,
                is_burst INTEGER NOT NULL DEFAULT 0,
                is_extracted INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS fragments (
                id TEXT PRIMARY KEY,
                article_id TEXT NOT NULL,
                blogger_id TEXT NOT NULL,
                fragment_type TEXT NOT NULL,
                type_label TEXT NOT NULL,
                content TEXT NOT NULL,
                source_title TEXT,
                tags TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS skillpacks (
                id TEXT PRIMARY KEY,
                blogger_id TEXT NOT NULL,
                name TEXT NOT NULL,
                template_type TEXT NOT NULL,
                summary TEXT NOT NULL,
                content TEXT NOT NULL DEFAULT '',
                style_dimensions TEXT NOT NULL,
                story_core TEXT NOT NULL,
                title_patterns TEXT NOT NULL,
                writing_rules TEXT NOT NULL,
                format_prompt TEXT NOT NULL,
                source_article_ids TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS word_nodes (
                word TEXT PRIMARY KEY,
                frequency INTEGER NOT NULL DEFAULT 0,
                weight REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS co_occurrences (
                id TEXT PRIMARY KEY,
                word_a TEXT NOT NULL,
                word_b TEXT NOT NULL,
                count INTEGER NOT NULL DEFAULT 0,
                strength REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS filter_rules (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                field TEXT NOT NULL,
                operator TEXT NOT NULL,
                value TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS monitor_tasks (
                id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                blogger_id TEXT NOT NULL,
                task_type TEXT NOT NULL,
                cron_expr TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1,
                last_run_at TEXT,
                next_run_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        self._ensure_columns()
        self._migrate_real_loop_schema()
        self.conn.commit()

    def _ensure_columns(self) -> None:
        migrations = {
            "bloggers": {
                "profile_url": "TEXT NOT NULL DEFAULT ''",
                "avatar_url": "TEXT",
                "follower_count": "INTEGER NOT NULL DEFAULT 0",
                "fragment_count": "INTEGER NOT NULL DEFAULT 0",
                "skillpack_count": "INTEGER NOT NULL DEFAULT 0",
                "updated_at": "TEXT NOT NULL DEFAULT ''",
            },
            "articles": {
                "source_url": "TEXT",
                "cover_url": "TEXT",
                "duration_sec": "INTEGER NOT NULL DEFAULT 0",
                "favorite_count": "INTEGER NOT NULL DEFAULT 0",
                "share_count": "INTEGER NOT NULL DEFAULT 0",
                "filter_reason": "TEXT",
                "is_burst": "INTEGER NOT NULL DEFAULT 0",
                "is_extracted": "INTEGER NOT NULL DEFAULT 0",
                "updated_at": "TEXT NOT NULL DEFAULT ''",
            },
            "fragments": {
                "blogger_id": "TEXT NOT NULL DEFAULT ''",
                "type_label": "TEXT NOT NULL DEFAULT ''",
                "tags": "TEXT NOT NULL DEFAULT '[]'",
            },
            "skillpacks": {
                "summary": "TEXT NOT NULL DEFAULT ''",
                "content": "TEXT NOT NULL DEFAULT ''",
                "style_dimensions": "TEXT NOT NULL DEFAULT '{}'",
                "story_core": "TEXT NOT NULL DEFAULT '{}'",
                "title_patterns": "TEXT NOT NULL DEFAULT '[]'",
                "writing_rules": "TEXT NOT NULL DEFAULT '[]'",
                "format_prompt": "TEXT NOT NULL DEFAULT ''",
                "source_article_ids": "TEXT NOT NULL DEFAULT '[]'",
                "updated_at": "TEXT NOT NULL DEFAULT ''",
            },
            "co_occurrences": {
                "count": "INTEGER NOT NULL DEFAULT 0",
                "strength": "REAL NOT NULL DEFAULT 0",
            },
        }
        for table, columns in migrations.items():
            existing = {row["name"] for row in self.conn.execute(f"PRAGMA table_info({table})").fetchall()}
            for name, definition in columns.items():
                if name not in existing:
                    self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")

    def _column_names(self, table: str) -> set[str]:
        rows = self.conn.execute(f"PRAGMA table_info({table})").fetchall()
        return {row["name"] for row in rows}

    def _add_column_if_missing(self, table: str, column: str, ddl: str) -> None:
        if column not in self._column_names(table):
            self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")

    def _migrate_real_loop_schema(self) -> None:
        article_columns = {
            "source_id": "TEXT NOT NULL DEFAULT ''",
            "platform": "TEXT NOT NULL DEFAULT 'douyin'",
            "transcript": "TEXT NOT NULL DEFAULT ''",
            "transcript_status": "TEXT NOT NULL DEFAULT 'pending'",
            "transcript_provider": "TEXT NOT NULL DEFAULT ''",
            "transcript_model": "TEXT NOT NULL DEFAULT ''",
            "transcript_error": "TEXT NOT NULL DEFAULT ''",
            "download_status": "TEXT NOT NULL DEFAULT 'pending'",
            "download_error": "TEXT NOT NULL DEFAULT ''",
            "local_media_path": "TEXT NOT NULL DEFAULT ''",
            "local_audio_path": "TEXT NOT NULL DEFAULT ''",
            "comment_status": "TEXT NOT NULL DEFAULT 'pending'",
            "comment_error": "TEXT NOT NULL DEFAULT ''",
            "comment_collected_at": "TEXT NOT NULL DEFAULT ''",
            "raw_meta": "TEXT NOT NULL DEFAULT '{}'",
            "collected_at": "TEXT NOT NULL DEFAULT ''",
        }
        for column, ddl in article_columns.items():
            self._add_column_if_missing("articles", column, ddl)

        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS comments (
                id TEXT PRIMARY KEY,
                article_id TEXT NOT NULL,
                blogger_id TEXT NOT NULL,
                platform_comment_id TEXT NOT NULL,
                parent_comment_id TEXT NOT NULL DEFAULT '',
                author_name TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL,
                like_count INTEGER NOT NULL DEFAULT 0,
                reply_count INTEGER NOT NULL DEFAULT 0,
                created_at_platform TEXT NOT NULL DEFAULT '',
                raw_meta TEXT NOT NULL DEFAULT '{}',
                collected_at TEXT NOT NULL,
                UNIQUE(article_id, platform_comment_id)
            );

            CREATE TABLE IF NOT EXISTS comment_terms (
                id TEXT PRIMARY KEY,
                blogger_id TEXT NOT NULL,
                article_id TEXT,
                term TEXT NOT NULL,
                term_type TEXT NOT NULL,
                frequency INTEGER NOT NULL DEFAULT 0,
                weight REAL NOT NULL DEFAULT 0,
                examples TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_comment_terms_blogger
                ON comment_terms(blogger_id, article_id, term_type);

            CREATE TABLE IF NOT EXISTS collection_runs (
                id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                blogger_id TEXT NOT NULL DEFAULT '',
                kind TEXT NOT NULL,
                status TEXT NOT NULL,
                stage TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                message TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT '',
                input_url TEXT NOT NULL DEFAULT '',
                stats TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                finished_at TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS collection_run_items (
                id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                article_id TEXT NOT NULL DEFAULT '',
                source_url TEXT NOT NULL DEFAULT '',
                download_status TEXT NOT NULL DEFAULT 'pending',
                transcript_status TEXT NOT NULL DEFAULT 'pending',
                comment_status TEXT NOT NULL DEFAULT 'pending',
                fragment_status TEXT NOT NULL DEFAULT 'pending',
                error TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );
            """
        )

    def close(self) -> None:
        """关闭数据库连接"""
        self.conn.close()

    # ===== 博主 CRUD =====

    def _refresh_blogger_counts(self, blogger_id: str) -> None:
        """刷新博主的关联计数"""
        article_count = self.conn.execute(
            "SELECT COUNT(*) FROM articles WHERE blogger_id = ?",
            (blogger_id,),
        ).fetchone()[0]
        fragment_count = self.conn.execute(
            "SELECT COUNT(*) FROM fragments WHERE blogger_id = ?",
            (blogger_id,),
        ).fetchone()[0]
        skillpack_count = self.conn.execute(
            "SELECT COUNT(*) FROM skillpacks WHERE blogger_id = ?",
            (blogger_id,),
        ).fetchone()[0]
        self.conn.execute(
            """
            UPDATE bloggers
            SET video_count = ?, fragment_count = ?, skillpack_count = ?, updated_at = ?
            WHERE id = ?
            """,
            (article_count, fragment_count, skillpack_count, utc_now(), blogger_id),
        )
        self.conn.commit()

    def collect_blogger(self, url: str, name: str | None = None, min_likes: int = 1000, burst_likes: int = 10000) -> dict:
        """采集博主（占位逻辑，生成样本数据）"""
        blogger_id = str(uuid4())
        display_name = (name or "").strip() or f"对标博主 {blogger_id[:4]}"
        now = utc_now()
        articles = make_sample_articles(display_name, url)

        self.conn.execute(
            """
            INSERT INTO bloggers
            (id, name, platform, profile_url, avatar_url, follower_count, video_count, fragment_count, skillpack_count, enabled, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, 1, ?, ?)
            """,
            (
                blogger_id,
                display_name,
                "douyin",
                url,
                "",
                12000 + len(display_name) * 231,
                len(articles),
                now,
                now,
            ),
        )

        for article in articles:
            article["blogger_id"] = blogger_id
            is_filtered = article["like_count"] < min_likes
            is_burst = article["like_count"] >= burst_likes
            self.conn.execute(
                """
                INSERT INTO articles
                (id, blogger_id, title, content, source_url, cover_url, duration_sec, like_count, comment_count,
                 favorite_count, share_count, is_filtered, filter_reason, is_burst, is_extracted, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    article["id"],
                    blogger_id,
                    article["title"],
                    article["content"],
                    article["source_url"],
                    article["cover_url"],
                    article["duration_sec"],
                    article["like_count"],
                    article["comment_count"],
                    article["favorite_count"],
                    article["share_count"],
                    1 if is_filtered else 0,
                    f"点赞低于 {min_likes}" if is_filtered else "",
                    1 if is_burst else 0,
                    now,
                    now,
                ),
            )

            if not is_filtered:
                for fragment in extract_fragments(article):
                    self.conn.execute(
                        """
                        INSERT INTO fragments
                        (id, article_id, blogger_id, fragment_type, type_label, content, source_title, tags, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            fragment["id"],
                            fragment["article_id"],
                            fragment["blogger_id"],
                            fragment["fragment_type"],
                            fragment["type_label"],
                            fragment["content"],
                            fragment["source_title"],
                            fragment["tags"],
                            fragment["created_at"],
                        ),
                    )
                self.conn.execute("UPDATE articles SET is_extracted = 1 WHERE id = ?", (article["id"],))

        self.conn.commit()
        self.rebuild_word_graph()
        self._refresh_blogger_counts(blogger_id)
        return self.get_blogger(blogger_id)

    def list_bloggers(self) -> list[dict]:
        """列出所有博主"""
        rows = self.conn.execute("SELECT * FROM bloggers ORDER BY created_at DESC").fetchall()
        return rows_to_dicts(rows)

    def get_blogger(self, blogger_id: str) -> dict | None:
        """获取单个博主"""
        return row_to_dict(
            self.conn.execute("SELECT * FROM bloggers WHERE id = ?", (blogger_id,)).fetchone()
        )

    def update_blogger(self, blogger_id: str, updates: dict) -> dict | None:
        """更新博主信息"""
        clean = {k: v for k, v in updates.items() if k in {"name", "enabled"} and v is not None}
        if not clean:
            return self.get_blogger(blogger_id)
        clean["updated_at"] = utc_now()
        sets = ", ".join(f"{key} = ?" for key in clean)
        values = [int(v) if isinstance(v, bool) else v for v in clean.values()] + [blogger_id]
        cursor = self.conn.execute(f"UPDATE bloggers SET {sets} WHERE id = ?", values)
        self.conn.commit()
        if cursor.rowcount == 0:
            return None
        return self.get_blogger(blogger_id)

    def delete_blogger(self, blogger_id: str) -> bool:
        """删除博主及其关联数据"""
        if not self.get_blogger(blogger_id):
            return False
        for table in ("skillpacks", "fragments", "articles", "bloggers"):
            if table == "bloggers":
                self.conn.execute("DELETE FROM bloggers WHERE id = ?", (blogger_id,))
            else:
                self.conn.execute(f"DELETE FROM {table} WHERE blogger_id = ?", (blogger_id,))
        self.conn.commit()
        self.rebuild_word_graph()
        return True

    def insert_collected_blogger(
        self,
        blogger: dict,
        articles: list[dict],
        min_likes: int = 1000,
        burst_likes: int = 10000,
    ) -> dict:
        """写入真实采集结果，不生成任何样本数据。"""
        now = utc_now()
        blogger_id = blogger["id"]
        self.conn.execute(
            """
            INSERT INTO bloggers
            (id, name, platform, profile_url, avatar_url, follower_count, video_count,
             fragment_count, skillpack_count, enabled, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, 0, 0, 1, ?, ?)
            """,
            (
                blogger_id,
                blogger["name"],
                blogger.get("platform", "douyin"),
                blogger.get("profile_url", ""),
                blogger.get("avatar_url", ""),
                int(blogger.get("follower_count") or 0),
                now,
                now,
            ),
        )
        for article in articles:
            article_id = article.get("id") or str(uuid4())
            like_count = int(article.get("like_count") or 0)
            is_filtered = like_count < min_likes
            is_burst = like_count >= burst_likes
            self.conn.execute(
                """
                INSERT INTO articles
                (id, blogger_id, title, content, source_url, cover_url, duration_sec, like_count,
                 comment_count, favorite_count, share_count, is_filtered, filter_reason, is_burst,
                 is_extracted, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    article_id,
                    blogger_id,
                    article.get("title") or (article.get("content", "")[:60] or "未命名视频"),
                    article.get("content", ""),
                    article.get("source_url", ""),
                    article.get("cover_url", ""),
                    int(article.get("duration_sec") or 0),
                    like_count,
                    int(article.get("comment_count") or 0),
                    int(article.get("favorite_count") or 0),
                    int(article.get("share_count") or 0),
                    1 if is_filtered else 0,
                    f"点赞低于 {min_likes}" if is_filtered else "",
                    1 if is_burst else 0,
                    now,
                    now,
                ),
            )
        self.conn.commit()
        self._refresh_blogger_counts(blogger_id)
        saved = self.get_blogger(blogger_id)
        assert saved is not None
        return saved

    # ===== 文章 CRUD + 筛选 =====

    def list_articles(self, blogger_id: str | None = None, status: str = "all") -> list[dict]:
        """列出文章，支持按博主和状态筛选"""
        clauses = []
        params: list = []
        if blogger_id:
            clauses.append("blogger_id = ?")
            params.append(blogger_id)
        if status == "filtered":
            clauses.append("is_filtered = 1")
        elif status == "qualified":
            clauses.append("is_filtered = 0")
        elif status == "burst":
            clauses.append("is_burst = 1")
        elif status == "extracted":
            clauses.append("is_extracted = 1")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(f"SELECT * FROM articles {where} ORDER BY like_count DESC", params).fetchall()
        return rows_to_dicts(rows)

    def list_articles_paged(
        self,
        blogger_id: str | None = None,
        status: str = "all",
        page: int = 1,
        size: int = 20,
    ) -> dict:
        items = self.list_articles(blogger_id=blogger_id, status=status)
        page = max(1, page)
        size = min(100, max(1, size))
        start = (page - 1) * size
        return {"items": items[start:start + size], "total": len(items), "page": page, "size": size}

    def get_qualified_articles(self, blogger_id: str, top_k: int = 20) -> list[dict]:
        return self.list_articles(blogger_id=blogger_id, status="qualified")[:top_k]

    def get_article(self, article_id: str) -> dict | None:
        """获取单篇文章"""
        return row_to_dict(
            self.conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
        )

    def update_article_filter(self, article_id: str, is_filtered: bool, reason: str = "") -> dict | None:
        """更新文章筛选状态"""
        article = self.get_article(article_id)
        if not article:
            return None
        self.conn.execute(
            "UPDATE articles SET is_filtered = ?, filter_reason = ?, updated_at = ? WHERE id = ?",
            (1 if is_filtered else 0, reason, utc_now(), article_id),
        )
        self.conn.commit()
        return self.get_article(article_id)

    def mark_article_extracted(self, article_id: str, extracted: bool = True) -> None:
        self.conn.execute(
            "UPDATE articles SET is_extracted = ?, updated_at = ? WHERE id = ?",
            (1 if extracted else 0, utc_now(), article_id),
        )
        self.conn.commit()

    def mark_download_done(self, article_id: str, media_path: str, audio_path: str = "") -> None:
        self.conn.execute(
            """
            UPDATE articles
            SET download_status = 'done', download_error = '', local_media_path = ?,
                local_audio_path = ?, updated_at = ?
            WHERE id = ?
            """,
            (media_path, audio_path, utc_now(), article_id),
        )
        self.conn.commit()

    def mark_download_failed(self, article_id: str, error: str) -> None:
        self.conn.execute(
            """
            UPDATE articles
            SET download_status = 'failed', download_error = ?, updated_at = ?
            WHERE id = ?
            """,
            (error[:500], utc_now(), article_id),
        )
        self.conn.commit()

    def save_transcript(
        self,
        article_id: str,
        transcript: str,
        provider: str,
        model: str,
        audio_path: str,
        status: str = "done",
    ) -> None:
        self.conn.execute(
            """
            UPDATE articles
            SET transcript = ?, content = ?, transcript_status = ?, transcript_error = '',
                transcript_provider = ?, transcript_model = ?, local_audio_path = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (transcript, transcript, status, provider, model, audio_path, utc_now(), article_id),
        )
        self.conn.commit()

    def mark_transcript_failed(self, article_id: str, error: str) -> None:
        self.conn.execute(
            """
            UPDATE articles
            SET transcript_status = 'failed', transcript_error = ?, updated_at = ?
            WHERE id = ?
            """,
            (error[:500], utc_now(), article_id),
        )
        self.conn.commit()

    def batch_filter_articles(self, blogger_id: str, rules: list[dict]) -> dict:
        articles = self.list_articles(blogger_id=blogger_id, status="all")
        filtered_count = 0
        for article in articles:
            should_filter = False
            reason = ""
            for rule in rules:
                field = rule.get("field")
                operator = rule.get("operator") or rule.get("op")
                value = int(rule.get("value") or 0)
                if field not in {"like_count", "comment_count", "favorite_count", "share_count", "duration_sec"}:
                    continue
                current = int(article.get(field) or 0)
                should_filter = (
                    (operator in {"lt", "<"} and current < value)
                    or (operator in {"lte", "<="} and current <= value)
                    or (operator in {"gt", ">"} and current > value)
                    or (operator in {"gte", ">="} and current >= value)
                    or (operator in {"eq", "=="} and current == value)
                )
                if should_filter:
                    reason = f"{field} {operator} {value}"
                    break
            self.conn.execute(
                "UPDATE articles SET is_filtered = ?, filter_reason = ?, updated_at = ? WHERE id = ?",
                (1 if should_filter else 0, reason, utc_now(), article["id"]),
            )
            filtered_count += 1 if should_filter else 0
        self.conn.commit()
        self._refresh_blogger_counts(blogger_id)
        return {
            "filtered_count": filtered_count,
            "qualified_count": len(articles) - filtered_count,
            "total": len(articles),
        }

    # ===== 碎片批量插入 + 搜索 =====

    def insert_comment(self, comment: dict) -> bool:
        now = utc_now()
        raw_meta = json.dumps(comment.get("raw_meta") or comment.get("raw") or {}, ensure_ascii=False)
        cursor = self.conn.execute(
            """
            INSERT OR IGNORE INTO comments
            (id, article_id, blogger_id, platform_comment_id, parent_comment_id, author_name,
             content, like_count, reply_count, created_at_platform, raw_meta, collected_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                comment["id"],
                comment["article_id"],
                comment["blogger_id"],
                comment["platform_comment_id"],
                comment.get("parent_comment_id", ""),
                comment.get("author_name", ""),
                comment["content"],
                int(comment.get("like_count") or 0),
                int(comment.get("reply_count") or 0),
                comment.get("created_at_platform", ""),
                raw_meta,
                now,
            ),
        )
        self.conn.commit()
        return cursor.rowcount > 0

    def list_comments(self, article_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM comments WHERE article_id = ? ORDER BY like_count DESC, collected_at DESC",
            (article_id,),
        ).fetchall()
        return rows_to_dicts(rows)

    def replace_comment_terms(self, blogger_id: str, article_id: str | None, terms: list[dict]) -> int:
        if article_id is None:
            self.conn.execute(
                "DELETE FROM comment_terms WHERE blogger_id = ? AND article_id IS NULL",
                (blogger_id,),
            )
        else:
            self.conn.execute(
                "DELETE FROM comment_terms WHERE blogger_id = ? AND article_id = ?",
                (blogger_id, article_id),
            )

        now = utc_now()
        for term in terms:
            self.conn.execute(
                """
                INSERT INTO comment_terms
                (id, blogger_id, article_id, term, term_type, frequency, weight, examples, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid4()),
                    blogger_id,
                    article_id,
                    term["term"],
                    term["term_type"],
                    int(term.get("frequency") or 0),
                    float(term.get("weight") or 0),
                    json.dumps(term.get("examples") or [], ensure_ascii=False),
                    now,
                ),
            )
        self.conn.commit()
        return len(terms)

    def list_comment_terms(self, blogger_id: str, article_id: str | None = None) -> list[dict]:
        if article_id is None:
            rows = self.conn.execute(
                """
                SELECT * FROM comment_terms
                WHERE blogger_id = ? AND article_id IS NULL
                ORDER BY weight DESC, frequency DESC
                """,
                (blogger_id,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT * FROM comment_terms
                WHERE blogger_id = ? AND article_id = ?
                ORDER BY weight DESC, frequency DESC
                """,
                (blogger_id, article_id),
            ).fetchall()
        return rows_to_dicts(rows)

    def create_collection_run(self, account_id: str, input_url: str, kind: str = "douyin_full_collect") -> dict:
        run_id = str(uuid4())
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO collection_runs
            (id, account_id, kind, status, stage, progress, message, input_url, stats, created_at, updated_at)
            VALUES (?, ?, ?, 'pending', 'pending', 0, ?, ?, '{}', ?, ?)
            """,
            (run_id, account_id, kind, "Collection queued", input_url, now, now),
        )
        self.conn.commit()
        run = self.get_collection_run(run_id)
        assert run is not None
        return run

    def get_collection_run(self, run_id: str) -> dict | None:
        return row_to_dict(
            self.conn.execute("SELECT * FROM collection_runs WHERE id = ?", (run_id,)).fetchone()
        )

    def update_collection_run(
        self,
        run_id: str,
        status: str,
        stage: str,
        progress: int,
        message: str,
        stats: dict | None = None,
        error: str = "",
    ) -> None:
        finished_at = utc_now() if status in {"done", "failed", "canceled"} else ""
        self.conn.execute(
            """
            UPDATE collection_runs
            SET status = ?, stage = ?, progress = ?, message = ?, error = ?,
                stats = ?, updated_at = ?, finished_at = COALESCE(NULLIF(?, ''), finished_at)
            WHERE id = ?
            """,
            (
                status,
                stage,
                max(0, min(100, progress)),
                message,
                error[:500],
                json.dumps(stats or {}, ensure_ascii=False),
                utc_now(),
                finished_at,
                run_id,
            ),
        )
        self.conn.commit()

    def create_collection_run_item(self, run_id: str, article_id: str, source_url: str) -> dict:
        item_id = str(uuid4())
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO collection_run_items
            (id, run_id, article_id, source_url, download_status, transcript_status,
             comment_status, fragment_status, error, updated_at)
            VALUES (?, ?, ?, ?, 'pending', 'pending', 'pending', 'pending', '', ?)
            """,
            (item_id, run_id, article_id, source_url, now),
        )
        self.conn.commit()
        item = row_to_dict(
            self.conn.execute("SELECT * FROM collection_run_items WHERE id = ?", (item_id,)).fetchone()
        )
        assert item is not None
        return item

    def update_collection_run_item(
        self,
        item_id: str,
        download_status: str | None = None,
        transcript_status: str | None = None,
        comment_status: str | None = None,
        fragment_status: str | None = None,
        error: str = "",
    ) -> dict | None:
        updates: dict[str, str] = {"updated_at": utc_now()}
        if download_status is not None:
            updates["download_status"] = download_status
        if transcript_status is not None:
            updates["transcript_status"] = transcript_status
        if comment_status is not None:
            updates["comment_status"] = comment_status
        if fragment_status is not None:
            updates["fragment_status"] = fragment_status
        if error:
            updates["error"] = error[:500]

        sets = ", ".join(f"{key} = ?" for key in updates)
        values = list(updates.values()) + [item_id]
        cursor = self.conn.execute(f"UPDATE collection_run_items SET {sets} WHERE id = ?", values)
        self.conn.commit()
        if cursor.rowcount == 0:
            return None
        return row_to_dict(
            self.conn.execute("SELECT * FROM collection_run_items WHERE id = ?", (item_id,)).fetchone()
        )

    def list_collection_run_items(self, run_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM collection_run_items WHERE run_id = ? ORDER BY updated_at DESC",
            (run_id,),
        ).fetchall()
        return rows_to_dicts(rows)

    def list_fragments(self, blogger_id: str | None = None, fragment_type: str | None = None, query: str | None = None, limit: int = 80) -> list[dict]:
        """列出碎片，支持按博主/类型/关键词筛选"""
        clauses = []
        params: list = []
        if blogger_id:
            clauses.append("blogger_id = ?")
            params.append(blogger_id)
        if fragment_type:
            clauses.append("fragment_type = ?")
            params.append(fragment_type)
        if query:
            clauses.append("(content LIKE ? OR source_title LIKE ? OR tags LIKE ?)")
            needle = f"%{query}%"
            params.extend([needle, needle, needle])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        rows = self.conn.execute(
            f"SELECT * FROM fragments {where} ORDER BY created_at DESC LIMIT ?",
            params,
        ).fetchall()
        return rows_to_dicts(rows)

    def list_fragments_paged(
        self,
        blogger_id: str | None = None,
        fragment_type: str | None = None,
        query: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> dict:
        items = self.list_fragments(blogger_id=blogger_id, fragment_type=fragment_type, query=query, limit=10000)
        page = max(1, page)
        size = min(100, max(1, size))
        start = (page - 1) * size
        return {"items": items[start:start + size], "total": len(items), "page": page, "size": size}

    def search_fragments(self, query: str, top_k: int = 20, fragment_type: str | None = None) -> list[dict]:
        """搜索碎片（简易文本匹配，后续接入向量检索）"""
        words = compact_words(query)
        candidates = self.list_fragments(fragment_type=fragment_type, limit=300)
        scored = []
        for item in candidates:
            text = f"{item['content']} {item.get('source_title') or ''} {' '.join(item.get('tags') or [])}"
            score = sum(3 for word in words if word in text) + (2 if query and query in text else 0)
            if score == 0 and query:
                score = 1 if any(ch in text for ch in query[:6]) else 0
            if score > 0 or not query:
                item["score"] = min(0.99, 0.55 + score * 0.07)
                scored.append(item)
        return sorted(scored, key=lambda x: x["score"], reverse=True)[:top_k]

    def hybrid_search_fragments(
        self,
        query: str,
        top_k: int = 20,
        fragment_type: str | None = None,
        blogger_id: str | None = None,
    ) -> list[dict]:
        words = compact_words(query)
        candidates = self.list_fragments(blogger_id=blogger_id, fragment_type=fragment_type, limit=500)
        scored = []
        for item in candidates:
            text = f"{item['content']} {item.get('source_title') or ''} {' '.join(item.get('tags') or [])}"
            exact_score = 4 if query and query in text else 0
            keyword_score = sum(2 for word in words if word in text)
            type_bonus = 1 if item["fragment_type"] in {"hook", "golden_quote", "pain_point"} else 0
            score = exact_score + keyword_score + type_bonus
            if score == 0 and query:
                score = 1 if any(ch in text for ch in query[:8]) else 0
            if score > 0 or not query:
                item["score"] = min(0.99, 0.5 + score * 0.08)
                scored.append(item)
        return sorted(scored, key=lambda x: x["score"], reverse=True)[:top_k]

    def get_article_fragments(self, article_id: str) -> list[dict]:
        """获取某篇文章的所有碎片"""
        rows = self.conn.execute(
            "SELECT * FROM fragments WHERE article_id = ? ORDER BY fragment_type",
            (article_id,),
        ).fetchall()
        return rows_to_dicts(rows)

    def insert_fragments_batch(self, fragments: list[dict]) -> int:
        """批量插入碎片"""
        count = 0
        for frag in fragments:
            self.conn.execute(
                """
                INSERT OR IGNORE INTO fragments
                (id, article_id, blogger_id, fragment_type, type_label, content, source_title, tags, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    frag.get("id") or str(uuid4()),
                    frag["article_id"],
                    frag["blogger_id"],
                    frag["fragment_type"],
                    frag.get("type_label", frag["fragment_type"]),
                    frag["content"],
                    frag.get("source_title", ""),
                    json.dumps(frag.get("tags", []), ensure_ascii=False),
                    frag.get("created_at") or utc_now(),
                ),
            )
            count += 1
        self.conn.commit()
        return count

    # ===== 技能包 CRUD =====

    def generate_skillpack(self, blogger_id: str, template_type: str = "deep") -> dict:
        """生成技能包（占位逻辑，后续接入 AI 引擎）"""
        blogger = self.get_blogger(blogger_id)
        if not blogger:
            raise ValueError("博主不存在")
        articles = self.list_articles(blogger_id=blogger_id, status="qualified")[:20]
        if not articles:
            raise ValueError("没有可用于生成技能包的合格视频")

        titles = [a["title"] for a in articles[:5]]
        fragments = self.list_fragments(blogger_id=blogger_id, limit=50)
        hooks = [f["content"] for f in fragments if f["fragment_type"] == "hook"][:5]
        quotes = [f["content"] for f in fragments if f["fragment_type"] == "golden_quote"][:5]

        skillpack_id = str(uuid4())
        now = utc_now()
        style_dimensions = {
            "语言DNA": "短句推进，先戳痛点，再给行动路径",
            "句式指纹": "你有没有发现 / 真正有用的不是 / 先做一件小事",
            "段落骨架": "场景开场 -> 冲突解释 -> 方法拆解 -> 行动收束",
            "情感引擎": "理解焦虑，但不贩卖焦虑",
            "开篇密码": hooks[:3],
            "收尾签名": "把复杂问题落到今天能执行的一步",
            "论证武器库": titles,
        }
        story_core = {
            "身份": "卡在内容生产里的普通创作者",
            "困境": "没有素材、没有结构、害怕输出不稳定",
            "转变": "用素材库和拆解模板把灵感变成流程",
            "行动": "收集痛点，调用碎片，生成初稿，再人工校准",
        }
        title_patterns = [
            "为什么你总是{痛点}",
            "{人群}真正该学的不是{误区}，而是{方法}",
            "把{复杂问题}讲成{可执行动作}",
            "别急着{表面动作}，先做{关键动作}",
        ]
        writing_rules = [
            "开头必须出现具体人群或具体困境",
            "每 3 段至少给一个可执行动作",
            "避免空洞排比，多用场景、转折和复盘",
            "结尾给收藏、评论或立刻执行的理由",
        ]
        summary = f"{blogger['name']} 的风格核心：用温和但锋利的方式指出创作者痛点，再把问题拆成稳定流程。"
        format_prompt = "\n".join(
            [
                summary,
                "写作时优先注入钩子、金句、痛点碎片。",
                "不要机械罗列，要像一个熟悉用户处境的人在给路径。",
                *quotes[:3],
            ]
        )

        self.conn.execute(
            """
            INSERT INTO skillpacks
            (id, blogger_id, name, template_type, summary, style_dimensions, story_core, title_patterns,
             writing_rules, format_prompt, source_article_ids, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                skillpack_id,
                blogger_id,
                f"{blogger['name']} · {template_type} 技能包",
                template_type,
                summary,
                json.dumps(style_dimensions, ensure_ascii=False),
                json.dumps(story_core, ensure_ascii=False),
                json.dumps(title_patterns, ensure_ascii=False),
                json.dumps(writing_rules, ensure_ascii=False),
                format_prompt,
                json.dumps([a["id"] for a in articles], ensure_ascii=False),
                now,
                now,
            ),
        )
        self.conn.commit()
        self._refresh_blogger_counts(blogger_id)
        return self.get_skillpack(skillpack_id)

    def insert_skillpack(self, skillpack: dict) -> dict:
        """写入由真实 AI 生成的技能包。"""
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO skillpacks
            (id, blogger_id, name, template_type, summary, content, style_dimensions, story_core,
             title_patterns, writing_rules, format_prompt, source_article_ids, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                skillpack["id"],
                skillpack["blogger_id"],
                skillpack["name"],
                skillpack.get("template_type", "deep"),
                skillpack.get("summary", ""),
                skillpack.get("content", ""),
                json.dumps(skillpack.get("style_dimensions", {}), ensure_ascii=False),
                json.dumps(skillpack.get("story_core", {}), ensure_ascii=False),
                json.dumps(skillpack.get("title_patterns", []), ensure_ascii=False),
                json.dumps(skillpack.get("writing_rules", []), ensure_ascii=False),
                skillpack.get("format_prompt", ""),
                json.dumps(skillpack.get("source_article_ids", []), ensure_ascii=False),
                skillpack.get("created_at") or now,
                skillpack.get("updated_at") or now,
            ),
        )
        self.conn.commit()
        self._refresh_blogger_counts(skillpack["blogger_id"])
        saved = self.get_skillpack(skillpack["id"])
        assert saved is not None
        return saved

    def list_skillpacks(self, blogger_id: str | None = None) -> list[dict]:
        """列出技能包"""
        if blogger_id:
            rows = self.conn.execute(
                "SELECT * FROM skillpacks WHERE blogger_id = ? ORDER BY created_at DESC",
                (blogger_id,),
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM skillpacks ORDER BY created_at DESC").fetchall()
        return rows_to_dicts(rows)

    def get_skillpack(self, skillpack_id: str) -> dict | None:
        """获取单个技能包"""
        return row_to_dict(
            self.conn.execute("SELECT * FROM skillpacks WHERE id = ?", (skillpack_id,)).fetchone()
        )

    def update_skillpack(self, skillpack_id: str, updates: dict) -> dict | None:
        """更新技能包"""
        clean = {k: v for k, v in updates.items() if k in {"name", "summary", "format_prompt"} and v is not None}
        if not clean:
            return self.get_skillpack(skillpack_id)
        clean["updated_at"] = utc_now()
        sets = ", ".join(f"{key} = ?" for key in clean)
        values = list(clean.values()) + [skillpack_id]
        cursor = self.conn.execute(f"UPDATE skillpacks SET {sets} WHERE id = ?", values)
        self.conn.commit()
        if cursor.rowcount == 0:
            return None
        return self.get_skillpack(skillpack_id)

    def delete_skillpack(self, skillpack_id: str) -> bool:
        """删除技能包"""
        skillpack = self.get_skillpack(skillpack_id)
        if not skillpack:
            return False
        self.conn.execute("DELETE FROM skillpacks WHERE id = ?", (skillpack_id,))
        self.conn.commit()
        self._refresh_blogger_counts(skillpack["blogger_id"])
        return True

    # ===== 词共现图谱 =====

    def rebuild_word_graph(self) -> None:
        """重建词共现图谱"""
        fragments = self.list_fragments(limit=10000)
        self.conn.execute("DELETE FROM word_nodes")
        self.conn.execute("DELETE FROM co_occurrences")
        freq: dict[str, int] = {}
        co: dict[tuple[str, str], int] = {}
        for fragment in fragments:
            unique = list(dict.fromkeys(compact_words(fragment["content"])))
            for word in unique:
                freq[word] = freq.get(word, 0) + 1
            window = unique[:8]
            for i, word_a in enumerate(window):
                for word_b in window[i + 1 : i + 5]:
                    pair = tuple(sorted((word_a, word_b)))
                    co[pair] = co.get(pair, 0) + 1

        for word, count in sorted(freq.items(), key=lambda x: x[1], reverse=True)[:160]:
            self.conn.execute(
                "INSERT INTO word_nodes (word, frequency, weight) VALUES (?, ?, ?)",
                (word, count, float(count)),
            )
        for (word_a, word_b), count in sorted(co.items(), key=lambda x: x[1], reverse=True)[:260]:
            strength = count / max(1, min(freq.get(word_a, 1), freq.get(word_b, 1)))
            self.conn.execute(
                "INSERT INTO co_occurrences (id, word_a, word_b, count, strength) VALUES (?, ?, ?, ?, ?)",
                (str(uuid4()), word_a, word_b, count, strength),
            )
        self.conn.commit()

    def upsert_word_nodes(self, words: list[dict]) -> int:
        """批量更新/插入词节点"""
        count = 0
        for item in words:
            self.conn.execute(
                """
                INSERT INTO word_nodes (word, frequency, weight)
                VALUES (?, ?, ?)
                ON CONFLICT(word) DO UPDATE SET
                    frequency = frequency + excluded.frequency,
                    weight = weight + excluded.weight
                """,
                (item["word"], item.get("frequency", 1), item.get("weight", 1.0)),
            )
            count += 1
        self.conn.commit()
        return count

    def upsert_co_occurrences(self, edges: list[dict]) -> int:
        """批量更新/插入词共现关系"""
        count = 0
        for edge in edges:
            pair = tuple(sorted((edge["word_a"], edge["word_b"])))
            existing = self.conn.execute(
                "SELECT id, count FROM co_occurrences WHERE word_a = ? AND word_b = ?",
                pair,
            ).fetchone()
            if existing:
                self.conn.execute(
                    "UPDATE co_occurrences SET count = count + ?, strength = ? WHERE id = ?",
                    (edge.get("count", 1), edge.get("strength", 0.5), existing["id"]),
                )
            else:
                self.conn.execute(
                    "INSERT INTO co_occurrences (id, word_a, word_b, count, strength) VALUES (?, ?, ?, ?, ?)",
                    (str(uuid4()), pair[0], pair[1], edge.get("count", 1), edge.get("strength", 0.5)),
                )
            count += 1
        self.conn.commit()
        return count

    def top_words(self, limit: int = 30) -> list[dict]:
        """获取高频词 Top N"""
        rows = self.conn.execute(
            "SELECT * FROM word_nodes ORDER BY frequency DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return rows_to_dicts(rows)

    def co_occurrence_graph(self, word: str | None = None, limit: int = 80) -> dict:
        """获取词共现图数据"""
        params: list = []
        where = ""
        if word:
            where = "WHERE word_a LIKE ? OR word_b LIKE ?"
            needle = f"%{word}%"
            params.extend([needle, needle])
        params.append(limit)
        edges = rows_to_dicts(
            self.conn.execute(
                f"SELECT * FROM co_occurrences {where} ORDER BY strength DESC, count DESC LIMIT ?",
                params,
            ).fetchall()
        )
        node_words = sorted({edge["word_a"] for edge in edges} | {edge["word_b"] for edge in edges})
        nodes = []
        for item in node_words:
            row = self.conn.execute("SELECT * FROM word_nodes WHERE word = ?", (item,)).fetchone()
            if row:
                nodes.append(row_to_dict(row))
        return {"nodes": nodes, "edges": edges}

    def blind_spots(self, limit: int = 6) -> list[dict]:
        """发现词共现盲区（高维词之间的空缺连接）"""
        words = self.top_words(18)
        connected = {tuple(sorted((e["word_a"], e["word_b"]))) for e in self.co_occurrence_graph(limit=300)["edges"]}
        spots = []
        for i, left in enumerate(words):
            for right in words[i + 1 :]:
                pair = tuple(sorted((left["word"], right["word"])))
                if pair not in connected:
                    spots.append(
                        {
                            "word_a": left["word"],
                            "word_b": right["word"],
                            "gap_score": round((left["frequency"] + right["frequency"]) / 10, 2),
                            "suggestion": f"把「{left['word']}」和「{right['word']}」放在同一个选题里，可能形成新的角度。",
                        }
                    )
                if len(spots) >= limit:
                    return spots
        return spots

    # ===== 统计 =====

    def get_stats(self) -> dict:
        """获取知识库统计信息"""
        def count(table: str) -> int:
            return int(self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

        return {
            "ai_worker_count": count("bloggers"),
            "article_count": count("articles"),
            "fragment_count": count("fragments"),
            "skillpack_count": count("skillpacks"),
            "word_count": count("word_nodes"),
            "db_path": str(Path(self.path)),
        }

    # ===== 创作辅助（占位逻辑） =====

    def inject_fragments(self, topic: str) -> dict:
        """按主题注入碎片"""
        return {
            "hooks": self.search_fragments(topic, top_k=3, fragment_type="hook"),
            "quotes": self.search_fragments(topic, top_k=3, fragment_type="golden_quote"),
            "pain_points": self.search_fragments(topic, top_k=3, fragment_type="pain_point"),
        }

    def generate_content(self, skillpack_id: str, topic: str) -> dict:
        """基于技能包生成内容（占位逻辑）"""
        skillpack = self.get_skillpack(skillpack_id)
        if not skillpack:
            raise ValueError("技能包不存在")
        injected = self.inject_fragments(topic)
        hook = (injected["hooks"] or [{"content": f"你有没有发现，{topic}从来不是一个单点问题。"}])[0]["content"]
        quote = (injected["quotes"] or [{"content": "系统越稳，人的压力越小。"}])[0]["content"]
        pain = (injected["pain_points"] or [{"content": "真正让人卡住的，是没有可执行的下一步。"}])[0]["content"]
        rules = skillpack.get("writing_rules") or []
        content = (
            f"{hook}\n\n"
            f"很多人谈「{topic}」时，会直接给结论，但用户真正需要的不是一句正确的话，而是能把自己带出去的路径。\n\n"
            f"{pain}\n\n"
            "可以先做三件事。第一，把问题写成一个具体场景；第二，从素材库里找一句能代表情绪的原话；第三，给出今天就能完成的小动作。\n\n"
            f"{quote}\n\n"
            f"所以这篇内容不要写成宏大宣言，而要像一个懂行的人，把「{topic}」拆成可复用的流程：先识别痛点，再调用碎片，最后落到行动。\n\n"
            f"最后给一个收束：如果你现在也卡在「{topic}」，先别急着推翻重来，先把一个真实问题写下来，再用一个动作把它推进一步。"
        )
        score = min(96, 74 + len(topic) + len(rules) * 2)
        return {
            "content": content,
            "score": score,
            "skillpack": skillpack,
            "injected_fragments": injected,
        }

    def score_content(self, content: str) -> dict:
        """内容评分（占位逻辑）"""
        length_score = min(35, max(8, len(content) // 20))
        action_score = 25 if any(word in content for word in ["第一", "步骤", "动作", "先"]) else 12
        human_score = 20 if any(word in content for word in ["你", "很多人", "真实"]) else 10
        structure_score = 20 if content.count("\n\n") >= 3 else 12
        total = min(100, length_score + action_score + human_score + structure_score)
        return {
            "score": total,
            "dimensions": {
                "结构": structure_score,
                "行动感": action_score,
                "人味": human_score,
                "信息量": length_score,
            },
        }

    def deflavor(self, content: str) -> dict:
        """去AI味（占位逻辑）"""
        processed = content
        replacements = {
            "首先": "先说最关键的",
            "其次": "再往下看",
            "最后": "收一下",
            "综上所述": "说到底",
            "不可忽视": "别轻轻放过",
        }
        for source, target in replacements.items():
            processed = processed.replace(source, target)
        processed = re.sub(r"([。！？])\n(?=[^\n])", r"\1\n\n", processed)
        return {
            "original": content,
            "processed": processed,
            "diff": "已减少机械连接词，增加口语化停顿。",
        }
