# Real Content Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first real Douyin content loop: collect a creator, download videos, transcribe full speech through cloud ASR, collect comments, extract fragments, generate a skill pack, and use it in creation.

**Architecture:** Keep the current per-account SQLite `brain.db` for the first version, but add persistent run/item state and storage methods that hide SQL from pipeline code. Reuse the verified Xiaoxiaogou browser environment and Douyin download logic through new adapter modules, then add an independent cloud ASR layer and comment analysis layer.

**Tech Stack:** FastAPI, Python sqlite3, httpx, ffmpeg, yt-dlp, cloakbrowser/Playwright browser environment, React 19, Vite, TypeScript, Tailwind CSS.

---

## Scope Check

This plan implements one product slice: Douyin real content loop. It deliberately avoids SeekDB replacement, local Whisper, visual video analysis, auto-publishing, multi-platform crawling, and workflow orchestration.

The workspace at `C:\Users\MSI\Desktop\zhanghaodanao\wtaszx-copy` is currently not a git repository. Commit steps below are included for the real implementation branch or after initializing git; if the workspace remains without `.git`, record completed tasks in the plan instead of running `git commit`.

## Execution Status

Updated: 2026-05-22

- [x] Task 1: Runtime dependencies and settings.
- [x] Task 2: BrainDB schema, comments, terms, and persistent runs.
- [x] Task 3: Cloud ASR service.
- [x] Task 4: Browser/download adapter migration.
- [x] Task 5: Comment hot-word extraction.
- [x] Task 6: Durable pipeline/API.
- [x] Task 7: Skill pack and creation use transcripts and comment insights.
- [x] Task 8: Frontend APIs, types, progress, and comment insights.
- [x] Task 9: End-to-end QA record created.

Verification evidence is recorded in `docs/superpowers/qa/2026-05-22-real-content-loop-qa.md`.
The automated backend compile, backend tests, and frontend build passed. The Tauri info smoke check printed environment and package information but did not exit cleanly in this terminal session, so it remains documented as a follow-up environment issue rather than a completed smoke check. Manual real Douyin collection acceptance remains pending because it requires a live Douyin login/session, a creator URL, and a configured ASR API key.

## File Structure

Backend files to create:

- `backend/engines/transcription/__init__.py`: package exports.
- `backend/engines/transcription/base.py`: provider protocol, result type, ASR errors.
- `backend/engines/transcription/openai_compatible.py`: OpenAI-compatible `/audio/transcriptions` implementation.
- `backend/engines/transcription/service.py`: ffmpeg audio extraction, chunking, provider selection, transcript persistence.
- `backend/engines/media/__init__.py`: package marker.
- `backend/engines/media/legacy_douyin_download.py`: extracted Xiaoxiaogou download helpers without FastAPI routes or JSON storage.
- `backend/engines/media/douyin_downloader.py`: account-aware wrapper around Xiaoxiaogou download logic.
- `backend/engines/collector/douyin_browser_collector.py`: account-aware browser collector that returns normalized blogger/articles.
- `backend/engines/collector/douyin_comments.py`: browser comment collector wrapper.
- `backend/services/real_collect_pipeline.py`: durable pipeline orchestration.
- `backend/api/collection_runs.py`: persistent run status, run items, retries, comments and comment terms endpoints.
- `backend/tests/test_brain_db_real_loop.py`: schema and DB behavior tests.
- `backend/tests/test_transcription_service.py`: ASR service tests.
- `backend/tests/test_comment_analyzer.py`: comment term tests.
- `backend/tests/test_real_collect_pipeline.py`: pipeline status and failure tests.

Backend files to modify:

- `backend/requirements.txt`: add runtime dependencies used by migrated downloader/browser code.
- `backend/main.py`: register `collection_runs` router.
- `backend/db/brain_db.py`: schema migration, comments, comment terms, collection runs/items, article status methods.
- `backend/services/settings_store.py`: ASR and comment settings.
- `backend/api/settings.py`: expose ASR settings and `/settings/test-asr`.
- `backend/api/bloggers.py`: add `collect-real` endpoint and wire it to `RealCollectPipeline`.
- `backend/api/articles.py`: add article-level retry endpoints for download, transcription, and comments.
- `backend/engines/extractor/comment_analyzer.py`: replace the current skeleton with real high-frequency, pain-point, and question analysis.
- `backend/engines/generator/skillpack_generator.py`: use only transcript-success articles and inject comment terms.
- `backend/engines/generator/creation.py`: inject comment pain points and question terms.
- `backend/browser_env/*`: migrate Xiaoxiaogou browser environment and add `extract_video_comments`.

Frontend files to create:

- `desktop-ui/src/api/collectionRuns.ts`: run status, run items, retry APIs, comment insight APIs.
- `desktop-ui/src/components/RealCollectDialog.tsx`: real collect options.
- `desktop-ui/src/components/VideoProcessingBadges.tsx`: per-video processing status.
- `desktop-ui/src/components/CommentInsights.tsx`: high-frequency terms, pain points, question examples.

Frontend files to modify:

- `desktop-ui/src/api/types.ts`: add transcript, download, comment, run, run item, comment term types.
- `desktop-ui/src/api/bloggers.ts`: add `collectRealBlogger`.
- `desktop-ui/src/api/settings.ts`: add ASR setting fields and `testAsr`.
- `desktop-ui/src/pages/BloggerPage.tsx`: use real collect dialog and persistent run polling.
- `desktop-ui/src/components/ProgressDialog.tsx`: support full real collection stages and stats.
- `desktop-ui/src/pages/BloggerDetailPage.tsx`: show video processing badges, retry actions, and comment insights.
- `desktop-ui/src/pages/SettingsPage.tsx`: expose ASR settings.
- `desktop-ui/src/pages/CreatePage.tsx`: optionally include comment pain points/questions when generating.

Source project files to migrate from:

- `D:\xiaoying\xiaxiaogou\backend\browser_env\*.py`
- `D:\xiaoying\xiaxiaogou\backend\api\douyin.py`
- `D:\xiaoying\xiaxiaogou\backend\model_config.py` only as a reference for ASR provider settings, not as a direct replacement for this project's settings store.

---

### Task 1: Runtime Dependencies and Settings

**Files:**

- Modify: `backend/requirements.txt`
- Modify: `backend/services/settings_store.py`
- Modify: `backend/api/settings.py`
- Test: `backend/tests/test_settings_store_asr.py`

- [ ] **Step 1: Write settings tests**

Create `backend/tests/test_settings_store_asr.py`:

```python
from pathlib import Path

from services.settings_store import AppSettings, SettingsStore


def test_asr_settings_public_dict_masks_key(tmp_path: Path):
    store = SettingsStore(tmp_path / "settings.json")
    settings = store.update(
        {
            "asr_provider": "openai_compatible",
            "asr_api_key": "sk-1234567890",
            "asr_base_url": "https://api.example.com/v1",
            "asr_model": "whisper-1",
            "asr_language": "zh",
            "asr_max_file_mb": 24,
            "comment_limit_default": 100,
            "comment_limit_burst": 300,
            "comment_limit_low_engagement": 30,
        }
    )
    public = settings.public_dict()
    assert public["has_asr_api_key"] is True
    assert public["asr_api_key"] == "sk-1****7890"
    assert public["asr_provider"] == "openai_compatible"
    assert public["comment_limit_burst"] == 300


def test_asr_settings_defaults_are_ready_for_openai_compatible():
    settings = AppSettings()
    assert settings.asr_provider == "openai_compatible"
    assert settings.asr_base_url == "https://api.openai.com/v1"
    assert settings.asr_model == "whisper-1"
    assert settings.asr_language == "zh"
    assert settings.asr_max_file_mb == 24
```

- [ ] **Step 2: Run the failing tests**

Run:

```powershell
python -m pytest backend/tests/test_settings_store_asr.py -q
```

Expected: fails because `asr_provider`, `asr_api_key`, and comment limit fields do not exist.

- [ ] **Step 3: Add dependencies**

Modify `backend/requirements.txt` to include:

```text
yt-dlp>=2026.3.17
cloakbrowser>=0.3.28
playwright>=1.48.0
pytest>=8.0.0
```

Keep existing FastAPI/httpx/jieba dependencies.

- [ ] **Step 4: Extend `AppSettings`**

Modify `backend/services/settings_store.py`:

