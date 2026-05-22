from engines.collector.douyin_comments import DouyinCommentCollector, stable_comment_id
from engines.extractor.comment_analyzer import CommentAnalyzer


def test_comment_analyzer_extracts_high_freq_pain_and_questions():
    comments = [
        "新手怎么开始做账号？我总是卡住",
        "新手真的太难了，不知道选题怎么做",
        "新手怎么涨粉，能不能讲细一点",
        "预算太贵了，有没有替代方案",
    ]

    terms = CommentAnalyzer().analyze_terms(comments)

    high_freq = [term for term in terms if term["term_type"] == "high_freq"]
    questions = [term for term in terms if term["term_type"] == "question_word"]
    pain = [term for term in terms if term["term_type"] == "pain_point"]

    assert any(term["term"] == "新手" for term in high_freq)
    assert any("怎么" in term["term"] for term in questions)
    assert any(term["term"] in {"太难", "卡住", "不知道", "太贵"} for term in pain)
    assert all(term["examples"] for term in terms)


def test_stable_comment_id_is_deterministic():
    assert stable_comment_id("a1", "user", "hello") == stable_comment_id("a1", "user", "hello")
    assert stable_comment_id("a1", "user", "hello") != stable_comment_id("a1", "user", "other")


def test_comment_collector_normalizes_browser_payload(monkeypatch):
    import engines.collector.douyin_comments as comments_module

    captured = {}

    def fake_run_browser_action(req):
        captured["req"] = req
        return {
            "job": {
                "status": "success",
                "result": {
                    "comments": [
                        {
                            "content": "新手怎么开始",
                            "author_name": "u1",
                            "like_count": "3",
                            "raw": {"x": 1},
                        },
                        {"content": "   "},
                    ]
                },
            },
        }

    monkeypatch.setattr(comments_module.browser_env_service, "run_browser_action", fake_run_browser_action)

    rows = DouyinCommentCollector().collect(
        "acc-1",
        {"id": "article-1", "blogger_id": "blogger-1", "source_url": "https://www.douyin.com/video/1"},
        limit=50,
    )

    assert captured["req"].action == "extract_video_comments"
    assert captured["req"].options["limit"] == 50
    assert len(rows) == 1
    assert rows[0]["article_id"] == "article-1"
    assert rows[0]["blogger_id"] == "blogger-1"
    assert rows[0]["platform_comment_id"]
    assert rows[0]["like_count"] == 3
