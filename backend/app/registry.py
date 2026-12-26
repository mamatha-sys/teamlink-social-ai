"""Chooses each adapter from configuration. A real adapter is added here in its milestone."""

from collections.abc import Callable
from typing import cast

from app.core.config import Settings, get_settings
from app.platforms.base import SocialPlatformAdapter
from app.platforms.mock import MockPlatform
from app.providers.anthropic import AnthropicLLM
from app.providers.base import ImageProvider, LLMProvider, StockProvider, TTSProvider
from app.providers.gemini import GeminiLLM
from app.providers.mock import MockImage, MockLLM, MockStock, MockTTS

FACTORIES: dict[str, dict[str, Callable[[], object]]] = {
    "llm": {"mock": MockLLM, "anthropic": AnthropicLLM},
    "review_llm": {"mock": MockLLM, "gemini": GeminiLLM},
    "image": {"mock": MockImage},
    "tts": {"mock": MockTTS},
    "stock": {"mock": MockStock},
    "youtube": {"mock": lambda: MockPlatform("youtube")},
    "instagram": {"mock": lambda: MockPlatform("instagram")},
    "facebook": {"mock": lambda: MockPlatform("facebook")},
}


def configured(settings: Settings | None = None) -> dict[str, str]:
    s = settings or get_settings()
    return {
        "llm": s.llm_provider,
        "review_llm": s.review_llm_provider,
        "image": s.image_provider,
        "tts": s.tts_provider,
        "stock": s.stock_provider,
        "youtube": s.youtube_adapter,
        "instagram": s.instagram_adapter,
        "facebook": s.facebook_adapter,
    }


def check_configuration(settings: Settings | None = None) -> None:
    """Fail at startup on an unknown name, instead of quietly falling back to a mock."""
    for slot, name in configured(settings).items():
        if name not in FACTORIES[slot]:
            known = ", ".join(sorted(FACTORIES[slot]))
            raise RuntimeError(f"Unknown {slot} adapter '{name}'. Available: {known}")
    s = settings or get_settings()
    if s.llm_provider == "anthropic" and not s.anthropic_api_key.get_secret_value():
        raise RuntimeError("LLM_PROVIDER=anthropic needs ANTHROPIC_API_KEY")
    if s.review_llm_provider == "gemini" and not s.gemini_api_key.get_secret_value():
        raise RuntimeError("REVIEW_LLM_PROVIDER=gemini needs GEMINI_API_KEY")


def _build(slot: str) -> object:
    return FACTORIES[slot][configured()[slot]]()


def get_llm() -> LLMProvider:
    return cast(LLMProvider, _build("llm"))


def get_review_llm() -> LLMProvider:
    return cast(LLMProvider, _build("review_llm"))


def get_image() -> ImageProvider:
    return cast(ImageProvider, _build("image"))


def get_tts() -> TTSProvider:
    return cast(TTSProvider, _build("tts"))


def get_stock() -> StockProvider:
    return cast(StockProvider, _build("stock"))


def get_platform(platform: str) -> SocialPlatformAdapter:
    if platform not in ("youtube", "instagram", "facebook"):
        raise ValueError(f"unsupported platform: {platform}")
    return cast(SocialPlatformAdapter, _build(platform))
