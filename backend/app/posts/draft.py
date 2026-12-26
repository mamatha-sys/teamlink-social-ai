"""The words of one post, and the rules code can check without a model."""

import re
from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.brands.kit import BrandKit, Language
from app.campaigns.rules import Format, Platform, banned_found, looks_telugu

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, max_length=800)]

VIDEO_SECONDS = (30, 60)
SPOKEN_CHARACTERS_PER_SECOND = 14.5  # Section 14; measured again with real voices in M4
SLIDES: dict[str, tuple[int, int]] = {"image": (1, 1), "carousel": (3, 8)}
ASPECT_RATIO: dict[str, str] = {"short_video": "9:16", "image": "4:5", "carousel": "4:5"}

# Limits of the official APIs, checked 26 Dec 2026. Meta's API reference still says 30 hashtags,
# but Instagram allows 5 since December 2025. Five is used everywhere.
MAX_HASHTAGS = 5
MAX_CAPTION: dict[str, int] = {"youtube": 5000, "instagram": 2200, "facebook": 2200}
MAX_YOUTUBE_TITLE = 100
MAX_YOUTUBE_TAGS = 500

_URL = re.compile(
    r"(?:https?://|www\.)[^\s<>()]+|\b[\w-]+\.(?:com|in|org|net|co|io)\b[^\s<>()]*", re.I
)
_PHONE = re.compile(r"\+?\d[\d\s-]{6,}\d")


class Scene(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seconds: int = Field(ge=2, le=20)
    voiceover: Long
    on_screen_text: Short
    visual: Long


class Slide(BaseModel):
    model_config = ConfigDict(extra="forbid")

    heading: Short
    text: Long
    visual: Long


class PlatformText(BaseModel):
    model_config = ConfigDict(extra="forbid")

    platform: Platform
    title: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
    caption: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
    hashtags: list[str] = Field(max_length=10)
    tags: list[str] = Field(max_length=40)

    @property
    def full_caption(self) -> str:
        """Exactly what the platform receives."""
        return "\n\n".join(filter(None, [self.caption, " ".join(self.hashtags)]))


class Content(BaseModel):
    """What a person can edit."""

    model_config = ConfigDict(extra="forbid")

    scenes: list[Scene] = Field(max_length=12)
    slides: list[Slide] = Field(max_length=8)
    posts: list[PlatformText] = Field(min_length=1, max_length=3)

    def public_text(self) -> str:
        """Everything the audience will read or hear."""
        parts = [t for s in self.scenes for t in (s.voiceover, s.on_screen_text)]
        parts += [t for s in self.slides for t in (s.heading, s.text)]
        parts += [t for p in self.posts for t in (p.title, p.full_caption, " ".join(p.tags))]
        return "\n".join(filter(None, parts))


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quote: str = Field(min_length=1, max_length=400)
    kind: Literal["statistic", "health", "finance", "legal", "comparison", "other"]
    source_quote: str = Field(max_length=400)


class Draft(Content):
    """What the writer returns."""

    claims: list[Claim] = Field(max_length=20)


def squeeze(text: str) -> str:
    return " ".join(text.casefold().split())


def _youtube_tags_length(tags: Sequence[str]) -> int:
    """YouTube counts the separators, and two quotation marks around a tag with a space."""
    return sum(len(t) + 2 * (" " in t) for t in tags) + max(0, len(tags) - 1)


def _contact_problems(text: str, kit: BrandKit) -> list[str]:
    """A wrong phone number or address sends customers to somebody else."""
    problems = []
    phone = re.sub(r"\D", "", kit.phone)
    site = re.sub(r"^(https?://)?(www\.)?", "", kit.website.casefold()).split("/")[0]
    for found in _URL.findall(text):
        host = re.sub(r"^(https?://)?(www\.)?", "", found.casefold()).split("/")[0].rstrip(".,")
        if host != site:
            problems.append(f'the web address "{found}" is not in the brand kit')
    for found in _PHONE.findall(_URL.sub(" ", text)):
        digits = re.sub(r"\D", "", found)
        if len(digits) >= 10 and (not phone or digits[-10:] != phone[-10:]):
            problems.append(f'the number "{found.strip()}" is not the phone in the brand kit')
    return problems


def _platform_problems(post: PlatformText, language: Language) -> list[str]:
    where = post.platform
    problems = []
    if not post.caption:
        problems.append(f"{where}: the caption is empty")
    if len(post.full_caption) > MAX_CAPTION[where]:
        problems.append(f"{where}: caption and hashtags are over {MAX_CAPTION[where]} characters")
    if len(post.hashtags) > MAX_HASHTAGS:
        problems.append(f"{where}: use at most {MAX_HASHTAGS} hashtags")
    if len({h.casefold() for h in post.hashtags}) != len(post.hashtags):
        problems.append(f"{where}: a hashtag is repeated")
    if any(not re.fullmatch(r"#[^\s#]+", h) for h in post.hashtags):
        problems.append(f"{where}: each hashtag starts with # and has no space")
    if language == "te" and not looks_telugu(post.caption):
        problems.append(f"{where}: write the caption in Telugu script")
    if where == "youtube":
        if not 1 <= len(post.title) <= MAX_YOUTUBE_TITLE:
            problems.append(f"youtube: the title must have 1 to {MAX_YOUTUBE_TITLE} characters")
        if re.search(r"[<>]", post.title + post.full_caption + "".join(post.tags)):
            problems.append("youtube: the characters < and > are not allowed")
        if _youtube_tags_length(post.tags) > MAX_YOUTUBE_TAGS:
            problems.append(f"youtube: the tags are over {MAX_YOUTUBE_TAGS} characters together")
    return problems


def content_problems(
    content: Content,
    *,
    fmt: Format,
    language: Language,
    platforms: Sequence[str],
    kit: BrandKit,
) -> list[str]:
    problems: list[str] = []
    if sorted(p.platform for p in content.posts) != sorted(platforms):
        problems.append(f"give one text for each platform: {', '.join(platforms)}")
    for post in content.posts:
        problems += _platform_problems(post, language)

    if fmt == "short_video":
        low, high = VIDEO_SECONDS
        total = sum(s.seconds for s in content.scenes)
        speech = sum(len(s.voiceover) for s in content.scenes) / SPOKEN_CHARACTERS_PER_SECOND
        if content.slides or len(content.scenes) < 3:
            problems.append("a video needs at least 3 scenes and no slides")
        if not low <= total <= high:
            problems.append(f"the scenes take {total} seconds; they must take {low} to {high}")
        elif not 0.6 * total <= speech <= 1.15 * total:
            problems.append(
                f"the voice-over takes about {speech:.0f} seconds but the scenes take {total}"
            )
        spoken = " ".join(s.voiceover for s in content.scenes)
    else:
        fewest, most = SLIDES[fmt]
        if content.scenes or not fewest <= len(content.slides) <= most:
            problems.append(
                "an image post needs exactly 1 slide and no scenes"
                if most == 1
                else f"a carousel needs {fewest} to {most} slides and no scenes"
            )
        if any(not s.heading for s in content.slides):
            problems.append("every slide needs a heading")
        spoken = " ".join(f"{s.heading} {s.text}" for s in content.slides)
    if language == "te" and not looks_telugu(spoken):
        problems.append("write the voice-over and slides in Telugu script")

    text = content.public_text()
    problems += [f'the phrase "{p}" is not allowed' for p in banned_found(text, kit.banned_phrases)]
    return problems + _contact_problems(text, kit)
