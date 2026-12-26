"""The one fixed campaign workflow. It asks the database what is next, does it, and waits for
a person where a person must decide."""

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator, Callable
from datetime import timedelta
from typing import Any

from sqlalchemy import text
from temporalio import activity, workflow
from temporalio.common import RetryPolicy, WorkflowIDReusePolicy
from temporalio.exceptions import ActivityError, ApplicationError

with workflow.unsafe.imports_passed_through():
    from app.agents.runner import AgentFailed
    from app.campaigns import steps
    from app.campaigns.steps import CampaignRef
    from app.core.config import get_settings
    from app.core.db import transaction
    from app.core.temporal import get_temporal
    from app.posts import steps as post_steps

log = logging.getLogger(__name__)


@contextlib.asynccontextmanager
async def _agent_step() -> AsyncIterator[None]:
    """Reports that the worker is alive, and tells Temporal which failures to try again."""

    async def beat() -> None:
        while True:
            activity.heartbeat()
            await asyncio.sleep(10)

    beating = asyncio.create_task(beat())
    try:
        yield
    except AgentFailed as exc:
        raise ApplicationError(
            exc.code,
            type=exc.code,
            non_retryable=not exc.retry,
            next_retry_delay=(
                timedelta(seconds=min(exc.retry_after, 900)) if exc.retry_after else None
            ),
        ) from exc
    finally:
        beating.cancel()


@activity.defn
async def next_step(ref: CampaignRef) -> str:
    return await steps.next_step(ref)


@activity.defn
async def record_failure(ref: CampaignRef, code: str) -> None:
    await steps.record_failure(ref, code)


@activity.defn
async def read_brief(ref: CampaignRef) -> None:
    async with _agent_step():
        await steps.read_brief(ref)


@activity.defn
async def write_plan(ref: CampaignRef) -> None:
    async with _agent_step():
        await steps.write_plan(ref)


@activity.defn
async def posts_to_make(ref: CampaignRef) -> list[str]:
    return await post_steps.posts_to_make(ref)


@activity.defn
async def make_post(ref: CampaignRef, post_id: str) -> None:
    async with _agent_step():
        await post_steps.make_post(ref, post_id)


@activity.defn
async def record_post_failure(ref: CampaignRef, post_id: str, code: str) -> None:
    await post_steps.record_post_failure(ref, post_id, code)


CAMPAIGN_ACTIVITIES: list[Callable[..., Any]] = [
    next_step,
    record_failure,
    read_brief,
    write_plan,
    posts_to_make,
    make_post,
    record_post_failure,
]
POSTS_AT_ONCE = 3
AGENT_RETRY = RetryPolicy(
    initial_interval=timedelta(seconds=2),
    maximum_interval=timedelta(seconds=60),
    maximum_attempts=5,
)


@workflow.defn
class CampaignWorkflow:
    def __init__(self) -> None:
        self._nudged = False

    @workflow.signal
    def nudge(self) -> None:
        """Something changed in the database. The signal carries no data on purpose."""
        self._nudged = True

    @workflow.run
    async def run(self, ref: CampaignRef) -> None:
        while True:
            self._nudged = False
            step = await workflow.execute_activity(
                next_step, ref, start_to_close_timeout=timedelta(seconds=30)
            )
            if step == "stop":
                if self._nudged:
                    continue
                return
            if step == "wait":
                await workflow.wait_condition(lambda: self._nudged)
                continue
            if step == "make_posts":
                await self._make_posts(ref)
                continue
            if code := await self._agent_work(step, ref):
                await workflow.execute_activity(
                    record_failure,
                    args=[ref, code],
                    start_to_close_timeout=timedelta(seconds=30),
                )

    async def _agent_work(self, step: str, *args: Any) -> str | None:
        """Returns the reason when the work failed."""
        try:
            await workflow.execute_activity(
                step,
                args=args,
                start_to_close_timeout=timedelta(minutes=45),
                heartbeat_timeout=timedelta(seconds=60),
                retry_policy=AGENT_RETRY,
            )
        except ActivityError as exc:
            cause = exc.cause
            if isinstance(cause, ApplicationError) and cause.type in KNOWN_FAILURES:
                return cause.type
            return "UNEXPECTED"
        return None

    async def _make_posts(self, ref: CampaignRef) -> None:
        """A few posts at a time. One that fails does not stop the others."""
        ids = await workflow.execute_activity(
            posts_to_make, ref, start_to_close_timeout=timedelta(seconds=30)
        )

        async def make(post_id: str) -> None:
            if code := await self._agent_work("make_post", ref, post_id):
                await workflow.execute_activity(
                    record_post_failure,
                    args=[ref, post_id, code],
                    start_to_close_timeout=timedelta(seconds=30),
                )

        # The next group is read from the database again, so new requests are not missed.
        await asyncio.gather(*(make(i) for i in ids[:POSTS_AT_ONCE]))


KNOWN_FAILURES = {
    "MONTHLY_CAP",
    "CAMPAIGN_CAP",
    "BRAND_MISSING",
    "VALIDATION",
    "POLICY",
    "PERMANENT",
    "TRANSIENT",
    "RATE_LIMIT",
    "MEDIA_CHECKS",
    "TEXT_TOO_LONG",
    "SCENE_WITHOUT_VOICE",
    "RENDERER_DOWN",
    "RENDER_FAILED",
}


async def nudge_campaign(ref: CampaignRef) -> None:
    """Wakes the campaign's workflow, or starts it. Call after the database commit."""
    try:
        async with asyncio.timeout(10):
            client = await get_temporal()
            await client.start_workflow(
                CampaignWorkflow.run,
                ref,
                id=f"campaign-{ref.campaign_id}",
                task_queue=get_settings().temporal_task_queue,
                id_reuse_policy=WorkflowIDReusePolicy.ALLOW_DUPLICATE,
                start_signal="nudge",
            )
    except Exception:
        log.exception("could not reach the workflow engine")
        await steps.record_failure(ref, "WORKFLOW_UNAVAILABLE")


async def wake_campaigns() -> None:
    """After a restart or an update, posts may be waiting for a step that nobody asks for."""
    async with transaction() as conn:
        rows = (await conn.execute(text("SELECT * FROM campaigns_with_open_work()"))).all()
    for row in rows:
        await nudge_campaign(CampaignRef(str(row.org_id), str(row.campaign_id)))
