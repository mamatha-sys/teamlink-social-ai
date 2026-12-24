import hashlib

from app.platforms.base import CapabilitySet, MetricRow, PostDraft, PublishResult


class MockPlatform:
    """Pretends to publish. Nothing leaves this computer and no real link is returned."""

    def __init__(self, platform: str) -> None:
        self.platform = platform

    def capabilities(self) -> CapabilitySet:
        return CapabilitySet(
            actions={"post_image": "api", "post_carousel": "api", "post_short_video": "api"},
            verified_on="mock",
            source_url="",
        )

    def validate_content(self, post: PostDraft) -> list[str]:
        return []

    async def publish(
        self, account_id: str, post: PostDraft, idempotency_key: str
    ) -> PublishResult:
        # Built from the key, so a retry returns the same post and never a second one.
        digest = hashlib.sha256(f"{account_id}:{idempotency_key}".encode()).hexdigest()[:16]
        return PublishResult(
            state="published", external_post_id=f"mock-{self.platform}-{digest}", is_mock=True
        )

    async def get_publish_status(self, account_id: str, publish_id: str) -> PublishResult:
        return PublishResult(state="published", external_post_id=publish_id, is_mock=True)

    async def fetch_metrics(self, account_id: str, post_ids: list[str]) -> list[MetricRow]:
        return []
