"""Chooses each adapter from configuration. A real adapter is added here in its milestone."""

from collections.abc import Callable
from typing import cast

from pydantic import SecretStr

from app.core.config import Settings, get_settings
from app.media.storage import LocalStorage, S3Storage, Storage
from app.platforms.base import PLATFORMS, SocialPlatformAdapter
from app.platforms.google import YouTube
from app.platforms.meta import Facebook, Instagram
from app.platforms.mock import MockPlatform
from app.providers.anthropic import AnthropicLLM
from app.providers.base import ImageProvider, LLMProvider, StockProvider, TTSProvider
from app.providers.bfl import BflImage
from app.providers.gemini import GeminiLLM
from app.providers.mock import MockImage, MockLLM, MockStock, MockTTS
from app.providers.pexels import PexelsStock
from app.providers.sarvam import SarvamTTS

FACTORIES: dict[str, dict[str, Callable[[], object]]] = {
    "llm": {"mock": MockLLM, "anthropic": AnthropicLLM},
    "review_llm": {"mock": MockLLM, "gemini": GeminiLLM},
    "image": {"mock": MockImage, "bfl": BflImage},
    "tts": {"mock": MockTTS, "sarvam": SarvamTTS},
    "stock": {"mock": MockStock, "pexels": PexelsStock},
    "storage": {"local": LocalStorage, "s3": S3Storage},
    "youtube": {"mock": lambda: MockPlatform("youtube"), "google": YouTube},
    "instagram": {"mock": lambda: MockPlatform("instagram"), "meta": Instagram},
    "facebook": {"mock": lambda: MockPlatform("facebook"), "meta": Facebook},
}


# What each real adapter needs before it can work.
NEEDS = [
    ("llm", "anthropic", "anthropic_api_key"),
    ("review_llm", "gemini", "gemini_api_key"),
    ("image", "bfl", "bfl_api_key"),
    ("tts", "sarvam", "sarvam_api_key"),
    ("stock", "pexels", "pexels_api_key"),
    ("storage", "s3", "s3_endpoint_url", "s3_bucket", "s3_access_key_id", "s3_secret_access_key"),
    ("youtube", "google", "google_client_id", "google_client_secret"),
    ("instagram", "meta", "meta_app_id", "meta_app_secret"),
    ("facebook", "meta", "meta_app_id", "meta_app_secret"),
]


def configured(settings: Settings | None = None) -> dict[str, str]:
    s = settings or get_settings()
    return {
        "llm": s.llm_provider,
        "review_llm": s.review_llm_provider,
        "image": s.image_provider,
        "tts": s.tts_provider,
        "stock": s.stock_provider,
        "storage": s.storage_provider,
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
    chosen = configured(s)
    for slot, name, *needed in NEEDS:
        if chosen[slot] == name:
            for setting in needed:
                value = getattr(s, setting)
                if not (value.get_secret_value() if isinstance(value, SecretStr) else value):
                    raise RuntimeError(f"{setting.upper()} is empty, but {slot} is set to '{name}'")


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


def get_storage() -> Storage:
    return cast(Storage, _build("storage"))


def get_platform(platform: str) -> SocialPlatformAdapter:
    if platform not in PLATFORMS:
        raise ValueError(f"unsupported platform: {platform}")
    return cast(SocialPlatformAdapter, _build(platform))


def platform_for(platform: str, *, account_is_mock: bool) -> SocialPlatformAdapter | None:
    """A test account always gets the mock. A real account never does: None means that the real
    connection is switched off in the configuration."""
    if account_is_mock:
        return MockPlatform(platform)
    adapter = get_platform(platform)
    return None if adapter.is_mock else adapter
