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
