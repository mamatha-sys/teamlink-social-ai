"""From approved words to finished files, and the second approval."""

import io
import wave
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import psycopg
import pytest
from PIL import Image

from app.core.config import get_settings
from app.media import steps as media_steps
from app.media.storage import LocalStorage
from app.providers.base import (
    ErrorKind,
    ImageRequest,
    MediaResult,
    ProviderError,
    StockClip,
    TTSRequest,
)
from tests.conftest import Tenant, sign_in
from tests.flow import (  # noqa: F401
    POSTS,
    FakeRenderer,
    jpeg,
    new_campaign,
    renderer,
    workflow,
)
from tests.test_post_flow import act, approved_plan, finished, posts

FX = get_settings().usd_inr


class PaidImage:
    key = "bfl"
    is_mock = False

    def __init__(self, *failures: ProviderError) -> None:
        self.asked: list[ImageRequest] = []
        self.failures = list(failures)

    def worst_case_cost_usd(self, request: ImageRequest) -> Decimal:
        return Decimal("0.05")

    async def generate(self, request: ImageRequest) -> MediaResult:
        self.asked.append(request)
        if self.failures:
            raise self.failures.pop(0)
        return MediaResult(
            "bfl", "m", Decimal("0.03"), {"images": 1}, data=jpeg(64, 48), mime_type="image/jpeg"
        )


