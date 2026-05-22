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
            raise TranscriptionError("ASR API key is missing")
        if not audio_path.exists():
            raise TranscriptionError(f"Audio file does not exist: {audio_path}")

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
            raise TranscriptionError("ASR request timed out") from exc
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:300]
            raise TranscriptionError(
                f"ASR API returned HTTP {exc.response.status_code}: {detail}"
            ) from exc
        except TranscriptionError:
            raise
        except Exception as exc:
            raise TranscriptionError(f"ASR request failed: {exc}") from exc
