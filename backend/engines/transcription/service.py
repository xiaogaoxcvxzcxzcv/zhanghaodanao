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
            raise TranscriptionError(f"Unsupported ASR provider: {settings.asr_provider}")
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
            raise TranscriptionError("ffmpeg was not found in PATH")
        return found

    def extract_audio(self, media_path: Path, output_dir: Path) -> Path:
        if not media_path.exists():
            raise TranscriptionError(f"Media file does not exist: {media_path}")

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
            message = completed.stderr or completed.stdout or "ffmpeg failed"
            raise TranscriptionError(message[:500])
        return audio_path

    def quality_status(self, text: str, duration_sec: int | float = 0) -> str:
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

    def transcribe_media(
        self,
        media_path: Path,
        output_dir: Path,
        language: str = "zh",
    ) -> tuple[TranscriptionResult, Path]:
        audio_path = self.extract_audio(media_path, output_dir)
        result = self.get_provider().transcribe(audio_path, language=language)
        self.persist_transcript(output_dir, result)
        return result, audio_path

    def test_connection(self) -> dict:
        provider = self.get_provider()
        return {"success": True, "provider": provider.provider_id, "model": provider.model}


transcription_service = TranscriptionService()
