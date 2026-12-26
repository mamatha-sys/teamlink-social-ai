"""Claude, through the official SDK."""

import json
from decimal import Decimal

import anthropic
import httpx2
from anthropic.types import Message, Usage

from app.core.config import get_settings
from app.providers.base import ErrorKind, LLMRequest, LLMResult, ProviderError

MILLION = Decimal(1_000_000)
# Dollars per million tokens: input, output. An unlisted model is refused, because its cost
# could not be recorded. https://platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-sonnet-5-6": (Decimal(2), Decimal(10)),
    "claude-opus-5-6": (Decimal(4), Decimal(20)),
}
CACHE_WRITE = Decimal("1.25")


def _cost(model: str, usage: Usage) -> Decimal:
    price_in, price_out = PRICES[model]
    # Cache reads are cheaper than this. We do not ask for caching, so none are expected.
    tokens_in = usage.input_tokens + (usage.cache_read_input_tokens or 0)
    written = (usage.cache_creation_input_tokens or 0) * CACHE_WRITE
    return ((tokens_in + written) * price_in + usage.output_tokens * price_out) / MILLION


class AnthropicLLM:
    key = "anthropic"
    is_mock = False

    def __init__(self, http_client: httpx2.AsyncClient | None = None) -> None:
        settings = get_settings()
        self._models = {
            "strong": settings.llm_model_strong,
            "escalation": settings.llm_model_escalation,
        }
        for model in self._models.values():
            if model not in PRICES:
                raise RuntimeError(f"No price is known for the model '{model}'")
        # No retries inside the SDK: every attempt must pass the budget check and be recorded.
        self._client = anthropic.AsyncAnthropic(
            api_key=settings.anthropic_api_key.get_secret_value(),
            max_retries=0,
            timeout=600,
            http_client=http_client,
        )

    def worst_case_cost_usd(self, request: LLMRequest) -> Decimal:
        price_in, price_out = PRICES[self._models[request.tier]]
        # A token is at least one byte, so the byte count can only be too high.
        sent = request.system + request.prompt + json.dumps(request.output_schema)
        tokens_in = len(sent.encode()) + 2_000
        return (tokens_in * price_in + request.max_output_tokens * price_out) / MILLION

    async def complete(self, request: LLMRequest) -> LLMResult:
        model = self._models[request.tier]
        try:
            async with self._client.messages.stream(
                model=model,
                max_tokens=request.max_output_tokens,
                system=request.system,
                messages=[{"role": "user", "content": request.prompt}],
                output_config={
                    "effort": "medium",
                    "format": {
                        "type": "json_schema",
                        "schema": anthropic.transform_schema(request.output_schema),
                    },
                },
            ) as stream:
                message = await stream.get_final_message()
        except anthropic.APIStatusError as exc:
            raise _status_error(exc, model) from exc
        except anthropic.APIConnectionError as exc:
            never_sent = isinstance(exc.__cause__, httpx2.ConnectError | httpx2.ConnectTimeout)
            raise ProviderError(
                ErrorKind.TRANSIENT,
                "Could not reach Claude",
                cost_usd=Decimal(0) if never_sent else None,
                model=model,
            ) from exc
        except (httpx2.HTTPError, anthropic.APIError) as exc:  # the answer broke off part-way
            raise ProviderError(
                ErrorKind.TRANSIENT, "Claude's answer broke off", cost_usd=None, model=model
            ) from exc
        return _result(message, model)


def _status_error(exc: anthropic.APIStatusError, model: str) -> ProviderError:
    retry_after: float | None = None
    if exc.status_code == 429:
        kind = ErrorKind.RATE_LIMIT
        try:
            retry_after = float(exc.response.headers.get("retry-after", ""))
        except ValueError:
            retry_after = None
    elif exc.status_code in (408, 409) or exc.status_code >= 500:
        kind = ErrorKind.TRANSIENT
    else:
        kind = ErrorKind.PERMANENT
    # An error that arrives inside a started stream has status 200, and may have been billed.
    cost = None if exc.status_code < 400 else Decimal(0)
    if cost is None:
        kind = ErrorKind.TRANSIENT
    return ProviderError(
        kind,
        f"Claude returned an error ({exc.status_code})",
        cost_usd=cost,
        model=model,
        retry_after=retry_after,
    )


def _result(message: Message, model: str) -> LLMResult:
    cost = _cost(model, message.usage)
    units: dict[str, float] = {
        "input_tokens": message.usage.input_tokens,
        "output_tokens": message.usage.output_tokens,
    }

    def failure(kind: ErrorKind, text: str) -> ProviderError:
        return ProviderError(kind, text, cost_usd=cost, model=model, units=units)

    # A refusal goes to a person. It is never sent again in other words (Section 4.5).
    if message.stop_reason == "refusal":
        raise failure(ErrorKind.POLICY, "Claude declined this request")
    if message.stop_reason != "end_turn":
        raise failure(ErrorKind.VALIDATION, f"The answer was incomplete ({message.stop_reason})")
    texts = [block.text for block in message.content if block.type == "text"]
    try:
        output = json.loads(texts[-1])
    except (IndexError, ValueError) as exc:
        raise failure(ErrorKind.VALIDATION, "The answer was not valid JSON") from exc
    return LLMResult(provider="anthropic", model=model, cost_usd=cost, units=units, output=output)
