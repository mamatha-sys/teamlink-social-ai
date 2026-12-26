"""Interfaces for AI and media providers. Product code uses only these, never a vendor SDK."""

from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal, Protocol


class ErrorKind(StrEnum):
    """Section 4.5. The kind decides whether a call is tried again."""

    TRANSIENT = "TRANSIENT"
    RATE_LIMIT = "RATE_LIMIT"
    VALIDATION = "VALIDATION"
    POLICY = "POLICY"
    PERMANENT = "PERMANENT"


class ProviderError(Exception):
    def __init__(
        self,
        kind: ErrorKind,
        message: str,
        *,
        cost_usd: Decimal | None = Decimal(0),
        model: str | None = None,
        units: dict[str, float] | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.kind = kind
        self.cost_usd = cost_usd  # None: the provider may have charged us, amount unknown
        self.model = model
        self.units = units or {}
        self.retry_after = retry_after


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
    tier: Literal["strong", "escalation"] = "strong"
    sample: Callable[[], dict[str, Any]] | None = None  # what the mock returns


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
    language: Literal["te", "en"]
    voice: Literal["female", "male"]
    pace: float = 1.0


@dataclass(frozen=True)
class StockClip:
    source: str
    source_id: str
    page_url: str
    download_url: str
    author: str
    licence: str
    width: int
    height: int
    duration_ms: int


class LLMProvider(Protocol):
    key: str
    is_mock: bool

    def worst_case_cost_usd(self, request: LLMRequest) -> Decimal:
        """The most this call can cost. Reserved against the budget before the call."""
        ...

    async def complete(self, request: LLMRequest) -> LLMResult: ...


class ImageProvider(Protocol):
    key: str
    is_mock: bool

    def worst_case_cost_usd(self, request: ImageRequest) -> Decimal: ...

    async def generate(self, request: ImageRequest) -> MediaResult: ...


class TTSProvider(Protocol):
    key: str
    is_mock: bool

    def worst_case_cost_usd(self, request: TTSRequest) -> Decimal: ...

    async def synthesize(self, request: TTSRequest) -> MediaResult: ...


class StockProvider(Protocol):
    """Free of charge. Clips are upright and at least 1080 x 1920."""

    key: str
    is_mock: bool

    async def search_videos(self, query: str) -> list[StockClip]: ...

    async def download(self, clip: StockClip) -> bytes: ...
