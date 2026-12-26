"""The Claude adapter against a pretend server. No key is needed and nothing is billed."""

import json
from decimal import Decimal
from typing import Any

import httpx2
import pytest

from app.agents.brief import ParsedBrief
from app.providers.anthropic import AnthropicLLM
from app.providers.base import ErrorKind, LLMRequest, ProviderError

REQUEST = LLMRequest("system", "ప్రశ్న", ParsedBrief.model_json_schema(), max_output_tokens=1000)


def stream(text: str, stop_reason: str = "end_turn") -> str:
    usage = {"input_tokens": 1000, "output_tokens": 1}
    message = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-6",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": usage,
    }
    events: list[dict[str, Any]] = [
        {"type": "message_start", "message": message},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
        {"type": "content_block_stop", "index": 0},
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop_reason, "stop_sequence": None},
            "usage": {"output_tokens": 200},
        },
        {"type": "message_stop"},
    ]
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)


def llm(reply: httpx2.Response | Exception, seen: list[httpx2.Request]) -> AnthropicLLM:
    def handle(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        if isinstance(reply, Exception):
            raise reply
        return reply

    return AnthropicLLM(httpx2.AsyncClient(transport=httpx2.MockTransport(handle)))


def sse(body: str) -> httpx2.Response:
    return httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=body)


async def test_answer_and_cost() -> None:
    seen: list[httpx2.Request] = []
    adapter = llm(sse(stream('{"a": "తెలుగు"}')), seen)
    result = await adapter.complete(REQUEST)
    assert result.output == {"a": "తెలుగు"} and not result.is_mock
    assert result.cost_usd == Decimal("0.004")  # 1000 x $2/M + 200 x $10/M
    assert result.cost_usd < adapter.worst_case_cost_usd(REQUEST)
    body = json.loads(seen[0].content)
    assert body["model"] == "claude-sonnet-5-6"
    assert body["output_config"]["format"]["schema"]["additionalProperties"] is False


@pytest.mark.parametrize(
    ("reply", "kind", "cost"),
    [
        (sse(stream("", "refusal")), ErrorKind.POLICY, Decimal("0.004")),
        (sse(stream('{"a"', "max_tokens")), ErrorKind.VALIDATION, Decimal("0.004")),
        (sse(stream("{}", "schema_enforcement_failed")), ErrorKind.VALIDATION, Decimal("0.004")),
        (httpx2.Response(401, json={}), ErrorKind.PERMANENT, Decimal(0)),
        (
            httpx2.Response(429, json={}, headers={"retry-after": "7"}),
            ErrorKind.RATE_LIMIT,
            Decimal(0),
        ),
        (httpx2.Response(529, json={}), ErrorKind.TRANSIENT, Decimal(0)),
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
    assert len(seen) == 1  # the SDK must not retry on its own