```python
@dataclass
class AppSettings:
    deepseek_api_key: str = ""
    deepseek_base_url: str = DEEPSEEK_BASE_URL
    default_model: str = DEFAULT_MODEL
    collect_min_likes: int = 1000
    collect_burst_likes: int = 10000
    asr_provider: str = "openai_compatible"
    asr_api_key: str = ""
    asr_base_url: str = "https://api.openai.com/v1"
    asr_model: str = "whisper-1"
    asr_language: str = "zh"
    asr_max_file_mb: int = 24
    comment_limit_default: int = 100
    comment_limit_burst: int = 300
    comment_limit_low_engagement: int = 30

    def public_dict(self) -> dict[str, Any]:
        return {
            "deepseek_api_key": mask_secret(self.deepseek_api_key),
            "has_deepseek_api_key": bool(self.deepseek_api_key.strip()),
            "deepseek_base_url": self.deepseek_base_url,
            "default_model": self.default_model,
            "collect_min_likes": self.collect_min_likes,
            "collect_burst_likes": self.collect_burst_likes,
            "asr_provider": self.asr_provider,
            "asr_api_key": mask_secret(self.asr_api_key),
            "has_asr_api_key": bool(self.asr_api_key.strip()),
            "asr_base_url": self.asr_base_url,
            "asr_model": self.asr_model,
            "asr_language": self.asr_language,
            "asr_max_file_mb": self.asr_max_file_mb,
            "comment_limit_default": self.comment_limit_default,
            "comment_limit_burst": self.comment_limit_burst,
            "comment_limit_low_engagement": self.comment_limit_low_engagement,
        }
```

Update `SettingsStore.get()` and `SettingsStore.update()` to read and persist each new field. Clamp values with these rules:

```python
data["asr_max_file_mb"] = max(1, min(int(data["asr_max_file_mb"]), 100))
data["comment_limit_default"] = max(1, min(int(data["comment_limit_default"]), 1000))
data["comment_limit_burst"] = max(data["comment_limit_default"], min(int(data["comment_limit_burst"]), 3000))
data["comment_limit_low_engagement"] = max(1, min(int(data["comment_limit_low_engagement"]), data["comment_limit_default"]))
```

- [ ] **Step 5: Extend settings API**

Modify `backend/api/settings.py`:

```python
class SettingsUpdateRequest(BaseModel):
    deepseek_api_key: str | None = None
    deepseek_base_url: str | None = None
    default_model: str | None = None
    collect_min_likes: int | None = None
    collect_burst_likes: int | None = None
    asr_provider: str | None = None
    asr_api_key: str | None = None
    asr_base_url: str | None = None
    asr_model: str | None = None
    asr_language: str | None = None
    asr_max_file_mb: int | None = None
    comment_limit_default: int | None = None
    comment_limit_burst: int | None = None
    comment_limit_low_engagement: int | None = None
```

Add:

```python
@router.post("/test-asr")
async def test_asr():
    from engines.transcription.service import transcription_service

    try:
        return ok(transcription_service.test_connection())
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
```

The imported service is created in Task 3.

- [ ] **Step 6: Verify settings tests pass**

Run:

```powershell
python -m pytest backend/tests/test_settings_store_asr.py -q
```

Expected: both tests pass.

- [ ] **Step 7: Commit**

Run only in a git repository:

```powershell
git add backend/requirements.txt backend/services/settings_store.py backend/api/settings.py backend/tests/test_settings_store_asr.py
git commit -m "feat: add ASR and comment settings"
```

---

### Task 2: BrainDB Schema, Comments, Terms, and Persistent Runs

**Files:**

- Modify: `backend/db/brain_db.py`
- Test: `backend/tests/test_brain_db_real_loop.py`

- [ ] **Step 1: Write schema and behavior tests**

Create `backend/tests/test_brain_db_real_loop.py`:

```python
import json
from pathlib import Path

import db.brain_db as brain_module
import utils.path_utils as path_utils
from db.brain_db import BrainDB


def make_brain(tmp_path: Path) -> BrainDB:
    data_dir = tmp_path / "data"
    brain_module.brain_db_path = lambda account_id: data_dir / "accounts" / account_id / "brain.db"
    path_utils.brain_db_path = lambda account_id: data_dir / "accounts" / account_id / "brain.db"
    return BrainDB("acc-1")


def test_real_loop_schema_columns_exist(tmp_path: Path):
    brain = make_brain(tmp_path)
    columns = {row["name"] for row in brain.conn.execute("PRAGMA table_info(articles)").fetchall()}
    assert "transcript" in columns
    assert "download_status" in columns
    assert "comment_status" in columns
    tables = {
        row["name"]
        for row in brain.conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    assert {"comments", "comment_terms", "collection_runs", "collection_run_items"} <= tables


def test_article_content_not_faked_when_transcript_fails(tmp_path: Path):
    brain = make_brain(tmp_path)
    blogger = {
        "id": "blogger-1",
        "name": "博主",
        "platform": "douyin",
        "profile_url": "https://www.douyin.com/user/demo",
        "avatar_url": "",
        "follower_count": 1,
    }
    article = {
        "id": "article-1",
        "source_id": "aweme-1",
        "title": "这只是标题",
        "content": "",
        "source_url": "https://www.douyin.com/video/1",
        "like_count": 5000,
        "comment_count": 10,
    }
    brain.insert_collected_blogger(blogger, [article], min_likes=0, burst_likes=10000)
    brain.mark_transcript_failed("article-1", "ASR timeout")
    row = brain.get_article("article-1")
    assert row["content"] == ""
    assert row["transcript_status"] == "failed"
    assert "ASR timeout" in row["transcript_error"]


def test_comments_deduplicate_and_terms_can_aggregate(tmp_path: Path):
    brain = make_brain(tmp_path)
    brain.insert_comment(
        {
            "id": "c1",
            "article_id": "a1",
            "blogger_id": "b1",
            "platform_comment_id": "pc1",
            "author_name": "u1",
            "content": "新手怎么开始",
            "like_count": 3,
            "reply_count": 0,
            "raw_meta": {"x": 1},
        }
    )
    brain.insert_comment(
        {
            "id": "c2",
            "article_id": "a1",
            "blogger_id": "b1",
            "platform_comment_id": "pc1",
            "author_name": "u1",
            "content": "新手怎么开始",
            "like_count": 3,
            "reply_count": 0,
            "raw_meta": {"x": 1},
        }
    )
    assert len(brain.list_comments("a1")) == 1
    brain.replace_comment_terms(
        blogger_id="b1",
        article_id="a1",
        terms=[
            {
                "term": "新手",
                "term_type": "high_freq",
                "frequency": 2,
                "weight": 2.0,
                "examples": ["新手怎么开始"],
            }
        ],
    )
    terms = brain.list_comment_terms(blogger_id="b1", article_id="a1")
    assert terms[0]["term"] == "新手"
    assert json.loads(terms[0]["examples"]) == ["新手怎么开始"]
```

- [ ] **Step 2: Run failing tests**

Run:

```powershell
python -m pytest backend/tests/test_brain_db_real_loop.py -q
```

Expected: fails because the schema and methods do not exist.

- [ ] **Step 3: Add idempotent migration helper**

Modify `backend/db/brain_db.py`, inside `BrainDB._init_tables()` after the existing `executescript()`:

```python
self._migrate_real_loop_schema()
self.conn.commit()
```

Add methods:

```python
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
```

- [ ] **Step 4: Add article status methods**

Add methods in `BrainDB`:

```python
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
```

- [ ] **Step 5: Add comment and term methods**

Add:

```python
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
    self.conn.execute(
        "DELETE FROM comment_terms WHERE blogger_id = ? AND article_id IS ?",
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
            "SELECT * FROM comment_terms WHERE blogger_id = ? AND article_id IS NULL ORDER BY weight DESC, frequency DESC",
            (blogger_id,),
        ).fetchall()
    else:
        rows = self.conn.execute(
            "SELECT * FROM comment_terms WHERE blogger_id = ? AND article_id = ? ORDER BY weight DESC, frequency DESC",
            (blogger_id, article_id),
        ).fetchall()
    return rows_to_dicts(rows)
```

- [ ] **Step 6: Add collection run methods**

Add:

```python
def create_collection_run(self, account_id: str, input_url: str, kind: str = "douyin_full_collect") -> dict:
    run_id = str(uuid4())
    now = utc_now()
    self.conn.execute(
        """
        INSERT INTO collection_runs
        (id, account_id, kind, status, stage, progress, message, input_url, stats, created_at, updated_at)
        VALUES (?, ?, ?, 'pending', 'pending', 0, ?, ?, '{}', ?, ?)
        """,
        (run_id, account_id, kind, "采集任务已创建", input_url, now, now),
    )
    self.conn.commit()
    return self.get_collection_run(run_id)

def get_collection_run(self, run_id: str) -> dict | None:
    return row_to_dict(self.conn.execute("SELECT * FROM collection_runs WHERE id = ?", (run_id,)).fetchone())

def update_collection_run(self, run_id: str, status: str, stage: str, progress: int, message: str, stats: dict | None = None, error: str = "") -> None:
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
```

Add:

```python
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
    return row_to_dict(
        self.conn.execute("SELECT * FROM collection_run_items WHERE id = ?", (item_id,)).fetchone()
    )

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
```

- [ ] **Step 7: Update `row_to_dict` JSON handling**

Extend JSON decoding keys:

```python
for key in (
    "settings", "source_article_ids", "style_dimensions", "story_core",
    "title_patterns", "writing_rules", "tags", "raw_meta", "stats", "examples",
):
    ...
```

- [ ] **Step 8: Verify DB tests pass**

Run:

```powershell
python -m pytest backend/tests/test_brain_db_real_loop.py -q
```

Expected: all tests pass.

