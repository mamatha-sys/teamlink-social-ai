"""FLUX.2 [pro] by Black Forest Labs. It makes backgrounds only; words are drawn by our own
templates. https://docs.bfl.ai, checked 26 Dec 2026."""

import asyncio
from decimal import Decimal
from math import ceil
from typing import Any
from urllib.parse import urlsplit

import httpx2

from app.core.config import get_settings
from app.providers.base import ErrorKind, ImageRequest, MediaResult, ProviderError
from app.providers.http import refused, unreachable

URL = "https://api.bfl.ai/v1/flux-2-pro"
MODEL = "flux-2-pro"
FIRST_MEGAPIXEL = Decimal("0.03")
NEXT_MEGAPIXEL = Decimal("0.015")
CREDIT = Decimal("0.01")
POLL_SECONDS = 1.5
WAIT_SECONDS = 180
MODERATED = {"Request Moderated", "Content Moderated"}


def _ours(url: str) -> bool:
    """The key is sent to the polling address, so it must belong to BFL."""
    parts = urlsplit(url)
    return parts.scheme == "https" and (parts.hostname or "").endswith(".bfl.ai")


class BflImage:
    key = "bfl"
    is_mock = False

    def __init__(
        self, http_client: httpx2.AsyncClient | None = None, poll_seconds: float = POLL_SECONDS
    ) -> None:
        self._headers = {"x-key": get_settings().bfl_api_key.get_secret_value()}
        self._http = http_client
        self._poll = poll_seconds

    def worst_case_cost_usd(self, request: ImageRequest) -> Decimal:
        megapixels = ceil(request.width * request.height / 1_000_000)
        return FIRST_MEGAPIXEL + NEXT_MEGAPIXEL * (megapixels - 1)

    async def generate(self, request: ImageRequest) -> MediaResult:
        if self._http is not None:
            return await self._make(self._http, request)
        async with httpx2.AsyncClient(timeout=60) as http:
            return await self._make(http, request)

    async def _make(self, http: httpx2.AsyncClient, request: ImageRequest) -> MediaResult:
        body = {
            "prompt": request.prompt,
            "width": request.width,
            "height": request.height,
            "output_format": "jpeg",
        }
        try:
            sent = await http.post(URL, json=body, headers=self._headers)
        except httpx2.HTTPError as exc:
            raise unreachable("the image service", exc, cost_usd=None, model=MODEL) from exc
        if sent.status_code != 200:
            raise refused("The image service", sent, model=MODEL)
        order = sent.json()
        cost = (
            Decimal(str(order["cost"])) * CREDIT
            if order.get("cost") is not None
            else self.worst_case_cost_usd(request)
        )
        try:
            sample = await self._wait(http, order["polling_url"], cost)
            # The link works for ten minutes and needs no key.
            picture = await http.get(sample)
        except httpx2.HTTPError as exc:
            raise ProviderError(
                ErrorKind.TRANSIENT, "The picture could not be fetched", cost_usd=cost, model=MODEL
            ) from exc
        if picture.status_code != 200 or not picture.content:
            raise ProviderError(
                ErrorKind.TRANSIENT, "The picture could not be fetched", cost_usd=cost, model=MODEL
            )
        return MediaResult(
            provider=self.key,
            model=MODEL,
            cost_usd=cost,
            units={"images": 1},
            data=picture.content,
            mime_type="image/jpeg",
        )

    async def _wait(self, http: httpx2.AsyncClient, polling_url: str, cost: Decimal) -> str:
        def failure(kind: ErrorKind, text: str) -> ProviderError:
            return ProviderError(kind, text, cost_usd=cost, model=MODEL)

        if not _ours(polling_url):
            raise failure(ErrorKind.PERMANENT, "The image service gave an unknown address")
        for _ in range(int(WAIT_SECONDS / POLL_SECONDS)):
            await asyncio.sleep(self._poll)
            answer = await http.get(polling_url, headers=self._headers)
            if answer.status_code == 429 or answer.status_code >= 500:
                continue
            if answer.status_code != 200:
                raise failure(ErrorKind.PERMANENT, f"The image was lost ({answer.status_code})")
            found: dict[str, Any] = answer.json()
            status = found.get("status")
            if status == "Ready":
                return str(found["result"]["sample"])
            if status in MODERATED:
                raise failure(ErrorKind.POLICY, "The image service declined this picture")
            if status in ("Error", "Task not found"):
                raise failure(ErrorKind.TRANSIENT, "The image service failed")
        raise failure(ErrorKind.TRANSIENT, "The image service took too long")
