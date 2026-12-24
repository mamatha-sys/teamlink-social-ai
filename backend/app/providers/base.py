"""Interfaces for AI and media providers. Product code uses only these, never a vendor SDK."""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Protocol


@dataclass(frozen=True)
class ProviderResult:
    provider: str
    model: str
    cost_usd: Decimal  # every call reports its cost, including zero
    units: dict[str, float] = field(default_factory=dict)
    is_mock: bool = False


@dataclass(frozen=True)
class LLMRequest:
    system: str
    prompt: str
    output_schema: dict[str, Any]  # JSON Schema; every call returns structured output
    max_output_tokens: int = 16_000


@dataclass(frozen=True)
class LLMResult(ProviderResult):
    output: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ImageRequest:
    prompt: str  # backgrounds only: text is drawn later with a real font
    width: int
    height: int


@dataclass(frozen=True)
class MediaResult(ProviderResult):
    data: bytes = b""
    mime_type: str = ""
    duration_ms: int | None = None


@dataclass(frozen=True)
class TTSRequest:
    text: str
    language: str
    voice: str
    pace: float = 1.0


@dataclass(frozen=True)
class StockClip:
    source: str
    source_id: str
    page_url: str
    download_url: str
    licence: str
    width: int
    height: int
    duration_ms: int


class LLMProvider(Protocol):
    async def complete(self, request: LLMRequest) -> LLMResult: ...


class ImageProvider(Protocol):
    async def generate(self, request: ImageRequest) -> MediaResult: ...


class TTSProvider(Protocol):
    async def synthesize(self, request: TTSRequest) -> MediaResult: ...


class StockProvider(Protocol):
    async def search_videos(self, query: str, *, portrait: bool) -> list[StockClip]: ...
