"""Asks a service whether it accepts a key, with a request that costs nothing."""

import asyncio
from typing import Any, Literal

import httpx2

Answer = Literal["accepted", "rejected", "not_checked"]

# Sarvam has no free request for this. Google and Meta are checked when an account is connected.
REQUESTS: dict[str, tuple[str, str, str]] = {
    "claude": ("https://api.anthropic.com/v1/models", "x-api-key", "anthropic_api_key"),
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/models",
        "x-goog-api-key",
        "gemini_api_key",
    ),
    "flux": ("https://api.bfl.ai/v1/credits", "x-key", "bfl_api_key"),
    "pexels": (
        "https://api.pexels.com/videos/search?query=office&per_page=1",
        "Authorization",
        "pexels_api_key",
    ),
}


def _bucket_answers(values: dict[str, str]) -> Answer:
    import boto3
    from botocore.config import Config
    from botocore.exceptions import BotoCoreError, ClientError

    try:
        client: Any = boto3.client(
            "s3",
            endpoint_url=values["s3_endpoint_url"],
            aws_access_key_id=values["s3_access_key_id"],
            aws_secret_access_key=values["s3_secret_access_key"],
            region_name="auto",
            config=Config(connect_timeout=10, read_timeout=10, retries={"max_attempts": 1}),
        )
        client.head_bucket(Bucket=values["s3_bucket"])
    except ClientError:
        return "rejected"
    except (BotoCoreError, ValueError):
        return "not_checked"
    return "accepted"


async def check(
    service: str, values: dict[str, str], http: httpx2.AsyncClient | None = None
) -> Answer:
    if service == "r2":
        return await asyncio.to_thread(_bucket_answers, values)
    if service not in REQUESTS:
        return "not_checked"
    url, header, field = REQUESTS[service]
    headers = {header: values[field]}
    if service == "claude":
        headers["anthropic-version"] = "2023-06-01"
    try:
        if http is not None:
            answer = await http.get(url, headers=headers)
        else:
            async with httpx2.AsyncClient(timeout=15) as client:
                answer = await client.get(url, headers=headers)
    except (httpx2.HTTPError, UnicodeError):
        return "not_checked"
    if answer.status_code == 200:
        return "accepted"
    # Gemini answers 400 to a key that does not exist.
    return "rejected" if answer.status_code in (400, 401, 403) else "not_checked"
