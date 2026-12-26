"""Interface for social platforms (Section 9.2), limited to what the MVP uses.

Publishing goes in small steps. After each one the publisher stores `state`, and before a step
that cannot be undone it stores it first. After a crash the adapter can therefore find out what
happened instead of posting twice.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal, Protocol

from app.platforms.vault import Tokens

Action = Literal["api", "manual", "unsupported"]
PLATFORMS = ("youtube", "instagram", "facebook")


class Trouble(StrEnum):
    RETRY = "RETRY"  # try again soon
    WAIT = "WAIT"  # a limit of the platform; try again much later, it is nobody's fault
    REFUSED = "REFUSED"  # trying again will not help
    REAUTH = "REAUTH"  # the account has to be connected again
    UNSURE = "UNSURE"  # it may be posted already, so only a person may try again


class PlatformError(Exception):
    def __init__(
        self,
        trouble: Trouble,
        code: str,
        message: str = "",
        *,
        http_status: int | None = None,
        wait_seconds: int | None = None,
        state: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message or code)
        self.trouble = trouble
        self.code = code
        self.http_status = http_status
        self.wait_seconds = wait_seconds
        self.state = state  # replaces the stored state, when the failure itself taught us something


@dataclass(frozen=True)
class PostFile:
    mime_type: str
    read: Callable[[], Awaitable[bytes]]
    public_url: Callable[[], Awaitable[str | None]]


@dataclass(frozen=True)
class PostDraft:
    format: str
    title: str
    text: str
    tags: list[str]
    files: list[PostFile]
    ai_generated: bool
    cover: PostFile | None = None


@dataclass(frozen=True)
class Access:
    """What a call needs to act for an account. `account_id` is the platform's own id."""

    token: str = field(repr=False)
    account_id: str


@dataclass(frozen=True)
class Published:
    post_id: str
    url: str | None
    # Something the API cannot do or would not do. The UI shows "manual step needed".
    manual_step: str | None = None


@dataclass(frozen=True)
class Progress:
    state: dict[str, Any]
    done: Published | None = None
    wait_seconds: int = 0


@dataclass(frozen=True)
class CapabilitySet:
    """What the official API can do. The UI shows "manual step needed" for "manual"."""

    actions: dict[str, Action]
    verified_on: str
    source_url: str


# A metric the platform does not give stays None. It is never written as 0.
@dataclass(frozen=True)
class Metrics:
    views: int | None = None
    impressions: int | None = None
    reach: int | None = None
    likes: int | None = None
    comments: int | None = None
    shares: int | None = None
    saves: int | None = None
    watch_time_seconds: int | None = None
    avg_view_duration_seconds: float | None = None
    raw: dict[str, Any] = field(default_factory=dict)


type BeforeSending = Callable[[dict[str, Any]], Awaitable[None]]


class SocialPlatformAdapter(Protocol):
    platform: str
    is_mock: bool

    def capabilities(self) -> CapabilitySet: ...

    def problems(self, post: PostDraft) -> list[str]:
        """Codes for what the platform would refuse, before anything is sent."""
        ...

    async def advance(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        """Does the next step. `before_sending` must be awaited, with the new state, directly
        before the call that makes the post public. It stops the job if the kill switch is on."""
        ...

    async def refresh(self, tokens: Tokens) -> Tokens | None:
        """A new access token, or None when this one is still good."""
        ...

    async def check(self, access: Access) -> None:
        """Raises PlatformError when the account can no longer be used."""
        ...

    async def metrics(self, access: Access, post_id: str, format: str) -> Metrics: ...