- [ ] **Step 9: Commit**

Run only in a git repository:

```powershell
git add backend/db/brain_db.py backend/tests/test_brain_db_real_loop.py
git commit -m "feat: add real collection database state"
```

---

### Task 3: Cloud ASR Service

**Files:**

- Create: `backend/engines/transcription/__init__.py`
- Create: `backend/engines/transcription/base.py`
- Create: `backend/engines/transcription/openai_compatible.py`
- Create: `backend/engines/transcription/service.py`
- Test: `backend/tests/test_transcription_service.py`

- [ ] **Step 1: Write tests**

Create `backend/tests/test_transcription_service.py`:

```python
from pathlib import Path

from engines.transcription.base import TranscriptionResult
from engines.transcription.service import TranscriptionService


class FakeProvider:
    provider_id = "fake"
    model = "fake-model"

    def transcribe(self, audio_path: Path, language: str = "zh") -> TranscriptionResult:
        return TranscriptionResult(
            text="这是完整转写文案",
            segments=[{"start": 0, "end": 1, "text": "这是完整转写文案"}],
            duration_sec=1.0,
            provider="fake",
            model="fake-model",
            raw={"ok": True},
        )


def test_transcription_result_detects_low_quality():
    service = TranscriptionService(provider=FakeProvider(), ffmpeg_path="ffmpeg")
    assert service.quality_status("短") == "low_quality"
    assert service.quality_status("这是一个足够长的真实转写文案，用来参与拆解和技能包训练。") == "done"


def test_persist_transcript_writes_text_and_json(tmp_path: Path):
    service = TranscriptionService(provider=FakeProvider(), ffmpeg_path="ffmpeg")
    result = FakeProvider().transcribe(tmp_path / "audio.mp3")
    service.persist_transcript(tmp_path, result)
    assert (tmp_path / "transcript.txt").read_text(encoding="utf-8") == "这是完整转写文案"
    saved = (tmp_path / "transcript.json").read_text(encoding="utf-8")
    assert "fake-model" in saved
```

- [ ] **Step 2: Run failing tests**

Run:

```powershell
python -m pytest backend/tests/test_transcription_service.py -q
```

Expected: fails because transcription modules do not exist.

- [ ] **Step 3: Create base types**

Create `backend/engines/transcription/base.py`:

```python
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


class TranscriptionError(RuntimeError):
    pass


@dataclass
class TranscriptionResult:
    text: str
    segments: list[dict[str, Any]] = field(default_factory=list)
    duration_sec: float = 0.0
    provider: str = ""
    model: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


class TranscriptionProvider(Protocol):
    provider_id: str
    model: str

    def transcribe(self, audio_path: Path, language: str = "zh") -> TranscriptionResult:
        ...
```

Create `backend/engines/transcription/__init__.py`:

```python
from .base import TranscriptionError, TranscriptionProvider, TranscriptionResult

__all__ = ["TranscriptionError", "TranscriptionProvider", "TranscriptionResult"]
```

- [ ] **Step 4: Create OpenAI-compatible provider**

Create `backend/engines/transcription/openai_compatible.py`:

```python
from pathlib import Path

import httpx

from .base import TranscriptionError, TranscriptionResult


class OpenAICompatibleTranscriptionProvider:
    provider_id = "openai_compatible"

    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def transcribe(self, audio_path: Path, language: str = "zh") -> TranscriptionResult:
        if not self.api_key:
            raise TranscriptionError("ASR API Key 未配置")
        if not audio_path.exists():
            raise TranscriptionError(f"音频文件不存在: {audio_path}")

        url = f"{self.base_url}/audio/transcriptions"
        try:
            with audio_path.open("rb") as file_obj:
                response = httpx.post(
                    url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    data={
                        "model": self.model,
                        "language": language,
                        "response_format": "verbose_json",
                    },
                    files={"file": (audio_path.name, file_obj, "audio/mpeg")},
                    timeout=300,
                )
            response.raise_for_status()
            payload = response.json()
            return TranscriptionResult(
                text=str(payload.get("text") or "").strip(),
                segments=payload.get("segments") or [],
                duration_sec=float(payload.get("duration") or 0),
                provider=self.provider_id,
                model=self.model,
                raw=payload,
            )
        except httpx.TimeoutException as exc:
            raise TranscriptionError("ASR 转写超时") from exc
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:300]
            raise TranscriptionError(f"ASR API 返回错误: HTTP {exc.response.status_code} {detail}") from exc
        except Exception as exc:
            raise TranscriptionError(f"ASR 转写失败: {exc}") from exc
```

- [ ] **Step 5: Create service**

Create `backend/engines/transcription/service.py`:

```python
import json
import shutil
import subprocess
from pathlib import Path

from services.settings_store import settings_store

from .base import TranscriptionError, TranscriptionProvider, TranscriptionResult
from .openai_compatible import OpenAICompatibleTranscriptionProvider


class TranscriptionService:
    def __init__(self, provider: TranscriptionProvider | None = None, ffmpeg_path: str | None = None) -> None:
        self.provider = provider
        self.ffmpeg_path = ffmpeg_path

    def get_provider(self) -> TranscriptionProvider:
        if self.provider:
            return self.provider
        settings = settings_store.get()
        if settings.asr_provider != "openai_compatible":
            raise TranscriptionError(f"暂不支持的 ASR 服务商: {settings.asr_provider}")
        return OpenAICompatibleTranscriptionProvider(
            api_key=settings.asr_api_key,
            base_url=settings.asr_base_url,
            model=settings.asr_model,
        )

    def resolve_ffmpeg(self) -> str:
        if self.ffmpeg_path:
            return self.ffmpeg_path
        found = shutil.which("ffmpeg")
        if not found:
            raise TranscriptionError("未检测到 ffmpeg，请先安装 ffmpeg")
        return found

    def extract_audio(self, media_path: Path, output_dir: Path) -> Path:
        if not media_path.exists():
            raise TranscriptionError(f"媒体文件不存在: {media_path}")
        output_dir.mkdir(parents=True, exist_ok=True)
        audio_path = output_dir / "audio.mp3"
        cmd = [
            self.resolve_ffmpeg(),
            "-y",
            "-i",
            str(media_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-b:a",
            "64k",
            str(audio_path),
        ]
        completed = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if completed.returncode != 0:
            raise TranscriptionError((completed.stderr or completed.stdout or "ffmpeg 抽音频失败")[:500])
        return audio_path

    def quality_status(self, text: str, duration_sec: int = 0) -> str:
        clean = (text or "").strip()
        if len(clean) < 30:
            return "low_quality"
        if duration_sec > 60 and len(clean) < 80:
            return "low_quality"
        return "done"

    def persist_transcript(self, output_dir: Path, result: TranscriptionResult) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "transcript.txt").write_text(result.text, encoding="utf-8")
        (output_dir / "transcript.json").write_text(
            json.dumps(
                {
                    "text": result.text,
                    "segments": result.segments,
                    "duration_sec": result.duration_sec,
                    "provider": result.provider,
                    "model": result.model,
                    "raw": result.raw,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def transcribe_media(self, media_path: Path, output_dir: Path, language: str = "zh") -> tuple[TranscriptionResult, Path]:
        audio_path = self.extract_audio(media_path, output_dir)
        result = self.get_provider().transcribe(audio_path, language=language)
        self.persist_transcript(output_dir, result)
        return result, audio_path

    def test_connection(self) -> dict:
        provider = self.get_provider()
        return {"success": True, "provider": provider.provider_id, "model": provider.model}


transcription_service = TranscriptionService()
```

- [ ] **Step 6: Verify tests pass**

Run:

```powershell
python -m pytest backend/tests/test_transcription_service.py -q
```

Expected: tests pass.

- [ ] **Step 7: Commit**

Run only in a git repository:

```powershell
git add backend/engines/transcription backend/tests/test_transcription_service.py
git commit -m "feat: add cloud ASR transcription service"
```

---

### Task 4: Migrate Browser Environment and Download Wrapper

**Files:**

- Modify/Create: `backend/browser_env/*`
- Create: `backend/engines/media/__init__.py`
- Create: `backend/engines/media/douyin_downloader.py`
- Create: `backend/engines/collector/douyin_browser_collector.py`
- Test: `backend/tests/test_douyin_adapters.py`

- [ ] **Step 1: Write adapter tests**

Create `backend/tests/test_douyin_adapters.py`:

```python
from engines.collector.douyin_browser_collector import normalize_browser_profile, normalize_browser_video


def test_normalize_browser_profile():
    profile = normalize_browser_profile(
        {
            "nickname": "测试博主",
            "avatar": "https://img",
            "followers": 1200,
            "url": "https://www.douyin.com/user/demo",
        }
    )
    assert profile["name"] == "测试博主"
    assert profile["platform"] == "douyin"
    assert profile["profile_url"].startswith("https://")


def test_normalize_browser_video_keeps_source_id_and_empty_content():
    video = normalize_browser_video(
        {
            "aweme_id": "123",
            "title": "视频标题",
            "url": "https://www.douyin.com/video/123",
            "likes": 2000,
            "comments": 33,
        },
        blogger_id="blogger-1",
    )
    assert video["source_id"] == "123"
    assert video["content"] == ""
    assert video["like_count"] == 2000
```

