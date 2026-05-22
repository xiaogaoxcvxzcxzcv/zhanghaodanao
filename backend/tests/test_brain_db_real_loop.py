from pathlib import Path

import db.brain_db as brain_module
import utils.path_utils as path_utils
from db.brain_db import BrainDB


def make_brain(tmp_path: Path) -> BrainDB:
    data_dir = tmp_path / "data"
    db_path = lambda account_id: data_dir / "accounts" / account_id / "brain.db"
    brain_module.brain_db_path = db_path
    path_utils.brain_db_path = db_path
    return BrainDB("acc-1")


def seed_article(brain: BrainDB) -> None:
    brain.insert_collected_blogger(
        {
            "id": "blogger-1",
            "name": "Demo Blogger",
            "platform": "douyin",
            "profile_url": "https://www.douyin.com/user/demo",
            "avatar_url": "",
            "follower_count": 1,
        },
        [
            {
                "id": "article-1",
                "source_id": "aweme-1",
                "title": "A real video",
                "content": "",
                "source_url": "https://www.douyin.com/video/1",
                "like_count": 5000,
                "comment_count": 10,
            }
        ],
        min_likes=0,
        burst_likes=10000,
    )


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
    seed_article(brain)

    brain.mark_transcript_failed("article-1", "ASR timeout")

    row = brain.get_article("article-1")
    assert row["content"] == ""
    assert row["transcript_status"] == "failed"
    assert "ASR timeout" in row["transcript_error"]


def test_save_transcript_and_download_statuses_update_article(tmp_path: Path):
    brain = make_brain(tmp_path)
    seed_article(brain)

    brain.mark_download_done("article-1", "media/video.mp4", "audio/audio.mp3")
    brain.save_transcript("article-1", "full spoken transcript", "fake", "fake-model", "audio/audio.mp3")

    row = brain.get_article("article-1")
    assert row["download_status"] == "done"
    assert row["local_media_path"] == "media/video.mp4"
    assert row["transcript_status"] == "done"
    assert row["content"] == "full spoken transcript"
    assert row["transcript"] == "full spoken transcript"


def test_comments_deduplicate_and_terms_can_aggregate(tmp_path: Path):
    brain = make_brain(tmp_path)

    inserted = brain.insert_comment(
        {
            "id": "c1",
            "article_id": "a1",
            "blogger_id": "b1",
            "platform_comment_id": "pc1",
            "author_name": "u1",
            "content": "how do beginners start",
            "like_count": 3,
            "reply_count": 0,
            "raw_meta": {"x": 1},
        }
    )
    duplicate = brain.insert_comment(
        {
            "id": "c2",
            "article_id": "a1",
            "blogger_id": "b1",
            "platform_comment_id": "pc1",
            "author_name": "u1",
            "content": "how do beginners start",
            "like_count": 3,
            "reply_count": 0,
            "raw_meta": {"x": 1},
        }
    )

    comments = brain.list_comments("a1")
    assert inserted is True
    assert duplicate is False
    assert len(comments) == 1
    assert comments[0]["raw_meta"] == {"x": 1}

    brain.replace_comment_terms(
        blogger_id="b1",
        article_id="a1",
        terms=[
            {
                "term": "beginner",
                "term_type": "high_freq",
                "frequency": 2,
                "weight": 2.0,
                "examples": ["how do beginners start"],
            }
        ],
    )
    terms = brain.list_comment_terms(blogger_id="b1", article_id="a1")
    assert terms[0]["term"] == "beginner"
    assert terms[0]["examples"] == ["how do beginners start"]


def test_collection_run_and_items_persist_progress(tmp_path: Path):
    brain = make_brain(tmp_path)

    run = brain.create_collection_run("acc-1", "https://www.douyin.com/user/demo")
    item = brain.create_collection_run_item(run["id"], "article-1", "https://www.douyin.com/video/1")
    brain.update_collection_run_item(item["id"], download_status="done", transcript_status="failed", error="ASR timeout")
    brain.update_collection_run(
        run["id"],
        status="failed",
        stage="transcribe",
        progress=48,
        message="Transcription failed",
        stats={"videos": 1, "failed_items": 1},
        error="ASR timeout",
    )

    saved_run = brain.get_collection_run(run["id"])
    items = brain.list_collection_run_items(run["id"])
    assert saved_run["status"] == "failed"
    assert saved_run["stats"] == {"videos": 1, "failed_items": 1}
    assert saved_run["finished_at"]
    assert items[0]["download_status"] == "done"
    assert items[0]["transcript_status"] == "failed"
    assert items[0]["error"] == "ASR timeout"
