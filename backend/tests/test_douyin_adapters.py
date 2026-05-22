from engines.collector.douyin_browser_collector import normalize_browser_profile, normalize_browser_video
from engines.media.douyin_downloader import DouyinDownloader


def test_normalize_browser_profile():
    profile = normalize_browser_profile(
        {
            "nickname": "Demo Creator",
            "avatar": "https://img",
            "followers": "1,200",
            "url": "https://www.douyin.com/user/demo",
        }
    )

    assert profile["name"] == "Demo Creator"
    assert profile["platform"] == "douyin"
    assert profile["profile_url"].startswith("https://")
    assert profile["follower_count"] == 1200
    assert profile["raw_meta"]["nickname"] == "Demo Creator"


def test_normalize_browser_video_keeps_source_id_and_empty_content():
    video = normalize_browser_video(
        {
            "aweme_id": "123",
            "title": "Real video title",
            "url": "https://www.douyin.com/video/123",
            "likes": "2,000",
            "comments": 33,
        },
        blogger_id="blogger-1",
    )

    assert video["source_id"] == "123"
    assert video["content"] == ""
    assert video["like_count"] == 2000
    assert video["comment_count"] == 33
    assert video["raw_meta"]["aweme_id"] == "123"


def test_downloader_skips_existing_media(tmp_path, monkeypatch):
    import engines.media.douyin_downloader as downloader_module

    monkeypatch.setattr(downloader_module, "account_data_dir", lambda account_id: tmp_path / account_id)
    media_dir = tmp_path / "acc-1" / "media" / "blogger-1" / "article-1"
    media_dir.mkdir(parents=True)
    existing = media_dir / "video.mp4"
    existing.write_bytes(b"already downloaded")

    result = DouyinDownloader().download(
        "acc-1",
        {"id": "blogger-1", "name": "Demo Creator"},
        {"id": "article-1", "source_url": "https://www.douyin.com/video/123"},
    )

    assert result.skipped is True
    assert result.media_path == existing