- [ ] **Step 2: Run failing tests**

Run:

```powershell
python -m pytest backend/tests/test_douyin_adapters.py -q
```

Expected: fails because adapter modules do not exist.

- [ ] **Step 3: Copy browser environment**

Copy the Xiaoxiaogou browser environment files into `backend/browser_env/`:

```powershell
Copy-Item -Force 'D:\xiaoying\xiaxiaogou\backend\browser_env\*.py' 'backend\browser_env\'
```

Then replace project-specific paths:

```powershell
rg -n "\.xiaxiaogou|xiaxiaogou" backend\browser_env
```

Change those occurrences to `.zhanghaodanao` or project `data/browser_accounts` according to the design. Keep the public functions used by the current code:

- `request_export_cookies(account_id)`
- `execute_browser_job(job_id)`
- `create_browser_job(...)`
- browser action execution through `executor.py`

- [ ] **Step 4: Add comment action to browser env**

In `backend/browser_env/executor.py`, include `"extract_video_comments"` in `SUPPORTED_ACTIONS`. Route it through `cloak_adapter.run_with_context`.

In `backend/browser_env/cloak_adapter.py`, extend accepted actions:

```python
if action not in {"collect_profile", "check_creator_updates", "extract_video_sample", "extract_video_comments"}:
    ...
```

Add a page evaluator function that returns comment objects:

```python
def _extract_video_comments(page, limit: int = 100) -> list[dict]:
    comments = page.evaluate(
        """
        (limit) => {
          const rows = [];
          const nodes = Array.from(document.querySelectorAll('[data-e2e*="comment"], div, span'));
          for (const node of nodes) {
            const text = (node.innerText || node.textContent || '').trim();
            if (!text || text.length < 2 || text.length > 500) continue;
            if (/^(点赞|回复|分享|收藏)$/.test(text)) continue;
            rows.push({
              platform_comment_id: '',
              author_name: '',
              content: text,
              like_count: 0,
              reply_count: 0,
              created_at_platform: '',
              raw: { text }
            });
            if (rows.length >= limit) break;
          }
          return rows;
        }
        """,
        limit,
    )
    return comments or []
```

When `action == "extract_video_comments"`, set `result["comments"] = _extract_video_comments(page, limit)`.

- [ ] **Step 5: Create browser collector adapter**

Create `backend/engines/collector/douyin_browser_collector.py`:

```python
from typing import Any
from uuid import uuid4

from browser_env.schemas import BrowserActionRequest
from browser_env import service as browser_env_service


class DouyinBrowserCollectorError(RuntimeError):
    pass


def _int(value: Any) -> int:
    try:
        return int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return 0


def normalize_browser_profile(profile: dict) -> dict:
    return {
        "id": str(uuid4()),
        "name": profile.get("nickname") or profile.get("name") or "抖音对标博主",
        "platform": "douyin",
        "profile_url": profile.get("url") or profile.get("profile_url") or "",
        "avatar_url": profile.get("avatar") or profile.get("avatar_url") or "",
        "follower_count": _int(profile.get("followers") or profile.get("follower_count")),
        "raw_meta": profile,
    }


def normalize_browser_video(video: dict, blogger_id: str) -> dict:
    source_id = str(video.get("aweme_id") or video.get("platform_item_id") or video.get("id") or "")
    return {
        "id": str(uuid4()),
        "source_id": source_id,
        "blogger_id": blogger_id,
        "title": video.get("title") or video.get("caption") or "未命名视频",
        "content": "",
        "source_url": video.get("url") or video.get("share_url") or "",
        "cover_url": video.get("thumbnail") or video.get("cover_url") or "",
        "duration_sec": _int(video.get("duration") or video.get("duration_sec")),
        "like_count": _int(video.get("likes") or video.get("like_count")),
        "comment_count": _int(video.get("comments") or video.get("comment_count")),
        "favorite_count": _int(video.get("collects") or video.get("favorite_count")),
        "share_count": _int(video.get("shares") or video.get("share_count")),
        "raw_meta": video,
    }


class DouyinBrowserCollector:
    def collect(self, account_id: str, url: str, max_items: int | None = None) -> tuple[dict, list[dict]]:
        job = browser_env_service.create_browser_job(
            BrowserActionRequest(
                account_id=account_id,
                platform="douyin",
                action="collect_profile",
                url=url,
            )
        )
        result = browser_env_service.execute_browser_job(job["id"])
        if result.get("status") not in {"success", "done"} and not result.get("result"):
            raise DouyinBrowserCollectorError(result.get("error") or "抖音主页采集失败")
        payload = result.get("result") or {}
        profile = payload.get("profile") or {}
        blogger = normalize_browser_profile({**profile, "url": url})
        raw_items = profile.get("videos") or payload.get("observed_items") or payload.get("items") or []
        if max_items:
            raw_items = raw_items[:max_items]
        articles = [normalize_browser_video(item, blogger["id"]) for item in raw_items]
        return blogger, articles
```

After copying `D:\xiaoying\xiaxiaogou\backend\browser_env\schemas.py`, `BrowserActionRequest` has these fields:

```python
class BrowserActionRequest(BaseModel):
    account_id: str
    platform: str
    action: str
    url: Optional[str] = None
    options: dict = Field(default_factory=dict)
```

Use the exact constructor shown in this step: `BrowserActionRequest(account_id=account_id, platform="douyin", action="collect_profile", url=url, options={})`.

- [ ] **Step 6: Create download wrapper**

Create `backend/engines/media/__init__.py`:

```python
"""Media download and local file helpers."""
```

Create `backend/engines/media/legacy_douyin_download.py` by copying these functions and constants from `D:\xiaoying\xiaxiaogou\backend\api\douyin.py`, removing every FastAPI route and every JSON `_read/_write/_list` storage function:

```text
_now
_ffmpeg_path
_ffprobe_path
_safe_path_part
_run_ffmpeg
_video_codec
_ensure_browser_preview
_browser_cookie_file
_refresh_browser_cookies
_browser_video_sample
_media_extension_from_response
_download_direct_media
_existing_media_file
_normalize_ydl_info
_download_video_media
```

In the copied file, replace media directory helpers with this account-aware function:

```python
from pathlib import Path

from utils.path_utils import account_data_dir


def _video_media_dir_for_account(account_id: str, blogger_id: str, article_id: str) -> Path:
    return account_data_dir(account_id) / "media" / blogger_id / article_id
```

Then update `_download_video_media(data, video, account_id, overwrite=False)` so it uses:

```python
media_dir = _video_media_dir_for_account(account_id or "default", data["id"], video["id"])
```

Create `backend/engines/media/douyin_downloader.py`:

```python
from dataclasses import dataclass
from pathlib import Path

from utils.path_utils import account_data_dir


class DouyinDownloadError(RuntimeError):
    pass


@dataclass
class DownloadResult:
    media_path: Path
    media_dir: Path
    skipped: bool = False
    raw: dict | None = None


def article_media_dir(account_id: str, blogger_id: str, article_id: str) -> Path:
    return account_data_dir(account_id) / "media" / blogger_id / article_id


class DouyinDownloader:
    def download(self, account_id: str, blogger: dict, article: dict, overwrite: bool = False) -> DownloadResult:
        media_dir = article_media_dir(account_id, blogger["id"], article["id"])
        media_dir.mkdir(parents=True, exist_ok=True)
        existing = next((p for p in media_dir.iterdir() if p.suffix.lower() in {".mp4", ".m4a", ".mp3"}), None)
        if existing and not overwrite:
            return DownloadResult(media_path=existing, media_dir=media_dir, skipped=True, raw={"skipped": True})

        from engines.media import legacy_douyin_download

        data = {"id": blogger["id"], "name": blogger["name"], "videos": [article]}
        result = legacy_douyin_download._download_video_media(data, article, account_id=account_id, overwrite=overwrite)
        if not result.get("success"):
            raise DouyinDownloadError(result.get("error") or "视频下载失败")
        media_path = Path(result["media_path"])
        return DownloadResult(media_path=media_path, media_dir=media_dir, skipped=bool(result.get("skipped")), raw=result)
```

Do not import a FastAPI router module for downloads. All reused download code must live in `backend/engines/media/legacy_douyin_download.py`.

- [ ] **Step 7: Verify adapter tests pass**

Run:

```powershell
python -m pytest backend/tests/test_douyin_adapters.py -q
```

Expected: both normalization tests pass.

- [ ] **Step 8: Commit**

Run only in a git repository:

```powershell
git add backend/browser_env backend/engines/media backend/engines/collector/douyin_browser_collector.py backend/tests/test_douyin_adapters.py
git commit -m "feat: migrate Douyin browser collection adapters"
```

---

### Task 5: Comment Collection and Analysis

**Files:**

- Create/Modify: `backend/engines/collector/douyin_comments.py`
- Modify: `backend/engines/extractor/comment_analyzer.py`
- Test: `backend/tests/test_comment_analyzer.py`

