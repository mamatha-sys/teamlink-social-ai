"""What the real platform adapters share."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2

from app.platforms.base import PlatformError, Trouble

TIMEOUT = httpx2.Timeout(300, connect=15)


@asynccontextmanager
async def client_for(given: httpx2.AsyncClient | None) -> AsyncIterator[httpx2.AsyncClient]:
    if given is not None:
        yield given
    else:
        async with httpx2.AsyncClient(timeout=TIMEOUT) as http:
            yield http


async def call(
    given: httpx2.AsyncClient | None, method: str, url: str, **options: Any
) -> httpx2.Response:
    try:
        async with client_for(given) as http:
            return await http.request(method, url, **options)
    except httpx2.HTTPError as exc:
        # The text of the error can contain the address, so it is not repeated.
        raise PlatformError(Trouble.RETRY, "UNREACHABLE", type(exc).__name__) from None


def body(answer: httpx2.Response) -> dict[str, Any]:
    try:
        found = answer.json()
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}
