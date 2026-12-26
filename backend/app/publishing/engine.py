"""Sends approved posts. This is the only code that may publish: it signs in to the database as
teamlink_publisher, and the database refuses these steps to every other part of the application.

The database is also the to-do list, so a stopped publisher simply continues later.
"""

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from functools import lru_cache
from types import SimpleNamespace
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from app import registry
from app.core.config import get_settings
from app.core.db import transaction
from app.platforms.base import (
    Access,
    Metrics,
    PlatformError,
    Progress,
    Published,
    SocialPlatformAdapter,
    Trouble,
)
from app.platforms.vault import CannotOpen, Sealed, Tokens, seal, unseal
from app.publishing.draft import load_draft

log = logging.getLogger(__name__)

# A step that is still running is not started a second time until this has passed.
LEASE = timedelta(minutes=20)
# A post about today's offer should not appear tomorrow because the computer was off.
TOO_LATE = timedelta(hours=3)
RETRY_SECONDS = (60, 300, 900, 3600)
STEPS_AT_ONCE = 30


class Stopped(Exception):
    """The kill switch was turned on, or the job changed, before anything became public."""


@dataclass(frozen=True)
class Job:
    org_id: UUID
    id: UUID


@lru_cache
def get_publisher_engine() -> AsyncEngine:
    return create_async_engine(get_settings().publisher_database_url, pool_pre_ping=True)


def _tx(org_id: UUID | None = None) -> Any:
    return transaction(org_id=org_id, engine=get_publisher_engine())


async def _due(function: str) -> list[Job]:
    async with _tx() as conn:
        rows = await conn.execute(text(f"SELECT * FROM {function}()"))  # noqa: S608 - our own names
        return [Job(*row) for row in rows]


async def publish_due(
    adapter_for: Callable[..., SocialPlatformAdapter | None] | None = None,
) -> int:
    """One round. Returns how many jobs it worked on."""
    jobs = await _due("due_publishing_jobs")
    for job in jobs:
        try:
            await work_on(job, adapter_for or registry.platform_for)
        except Exception:
            # The lease keeps this job quiet for a while, and the others go on.
            log.exception("publishing job %s stopped unexpectedly", job.id)
    return len(jobs)


async def _history(
    conn: AsyncConnection,
    job: Any,
    to: str,
    *,
    code: str | None = None,
    detail: str | None = None,
    http_status: int | None = None,
) -> None:
    await conn.execute(
        text(
            "INSERT INTO publishing_history (org_id, publishing_job_id, attempt_no, from_status,"
            " to_status, http_status, error_code, detail)"
            " VALUES (:o, :j, :n, :f, :t, :h, :c, :d)"
        ),
        {
            "o": job.org_id,
            "j": job.id,
            "n": job.attempt_count,
            "f": job.status,
            "t": to,
            "h": http_status,
            "c": code,
            "d": detail,
        },
    )


async def _claim(job: Job) -> Any:
    """Takes the job for this round. None when there is nothing to do any more."""
    async with _tx(job.org_id) as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT j.*, a.platform, a.platform_account_id, a.is_mock AS account_is_mock,"
                    " a.status AS account_status, now() - j.scheduled_at AS late,"
                    " a.first_publish_approved_at IS NOT NULL AS first_ok"
                    " FROM publishing_jobs j JOIN social_accounts a ON a.id = j.social_account_id"
                    " WHERE j.id = :j AND j.status IN ('scheduled','uploading','processing')"
                    " AND coalesce(j.next_retry_at, '-infinity') <= now()"
                    " FOR UPDATE OF j SKIP LOCKED"
                ),
                {"j": job.id},
            )
        ).one_or_none()
        if row is None:
            return None
        starting = row.status == "scheduled"
        if starting and row.attempt_count == 0 and row.late > TOO_LATE:
            await _pause(conn, row, "MISSED")
            return None
        if starting and (row.account_status != "connected" or not row.first_ok):
            await _pause(conn, row, "NEEDS_REAUTH" if row.first_ok else "FIRST_POST")
            return None
        claimed = (
            await conn.execute(
                text(
                    "UPDATE publishing_jobs SET next_retry_at = now() + :lease,"
                    " status = CASE WHEN status = 'scheduled' THEN 'uploading' ELSE status END,"
                    " attempt_count = attempt_count + CASE WHEN status = 'scheduled' THEN 1"
                    "  ELSE 0 END WHERE id = :j RETURNING status, attempt_count"
                ),
                {"j": job.id, "lease": LEASE},
            )
        ).one()
        if starting:
            await _history(conn, row, "uploading")
    return dict(row._mapping) | dict(claimed._mapping)


