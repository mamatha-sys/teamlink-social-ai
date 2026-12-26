"""Free stock video from Pexels. https://www.pexels.com/api/documentation/, checked 26 Dec 2026.
The licence allows commercial use without credit; we keep who made each clip all the same."""

from typing import Any
from urllib.parse import urlsplit

import httpx2

from app.core.config import get_settings
from app.providers.base import ErrorKind, ProviderError, StockClip
from app.providers.http import refused, unreachable

URL = "https://api.pexels.com/v1/videos/search"
MAX_BYTES = 150 * 1024 * 1024


def _best_file(files: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The smallest upright file that fills a 1080 x 1920 picture."""
    usable = [
        f
        for f in files
        if f.get("file_type") == "video/mp4"
        and (f.get("width") or 0) >= 1080
        and (f.get("height") or 0) >= 1920
        and urlsplit(f.get("link", "")).scheme == "https"
        and (urlsplit(f["link"]).hostname or "").endswith(".pexels.com")
    ]
    return min(usable, key=lambda f: f["width"] * f["height"], default=None)


class PexelsStock:
    key = "pexels"
    is_mock = False

    def __init__(self, http_client: httpx2.AsyncClient | None = None) -> None:
        self._key = get_settings().pexels_api_key.get_secret_value()
        self._http = http_client

    async def search_videos(self, query: str) -> list[StockClip]:
        params = {"query": query[:100], "orientation": "portrait", "size": "medium", "per_page": 15}
        if self._http is not None:
            answer = await self._get(self._http, URL, params)
        else:
            async with httpx2.AsyncClient(timeout=30) as http:
                answer = await self._get(http, URL, params)
        clips = []
        for video in answer.json().get("videos", []):
            if found := _best_file(video.get("video_files", [])):
                clips.append(
                    StockClip(
                        source="Pexels",
                        source_id=str(video["id"]),
                        page_url=str(video.get("url", "")),
                        download_url=str(found["link"]),
                        author=str((video.get("user") or {}).get("name", "")),
                        licence="Pexels License",
                        width=found["width"],
                        height=found["height"],
                        duration_ms=int(video.get("duration", 0) * 1000),
                    )
                )
        return clips

    async def download(self, clip: StockClip) -> bytes:
        if self._http is not None:
            answer = await self._get(self._http, clip.download_url, None)
        else:
            async with httpx2.AsyncClient(timeout=300, follow_redirects=True) as http:
                answer = await self._get(http, clip.download_url, None)
        if not answer.content or len(answer.content) > MAX_BYTES:
            raise ProviderError(ErrorKind.PERMANENT, "The stock video has an unusable size")
        return answer.content

    async def _get(
        self, http: httpx2.AsyncClient, url: str, params: dict[str, Any] | None
    ) -> httpx2.Response:
        headers = {"Authorization": self._key} if params is not None else {}
        try:
            answer = await http.get(url, params=params, headers=headers)
        except httpx2.HTTPError as exc:
            raise unreachable("the stock video service", exc, cost_usd=None) from exc
        if answer.status_code != 200:
            raise refused("The stock video service", answer)
        return answer
