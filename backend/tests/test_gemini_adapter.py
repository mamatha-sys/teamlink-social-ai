"""The Gemini adapter against a pretend server. No key is needed and nothing is billed."""

import json
from decimal import Decimal
from typing import Any

import httpx2
import pytest

from app.agents.review import Review
from app.core.config import Settings
from app.providers.base import ErrorKind, LLMRequest, ProviderError
from app.providers.gemini import GeminiLLM
from app.registry import check_configuration

REQUEST = LLMRequest("system", "ప్రశ్న", Review.model_json_schema(), max_output_tokens=1000)
USAGE = {"promptTokenCount": 1000, "candidatesTokenCount": 100, "thoughtsTokenCount": 100}


def answer(text: str = "{}", reason: str = "STOP", **changes: Any) -> httpx2.Response:
    body = {
        "candidates": [{"finishReason": reason, "content": {"parts": [{"text": text}]}}],
        "usageMetadata": USAGE,
    }
    return httpx2.Response(200, json=body | changes)


def llm(reply: httpx2.Response | Exception, seen: list[httpx2.Request]) -> GeminiLLM:
    def handle(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        if isinstance(reply, Exception):
            raise reply
        return reply

    return GeminiLLM(httpx2.AsyncClient(transport=httpx2.MockTransport(handle)))


async def test_answer_and_cost() -> None:
    seen: list[httpx2.Request] = []
    adapter = llm(answer('{"a": "తెలుగు"}'), seen)
    result = await adapter.complete(REQUEST)
    assert result.output == {"a": "తెలుగు"} and not result.is_mock
    assert result.cost_usd == Decimal("0.003")  # 1000 x $1.5/M + 200 x $7.5/M, thinking included
    assert result.cost_usd < adapter.worst_case_cost_usd(REQUEST)
    config = json.loads(seen[0].content)["generationConfig"]
    assert config["responseFormat"]["text"]["mimeType"] == "APPLICATION_JSON"
    assert config["maxOutputTokens"] == 1000
    assert "key=" not in str(seen[0].url)  # a key in an address ends up in logs


@pytest.mark.parametrize(
    ("reply", "kind", "cost"),
    [
        (answer("", "SAFETY"), ErrorKind.POLICY, Decimal("0.003")),
        (answer(candidates=[]), ErrorKind.POLICY, Decimal("0.003")),
        (answer('{"a"', "MAX_TOKENS"), ErrorKind.VALIDATION, Decimal("0.003")),
        (answer("not json"), ErrorKind.VALIDATION, Decimal("0.003")),
        (answer(usageMetadata=None), ErrorKind.TRANSIENT, None),
        (httpx2.Response(400, json={}), ErrorKind.PERMANENT, Decimal(0)),
        (httpx2.Response(429, json={}), ErrorKind.RATE_LIMIT, Decimal(0)),
        (httpx2.Response(503, json={}), ErrorKind.TRANSIENT, Decimal(0)),
        (httpx2.ConnectError("offline"), ErrorKind.TRANSIENT, Decimal(0)),
        (httpx2.ReadTimeout("slow"), ErrorKind.TRANSIENT, None),
    ],
)
async def test_failures(
    reply: httpx2.Response | Exception, kind: ErrorKind, cost: Decimal | None
) -> None:
    seen: list[httpx2.Request] = []
    with pytest.raises(ProviderError) as failure:
        await llm(reply, seen).complete(REQUEST)
    assert (failure.value.kind, failure.value.cost_usd) == (kind, cost)
    assert len(seen) == 1


def test_the_reviewer_needs_its_key() -> None:
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        check_configuration(Settings(review_llm_provider="gemini"))
