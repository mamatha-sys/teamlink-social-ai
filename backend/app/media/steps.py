"""Turns approved words into finished files. A08 makes the pictures, A07 the voice, A06 the
video. Words are always drawn by our templates, never by an AI picture."""

import io
import re
from dataclasses import dataclass
from hashlib import sha256
from typing import Any, Literal
from uuid import UUID

from PIL import Image
from sqlalchemy import text

from app.agents.runner import AgentFailed
from app.brands.kit import BrandKit
from app.campaigns.steps import CampaignRef
from app.core.db import transaction
from app.media.paid import Asset, buy, load_asset, save_asset
from app.media.render import Rendered, render
from app.posts.draft import Content, Scene, Slide
from app.providers.base import ErrorKind, ImageRequest, ProviderError, TTSRequest
from app.registry import get_image, get_stock, get_tts

PICTURE_VERSION = "A08-background@1.0.0"
VOICE_VERSION = "A07-voice@1.0.0"
AI_LABEL = {"te": "AI తో తయారు చేసినది", "en": "Made with AI"}
# Just under one megapixel, which is the cheapest size. The renderer fits it to the frame.
WIDE = (1088, 736)
TALL = (736, 1312)
END_SECONDS = 2.5
PAUSE_SECONDS = 0.35
SHORTEST_SCENE = 2.0
CUE_CHARACTERS = 42
VIDEO_LIMITS = (10, 90)  # Facebook takes Reels of 3 to 90 seconds
MAX_JPEG = 8 * 1024 * 1024  # Instagram's limit
OUR_WORK = "Made in this app"


@dataclass(frozen=True)
class Made:
    asset_ids: list[UUID]
    cover_id: UUID
    report: dict[str, Any]


@dataclass(frozen=True)
class _Job:
    ref: CampaignRef
    item: Any
    kit: BrandKit
    content: Content
    words_are_mock: bool

    async def picture(self, visual: str, size: tuple[int, int]) -> Asset:
        provider = get_image()
        prompt = (
            f"Photograph for a small business in Hyderabad, India: {visual}. Natural light, real"
            " people and places, uncluttered. No text, letters, numbers, signs, logos or"
            " watermarks anywhere in the picture. No famous people."
        )
        request = ImageRequest(prompt, *size)
        return await self._buy(
            "image",
            f"{prompt}|{size}",
            agent="A08",
            version=PICTURE_VERSION,
            provider=provider,
            worst_usd=provider.worst_case_cost_usd(request),
            unit_name="images",
            origin={"prompt": prompt},
            call=lambda: provider.generate(request),
        )

    async def voice(self, scene: Scene) -> Asset:
        provider = get_tts()
        request = TTSRequest(scene.voiceover, self.item.language, self.kit.voice)
        return await self._buy(
            "audio",
            f"{provider.key}|{request}",
            agent="A07",
            version=VOICE_VERSION,
            provider=provider,
            worst_usd=provider.worst_case_cost_usd(request),
            unit_name="characters",
            origin={"text": scene.voiceover, "voice": self.kit.voice},
            call=lambda: provider.synthesize(request),
        )

    async def _buy(self, kind: Literal["image", "audio"], what: str, **details: Any) -> Asset:
        # Named after what is asked for, so changing one slide does not buy the others again.
        name = sha256(what.encode()).hexdigest()[:20]
        return await buy(
            self.ref.org,
            self.ref.campaign,
            self.item.id,
            f"{'voice' if kind == 'audio' else kind}:{self.item.id}:{name}:{self.item.media_run}",
            kind=kind,
            **details,
        )

    async def clip(self, scene: Scene, seconds: float, used: set[str]) -> Asset | None:
        """A stock video long enough for the scene, or None."""
        stock = get_stock()
        async with transaction(org_id=self.ref.org) as conn:
            kept = (
                await conn.execute(
                    text(
                        "SELECT id, origin->>'id' AS source_id FROM media_assets"
                        " WHERE content_item_id = :i AND source = 'stock'"
                        " AND origin->>'search' = :q AND (origin->>'run')::int = :r"
                        " AND duration_ms >= :ms ORDER BY id"
                    ),
                    {
                        "i": self.item.id,
                        "q": scene.visual,
                        "r": self.item.media_run,
                        "ms": seconds * 1000,
                    },
                )
            ).all()
        for row in kept:
            if row.source_id not in used:
                used.add(row.source_id)
                return await load_asset(self.ref.org, row.id)
        try:
            found = [
                c
                for c in await stock.search_videos(scene.visual)
                if c.duration_ms >= seconds * 1000 and c.source_id not in used
            ]
            if not found:
                return None
            chosen = found[(self.item.media_run - 1) % len(found)]
            data = await stock.download(chosen)
        except ProviderError as exc:
            raise AgentFailed(
                exc.kind,
                retry=exc.kind in (ErrorKind.TRANSIENT, ErrorKind.RATE_LIMIT),
                retry_after=exc.retry_after,
            ) from exc
        used.add(chosen.source_id)
        return await save_asset(
            self.ref.org,
            self.item.id,
            data,
            "video/mp4",
            kind="video",
            source="stock",
            licence=chosen.licence,
            provider=stock.key,
            width=chosen.width,
            height=chosen.height,
            duration_ms=chosen.duration_ms,
            origin={
                "id": chosen.source_id,
                "site": chosen.source,
                "page": chosen.page_url,
                "author": chosen.author,
                "search": scene.visual,
                "run": self.item.media_run,
            },
        )

    async def common(self, *used: Asset) -> tuple[dict[str, Any], dict[str, bytes]]:
        """What every template needs, and the logo file."""
        files: dict[str, bytes] = {}
        logo = None
        async with transaction(org_id=self.ref.org) as conn:
            logo_id = (
                await conn.execute(
                    text("SELECT logo_asset_id FROM brands WHERE id = :b"),
                    {"b": self.item.brand_id},
                )
            ).scalar_one()
        if logo_id:
            asset = await load_asset(self.ref.org, logo_id)
            logo = f"logo.{asset.extension}"
            files[logo] = await asset.read()
        return {
            "language": self.item.language,
            "aiLabel": AI_LABEL[self.item.language],
            "mock": self.words_are_mock or any(a.is_mock for a in used),
            "brand": {
                "name": self.kit.name,
                "logo": logo,
                "colours": self.kit.colours,
                "callToAction": self.kit.call_to_action,
                "phone": self.kit.phone,
                "website": self.kit.website,
            },
        }, files


