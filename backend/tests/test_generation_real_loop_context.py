from engines.generator.creation import format_comment_terms


def test_format_comment_terms_includes_examples():
    terms = [
        {
            "term": "新手",
            "term_type": "high_freq",
            "frequency": 3,
            "examples": ["新手怎么开始做账号", "新手有没有完整教程"],
        }
    ]

    text = format_comment_terms(terms)

    assert "新手" in text
    assert "新手怎么开始做账号" in text
    assert "high_freq" not in text


def test_format_comment_terms_accepts_json_examples():
    terms = [
        {
            "term": "怎么",
            "term_type": "question_word",
            "frequency": 2,
            "examples": '["怎么涨粉", "怎么选题"]',
        }
    ]

    text = format_comment_terms(terms)

    assert "问题" in text
    assert "怎么涨粉" in text
