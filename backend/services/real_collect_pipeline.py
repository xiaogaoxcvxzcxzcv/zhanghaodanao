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
        stats = {
            "videos": 0,
            "downloaded": 0,
            "transcribed": 0,
            "comments": 0,
            "fragments": 0,
            "failed_items": 0,
        }
        run_items: dict[str, dict] = {}

        try:
            brain.update_collection_run(run_id, "running", "profile", 5, "Collecting creator profile", stats)
            blogger, articles = self.collector.collect(account_id, input_url, max_items=max_items)
            if not articles:
                raise RuntimeError("No videos were collected from this creator")
            stats["videos"] = len(articles)

            brain.update_collection_run(
                run_id,
                "running",
                "videos",
                15,
                f"Collected {len(articles)} videos",
                stats,
            )
            blogger = brain.insert_collected_blogger(blogger, articles, min_likes=0, burst_likes=10000)
            qualified = brain.get_qualified_articles(blogger["id"], top_k=9999)

            for article in qualified:
                run_items[article["id"]] = brain.create_collection_run_item(
                    run_id,
                    article["id"],
                    article.get("source_url") or "",
                )

            settings = settings_store.get()
            for index, article in enumerate(qualified, start=1):
                item = run_items.get(article["id"]) or {}
                item_id = item.get("id", "")
                try:
                    progress = 30 + int((index - 1) / max(1, len(qualified)) * 25)
                    brain.update_collection_run(
                        run_id,
                        "running",
                        "download",
                        progress,
                        f"Downloading video {index}/{len(qualified)}",
                        stats,
                    )
                    if item_id:
                        brain.update_collection_run_item(item_id, download_status="running")
                    download = self.downloader.download(account_id, blogger, article)
                    brain.mark_download_done(article["id"], str(download.media_path))
                    if item_id:
                        brain.update_collection_run_item(item_id, download_status="done")
                    stats["downloaded"] += 1

                    brain.update_collection_run(
                        run_id,
                        "running",
                        "transcribe",
                        55,
                        f"Transcribing video {index}/{len(qualified)}",
                        stats,
                    )
                    if item_id:
                        brain.update_collection_run_item(item_id, transcript_status="running")
                    result, audio_path = self.transcription.transcribe_media(
                        download.media_path,
                        download.media_dir,
                        language=settings.asr_language,
                    )
                    transcript_status = self.transcription.quality_status(result.text, article.get("duration_sec") or 0)
                    brain.save_transcript(
                        article["id"],
                        result.text,
                        result.provider,
                        result.model,
                        str(audio_path),
                        status=transcript_status,
                    )
                    if item_id:
                        brain.update_collection_run_item(item_id, transcript_status=transcript_status)
                    if transcript_status == "done":
                        stats["transcribed"] += 1

                    brain.update_collection_run(
                        run_id,
                        "running",
                        "comments",
                        70,
                        f"Collecting comments {index}/{len(qualified)}",
                        stats,
                    )
                    if item_id:
                        brain.update_collection_run_item(item_id, comment_status="running")
                    limit = settings.comment_limit_burst if article.get("is_burst") else settings.comment_limit_default
                    comments = self.comment_collector.collect(account_id, article, limit=limit)
                    for comment in comments:
                        brain.insert_comment(comment)
                    stats["comments"] += len(comments)
                    terms = self.comment_analyzer.analyze_terms([comment["content"] for comment in comments])
                    brain.replace_comment_terms(blogger["id"], article["id"], terms)
                    if item_id:
                        brain.update_collection_run_item(item_id, comment_status="done")
                except Exception as item_exc:
                    stats["failed_items"] += 1
                    brain.mark_download_failed(article["id"], str(item_exc))
                    brain.mark_transcript_failed(article["id"], str(item_exc))
                    if item_id:
                        brain.update_collection_run_item(
                            item_id,
                            download_status="failed",
                            transcript_status="failed",
                            error=str(item_exc),
                        )

            if stats["transcribed"] == 0:
                raise RuntimeError("No transcript was generated successfully")

            brain.update_collection_run(run_id, "running", "fragments", 85, "Extracting transcript fragments", stats)
            for article in brain.get_qualified_articles(blogger["id"], top_k=9999):
                if article.get("transcript_status") != "done":
                    continue
                item = run_items.get(article["id"]) or {}
                item_id = item.get("id", "")
                if item_id:
                    brain.update_collection_run_item(item_id, fragment_status="running")
                fragments = self.fragment_extractor.extract(article)
                stats["fragments"] += brain.insert_fragments_batch(fragments)
                brain.mark_article_extracted(article["id"], bool(fragments))
                if item_id:
                    brain.update_collection_run_item(item_id, fragment_status="done" if fragments else "skipped")

            all_comments = []
            for article in brain.get_qualified_articles(blogger["id"], top_k=9999):
                all_comments.extend([comment["content"] for comment in brain.list_comments(article["id"])])
            blogger_terms = self.comment_analyzer.analyze_terms(all_comments)
            brain.replace_comment_terms(blogger["id"], None, blogger_terms)

            brain.update_collection_run(run_id, "done", "done", 100, "Real content collection completed", stats)
        except Exception as exc:
            brain.update_collection_run(run_id, "failed", "failed", 100, str(exc), stats, error=str(exc))
