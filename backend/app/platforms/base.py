"""Interface for social platforms (Section 9.2), limited to what the MVP uses."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol

Action = Literal["api", "manual", "unsupported"]
PublishState = Literal["published", "processing", "failed", "manual_required"]


@dataclass(frozen=True)
class PostDraft:
    format: str
    title: str
    caption: str
    tags: list[str]
    media_urls: list[str]
    contains_synthetic_media: bool
    cover_url: str | None = None


@dataclass(frozen=True)
class PublishResult:
    state: PublishState
    external_post_id: str | None = None
    url: str | None = None
    error_code: str | None = None
    is_mock: bool = False


@dataclass(frozen=True)
class CapabilitySet:
    """What the official API can do. The UI shows "manual step needed" for "manual"."""

    actions: dict[str, Action]
    verified_on: str
    source_url: str


@dataclass(frozen=True)
class MetricRow:
    external_post_id: str
    captured_at: datetime
    values: dict[str, int | float] = field(default_factory=dict)  # a missing metric stays missing


class SocialPlatformAdapter(Protocol):
    platform: str

    def capabilities(self) -> CapabilitySet: ...

    def validate_content(self, post: PostDraft) -> list[str]: ...

    async def publish(
        self, account_id: str, post: PostDraft, idempotency_key: str
    ) -> PublishResult: ...

    async def get_publish_status(self, account_id: str, publish_id: str) -> PublishResult: ...

    async def fetch_metrics(self, account_id: str, post_ids: list[str]) -> list[MetricRow]: ...