- [ ] **Step 1: Write comment analyzer tests**

Create `backend/tests/test_comment_analyzer.py`:

```python
from engines.extractor.comment_analyzer import CommentAnalyzer


def test_comment_analyzer_extracts_high_freq_pain_and_questions():
    comments = [
        "新手到底怎么开始做这个",
        "有没有详细教程，新手太难了",
        "普通人适合吗，价格贵不贵",
        "我也焦虑，不知道第一步怎么做",
    ]
    terms = CommentAnalyzer().analyze_terms(comments)
    high_freq = [t for t in terms if t["term_type"] == "high_freq"]
    questions = [t for t in terms if t["term_type"] == "question_word"]
    pain = [t for t in terms if t["term_type"] == "pain_point"]
    assert any(t["term"] == "新手" for t in high_freq)
    assert any("怎么" in t["term"] for t in questions)
    assert any(t["term"] in {"焦虑", "太难"} for t in pain)
    assert all(t["examples"] for t in terms)
```

- [ ] **Step 2: Run failing test**

Run:

```powershell
python -m pytest backend/tests/test_comment_analyzer.py -q
```

Expected: fails because `analyze_terms` does not exist.

- [ ] **Step 3: Implement analyzer**

Replace `backend/engines/extractor/comment_analyzer.py` with:

```python
import re
from collections import Counter, defaultdict

import jieba


STOP_WORDS = {
    "这个", "那个", "就是", "真的", "一个", "我们", "你们", "他们",
    "可以", "没有", "什么", "怎么", "为什么", "是不是", "有没有",
}

PAIN_WORDS = {"焦虑", "太难", "不会", "不知道", "困惑", "迷茫", "卡住", "太贵", "没效果", "新手"}
QUESTION_PATTERNS = ("怎么", "如何", "为什么", "有没有", "能不能", "适合吗", "贵不贵", "哪里")


class CommentAnalyzer:
    def analyze_terms(self, comments: list[str], limit: int = 80) -> list[dict]:
        clean_comments = [self._clean(c) for c in comments if self._clean(c)]
        freq: Counter[str] = Counter()
        examples: dict[tuple[str, str], list[str]] = defaultdict(list)

        for comment in clean_comments:
            for word in self._words(comment):
                freq[word] += 1
                self._push_example(examples, ("high_freq", word), comment)
            for pain in PAIN_WORDS:
                if pain in comment:
                    freq[pain] += 1
                    self._push_example(examples, ("pain_point", pain), comment)
            for pattern in QUESTION_PATTERNS:
                if pattern in comment or "？" in comment or "?" in comment:
                    term = pattern if pattern in comment else "问题句"
                    self._push_example(examples, ("question_word", term), comment)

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
        rows.sort(key=lambda item: (item["weight"], item["frequency"]), reverse=True)
        return rows[:limit]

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

    def _push_example(self, examples: dict, key: tuple[str, str], comment: str) -> None:
        if comment not in examples[key]:
            examples[key].append(comment)
```

- [ ] **Step 4: Create comment collector**

Create `backend/engines/collector/douyin_comments.py`:

```python
import hashlib
from uuid import uuid4

from browser_env.schemas import BrowserActionRequest
from browser_env import service as browser_env_service


class DouyinCommentCollectorError(RuntimeError):
    pass


def stable_comment_id(article_id: str, author_name: str, content: str) -> str:
    digest = hashlib.sha1(f"{article_id}|{author_name}|{content}".encode("utf-8")).hexdigest()
    return digest


class DouyinCommentCollector:
    def collect(self, account_id: str, article: dict, limit: int = 100, sort_mode: str = "hot") -> list[dict]:
        job = browser_env_service.create_browser_job(
            BrowserActionRequest(
                account_id=account_id,
                platform="douyin",
                action="extract_video_comments",
                url=article["source_url"],
                options={"limit": limit, "sort_mode": sort_mode},
            )
        )
        result = browser_env_service.execute_browser_job(job["id"])
        payload = result.get("result") or {}
        raw_comments = payload.get("comments") or []
        rows = []
        for raw in raw_comments:
            content = str(raw.get("content") or "").strip()
            if not content:
                continue
            author = str(raw.get("author_name") or "")
            platform_id = raw.get("platform_comment_id") or stable_comment_id(article["id"], author, content)
            rows.append(
                {
                    "id": str(uuid4()),
                    "article_id": article["id"],
                    "blogger_id": article["blogger_id"],
                    "platform_comment_id": platform_id,
                    "parent_comment_id": raw.get("parent_comment_id") or "",
                    "author_name": author,
                    "content": content,
                    "like_count": int(raw.get("like_count") or 0),
                    "reply_count": int(raw.get("reply_count") or 0),
                    "created_at_platform": raw.get("created_at_platform") or "",
                    "raw_meta": raw.get("raw") or raw,
                }
            )
        return rows
```

Use the migrated `BrowserActionRequest(account_id=account_id, platform="douyin", action="extract_video_comments", url=article["source_url"], options={"limit": limit, "sort_mode": sort_mode})` constructor exactly.

- [ ] **Step 5: Verify tests pass**

Run:

```powershell
python -m pytest backend/tests/test_comment_analyzer.py -q
```

Expected: test passes.

- [ ] **Step 6: Commit**

Run only in a git repository:

```powershell
git add backend/engines/collector/douyin_comments.py backend/engines/extractor/comment_analyzer.py backend/tests/test_comment_analyzer.py
git commit -m "feat: add Douyin comment insights"
```

---

### Task 6: Durable Real Collection Pipeline and API

**Files:**

- Create: `backend/services/real_collect_pipeline.py`
- Create: `backend/api/collection_runs.py`
- Modify: `backend/api/bloggers.py`
- Modify: `backend/main.py`
- Test: `backend/tests/test_real_collect_pipeline.py`

- [ ] **Step 1: Write pipeline tests with fakes**

Create `backend/tests/test_real_collect_pipeline.py`:

```python
from pathlib import Path

from services.real_collect_pipeline import RealCollectPipeline
from engines.transcription.base import TranscriptionResult


class FakeBrain:
    def __init__(self):
        self.events = []
        self.article = {
            "id": "a1",
            "blogger_id": "b1",
            "title": "标题",
            "source_url": "https://www.douyin.com/video/1",
            "duration_sec": 10,
        }

    def create_collection_run(self, account_id, input_url, kind="douyin_full_collect"):
        return {"id": "run-1", "account_id": account_id, "input_url": input_url}

    def update_collection_run(self, run_id, status, stage, progress, message, stats=None, error=""):
        self.events.append((status, stage, progress, message, stats or {}, error))

    def insert_collected_blogger(self, blogger, articles, min_likes=0, burst_likes=10000):
        return {"id": "b1", "name": "博主"}

    def get_qualified_articles(self, blogger_id, top_k=999):
        return [self.article]

    def mark_download_done(self, article_id, media_path, audio_path=""):
        self.events.append(("article", "download_done", 0, media_path, {}, ""))

    def save_transcript(self, article_id, transcript, provider, model, audio_path, status="done"):
        self.events.append(("article", "transcript", 0, transcript, {"status": status}, ""))

    def insert_comment(self, comment):
        return True

    def replace_comment_terms(self, blogger_id, article_id, terms):
        self.events.append(("terms", str(article_id), len(terms), "", {}, ""))
        return len(terms)

    def insert_fragments_batch(self, fragments):
        return len(fragments)

    def mark_article_extracted(self, article_id, extracted):
        self.events.append(("article", "fragment", 0, str(extracted), {}, ""))


class FakeCollector:
    def collect(self, account_id, url, max_items=None):
        return {"id": "b1", "name": "博主"}, [{"id": "a1", "title": "标题", "source_url": "https://www.douyin.com/video/1", "like_count": 1}]


class FakeDownloader:
    def download(self, account_id, blogger, article, overwrite=False):
        class Result:
            media_path = Path("video.mp4")
            media_dir = Path(".")
            raw = {}
        return Result()


class FakeTranscription:
    def transcribe_media(self, media_path, output_dir, language="zh"):
        return TranscriptionResult(text="这是完整转写文案，足够用于拆解和技能包。", provider="fake", model="fake"), Path("audio.mp3")

    def quality_status(self, text, duration_sec=0):
        return "done"


class FakeComments:
    def collect(self, account_id, article, limit=100, sort_mode="hot"):
        return [{"id": "c1", "article_id": "a1", "blogger_id": "b1", "platform_comment_id": "p1", "content": "新手怎么开始"}]


class FakeExtractor:
    def extract(self, article):
        return [{"id": "f1", "article_id": "a1", "blogger_id": "b1", "fragment_type": "hook", "type_label": "钩子", "content": "开头"}]


class FakeAnalyzer:
    def analyze_terms(self, comments):
        return [{"term": "新手", "term_type": "high_freq", "frequency": 1, "weight": 1.0, "examples": comments}]


def test_pipeline_records_done_with_transcript_and_comment_terms():
    brain = FakeBrain()
    pipeline = RealCollectPipeline(
        brain_factory=lambda account_id: brain,
        collector=FakeCollector(),
        downloader=FakeDownloader(),
        transcription=FakeTranscription(),
        comment_collector=FakeComments(),
        fragment_extractor=FakeExtractor(),
        comment_analyzer=FakeAnalyzer(),
    )
    run = pipeline.create_run("acc-1", "https://www.douyin.com/user/demo")
    pipeline.run("acc-1", run["id"], "https://www.douyin.com/user/demo")
    assert any(event[1] == "transcript" for event in brain.events)
    assert any(event[0] == "terms" for event in brain.events)
    assert brain.events[-1][0] == "done"
```