async def _pause(conn: AsyncConnection, job: Any, code: str) -> None:
    await conn.execute(
        text("UPDATE publishing_jobs SET status = 'paused', last_error_code = :c WHERE id = :j"),
        {"j": job.id, "c": code},
    )
    await _history(conn, job, "paused", code=code)


async def work_on(job: Job, adapter_for: Callable[..., SocialPlatformAdapter | None]) -> None:
    claimed = await _claim(job)
    if claimed is None:
        return
    row = SimpleNamespace(**claimed)
    state: dict[str, Any] = {**row.publish_state, "job": str(row.id)}

    async def before_sending(new: dict[str, Any]) -> None:
        async with _tx(job.org_id) as conn:
            if await _is_paused(conn, row.social_account_id):
                raise Stopped
            await _save_state(conn, row.id, new)

    try:
        adapter = adapter_for(row.platform, account_is_mock=row.account_is_mock)
        if adapter is None:
            raise PlatformError(Trouble.REFUSED, "ADAPTER_OFF")
        async with _tx(job.org_id) as conn:
            post, made_by_mock = await load_draft(conn, row.content_variant_id)
        if made_by_mock and not adapter.is_mock:
            raise PlatformError(Trouble.REFUSED, "MOCK_CONTENT")
        if problems := adapter.problems(post):
            raise PlatformError(Trouble.REFUSED, problems[0])
        access = await open_account(
            job.org_id, row.social_account_id, row.platform_account_id, adapter
        )
        for _ in range(STEPS_AT_ONCE):
            progress = await adapter.advance(access, post, state, before_sending)
            state = progress.state
            if progress.done:
                await _published(row, state, progress.done)
                return
            await _progress(row, progress)
            if progress.wait_seconds:
                return
    except Stopped:
        await _stopped(row)
    except PlatformError as exc:
        await _failed(row, exc)


async def _is_paused(conn: AsyncConnection, account_id: UUID) -> bool:
    paused: bool = (
        await conn.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM publishing_controls WHERE paused"
                " AND (scope IN ('global','tenant') OR social_account_id = :a))"
            ),
            {"a": account_id},
        )
    ).scalar_one()
    return paused


async def _save_state(conn: AsyncConnection, job_id: UUID, state: dict[str, Any]) -> None:
    await conn.execute(
        text("UPDATE publishing_jobs SET publish_state = CAST(:s AS jsonb) WHERE id = :j"),
        {"j": job_id, "s": json.dumps(state)},
    )


async def _progress(row: Any, progress: Progress) -> None:
    async with _tx(row.org_id) as conn:
        await _save_state(conn, row.id, progress.state)
        if not progress.wait_seconds:
            return
        await conn.execute(
            text(
                "UPDATE publishing_jobs SET status = 'processing',"
                " next_retry_at = now() + make_interval(secs => :w) WHERE id = :j"
            ),
            {"j": row.id, "w": progress.wait_seconds},
        )
        if row.status != "processing":
            await _history(conn, row, "processing")