class PaidVoice:
    key = "sarvam"
    is_mock = False

    def __init__(self) -> None:
        self.asked: list[TTSRequest] = []

    def worst_case_cost_usd(self, request: TTSRequest) -> Decimal:
        return Decimal("0.004")

    async def synthesize(self, request: TTSRequest) -> MediaResult:
        self.asked.append(request)
        sound = io.BytesIO()
        with wave.open(sound, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(8000)
            w.writeframes(b"\0\0" * 8000 * 5)
        return MediaResult(
            "sarvam",
            "v",
            Decimal("0.004"),
            {"characters": 10},
            data=sound.getvalue(),
            mime_type="audio/wav",
            duration_ms=5000,
        )


class Stock:
    key = "pexels"
    is_mock = False

    def __init__(self) -> None:
        self.downloaded: list[str] = []

    async def search_videos(self, query: str) -> list[StockClip]:
        lengths = {"1": 2, "2": 9, "3": 9}  # the first is too short for a scene
        return [
            StockClip(
                "Pexels", i, f"https://p/{i}", f"https://d/{i}", "Ravi", "L", 1080, 1920, s * 1000
            )
            for i, s in lengths.items()
        ]

    async def download(self, clip: StockClip) -> bytes:
        self.downloaded.append(clip.source_id)
        return b"clip " + clip.source_id.encode()


async def one_post(client: httpx.AsyncClient, fmt: str) -> dict[str, Any]:
    return (await posts(client, await approved_plan(client)))[fmt]


async def test_every_slide_gets_a_picture_in_order(
    client: httpx.AsyncClient,
    tenant: Tenant,
    renderer: FakeRenderer,  # noqa: F811
) -> None:
    await sign_in(client, tenant.email)
    post = await finished(client, await one_post(client, "carousel"))
    assert [f["kind"] for f in post["media"]] == ["image"] * 4
    assert all(f["is_mock"] for f in post["media"]) and post["media_report"]["is_mock"]
    drawn = [props for template, props, _ in renderer.asked if template == "slide"]
    assert [p["heading"] for p in drawn] == [s["heading"] for s in post["content"]["slides"]]
    assert [p["index"] for p in drawn] == [0, 1, 2, 3] and all(p["mock"] for p in drawn)
    assert drawn[0]["aiLabel"] in ("AI తో తయారు చేసినది", "Made with AI")

    r = await client.get(f"/api/v1/media/{post['media'][0]['id']}")
    assert Image.open(io.BytesIO(r.content)).size == (1080, 1350)
    assert r.headers["cache-control"].startswith("private")

    assert await act(client, post, "approve") == 204
    seen = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert (seen["status"], seen["waiting_for"]) == ("approved", None)


async def test_a_video_has_a_voice_a_picture_and_subtitles_for_each_scene(
    client: httpx.AsyncClient,
    tenant: Tenant,
    monkeypatch: pytest.MonkeyPatch,
    renderer: FakeRenderer,  # noqa: F811
) -> None:
    await sign_in(client, tenant.email)
    voice, image, stock = PaidVoice(), PaidImage(), Stock()
    monkeypatch.setattr(media_steps, "get_tts", lambda: voice)
    monkeypatch.setattr(media_steps, "get_image", lambda: image)
    monkeypatch.setattr(media_steps, "get_stock", lambda: stock)
    post = await finished(client, await one_post(client, "short_video"))
    assert [f["kind"] for f in post["media"]] == ["video"] and post["media"][0]["cover_id"]

    _, props, files = next(a for a in renderer.asked if a[0] == "video")
    scenes = props["scenes"]
    # Two clips were long enough, each used once. The other scenes got pictures.
    assert [s["kind"] for s in scenes] == ["video"] * 2 + ["image"] * 4
    assert stock.downloaded == ["2", "3"]
    # The six sample scenes say and show the same thing, so one recording and one picture do.
    assert (len(voice.asked), len(image.asked)) == (1, 1)
    assert all(s["seconds"] == 5.35 for s in scenes)
    assert scenes[0]["cues"][0]["from"] == 0 and scenes[0]["cues"][-1]["to"] == 5
    assert set(props["voices"]) <= set(files)
    assert props["mock"]  # the words are still samples
    assert post["credits"] == [
        {"site": "Pexels", "author": "Ravi", "page": f"https://p/{i}"} for i in "23"
    ]
    assert post["cost_inr"] == pytest.approx(float(Decimal("0.034") * FX))


async def test_pictures_are_paid_for_once(
    client: httpx.AsyncClient,
    tenant: Tenant,
    monkeypatch: pytest.MonkeyPatch,
    admin: psycopg.Connection,
) -> None:
    """Changing the words keeps the pictures. Asking for new ones buys them again."""
    await sign_in(client, tenant.email)
    image = PaidImage()
    monkeypatch.setattr(media_steps, "get_image", lambda: image)
    post = await finished(client, await one_post(client, "image"))
    content = {k: v for k, v in post["content"].items() if k != "claims"}
    content["slides"][0]["heading"] += " 2"
    r = await client.put(
        f"{POSTS}/{post['id']}/content", json={"seen": post["seen"], "content": content}
    )
    assert r.status_code == 202, r.text
    again = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert again["media"] == [] and again["waiting_for"] == "words"
    edited = await finished(client, again)
    assert len(image.asked) == 1 and edited["media"][0]["id"] != post["media"][0]["id"]

    assert await act(client, edited, "new-media") == 202
    assert await act(client, edited, "approve") == "post_moved_on"  # an older picture
    fresh = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert len(image.asked) == 2 and fresh["waiting_for"] == "post"
    assert fresh["cost_inr"] == pytest.approx(float(2 * Decimal("0.03") * FX))
    rows = admin.execute(
        "SELECT category, unit_name, units FROM cost_transactions WHERE content_item_id = %s",
        [post["id"]],
    ).fetchall()
    assert rows == [("image", "images", 1)] * 2


async def test_failed_media_is_shown_and_can_be_made_again(
    client: httpx.AsyncClient,
    tenant: Tenant,
    monkeypatch: pytest.MonkeyPatch,
    renderer: FakeRenderer,  # noqa: F811
) -> None:
    await sign_in(client, tenant.email)
    post = await one_post(client, "image")
    declined = ProviderError(ErrorKind.POLICY, "no", cost_usd=Decimal("0.03"))
    image = PaidImage(declined)
    monkeypatch.setattr(media_steps, "get_image", lambda: image)
    assert await act(client, post, "approve") == 204
    failed = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert (failed["status"], failed["error_code"]) == ("producing", "POLICY")
    assert failed["cost_inr"] == pytest.approx(float(Decimal("0.03") * FX))
    assert (await client.post(f"{POSTS}/{post['id']}/retry")).status_code == 202
    assert (await client.get(f"{POSTS}/{post['id']}")).json()["waiting_for"] == "post"


async def test_a_video_that_fails_the_checks_is_not_offered_for_approval(
    client: httpx.AsyncClient,
    tenant: Tenant,
    renderer: FakeRenderer,  # noqa: F811
) -> None:
    await sign_in(client, tenant.email)
    post = await one_post(client, "short_video")
    renderer.report = {"black_seconds": 6}
    assert await act(client, post, "approve") == 204
    failed = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert (failed["status"], failed["error_code"]) == ("producing", "MEDIA_CHECKS")
    assert [c["name"] for c in failed["media_report"]["checks"] if not c["ok"]] == ["black_picture"]
    renderer.report = {}
    assert await act(client, failed, "new-media") == 202
    assert (await client.get(f"{POSTS}/{post['id']}")).json()["waiting_for"] == "post"


async def test_the_cap_stops_pictures(
    client: httpx.AsyncClient,
    tenant: Tenant,
    monkeypatch: pytest.MonkeyPatch,
    admin: psycopg.Connection,
) -> None:
    await sign_in(client, tenant.email)
    post = await one_post(client, "carousel")
    image = PaidImage()
    monkeypatch.setattr(media_steps, "get_image", lambda: image)
    admin.execute("UPDATE campaigns SET budget_inr = 4 WHERE id = %s", [post["campaign_id"]])
    for flag in post["flags"]:
        await client.put(f"{POSTS}/{post['id']}/flags/{flag['id']}", json={"confirmed": True})
    assert await act(client, post, "approve") == 204
    assert (await client.get(f"{POSTS}/{post['id']}")).json()["error_code"] == "CAMPAIGN_CAP"
    assert image.asked == []


async def test_media_of_another_organisation_cannot_be_opened(
    client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    post = await finished(client, await one_post(client, "image"))
    url = f"/api/v1/media/{post['media'][0]['id']}"
    assert (await client.get(url)).status_code == 200
    await sign_in(client, other_tenant.email)
    assert (await client.get(url)).status_code == 404
    client.cookies.clear()
    assert (await client.get(url)).status_code == 401


async def test_logo(client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant) -> None:
    await sign_in(client, tenant.email)
    kit = {"name": "Logo brand", "languages": ["te"]}
    brand = (await client.post("/api/v1/brands", json=kit)).json()
    url = f"/api/v1/brands/{brand['id']}/logo"
    for bad in (b"<svg/>", b"", jpeg(10, 10)[:80]):
        assert (await client.put(url, content=bad)).json()["detail"] == "logo_unreadable"
    assert (await client.put(url, content=b"x" * (5 * 1024 * 1024 + 1))).status_code == 413
    saved = (await client.put(url, content=jpeg(2400, 600))).json()
    shown = await client.get(f"/api/v1/media/{saved['logo_id']}")
    picture = Image.open(io.BytesIO(shown.content))
    assert (picture.format, picture.size) == ("PNG", (1200, 300))
    await sign_in(client, other_tenant.email)
    assert (await client.put(url, content=jpeg(9, 9))).status_code == 404


def test_subtitles_cover_the_whole_scene_in_short_parts() -> None:
    spoken = "మీ కంపెనీకి మంచి ఉద్యోగులు దొరకడం లేదా? Teamlink HR టీమ్ మీకు పూర్తిగా సహాయం చేస్తుంది. ఇప్పుడే కాల్ చేయండి!"
    made = media_steps.cues(spoken, 9.0)
    assert " ".join(c["text"] for c in made) == spoken
    assert all(len(c["text"]) <= media_steps.CUE_CHARACTERS for c in made)
    assert made[0]["from"] == 0 and made[-1]["to"] == 9
    assert all(a["to"] == b["from"] for a, b in zip(made, made[1:], strict=False))


def test_local_storage_stays_in_its_folder(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="outside"):
        LocalStorage(tmp_path / "media").path("../secret")