async def produce(
    ref: CampaignRef, item: Any, kit: BrandKit, content: Content, *, words_are_mock: bool
) -> Made:
    job = _Job(ref, item, kit, content, words_are_mock)
    return await (_video(job) if item.format == "short_video" else _slides(job))


def _check(name: str, value: Any, ok: bool) -> dict[str, Any]:
    return {"name": name, "value": value, "ok": ok}


async def _slides(job: _Job) -> Made:
    saved: list[Asset] = []
    checks: list[dict[str, Any]] = []
    mock = False
    slides: list[Slide] = job.content.slides
    for index, slide in enumerate(slides):
        background = await job.picture(slide.visual, WIDE)
        props, files = await job.common(background)
        mock = mock or props["mock"]
        name = f"background.{background.extension}"
        made = await render(
            "slide",
            {
                **props,
                "heading": slide.heading,
                "text": slide.text,
                "image": name,
                "index": index,
                "total": len(slides),
            },
            {**files, name: await background.read()},
        )
        picture = made.files["cover.jpg"]
        checks += check_picture(picture, (1080, 1350), index + 1)
        saved.append(await _save_picture(job, picture, "image", is_mock=props["mock"]))
    return Made([a.id for a in saved], saved[0].id, {"checks": checks, "is_mock": mock})


async def _save_picture(job: _Job, data: bytes, kind: str, *, is_mock: bool) -> Asset:
    with Image.open(io.BytesIO(data)) as picture:
        width, height = picture.size
    return await save_asset(
        job.ref.org,
        job.item.id,
        data,
        "image/jpeg",
        kind=kind,
        source="derived",
        licence=OUR_WORK,
        width=width,
        height=height,
        is_mock=is_mock,
    )