- [ ] **Step 2: Run failing test**

Run:

```powershell
python -m pytest backend/tests/test_real_collect_pipeline.py -q
```

Expected: fails because `RealCollectPipeline` does not exist.

- [ ] **Step 3: Create pipeline**

Create `backend/services/real_collect_pipeline.py`:

```python
from pathlib import Path
from typing import Callable

from db import db_manager
from engines.collector.douyin_browser_collector import DouyinBrowserCollector
from engines.collector.douyin_comments import DouyinCommentCollector
from engines.extractor.comment_analyzer import CommentAnalyzer
from engines.extractor.fragments import FragmentExtractor
from engines.media.douyin_downloader import DouyinDownloader
from engines.transcription.service import transcription_service
from services.settings_store import settings_store


class RealCollectPipeline:
    def __init__(
        self,
        brain_factory: Callable | None = None,
        collector=None,
        downloader=None,
        transcription=None,
        comment_collector=None,
        fragment_extractor=None,
        comment_analyzer=None,
    ) -> None:
        self.brain_factory = brain_factory or db_manager.get_brain_db
        self.collector = collector or DouyinBrowserCollector()
        self.downloader = downloader or DouyinDownloader()
        self.transcription = transcription or transcription_service
        self.comment_collector = comment_collector or DouyinCommentCollector()
        self.fragment_extractor = fragment_extractor or FragmentExtractor()
        self.comment_analyzer = comment_analyzer or CommentAnalyzer()

    def create_run(self, account_id: str, input_url: str) -> dict:
        return self.brain_factory(account_id).create_collection_run(account_id, input_url)

    def run(self, account_id: str, run_id: str, input_url: str, max_items: int | None = None) -> None:
        brain = self.brain_factory(account_id)
        stats = {"videos": 0, "downloaded": 0, "transcribed": 0, "comments": 0, "fragments": 0, "failed_items": 0}
        try:
            brain.update_collection_run(run_id, "running", "profile", 5, "正在采集博主资料", stats)
            blogger, articles = self.collector.collect(account_id, input_url, max_items=max_items)
            if not articles:
                raise RuntimeError("没有采集到任何作品")
            stats["videos"] = len(articles)

            brain.update_collection_run(run_id, "running", "videos", 15, f"已采集 {len(articles)} 条作品", stats)
            blogger = brain.insert_collected_blogger(blogger, articles, min_likes=0, burst_likes=10000)
            qualified = brain.get_qualified_articles(blogger["id"], top_k=9999)

            settings = settings_store.get()
            for index, article in enumerate(qualified, start=1):
                try:
                    progress = 30 + int((index - 1) / max(1, len(qualified)) * 25)
                    brain.update_collection_run(run_id, "running", "download", progress, f"正在下载视频 {index}/{len(qualified)}", stats)
                    download = self.downloader.download(account_id, blogger, article)
                    brain.mark_download_done(article["id"], str(download.media_path))
                    stats["downloaded"] += 1

                    brain.update_collection_run(run_id, "running", "transcribe", 55, f"正在转写视频 {index}/{len(qualified)}", stats)
                    result, audio_path = self.transcription.transcribe_media(download.media_path, download.media_dir, language=settings.asr_language)
                    transcript_status = self.transcription.quality_status(result.text, article.get("duration_sec") or 0)
                    brain.save_transcript(article["id"], result.text, result.provider, result.model, str(audio_path), status=transcript_status)
                    if transcript_status == "done":
                        stats["transcribed"] += 1

                    brain.update_collection_run(run_id, "running", "comments", 70, f"正在采集评论 {index}/{len(qualified)}", stats)
                    limit = settings.comment_limit_burst if article.get("is_burst") else settings.comment_limit_default
                    comments = self.comment_collector.collect(account_id, article, limit=limit)
                    for comment in comments:
                        brain.insert_comment(comment)
                    stats["comments"] += len(comments)
                    terms = self.comment_analyzer.analyze_terms([c["content"] for c in comments])
                    brain.replace_comment_terms(blogger["id"], article["id"], terms)
                except Exception as item_exc:
                    stats["failed_items"] += 1
                    brain.mark_transcript_failed(article["id"], str(item_exc))

            if stats["transcribed"] == 0:
                raise RuntimeError("所有视频转写失败")

            brain.update_collection_run(run_id, "running", "fragments", 85, "正在拆解碎片", stats)
            for article in brain.get_qualified_articles(blogger["id"], top_k=9999):
                if article.get("transcript_status") != "done":
                    continue
                fragments = self.fragment_extractor.extract(article)
                stats["fragments"] += brain.insert_fragments_batch(fragments)
                brain.mark_article_extracted(article["id"], bool(fragments))

            all_comments = []
            for article in brain.get_qualified_articles(blogger["id"], top_k=9999):
                all_comments.extend([c["content"] for c in brain.list_comments(article["id"])])
            blogger_terms = self.comment_analyzer.analyze_terms(all_comments)
            brain.replace_comment_terms(blogger["id"], None, blogger_terms)

            brain.update_collection_run(run_id, "done", "done", 100, "真实内容闭环采集完成", stats)
        except Exception as exc:
            brain.update_collection_run(run_id, "failed", "failed", 100, str(exc), stats, error=str(exc))
```

- [ ] **Step 4: Add API router**

Create `backend/api/collection_runs.py`:

```python
from fastapi import APIRouter, BackgroundTasks, HTTPException

from db import db_manager
from models.common import ok
from services.real_collect_pipeline import RealCollectPipeline

router = APIRouter(prefix="/accounts/{account_id}", tags=["collection-runs"])


@router.get("/collection-runs/{run_id}")
async def get_collection_run(account_id: str, run_id: str):
    run = db_manager.get_brain_db(account_id).get_collection_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    return ok(run)


@router.get("/collection-runs/{run_id}/items")
async def list_collection_run_items(account_id: str, run_id: str):
    return ok(db_manager.get_brain_db(account_id).list_collection_run_items(run_id))


@router.post("/collection-runs/{run_id}/retry-failed")
async def retry_failed_items(account_id: str, run_id: str, background_tasks: BackgroundTasks):
    run = db_manager.get_brain_db(account_id).get_collection_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="采集任务不存在")
    background_tasks.add_task(RealCollectPipeline().run, account_id, run_id, run["input_url"])
    return ok({"run_id": run_id, "status": "queued"})
```

Add comments and terms endpoints:

```python
@router.get("/articles/{article_id}/comments")
async def list_article_comments(account_id: str, article_id: str):
    return ok(db_manager.get_brain_db(account_id).list_comments(article_id))


@router.get("/bloggers/{blogger_id}/comment-terms")
async def list_blogger_comment_terms(account_id: str, blogger_id: str):
    return ok(db_manager.get_brain_db(account_id).list_comment_terms(blogger_id=blogger_id, article_id=None))


@router.get("/articles/{article_id}/comment-terms")
async def list_article_comment_terms(account_id: str, article_id: str):
    article = db_manager.get_brain_db(account_id).get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    return ok(db_manager.get_brain_db(account_id).list_comment_terms(blogger_id=article["blogger_id"], article_id=article_id))
```

- [ ] **Step 5: Wire collect-real endpoint**

Modify `backend/api/bloggers.py`:

```python
class CollectRealBloggerRequest(BaseModel):
    url: str = Field(min_length=3)
    max_items: int | None = None
    auto_skillpack: bool = True


@router.post("/collect-real")
async def collect_real_blogger(account_id: str, payload: CollectRealBloggerRequest, background_tasks: BackgroundTasks):
    pipeline = RealCollectPipeline()
    run = pipeline.create_run(account_id, payload.url)
    background_tasks.add_task(pipeline.run, account_id, run["id"], payload.url, payload.max_items)
    return ok(run)
```

Import `RealCollectPipeline`.

- [ ] **Step 6: Register router**

Modify `backend/main.py`:

```python
from api.collection_runs import router as collection_runs_router
...
app.include_router(collection_runs_router, prefix="/api/v1")
```

- [ ] **Step 7: Verify tests pass**

Run:

```powershell
python -m pytest backend/tests/test_real_collect_pipeline.py -q
```

Expected: test passes.

- [ ] **Step 8: Commit**

Run only in a git repository:

```powershell
git add backend/services/real_collect_pipeline.py backend/api/collection_runs.py backend/api/bloggers.py backend/main.py backend/tests/test_real_collect_pipeline.py
git commit -m "feat: add durable real collection pipeline"
```