async def _published(row: Any, state: dict[str, Any], done: Published) -> None:
    if done.manual_step:
        state = {**state, "manual_step": done.manual_step}
    async with _tx(row.org_id) as conn:
        await conn.execute(
            text(
                "UPDATE publishing_jobs SET status = 'published', external_post_id = :p,"
                " external_url = :u, published_at = now(), next_retry_at = NULL,"
                " last_error_code = NULL, last_error = NULL, publish_state = CAST(:s AS jsonb)"
                " WHERE id = :j"
            ),
            {"j": row.id, "p": done.post_id, "u": done.url, "s": json.dumps(state)},
        )
        await _history(conn, row, "published", detail=done.manual_step)
        await conn.execute(
            text(
                "UPDATE content_items i SET status = 'published' FROM content_variants v"
                " WHERE v.id = :v AND i.id = v.content_item_id AND i.status = 'scheduled'"
                " AND NOT EXISTS (SELECT 1 FROM publishing_jobs j"
                "  JOIN content_variants o ON o.id = j.content_variant_id"
                "  WHERE o.content_item_id = i.id AND j.status NOT IN ('published','cancelled'))"
            ),
            {"v": row.content_variant_id},
        )


async def _stopped(row: Any) -> None:
    """Waits. The job is due again as soon as the kill switch is turned off."""
    starting = row.status == "uploading"
    async with _tx(row.org_id) as conn:
        await conn.execute(
            text(
                "UPDATE publishing_jobs SET next_retry_at = NULL,"
                " attempt_count = greatest(attempt_count - CAST(:n AS int), 0), status = :s"
                " WHERE id = :j"
            ),
            {
                "j": row.id,
                "n": int(starting),
                "s": "scheduled" if starting else row.status,
            },
        )
        await _history(conn, row, "scheduled" if starting else row.status, code="KILL_SWITCH")


async def _failed(row: Any, exc: PlatformError) -> None:
    log.warning("publishing job %s: %s %s", row.id, exc.trouble, exc.code)
    status, wait = "failed", None
    if exc.trouble is Trouble.WAIT:
        # A limit of the platform is not a failed attempt.
        status, wait = "processing", exc.wait_seconds or 3600
    elif exc.trouble is Trouble.RETRY:
        # A job that waits for the platform has no attempts of its own, so tries are counted here.
        tries = row.publish_state.get("tries", 0)
        if tries < len(RETRY_SECONDS):
            status, wait = "processing", RETRY_SECONDS[tries]
    elif exc.trouble is Trouble.REAUTH:
        status = "paused"
    async with _tx(row.org_id) as conn:
        if exc.state is not None:
            await _save_state(conn, row.id, exc.state)
        await conn.execute(
            text(
                "UPDATE publishing_jobs SET status = :s, last_error_code = :c, last_error = :m,"
                " next_retry_at = now() + make_interval(secs => CAST(:w AS float8)),"
                " publish_state = publish_state || jsonb_build_object('tries',"
                "  coalesce((publish_state->>'tries')::int, 0) + CAST(:t AS int)) WHERE id = :j"
            ),
            {
                "j": row.id,
                "s": status,
                "c": exc.code,
                "m": str(exc)[:500],
                "w": wait,
                "t": int(exc.trouble is Trouble.RETRY),
            },
        )
        await _history(
            conn, row, status, code=exc.code, detail=str(exc)[:500], http_status=exc.http_status
        )
        if exc.trouble is Trouble.REAUTH:
            await _needs_reauth(conn, row.social_account_id)


async def _needs_reauth(conn: AsyncConnection, account_id: UUID) -> None:
    await conn.execute(
        text(
            "UPDATE social_accounts SET status = 'needs_reauth'"
            " WHERE id = :a AND status = 'connected'"
        ),
        {"a": account_id},
    )


async def open_account(
    org_id: UUID, account_id: UUID, platform_account_id: str, adapter: SocialPlatformAdapter
) -> Access:
    """Decrypts the token, and renews it when it is about to end."""
    async with _tx(org_id) as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT * FROM oauth_connections"
                    " WHERE social_account_id = :a AND status = 'active'"
                ),
                {"a": account_id},
            )
        ).one_or_none()
    if row is None:
        raise PlatformError(Trouble.REAUTH, "NEEDS_REAUTH")
    sealed = Sealed(
        row.access_token_ciphertext, row.refresh_token_ciphertext, row.wrapped_dek, row.kms_key_id
    )
    try:
        tokens = unseal(account_id, sealed, row.access_expires_at)
    except CannotOpen:
        raise PlatformError(Trouble.REAUTH, "TOKEN_KEY_CHANGED") from None
    renewed = await adapter.refresh(tokens)
    if renewed is not None:
        await _store(org_id, row.id, account_id, renewed)
        tokens = renewed
    return Access(token=tokens.access, account_id=platform_account_id)


