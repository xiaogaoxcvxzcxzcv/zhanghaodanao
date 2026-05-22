from pathlib import Path

import httpx

from engines.transcription.base import TranscriptionError, TranscriptionResult
from engines.transcription.openai_compatible import OpenAICompatibleTranscriptionProvider
from engines.transcription.service import TranscriptionService


class FakeProvider:
    provider_id = "fake"
    model = "fake-model"

    def transcribe(self, audio_path: Path, language: str = "zh") -> TranscriptionResult:
        return TranscriptionResult(
            text="This is a complete transcript with enough useful spoken content.",
            segments=[{"start": 0, "end": 1, "text": "This is a complete transcript."}],
            duration_sec=1.0,
            provider="fake",
            model="fake-model",
            raw={"ok": True},
        )


def test_transcription_result_detects_low_quality():
    service = TranscriptionService(provider=FakeProvider(), ffmpeg_path="ffmpeg")
    assert service.quality_status("too short") == "low_quality"
    assert service.quality_status("short transcript", duration_sec=90) == "low_quality"
    assert service.quality_status("This transcript is long enough to be used as real source text.") == "done"


def test_persist_transcript_writes_text_and_json(tmp_path: Path):
    service = TranscriptionService(provider=FakeProvider(), ffmpeg_path="ffmpeg")
    result = FakeProvider().transcribe(tmp_path / "audio.mp3")

    service.persist_transcript(tmp_path, result)

    assert (tmp_path / "transcript.txt").read_text(encoding="utf-8") == result.text
    saved = (tmp_path / "transcript.json").read_text(encoding="utf-8")
    assert "fake-model" in saved
    assert "complete transcript" in saved


def test_transcribe_media_extracts_audio_then_persists(tmp_path: Path, monkeypatch):
    media = tmp_path / "video.mp4"
    media.write_bytes(b"fake video")
    audio = tmp_path / "out" / "audio.mp3"
    service = TranscriptionService(provider=FakeProvider(), ffmpeg_path="ffmpeg")

    def fake_extract_audio(media_path: Path, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        audio.write_bytes(b"fake audio")
        return audio

    monkeypatch.setattr(service, "extract_audio", fake_extract_audio)

    result, audio_path = service.transcribe_media(media, tmp_path / "out")

    assert audio_path == audio
    assert result.provider == "fake"
    assert (tmp_path / "out" / "transcript.txt").exists()


def test_openai_compatible_provider_parses_verbose_json(tmp_path: Path, monkeypatch):
    audio = tmp_path / "audio.mp3"
    audio.write_bytes(b"fake audio")

    class FakeResponse:
        status_code = 200
        text = '{"text":"hello"}'

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "text": " hello world ",
                "segments": [{"start": 0, "end": 1, "text": "hello world"}],
                "duration": 1.5,
            }

    def fake_post(url, headers, data, files, timeout):
        assert url == "https://api.example.com/v1/audio/transcriptions"
        assert headers["Authorization"] == "Bearer sk-test"
        assert data["model"] == "whisper-1"
        assert data["language"] == "zh"
        assert files["file"][0] == "audio.mp3"
        assert timeout == 300
        return FakeResponse()

    monkeypatch.setattr(httpx, "post", fake_post)
    provider = OpenAICompatibleTranscriptionProvider(
        api_key="sk-test",
        base_url="https://api.example.com/v1/",
        model="whisper-1",
    )

    result = provider.transcribe(audio, language="zh")

    assert result.text == "hello world"
    assert result.duration_sec == 1.5
    assert result.provider == "openai_compatible"
    assert result.model == "whisper-1"


def test_openai_compatible_provider_requires_api_key(tmp_path: Path):
    audio = tmp_path / "audio.mp3"
    audio.write_bytes(b"fake audio")
    provider = OpenAICompatibleTranscriptionProvider(api_key="", base_url="https://api.example.com/v1", model="m")

    try:
        provider.transcribe(audio)
    except TranscriptionError as exc:
        assert "API key" in str(exc)
    else:
        raise AssertionError("provider should reject an empty API key")
