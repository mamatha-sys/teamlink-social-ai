"""Gemini, the reviewer. It is a different company's model from the writer on purpose.

Uses generateContent, which Google still fully supports. The newer Interactions API stores
requests by default, and its documentation does not say how it reports a blocked request.
"""

import json
from decimal import Decimal
from typing import Any

import httpx2

from app.core.config import get_settings
from app.providers.base import ErrorKind, LLMRequest, LLMResult, ProviderError

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MILLION = Decimal(1_000_000)
# Dollars per million tokens: input, output (thinking counts as output). These are the prices
# from 1 January 2027; until then Google charges half. https://ai.google.dev/gemini-api/docs/pricing
PRICES = {"gemini-3.8-flash": (Decimal("1.50"), Decimal("7.50"))}
# Users report answers of up to twice maxOutputTokens, so twice as much is reserved.
OVERSHOOT = 2
BLOCKED = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "ESCALATION"}


class GeminiLLM:
    key = "gemini"
    is_mock = False

    def __init__(self, http_client: httpx2.AsyncClient | None = None) -> None:
        settings = get_settings()
        self._model = settings.review_llm_model
        if self._model not in PRICES:
            raise RuntimeError(f"No price is known for the model '{self._model}'")
        self._key = settings.gemini_api_key.get_secret_value()
        self._http = http_client

    def worst_case_cost_usd(self, request: LLMRequest) -> Decimal:
        price_in, price_out = PRICES[self._model]
        sent = request.system + request.prompt + json.dumps(request.output_schema)
        tokens_in = len(sent.encode()) + 2_000
        tokens_out = request.max_output_tokens * OVERSHOOT
        return (tokens_in * price_in + tokens_out * price_out) / MILLION

    async def complete(self, request: LLMRequest) -> LLMResult:
        body = {
            "systemInstruction": {"parts": [{"text": request.system}]},
            "contents": [{"role": "user", "parts": [{"text": request.prompt}]}],
            "generationConfig": {
                "maxOutputTokens": request.max_output_tokens,
                "responseFormat": {
                    "text": {"mimeType": "APPLICATION_JSON", "schema": request.output_schema}
                },
            },
        }
        if self._http is not None:
            return await self._send(self._http, body)
        async with httpx2.AsyncClient(timeout=600) as http:
            return await self._send(http, body)

    async def _send(self, http: httpx2.AsyncClient, body: dict[str, Any]) -> LLMResult:
        try:
            response = await http.post(
                URL.format(model=self._model), json=body, headers={"x-goog-api-key": self._key}
            )
        except httpx2.HTTPError as exc:
            never_sent = isinstance(exc, httpx2.ConnectError | httpx2.ConnectTimeout)
            raise ProviderError(
                ErrorKind.TRANSIENT,
                "Could not reach Gemini",
                cost_usd=Decimal(0) if never_sent else None,
                model=self._model,
            ) from exc
        if response.status_code != 200:
            raise self._status_error(response)
        try:
            answer = response.json()
        except ValueError as exc:
            raise ProviderError(
                ErrorKind.TRANSIENT, "Gemini's answer broke off", cost_usd=None, model=self._model
            ) from exc
        return self._result(answer)

    def _status_error(self, response: httpx2.Response) -> ProviderError:
        status = response.status_code
        retry_after: float | None = None
        if status == 429:
            kind = ErrorKind.RATE_LIMIT
            try:
                retry_after = float(response.headers.get("retry-after", ""))
            except ValueError:
                retry_after = None
        elif status == 408 or status >= 500:
            kind = ErrorKind.TRANSIENT
        else:
            kind = ErrorKind.PERMANENT
        return ProviderError(
            kind,
            f"Gemini returned an error ({status})",
            model=self._model,
            retry_after=retry_after,
        )

    def _result(self, answer: dict[str, Any]) -> LLMResult:
        usage = answer.get("usageMetadata")
        cost: Decimal | None = None
        units: dict[str, float] = {}
        if usage:
            tokens_in = usage.get("promptTokenCount", 0)
            tokens_out = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
            price_in, price_out = PRICES[self._model]
            cost = (tokens_in * price_in + tokens_out * price_out) / MILLION
            units = {"input_tokens": tokens_in, "output_tokens": tokens_out}

        def failure(kind: ErrorKind, text: str) -> ProviderError:
            return ProviderError(kind, text, cost_usd=cost, model=self._model, units=units)

        candidate = next(iter(answer.get("candidates") or []), None)
        reason = candidate.get("finishReason") if candidate else None
        if candidate is None or reason in BLOCKED:
            raise failure(ErrorKind.POLICY, f"Gemini declined this request ({reason or 'blocked'})")
        if reason != "STOP":
            raise failure(ErrorKind.VALIDATION, f"The answer was incomplete ({reason})")
        parts = candidate.get("content", {}).get("parts", [])
        written = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        try:
            output = json.loads(written)
        except ValueError as exc:
            raise failure(ErrorKind.VALIDATION, "The answer was not valid JSON") from exc
        if cost is None:
            raise failure(ErrorKind.TRANSIENT, "Gemini did not say what the answer cost")
        return LLMResult(
            provider=self.key, model=self._model, cost_usd=cost, units=units, output=output
        )