---

### Task 7: Skill Pack and Creation Use Transcripts and Comment Insights

**Files:**

- Modify: `backend/engines/generator/skillpack_generator.py`
- Modify: `backend/engines/generator/creation.py`
- Modify: `backend/prompts/skillpack_deep.txt`
- Modify: `backend/prompts/creation_system.txt`
- Test: `backend/tests/test_generation_real_loop_context.py`

- [ ] **Step 1: Write prompt context tests**

Create `backend/tests/test_generation_real_loop_context.py`:

```python
from engines.generator.creation import format_comment_terms


def test_format_comment_terms_includes_examples():
    terms = [
        {
            "term": "新手",
            "term_type": "high_freq",
            "frequency": 3,
            "examples": ["新手怎么开始", "新手有没有教程"],
        }
    ]
    text = format_comment_terms(terms)
    assert "新手" in text
    assert "新手怎么开始" in text
```

- [ ] **Step 2: Run failing test**

Run:

```powershell
python -m pytest backend/tests/test_generation_real_loop_context.py -q
```

Expected: fails because `format_comment_terms` does not exist.

- [ ] **Step 3: Add comment term formatting**

Modify `backend/engines/generator/creation.py`:

```python
def format_comment_terms(terms: list[dict]) -> str:
    if not terms:
        return "（无评论洞察）"
    lines = []
    labels = {"high_freq": "高频词", "pain_point": "痛点词", "question_word": "问题句"}
    for term in terms[:30]:
        label = labels.get(term.get("term_type"), term.get("term_type", "评论词"))
        lines.append(f"【{label}】{term.get('term')}（频次 {term.get('frequency', 0)}）")
        examples = term.get("examples") or []
        if isinstance(examples, str):
            try:
                examples = json.loads(examples)
            except json.JSONDecodeError:
                examples = [examples]
        for example in examples[:2]:
            lines.append(f"  - {example}")
    return "\n".join(lines)
```

Update `build_creation_messages` signature:

```python
def build_creation_messages(..., comment_terms: list[dict] | None = None) -> list[dict[str, str]]:
```

Add:

```python
comment_terms_text = format_comment_terms(comment_terms or [])
```

Pass `comment_terms=brain.list_comment_terms(skillpack["blogger_id"], None)` from `CreationGenerator.stream_content`.

Update `creation_system.txt` to include a `{comment_terms}` variable:

```text
【评论区用户反馈】
{comment_terms}

使用这些评论反馈来决定用户痛点、问题表达和评论区引导，但不要直接复制评论原文。
```

- [ ] **Step 4: Update skill pack generator**

Modify `backend/engines/generator/skillpack_generator.py`:

```python
articles = [
    article for article in brain.get_qualified_articles(blogger_id, top_k=50)
    if article.get("transcript_status") == "done" and len((article.get("content") or "").strip()) >= 30
][:20]
```

Fetch comment terms:

```python
comment_terms = brain.list_comment_terms(blogger_id=blogger_id, article_id=None)
comment_terms_text = "\n".join(
    f"- {item['term_type']}:{item['term']} x{item['frequency']} examples={item.get('examples')}"
    for item in comment_terms[:80]
)
```

Append comment terms to prompt:

```python
prompt = prompt_template.replace("{articles}", article_text)
prompt += f"\n\n【评论区用户反馈】\n{comment_terms_text or '（暂无评论洞察）'}"
```

- [ ] **Step 5: Verify tests pass**

Run:

```powershell
python -m pytest backend/tests/test_generation_real_loop_context.py -q
```

Expected: test passes.

- [ ] **Step 6: Commit**

Run only in a git repository:

```powershell
git add backend/engines/generator/skillpack_generator.py backend/engines/generator/creation.py backend/prompts/skillpack_deep.txt backend/prompts/creation_system.txt backend/tests/test_generation_real_loop_context.py
git commit -m "feat: use transcripts and comments in generation"
```

---

### Task 8: Frontend APIs, Types, Progress, and Comment Insights

**Files:**

- Create: `desktop-ui/src/api/collectionRuns.ts`
- Create: `desktop-ui/src/components/RealCollectDialog.tsx`
- Create: `desktop-ui/src/components/VideoProcessingBadges.tsx`
- Create: `desktop-ui/src/components/CommentInsights.tsx`
- Modify: `desktop-ui/src/api/types.ts`
- Modify: `desktop-ui/src/api/bloggers.ts`
- Modify: `desktop-ui/src/api/settings.ts`
- Modify: `desktop-ui/src/pages/BloggerPage.tsx`
- Modify: `desktop-ui/src/components/ProgressDialog.tsx`
- Modify: `desktop-ui/src/pages/BloggerDetailPage.tsx`
- Modify: `desktop-ui/src/pages/SettingsPage.tsx`

- [ ] **Step 1: Add TypeScript types**

Modify `desktop-ui/src/api/types.ts`:

```ts
export type ProcessingStatus = "pending" | "running" | "done" | "failed" | "skipped" | "low_quality";

export interface Article {
  id: string;
  blogger_id: string;
  title: string;
  content: string;
  source_url: string;
  cover_url: string;
  duration_sec: number;
  like_count: number;
  comment_count: number;
  favorite_count: number;
  share_count: number;
  is_filtered: boolean;
  filter_reason: string;
  is_burst: boolean;
  is_extracted: boolean;
  source_id?: string;
  platform?: Platform;
  transcript?: string;
  transcript_status?: ProcessingStatus;
  transcript_error?: string;
  download_status?: ProcessingStatus;
  download_error?: string;
  local_media_path?: string;
  local_audio_path?: string;
  comment_status?: ProcessingStatus;
  comment_error?: string;
  comment_collected_at?: string;
  created_at: string;
  updated_at: string;
}

export interface CollectionRun {
  id: string;
  account_id: string;
  blogger_id: string;
  kind: string;
  status: "pending" | "running" | "done" | "failed" | "canceled";
  stage: string;
  progress: number;
  message: string;
  error: string;
  input_url: string;
  stats: Record<string, number>;
  created_at: string;
  updated_at: string;
  finished_at: string;
}

export interface CollectionRunItem {
  id: string;
  run_id: string;
  article_id: string;
  source_url: string;
  download_status: ProcessingStatus;
  transcript_status: ProcessingStatus;
  comment_status: ProcessingStatus;
  fragment_status: ProcessingStatus;
  error: string;
  updated_at: string;
}

export interface CommentTerm {
  id: string;
  blogger_id: string;
  article_id?: string | null;
  term: string;
  term_type: "high_freq" | "pain_point" | "question_word";
  frequency: number;
  weight: number;
  examples: string[];
  created_at: string;
}
```

Extend `AppSettings` with ASR/comment fields from Task 1.

- [ ] **Step 2: Add collection run API client**

Create `desktop-ui/src/api/collectionRuns.ts`:

```ts
import { request } from "@/api/client";
import type { CollectionRun, CollectionRunItem, CommentTerm } from "@/api/types";

export const getCollectionRun = (accountId: string, runId: string) =>
  request<CollectionRun>(`/accounts/${accountId}/collection-runs/${runId}`);

export const listCollectionRunItems = (accountId: string, runId: string) =>
  request<CollectionRunItem[]>(`/accounts/${accountId}/collection-runs/${runId}/items`);

export const retryFailedCollectionItems = (accountId: string, runId: string) =>
  request<{ run_id: string; status: string }>(`/accounts/${accountId}/collection-runs/${runId}/retry-failed`, {
    method: "POST",
  });

export const listBloggerCommentTerms = (accountId: string, bloggerId: string) =>
  request<CommentTerm[]>(`/accounts/${accountId}/bloggers/${bloggerId}/comment-terms`);

export const listArticleCommentTerms = (accountId: string, articleId: string) =>
  request<CommentTerm[]>(`/accounts/${accountId}/articles/${articleId}/comment-terms`);
```

- [ ] **Step 3: Add real collect API**

Modify `desktop-ui/src/api/bloggers.ts`:

```ts
import type { Blogger, CollectionRun, TaskProgress } from "@/api/types";

export interface CollectRealBloggerInput {
  url: string;
  max_items?: number;
  auto_skillpack?: boolean;
}

export const collectRealBlogger = (accountId: string, payload: CollectRealBloggerInput) =>
  request<CollectionRun>(`/accounts/${accountId}/bloggers/collect-real`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
```

- [ ] **Step 4: Create real collect dialog**

Create `desktop-ui/src/components/RealCollectDialog.tsx`:

```tsx
import { FormEvent, useState } from "react";
import { Loader2 } from "lucide-react";

interface RealCollectDialogProps {
  open: boolean;
  submitting: boolean;
  onClose: () => void;
  onSubmit: (payload: { url: string; max_items?: number; auto_skillpack: boolean }) => Promise<void>;
}

export function RealCollectDialog({ open, submitting, onClose, onSubmit }: RealCollectDialogProps) {
  const [url, setUrl] = useState("");
  const [maxItems, setMaxItems] = useState("");
  const [autoSkillpack, setAutoSkillpack] = useState(true);

  if (!open) return null;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    await onSubmit({
      url: url.trim(),
      max_items: maxItems ? Number(maxItems) : undefined,
      auto_skillpack: autoSkillpack,
    });
  }

  return (
    <div className="fixed inset-0 z-20 flex items-center justify-center bg-gray-900/35 px-4">
      <form onSubmit={handleSubmit} className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">真实采集对标博主</h2>
        <label className="mt-5 block text-sm font-medium text-gray-700">
          抖音主页链接
          <input value={url} onChange={(e) => setUrl(e.target.value)} className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100" />
        </label>
        <label className="mt-4 block text-sm font-medium text-gray-700">
          最大作品数
          <input value={maxItems} onChange={(e) => setMaxItems(e.target.value)} placeholder="留空表示尽量全部采集" className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100" />
        </label>
        <label className="mt-4 flex items-center gap-2 text-sm text-gray-700">
          <input type="checkbox" checked={autoSkillpack} onChange={(e) => setAutoSkillpack(e.target.checked)} />
          采集后自动生成默认技能包
        </label>
        <div className="mt-6 flex justify-end gap-2">
          <button type="button" onClick={onClose} className="rounded-md border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50">取消</button>
          <button type="submit" disabled={submitting || !url.trim()} className="inline-flex min-w-28 items-center justify-center rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-green-700 disabled:opacity-60">
            {submitting ? <Loader2 className="animate-spin" size={16} /> : "开始真实采集"}
          </button>
        </div>
      </form>
    </div>
  );
}
```

- [ ] **Step 5: Update progress dialog for real stages**

Modify `desktop-ui/src/components/ProgressDialog.tsx` to accept `CollectionRun | TaskProgress` and add:

```tsx
const REAL_COLLECT_STAGES = [
  { key: "profile", label: "采集博主资料" },
  { key: "videos", label: "采集作品列表" },
  { key: "download", label: "下载视频" },
  { key: "transcribe", label: "语音转文字" },
  { key: "comments", label: "采集评论区" },
  { key: "fragments", label: "拆解碎片" },
  { key: "skillpack", label: "生成技能包" },
  { key: "done", label: "完成" },
];
```

Show stats when `task.stats` exists:

```tsx
{"stats" in task && task.stats ? (
  <div className="mt-4 grid grid-cols-2 gap-2 text-xs text-gray-600">
    <span>作品：{task.stats.videos ?? 0}</span>
    <span>下载：{task.stats.downloaded ?? 0}</span>
    <span>转写：{task.stats.transcribed ?? 0}</span>
    <span>评论：{task.stats.comments ?? 0}</span>
    <span>碎片：{task.stats.fragments ?? 0}</span>
    <span>失败：{task.stats.failed_items ?? 0}</span>
  </div>
) : null}
```

- [ ] **Step 6: Wire BloggerPage to real collect**

Modify `desktop-ui/src/pages/BloggerPage.tsx`:

- Import `collectRealBlogger`, `getCollectionRun`, and `RealCollectDialog`.
- Replace the old dialog with `RealCollectDialog`.
- Store `CollectionRun | null` as `progressRun`.
- Poll `getCollectionRun(accountId, progressRun.id)` every 1500ms.

Concrete handler:

```tsx
async function handleRealCollect(payload: { url: string; max_items?: number; auto_skillpack: boolean }) {
  setCollecting(true);
  try {
    const run = await collectRealBlogger(accountId, payload);
    setProgressTask(run as unknown as TaskProgress);
    setProgressOpen(true);
    setDialogOpen(false);
    toast.success("真实采集任务已创建");
  } catch (error) {
    toast.error(error instanceof Error ? error.message : "真实采集失败");
  } finally {
    setCollecting(false);
  }
}
```

- [ ] **Step 7: Add comment insights and badges**

Create `desktop-ui/src/components/VideoProcessingBadges.tsx`:

```tsx
import type { Article } from "@/api/types";

export function VideoProcessingBadges({ article }: { article: Article }) {
  const items = [
    ["下载", article.download_status],
    ["转写", article.transcript_status],
    ["评论", article.comment_status],
    ["拆解", article.is_extracted ? "done" : "pending"],
  ];
  return (
    <div className="flex flex-wrap gap-1.5">
      {items.map(([label, status]) => (
        <span key={label} className={`rounded px-2 py-0.5 text-xs ${status === "done" ? "bg-green-50 text-green-700" : status === "failed" ? "bg-red-50 text-red-700" : "bg-gray-100 text-gray-600"}`}>
          {label}：{status || "pending"}
        </span>
      ))}
    </div>
  );
}
```

Create `desktop-ui/src/components/CommentInsights.tsx`:

```tsx
import type { CommentTerm } from "@/api/types";

export function CommentInsights({ terms }: { terms: CommentTerm[] }) {
  const groups = {
    high_freq: terms.filter((t) => t.term_type === "high_freq").slice(0, 20),
    pain_point: terms.filter((t) => t.term_type === "pain_point").slice(0, 20),
    question_word: terms.filter((t) => t.term_type === "question_word").slice(0, 20),
  };
  return (
    <section className="space-y-4">
      {Object.entries(groups).map(([key, rows]) => (
        <div key={key}>
          <h3 className="text-sm font-semibold text-gray-900">{key === "high_freq" ? "高频词" : key === "pain_point" ? "痛点词" : "高频问题"}</h3>
          <div className="mt-2 flex flex-wrap gap-2">
            {rows.map((term) => (
              <span key={term.id} className="rounded-md bg-gray-100 px-2 py-1 text-xs text-gray-700" title={(term.examples || []).join("\n")}>
                {term.term} · {term.frequency}
              </span>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}
```

Use both components in `BloggerDetailPage.tsx`.

- [ ] **Step 8: Add ASR settings UI**

Modify `desktop-ui/src/api/settings.ts` so `updateSettings` accepts ASR fields. Modify `SettingsPage.tsx` with inputs for ASR provider, base URL, key, model, language, max file MB, and a “测试 ASR” button that calls `/settings/test-asr`.

- [ ] **Step 9: Run frontend build**

Run:

```powershell
npm run build
```

Expected: TypeScript and Vite build pass.

- [ ] **Step 10: Commit**

Run only in a git repository:

```powershell
git add desktop-ui/src
git commit -m "feat: add real collection frontend flow"
```

---

### Task 9: End-to-End Verification and Manual Acceptance

**Files:**

- Modify: `docs/superpowers/specs/2026-05-22-real-content-loop-design.md` if acceptance notes changed.
- Create: `docs/superpowers/qa/2026-05-22-real-content-loop-qa.md`

- [ ] **Step 1: Backend import and compile check**

Run:

```powershell
python -m compileall backend
```

Expected: all backend Python files compile.

- [ ] **Step 2: Backend tests**

Run:

```powershell
python -m pytest backend/tests -q
```

Expected: all backend tests pass.

- [ ] **Step 3: Frontend build**

Run:

```powershell
npm run build
```

Expected: frontend build passes.

- [ ] **Step 4: Tauri build smoke**

Run:

```powershell
npm run tauri -- info
```

Expected: Tauri reports project info without config errors.

- [ ] **Step 5: Manual real collection QA**

Create `docs/superpowers/qa/2026-05-22-real-content-loop-qa.md` with this checklist and fill results:

```markdown
# Real Content Loop QA

- [ ] Backend started on `http://localhost:18082`.
- [ ] Frontend started on `http://localhost:5173`.
- [ ] ASR API key saved in Settings.
- [ ] ASR test succeeded.
- [ ] Input Douyin creator homepage URL.
- [ ] Collection run created and persisted.
- [ ] Creator profile collected.
- [ ] Video list collected.
- [ ] At least one real video downloaded.
- [ ] ffmpeg extracted audio.
- [ ] Cloud ASR produced a transcript.
- [ ] `Article.content` equals transcript text, not title or description.
- [ ] Comments collected for at least one video.
- [ ] Comment terms generated.
- [ ] Fragments generated from transcript.
- [ ] Skill pack generated from transcript-success videos.
- [ ] Creation page generated content with the skill pack.
- [ ] Failed items, if any, show retry actions.
- [ ] Restarted backend still shows the collection run history.
```

- [ ] **Step 6: Final commit**

Run only in a git repository:

```powershell
git add docs/superpowers/qa/2026-05-22-real-content-loop-qa.md
git commit -m "test: record real content loop QA"
```

## Self-Review Checklist

- Spec coverage: Tasks 1-2 cover settings and persistent data; Tasks 3-6 cover ASR, migrated collection/download, comments, and pipeline; Task 7 covers skill pack and creation injection; Task 8 covers frontend; Task 9 covers acceptance.
- Placeholder scan: This plan uses concrete files, APIs, code snippets, and commands. No unresolved scope remains for this first implementation slice.
- Type consistency: Backend uses `collection_runs`, `collection_run_items`, `comments`, `comment_terms`; frontend mirrors them as `CollectionRun`, `CollectionRunItem`, and `CommentTerm`. ASR statuses use the same values in backend and frontend.
