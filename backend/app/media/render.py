"""Asks the renderer to draw a picture or a video. It is free, so it may simply run again."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx2

from app.agents.runner import AgentFailed
from app.core.config import get_settings

log = logging.getLogger(__name__)
HEADERS = {"X-Teamlink": "renderer"}
# A one-minute video takes several minutes on a small computer, and others may be waiting.
TIMEOUT = httpx2.Timeout(40 * 60, connect=10)


class Rendered:
    def __init__(self, files: dict[str, bytes], report: dict[str, Any]) -> None:
        self.files = files
        self.report = report


@asynccontextmanager
async def _client() -> AsyncIterator[httpx2.AsyncClient]:
    async with httpx2.AsyncClient(
        base_url=get_settings().renderer_url, headers=HEADERS, timeout=TIMEOUT, trust_env=False
    ) as http:
        yield http


async def render(template: str, props: dict[str, Any], files: dict[str, bytes]) -> Rendered:
    try:
        async with _client() as http:
            job = (await http.post("/jobs")).raise_for_status().json()["id"]
            try:
                for name, data in files.items():
                    (await http.put(f"/jobs/{job}/{name}", content=data)).raise_for_status()
                answer = await http.post(
                    f"/jobs/{job}/render", json={"template": template, "props": props}
                )
                if answer.status_code != 200:
                    error = answer.json()
                    log.error("render failed: %s", error)
                    if answer.status_code == 422:
                        raise AgentFailed(str(error["error"]))
                    raise AgentFailed("RENDER_FAILED", retry=True)
                report = answer.json()
                made = {}
                for name in report.pop("files"):
                    made[name] = (await http.get(f"/jobs/{job}/{name}")).raise_for_status().content
                return Rendered(made, report)
            finally:
                await http.delete(f"/jobs/{job}")
    except httpx2.HTTPError as exc:
        log.exception("the renderer did not answer")
        raise AgentFailed("RENDERER_DOWN", retry=True) from exc


async def renderer_works() -> None:
    async with _client() as http:
        (await http.get("/health", timeout=5)).raise_for_status()
