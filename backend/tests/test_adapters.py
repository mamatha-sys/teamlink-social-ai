import pytest
from pydantic import ValidationError

from app import registry
from app.core.config import Settings, get_settings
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


def test_a_real_account_never_uses_a_mock() -> None:
    assert registry.platform_for("instagram", account_is_mock=False) is None
    assert registry.platform_for("instagram", account_is_mock=True).is_mock


def test_the_token_key_must_be_a_real_key() -> None:
    for bad in ("", "short", "x" * 44):
        with pytest.raises(ValidationError, match="TOKEN_KEY"):
            Settings(**(get_settings().model_dump() | {"token_key": bad}))
