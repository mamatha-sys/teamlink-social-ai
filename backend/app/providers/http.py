"""What the plain HTTP adapters share: how a failed request is reported."""

from decimal import Decimal

import httpx2

from app.providers.base import ErrorKind, ProviderError


def unreachable(
    who: str, exc: httpx2.HTTPError, *, cost_usd: Decimal | None, model: str | None = None
) -> ProviderError:
    never_sent = isinstance(exc, httpx2.ConnectError | httpx2.ConnectTimeout)
    return ProviderError(
        ErrorKind.TRANSIENT,
        f"Could not reach {who}",
        cost_usd=Decimal(0) if never_sent else cost_usd,
        model=model,
    )


def refused(who: str, response: httpx2.Response, *, model: str | None = None) -> ProviderError:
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
        kind, f"{who} returned an error ({status})", model=model, retry_after=retry_after
    )