def check_picture(data: bytes, size: tuple[int, int], number: int) -> list[dict[str, Any]]:
    with Image.open(io.BytesIO(data)) as picture:
        picture.load()
        found, kind = picture.size, picture.format
    return [
        _check(f"picture_{number}_size", f"{found[0]}x{found[1]} {kind}", found == size),
        _check(f"picture_{number}_bytes", len(data), kind == "JPEG" and len(data) <= MAX_JPEG),
    ]


def cues(spoken: str, seconds: float) -> list[dict[str, Any]]:
    """Subtitles for one scene. Each part is shown for its share of the letters."""
    parts: list[str] = []
    for sentence in re.split(r"(?<=[.!?।])\s+", spoken.strip()):
        line = ""
        for word in sentence.split():
            if line and len(line) + 1 + len(word) > CUE_CHARACTERS:
                parts.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        if line:
            parts.append(line)
    letters = sum(map(len, parts))
    made = []
    at = 0.0
    for part in parts:
        end = at + seconds * len(part) / letters
        made.append({"text": part, "from": round(at, 3), "to": round(end, 3)})
        at = end
    return made


async def _video(job: _Job) -> Made:
    props_scenes = []
    voices = []
    files: dict[str, bytes] = {}
    used: list[Asset] = []
    clips: set[str] = set()
    for index, scene in enumerate(job.content.scenes):
        spoken = scene.voiceover.strip()
        if not spoken:
            raise AgentFailed("SCENE_WITHOUT_VOICE")
        voice = await job.voice(scene)
        speech = (voice.duration_ms or 0) / 1000
        seconds = max(SHORTEST_SCENE, speech + PAUSE_SECONDS)
        clip = await job.clip(scene, seconds, clips)
        shown = clip or await job.picture(scene.visual, TALL)
        used += [voice, shown]
        voices.append(f"voice{index}.{voice.extension}")
        files[voices[-1]] = await voice.read()
        name = f"scene{index}.{shown.extension}"
        files[name] = await shown.read()
        props_scenes.append(
            {
                "file": name,
                "kind": "video" if clip else "image",
                "seconds": round(seconds, 3),
                "onScreen": scene.on_screen_text,
                "cues": cues(spoken, speech),
            }
        )
    props, more = await job.common(*used)
    made = await render(
        "video",
        {**props, "scenes": props_scenes, "voices": voices, "endSeconds": END_SECONDS},
        {**files, **more},
    )
    mock_voice = any(a.is_mock for a in used if a.mime_type.startswith("audio"))
    checks = check_video(made, mock_voice=mock_voice)
    video = await save_asset(
        job.ref.org,
        job.item.id,
        made.files["video.mp4"],
        "video/mp4",
        kind="video",
        source="derived",
        licence=OUR_WORK,
        width=made.report["width"],
        height=made.report["height"],
        duration_ms=made.report["duration_ms"],
        is_mock=props["mock"],
    )
    cover = await _save_picture(job, made.files["cover.jpg"], "thumbnail", is_mock=props["mock"])
    return Made([video.id], cover.id, {"checks": checks, "is_mock": props["mock"]})


def check_video(made: Rendered, *, mock_voice: bool) -> list[dict[str, Any]]:
    r = made.report
    seconds = r["duration_ms"] / 1000
    checks = [
        _check(
            "video_format",
            f"{r['width']}x{r['height']} {r['fps']:g} fps {r['video_codec']}/{r['audio_codec']}",
            (r["width"], r["height"], r["fps"], r["video_codec"], r["audio_codec"])
            == (1080, 1920, 30, "h264", "aac"),
        ),
        _check("video_length", seconds, VIDEO_LIMITS[0] <= seconds <= VIDEO_LIMITS[1]),
        _check("black_picture", r["black_seconds"], r["black_seconds"] < 1),
    ]
    if not mock_voice:
        loudness, peak = r["loudness"], r["true_peak"]
        checks += [
            _check("loudness", loudness, loudness is not None and -16 <= loudness <= -12),
            _check("loudest_moment", peak, peak is not None and peak <= -1),
            _check("silence", r["silence_seconds"], r["silence_seconds"] <= END_SECONDS + 2),
        ]
    return checks
