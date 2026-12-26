"""Stand-ins used until real keys exist. They cost nothing and mark every result is_mock."""

import io
import struct
import wave
import zlib
from decimal import Decimal
from typing import Any

from app.providers.base import (
    ImageRequest,
    LLMRequest,
    LLMResult,
    MediaResult,
    StockClip,
    TTSRequest,
)

FREE = Decimal(0)


def _example(schema: dict[str, Any]) -> Any:
    """The smallest value that fits a JSON Schema."""
    if "enum" in schema:
        return schema["enum"][0]
    match schema.get("type"):
        case "object":
            return {name: _example(sub) for name, sub in schema.get("properties", {}).items()}
        case "array":
            return [_example(schema["items"])] if "items" in schema else []
        case "integer" | "number":
            return schema.get("minimum", 1)
        case "boolean":
            return False
        case _:
            return "[MOCK] sample text"


def _solid_png(width: int, height: int) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        crc = zlib.crc32(kind + body)
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", crc)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    rows = (b"\x00" + b"\x8a\x97\xa8" * width) * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


class MockLLM:
    key = "mock"
    is_mock = True

    def worst_case_cost_usd(self, request: LLMRequest) -> Decimal:
        return FREE

    async def complete(self, request: LLMRequest) -> LLMResult:
        return LLMResult(
            provider="mock",
            model="mock-llm",
            cost_usd=FREE,
            units={"input_tokens": 0, "output_tokens": 0},
            is_mock=True,
            output=request.sample() if request.sample else _example(request.output_schema),
        )


class MockImage:
    key = "mock"
    is_mock = True

    def worst_case_cost_usd(self, request: ImageRequest) -> Decimal:
        return FREE

    async def generate(self, request: ImageRequest) -> MediaResult:
        return MediaResult(
            provider="mock",
            model="mock-image",
            cost_usd=FREE,
            units={"images": 1},
            is_mock=True,
            data=_solid_png(request.width, request.height),
            mime_type="image/png",
        )


class MockTTS:
    """Silence of about the length a Telugu voice would need (14.5 characters a second)."""

    key = "mock"
    is_mock = True
    RATE = 24_000

    def worst_case_cost_usd(self, request: TTSRequest) -> Decimal:
        return FREE

    async def synthesize(self, request: TTSRequest) -> MediaResult:
        seconds = max(0.5, len(request.text) / 14.5 / request.pace)
        frames = int(seconds * self.RATE)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(self.RATE)
            audio.writeframes(b"\x00\x00" * frames)
        return MediaResult(
            provider="mock",
            model="mock-tts",
            cost_usd=FREE,
            units={"characters": len(request.text)},
            is_mock=True,
            data=buffer.getvalue(),
            mime_type="audio/wav",
            duration_ms=frames * 1000 // self.RATE,
        )


class MockStock:
    """Finds nothing, so every scene gets a sample picture instead."""

    key = "mock"
    is_mock = True

    async def search_videos(self, query: str) -> list[StockClip]:
        return []

    async def download(self, clip: StockClip) -> bytes:
        raise NotImplementedError
