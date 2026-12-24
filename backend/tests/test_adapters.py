import pytest
from pydantic import ValidationError

from app import registry
from app.core.config import Settings, get_settings
from app.platforms.base import PostDraft
from app.providers.base import ImageRequest, LLMRequest, TTSRequest


def test_unknown_adapter_stops_startup() -> None:
    settings = get_settings().model_copy(update={"youtube_adapter": "yutube"})
    with pytest.raises(RuntimeError, match="Unknown youtube adapter"):
        registry.check_configuration(settings)


def test_production_needs_https() -> None:
    values = get_settings().model_dump() | {"app_env": "production"}
    with pytest.raises(ValidationError, match="https"):
        Settings(**values)


async def test_mock_providers_say_they_are_mocks_and_cost_nothing() -> None:
    schema = {"type": "object", "properties": {"hook": {"type": "string"}}}
    llm = await registry.get_llm().complete(LLMRequest("", "", schema))
    image = await registry.get_image().generate(ImageRequest("", 1080, 1350))
    voice = await registry.get_tts().synthesize(TTSRequest("నమస్తే " * 20, "te", "any"))
    assert "MOCK" in llm.output["hook"]
    assert image.data.startswith(b"\x89PNG")
    assert voice.duration_ms and voice.duration_ms > 5000
    for result in (llm, image, voice):
        assert result.is_mock and result.cost_usd == 0


async def test_mock_publish_retry_returns_the_same_post() -> None:
    post = PostDraft("image", "", "caption", [], [], contains_synthetic_media=True)
    platform = registry.get_platform("instagram")
    first = await platform.publish("acct", post, "key-1")
    again = await platform.publish("acct", post, "key-1")
    other = await platform.publish("acct", post, "key-2")
    assert first == again != other
    assert first.is_mock and first.url is None