async def _store(org_id: UUID, connection_id: UUID, account_id: UUID, tokens: Tokens) -> None:
    sealed = seal(account_id, tokens)
    async with _tx(org_id) as conn:
        await conn.execute(
            text(
                "UPDATE oauth_connections SET access_token_ciphertext = :a,"
                " refresh_token_ciphertext = :r, wrapped_dek = :w, kms_key_id = :k,"
                " access_expires_at = :e, last_refreshed_at = now() WHERE id = :i"
            ),
            {
                "a": sealed.access,
                "r": sealed.refresh,
                "w": sealed.wrapped_key,
                "k": sealed.key_id,
                "e": tokens.access_expires_at,
                "i": connection_id,
            },
        )


# ---------------------------------------------------------------- results and account checks


async def collect_metrics() -> int:
    jobs = await _due("due_metrics")
    for job in jobs:
        try:
            await _collect(job)
        except Exception:
            log.exception("could not read the results of job %s", job.id)
    return len(jobs)


async def _collect(job: Job) -> None:
    async with _tx(job.org_id) as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT j.external_post_id, j.social_account_id, a.platform,"
                    " a.platform_account_id, a.is_mock, i.format FROM publishing_jobs j"
                    " JOIN social_accounts a ON a.id = j.social_account_id"
                    " JOIN content_variants v ON v.id = j.content_variant_id"
                    " JOIN content_items i ON i.id = v.content_item_id WHERE j.id = :j"
                ),
                {"j": job.id},
            )
        ).one()
    adapter = registry.platform_for(row.platform, account_is_mock=row.is_mock)
    if adapter is None:
        return
    found, problem = Metrics(), None
    try:
        access = await open_account(
            job.org_id, row.social_account_id, row.platform_account_id, adapter
        )
        found = await adapter.metrics(access, row.external_post_id, row.format)
    except PlatformError as exc:
        # An empty row is stored too, so the same question is not asked again every minute.
        problem = exc
        found = Metrics(raw={"error": exc.code})
        log.warning("no results for job %s: %s", job.id, exc.code)
    async with _tx(job.org_id) as conn:
        await conn.execute(
            text(
                "INSERT INTO analytics_snapshots (org_id, publishing_job_id, platform, captured_at,"
                " views, impressions, reach, likes, comments, shares, saves, watch_time_seconds,"
                " avg_view_duration_seconds, raw, is_mock)"
                " VALUES (:org, :job, :platform, now(), :views, :impressions, :reach, :likes,"
                " :comments, :shares, :saves, :watch_time_seconds, :avg_view_duration_seconds,"
                " CAST(:raw AS jsonb), :mock)"
            ),
            {
                **found.__dict__,
                "raw": json.dumps(found.raw),
                "org": job.org_id,
                "job": job.id,
                "platform": row.platform,
                "mock": adapter.is_mock,
            },
        )
        if problem is not None and problem.trouble is Trouble.REAUTH:
            await _needs_reauth(conn, row.social_account_id)


async def check_accounts() -> None:
    """Once a day, so a lost permission is noticed before the next post and not by it."""
    for found in await _due("due_account_checks"):
        async with _tx(found.org_id) as conn:
            row = (
                await conn.execute(
                    text("SELECT * FROM social_accounts WHERE id = :a"), {"a": found.id}
                )
            ).one()
        adapter = registry.platform_for(row.platform, account_is_mock=row.is_mock)
        if adapter is None:
            continue
        lost = False
        try:
            await adapter.check(
                await open_account(found.org_id, found.id, row.platform_account_id, adapter)
            )
        except PlatformError as exc:
            lost = exc.trouble is Trouble.REAUTH
            log.warning("account check %s: %s", found.id, exc.code)
        async with _tx(found.org_id) as conn:
            await conn.execute(
                text("UPDATE social_accounts SET checked_at = now() WHERE id = :a"),
                {"a": found.id},
            )
            if lost:
                await _needs_reauth(conn, found.id)
