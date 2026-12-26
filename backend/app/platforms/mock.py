import hashlib
import json
from typing import Any

from app.platforms.base import (
    Access,
    BeforeSending,
    CapabilitySet,
    Metrics,
    PostDraft,
    Progress,
    Published,
)
from app.platforms.vault import Tokens


class MockPlatform:
    """Pretends to publish. Nothing leaves this computer and no real link is returned."""

    is_mock = True

    def __init__(self, platform: str) -> None:
        self.platform = platform

    def capabilities(self) -> CapabilitySet:
        return CapabilitySet(
            actions={"image": "api", "carousel": "api", "short_video": "api", "ai_label": "api"},
            verified_on="mock",
            source_url="",
        )

    def problems(self, post: PostDraft) -> list[str]:
        return []

    async def advance(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        if "uploaded" not in state:
            return Progress({**state, "uploaded": True}, wait_seconds=5)
        await before_sending(state)
        # Built from the content, so a second try returns the same post and never a new one.
        content = json.dumps([access.account_id, post.title, post.text, state["job"]])
        digest = hashlib.sha256(content.encode()).hexdigest()[:16]
        return Progress(state, done=Published(f"mock-{self.platform}-{digest}", None))

    async def refresh(self, tokens: Tokens) -> Tokens | None:
        return None

    async def check(self, access: Access) -> None:
        return None

    async def metrics(self, access: Access, post_id: str, format: str) -> Metrics:
        """The same invented numbers for the same post, marked as a mock wherever they appear."""
        seed = int(hashlib.sha256(post_id.encode()).hexdigest()[:6], 16)
        views = 200 + seed % 1800
        return Metrics(
            views=views,
            reach=views * 4 // 5 if self.platform != "youtube" else None,
            likes=views // 18,
            comments=views // 150,
            shares=views // 90,
            saves=views // 110 if self.platform == "instagram" else None,
            raw={"mock": True},
        )
