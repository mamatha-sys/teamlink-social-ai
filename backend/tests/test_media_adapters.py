"""The picture, voice, stock and storage adapters, against recorded shapes of the real answers."""

import base64
import io
import wave
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import httpx2
import pytest

from app.core.config import get_settings
from app.media.storage import S3Storage
from app.providers.base import ErrorKind, ImageRequest, ProviderError, TTSRequest
from app.providers.bfl import BflImage
from app.providers.pexels import PexelsStock
from app.providers.sarvam import SarvamTTS

PICTURE = ImageRequest("An office", 1088, 736)
POLL = "https://api.eu1.bfl.ai/v1/get_result?id=1"


def http(handler: Callable[[httpx2.Request], httpx2.Response]) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(transport=httpx2.MockTransport(handler))


def bfl(*polls: dict[str, Any], order: dict[str, Any] | None = None) -> BflImage:
    answers = list(polls)

    def handle(request: httpx2.Request) -> httpx2.Response:
        if request.method == "POST":
            return httpx2.Response(200, json=order or {"id": "1", "polling_url": POLL, "cost": 3})
        if "get_result" in str(request.url):
            return httpx2.Response(200, json=answers.pop(0))
        assert "x-key" not in request.headers  # the picture's address is not theirs alone
        return httpx2.Response(200, content=b"jpeg")

    return BflImage(http(handle), poll_seconds=0)


async def test_flux_waits_and_reports_its_cost() -> None:
    ready = {"status": "Ready", "result": {"sample": "https://delivery.bfl.ai/x.jpg"}}
    made = await bfl({"status": "Pending"}, ready).generate(PICTURE)
    assert (made.data, made.cost_usd, made.is_mock) == (b"jpeg", Decimal("0.03"), False)


async def test_flux_refusal_goes_to_a_person_and_is_still_counted() -> None:
    with pytest.raises(ProviderError) as error:
        await bfl({"status": "Content Moderated"}).generate(PICTURE)
    assert (error.value.kind, error.value.cost_usd) == (ErrorKind.POLICY, Decimal("0.03"))


async def test_flux_key_is_not_sent_to_a_foreign_address() -> None:
    order = {"id": "1", "polling_url": "https://evil.example/bfl.ai", "cost": 3}
    with pytest.raises(ProviderError, match="unknown address"):
        await bfl(order=order).generate(PICTURE)


def test_flux_reserves_enough() -> None:
    assert BflImage().worst_case_cost_usd(PICTURE) == Decimal("0.03")
    assert BflImage().worst_case_cost_usd(ImageRequest("", 1088, 1936)) == Decimal("0.06")


def sound(seconds: int) -> str:
    made = io.BytesIO()
    with wave.open(made, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24_000)
        w.writeframes(b"\1\0" * 24_000 * seconds)
    return base64.b64encode(made.getvalue()).decode()


async def test_sarvam_speaks_telugu() -> None:
    sent: list[Any] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        sent.append(__import__("json").loads(request.content))
        return httpx2.Response(200, json={"request_id": "r", "audios": [sound(3)]})

    text = "నమస్తే " * 100
    made = await SarvamTTS(http(handle)).synthesize(TTSRequest(text, "te", "female"))
    assert (sent[0]["language_code"], sent[0]["model"]) == ("te-IN", "bulbul:v3")
    assert made.duration_ms == 3000
    rupees = made.cost_usd * get_settings().usd_inr
    assert rupees == pytest.approx(Decimal("0.7") * 3 * Decimal("1.18"))


@pytest.mark.parametrize(
    ("answer", "kind"),
    [
        (httpx2.Response(429), ErrorKind.RATE_LIMIT),
        (httpx2.Response(500), ErrorKind.TRANSIENT),
        (httpx2.Response(403), ErrorKind.PERMANENT),
        (httpx2.Response(200, json={"audios": []}), ErrorKind.TRANSIENT),
        (httpx2.Response(200, json={"audios": ["bm90IHNvdW5k"]}), ErrorKind.TRANSIENT),
    ],
)
async def test_sarvam_errors(answer: httpx2.Response, kind: ErrorKind) -> None:
    with pytest.raises(ProviderError) as error:
        await SarvamTTS(http(lambda _: answer)).synthesize(TTSRequest("x", "en", "male"))
    assert error.value.kind is kind


async def test_pexels_takes_upright_full_hd_files_only() -> None:
    def file(width: int, height: int, link: str = "https://videos.pexels.com/a.mp4") -> Any:
        return {"file_type": "video/mp4", "width": width, "height": height, "link": link}

    videos = [
        {"id": 1, "url": "u", "duration": 8, "user": {"name": "Asha"},
         "video_files": [file(2160, 3840), file(1080, 1920), file(540, 960)]},
        {"id": 2, "url": "u", "duration": 8, "video_files": [file(1920, 1080)]},
        {"id": 3, "url": "u", "duration": 8,
         "video_files": [file(1080, 1920, "https://evil.example/a.mp4")]},
    ]  # fmt: skip
    client = http(lambda _: httpx2.Response(200, json={"videos": videos}))
    found = await PexelsStock(client).search_videos("office")
    assert [(c.source_id, c.width, c.author, c.duration_ms) for c in found] == [
        ("1", 1080, "Asha", 8000)
    ]


async def test_bucket_links_are_signed_and_end() -> None:
    class Client:
        def generate_presigned_url(self, name: str, Params: Any, ExpiresIn: int) -> str:  # noqa: N803
            return f"{name}:{Params['Key']}:{ExpiresIn}"

    assert await S3Storage(Client()).public_url("o/1.jpg", 60) == "get_object:o/1.jpg:60"
