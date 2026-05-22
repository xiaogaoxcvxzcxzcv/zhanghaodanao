from pathlib import Path

from engines.transcription.base import TranscriptionResult
from services.real_collect_pipeline import RealCollectPipeline


class FakeBrain:
    def __init__(self):
        self.events = []
        self.comments = []
        self.article = {
            "id": "a1",
            "blogger_id": "b1",
            "title": "Real video",
            "source_url": "https://www.douyin.com/video/1",
            "duration_sec": 10,
            "transcript_status": "pending",
        }

    def create_collection_run(self, account_id, input_url, kind="douyin_full_collect"):
        return {"id": "run-1", "account_id": account_id, "input_url": input_url, "kind": kind}

    def update_collection_run(self, run_id, status, stage, progress, message, stats=None, error=""):
        self.events.append((status, stage, progress, message, stats or {}, error))

    def create_collection_run_item(self, run_id, article_id, source_url):
        self.events.append(("item", "created", 0, article_id, {"source_url": source_url}, ""))
        return {"id": "item-1", "run_id": run_id, "article_id": article_id, "source_url": source_url}

    def update_collection_run_item(
        self,
        item_id,
        download_status=None,
        transcript_status=None,
        comment_status=None,
        fragment_status=None,
        error="",
    ):
        self.events.append(
            (
                "item",
                item_id,
                0,
                "",
                {
                    "download_status": download_status,
                    "transcript_status": transcript_status,
                    "comment_status": comment_status,
                    "fragment_status": fragment_status,
                },
                error,
            )
        )
        return {"id": item_id}

    def insert_collected_blogger(self, blogger, articles, min_likes=0, burst_likes=10000):
        self.article.update(articles[0])
        self.article["blogger_id"] = blogger["id"]
        return {"id": "b1", "name": "Demo Blogger"}

    def get_qualified_articles(self, blogger_id, top_k=999):
        return [self.article]

    def mark_download_done(self, article_id, media_path, audio_path=""):
        self.events.append(("article", "download_done", 0, media_path, {}, ""))

    def mark_download_failed(self, article_id, error):
        self.events.append(("article", "download_failed", 0, "", {}, error))

    def save_transcript(self, article_id, transcript, provider, model, audio_path, status="done"):
        self.article["content"] = transcript
        self.article["transcript_status"] = status
        self.events.append(("article", "transcript", 0, transcript, {"status": status}, ""))

    def mark_transcript_failed(self, article_id, error):
        self.article["transcript_status"] = "failed"
        self.events.append(("article", "transcript_failed", 0, "", {}, error))

    def insert_comment(self, comment):
        self.comments.append(comment)
        return True

    def list_comments(self, article_id):
        return self.comments

    def replace_comment_terms(self, blogger_id, article_id, terms):
        self.events.append(("terms", str(article_id), len(terms), "", {}, ""))
        return len(terms)

    def insert_fragments_batch(self, fragments):
        self.events.append(("fragments", "insert", len(fragments), "", {}, ""))
        return len(fragments)

    def mark_article_extracted(self, article_id, extracted):
        self.events.append(("article", "fragment", 0, str(extracted), {}, ""))


class FakeCollector:
    def collect(self, account_id, url, max_items=None):
        return (
            {"id": "b1", "name": "Demo Blogger"},
            [{"id": "a1", "title": "Real video", "source_url": "https://www.douyin.com/video/1", "like_count": 1}],
        )


class FakeDownloader:
    def download(self, account_id, blogger, article, overwrite=False):
        class Result:
            media_path = Path("video.mp4")
            media_dir = Path(".")
            raw = {}

        return Result()


class FakeTranscription:
    def transcribe_media(self, media_path, output_dir, language="zh"):
        return (
            TranscriptionResult(
                text="This is a real transcript with enough length to become source content.",
                provider="fake",
                model="fake-model",
            ),
            Path("audio.mp3"),
        )

    def quality_status(self, text, duration_sec=0):
        return "done"


class FakeComments:
    def collect(self, account_id, article, limit=100, sort_mode="hot"):
        return [
            {
                "id": "c1",
                "article_id": article["id"],
                "blogger_id": article["blogger_id"],
                "platform_comment_id": "p1",
                "content": "新手怎么开始",
            }
        ]


class FakeExtractor:
    def extract(self, article):
        return [
            {
                "id": "f1",
                "article_id": article["id"],
                "blogger_id": article["blogger_id"],
                "fragment_type": "hook",
                "type_label": "hook",
                "content": "real hook",
            }
        ]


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
    assert any(event[0] == "fragments" for event in brain.events)
    assert any(event[0] == "item" and event[4].get("transcript_status") == "done" for event in brain.events)
    assert brain.events[-1][0] == "done"
