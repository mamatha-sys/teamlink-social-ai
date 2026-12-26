"""When approved posts go out, and the kill switch. Nothing here talks to a platform: this only
fills the schedule that the publisher works through."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.accounts.binding import settle
from app.core.audit import record_user_action
from app.core.db import transaction
from app.identity.deps import CurrentUser, User, client_ip, require
from app.posts.routes import locked_post
from app.publishing.draft import load_draft
from app.registry import platform_for

router = APIRouter(prefix="/api/v1", tags=["publishing"])
Scheduler = Annotated[CurrentUser, Depends(require("publish.schedule"))]
Pauser = Annotated[CurrentUser, Depends(require("publish.pause"))]
MAX_AHEAD = timedelta(days=180)


class Slot(BaseModel):
    platform: str
    at: AwareDatetime | None  # None: as soon as possible


class Schedule(BaseModel):
    seen: str
    slots: list[Slot] = Field(min_length=1, max_length=3)
    first_posts: list[str] = []  # platforms whose very first post the person has agreed to


class Move(BaseModel):
    at: AwareDatetime | None
    first_post: bool = False
    checked: bool = False  # the person looked at the platform and the post is not there


class Pause(BaseModel):
    paused: bool
    account_id: UUID | None = None  # None: the whole organisation


class Controls(BaseModel):
    paused: bool
    paused_by: str | None
    paused_at: datetime | None
    stopped_for_everyone: bool


class Job(BaseModel):
    id: UUID
    post_id: UUID
    title: str
    platform: str
    account: str
    is_mock: bool
    status: str
    scheduled_at: datetime
    published_at: datetime | None
    url: str | None
    error_code: str | None
    error: str | None
    manual_step: str | None


JOBS = """
SELECT j.id, i.id AS post_id, i.title, a.platform, a.display_name AS account, a.is_mock, j.status,
  j.scheduled_at, j.published_at, j.external_url AS url, j.last_error_code AS error_code,
  j.last_error AS error, CASE WHEN NOT j.manual_done THEN j.publish_state->>'manual_step' END
  AS manual_step
FROM publishing_jobs j
JOIN social_accounts a ON a.id = j.social_account_id
JOIN content_variants v ON v.id = j.content_variant_id
JOIN content_items i ON i.id = v.content_item_id
WHERE j.status <> 'cancelled'
"""


@router.get("/publishing/jobs")
async def list_jobs(user: User, post_id: UUID | None = None) -> list[Job]:
    sql = JOBS + (" AND i.id = :p ORDER BY a.platform" if post_id else "")
    if post_id is None:
        sql += (
            " AND (j.status <> 'published' OR j.published_at > now() - interval '30 days')"
            " ORDER BY j.status = 'published', j.scheduled_at LIMIT 300"
        )
    async with transaction(org_id=user.org_id) as conn:
        rows = await conn.execute(text(sql), {"p": post_id} if post_id else {})
        return [Job(**r) for r in rows.mappings()]


def _time(at: datetime | None) -> datetime:
    now = datetime.now(UTC)
    if at is None:
        return now
    if at < now - timedelta(minutes=5):
        raise HTTPException(422, "time_in_past")
    if at > now + MAX_AHEAD:
        raise HTTPException(422, "time_too_far")
    return at


async def _account_ready(
    conn: AsyncConnection, variant: Any, *, first_agreed: bool, user: CurrentUser
) -> None:
    """Checks everything that can be known now, so the problem is not found at posting time."""
    if variant.account_status != "connected":
        raise HTTPException(409, "NEEDS_REAUTH")
    adapter = platform_for(variant.platform, account_is_mock=variant.account_is_mock)
    if adapter is None:
        raise HTTPException(409, "ADAPTER_OFF")
    draft, made_by_mock = await load_draft(conn, variant.id)
    if made_by_mock and not adapter.is_mock:
        raise HTTPException(409, "MOCK_CONTENT")
    if problems := adapter.problems(draft):
        raise HTTPException(409, problems[0])
    if variant.first_publish_approved_at is None:
        if not first_agreed:
            raise HTTPException(409, "FIRST_POST")
        await conn.execute(
            text("UPDATE social_accounts SET first_publish_approved_at = now() WHERE id = :a"),
            {"a": variant.social_account_id},
        )
        await record_user_action(
            conn,
            org_id=user.org_id,
            user_id=user.user_id,
            action="account.first_post_approved",
            entity_type="social_account",
            entity_id=variant.social_account_id,
        )


VARIANT = """
SELECT v.id, v.platform, v.social_account_id, a.status AS account_status,
  a.is_mock AS account_is_mock, a.first_publish_approved_at,
  (SELECT r.id FROM approval_requests r WHERE r.content_variant_id = v.id AND r.covers = 'post'
     AND r.decision = 'approved' AND r.content_hash = v.content_hash) AS approval_id
FROM content_variants v JOIN social_accounts a ON a.id = v.social_account_id
"""


@router.post("/posts/{post_id}/schedule", status_code=204)
async def schedule(post_id: UUID, body: Schedule, request: Request, user: Scheduler) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await locked_post(conn, post_id, "approved", "scheduled", seen=body.seen)
        for slot in body.slots:
            at = _time(slot.at)
            variant = (
                await conn.execute(
                    text(VARIANT + " WHERE v.content_item_id = :i AND v.platform = :p"),
                    {"i": post_id, "p": slot.platform},
                )
            ).one_or_none()
            if variant is None:
                raise HTTPException(409, "account_missing")
            if variant.approval_id is None:
                raise HTTPException(409, "post_moved_on")
            await _account_ready(
                conn, variant, first_agreed=slot.platform in body.first_posts, user=user
            )
            taken = await conn.scalar(
                text(
                    "SELECT 1 FROM publishing_jobs WHERE content_variant_id = :v"
                    " AND status <> 'cancelled'"
                ),
                {"v": variant.id},
            )
            if taken:
                raise HTTPException(409, "already_scheduled")
            job = uuid4()
            await conn.execute(
                text(
                    "INSERT INTO publishing_jobs (id, org_id, content_variant_id,"
                    " social_account_id, approval_request_id, idempotency_key, scheduled_at,"
                    " status) VALUES (:id, :o, :v, :a, :r, :k, :at, 'scheduled')"
                ),
                {
                    "id": job,
                    "o": user.org_id,
                    "v": variant.id,
                    "a": variant.social_account_id,
                    "r": variant.approval_id,
                    "k": str(job),
                    "at": at,
                },
            )
        await conn.execute(
            text("UPDATE content_items SET status = 'scheduled' WHERE id = :i"), {"i": post_id}
        )
        await _audit(conn, request, user, "post.scheduled", post_id, body.model_dump(mode="json"))


async def _audit(
    conn: AsyncConnection,
    request: Request,
    user: CurrentUser,
    action: str,
    post_id: UUID | None,
    after: dict[str, Any] | None = None,
) -> None:
    await record_user_action(
        conn,
        org_id=user.org_id,
        user_id=user.user_id,
        action=action,
        entity_type="content_item" if post_id else "publishing",
        entity_id=post_id,
        after=after,
        ip=client_ip(request),
    )


async def _locked_job(conn: AsyncConnection, job_id: UUID, *allowed: str) -> Any:
    post_id = await conn.scalar(
        text(
            "SELECT v.content_item_id FROM publishing_jobs j"
            " JOIN content_variants v ON v.id = j.content_variant_id WHERE j.id = :j"
        ),
        {"j": job_id},
    )
    if post_id is None:
        raise HTTPException(404, "not_found")
    await locked_post(conn, post_id, "scheduled")
    job = (
        await conn.execute(
            text("SELECT * FROM publishing_jobs WHERE id = :j FOR UPDATE"), {"j": job_id}
        )
    ).one()
    if job.status not in allowed:
        raise HTTPException(409, "job_moved_on")
    return job, post_id


@router.put("/publishing/jobs/{job_id}", status_code=204)
async def move(job_id: UUID, body: Move, request: Request, user: Scheduler) -> None:
    """Another time, or another try."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        job, post_id = await _locked_job(conn, job_id, "scheduled", "paused", "failed")
        at = _time(body.at)
        if job.last_error_code == "UNSURE" and not body.checked:
            raise HTTPException(409, "UNSURE")
        variant = (
            await conn.execute(text(VARIANT + " WHERE v.id = :v"), {"v": job.content_variant_id})
        ).one_or_none()
        if variant is None or variant.approval_id is None:
            raise HTTPException(409, "post_moved_on")
        await _account_ready(conn, variant, first_agreed=body.first_post, user=user)
        # A try that failed begins from the start. One that only waited goes on where it was.
        again = job.status == "failed"
        await conn.execute(
            text(
                "UPDATE publishing_jobs SET status = 'scheduled', scheduled_at = :at,"
                " next_retry_at = NULL, attempt_count = 0, last_error_code = NULL,"
                " last_error = NULL, publish_state = CASE WHEN :again THEN '{}'::jsonb"
                "  ELSE publish_state - 'tries' END WHERE id = :j"
            ),
            {"j": job_id, "at": at, "again": again},
        )
        await _audit(
            conn,
            request,
            user,
            "post.publish_again" if again else "post.rescheduled",
            post_id,
            {"job": str(job_id), **body.model_dump(mode="json")},
        )


@router.delete("/publishing/jobs/{job_id}", status_code=204)
async def cancel(job_id: UUID, request: Request, user: Scheduler) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        _, post_id = await _locked_job(conn, job_id, "scheduled", "paused", "failed")
        await conn.execute(
            text("UPDATE publishing_jobs SET status = 'cancelled' WHERE id = :j"), {"j": job_id}
        )
        await settle(conn, post_id)
        await _audit(conn, request, user, "post.unscheduled", post_id, {"job": str(job_id)})


@router.post("/publishing/jobs/{job_id}/manual-done", status_code=204)
async def manual_done(job_id: UUID, request: Request, user: Scheduler) -> None:
    """The person has done on the platform what its API cannot do."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        post_id = await conn.scalar(
            text(
                "UPDATE publishing_jobs j SET manual_done = true FROM content_variants v"
                " WHERE j.id = :j AND v.id = j.content_variant_id AND j.status = 'published'"
                " RETURNING v.content_item_id"
            ),
            {"j": job_id},
        )
        if post_id is None:
            raise HTTPException(404, "not_found")
        await _audit(conn, request, user, "post.manual_step_done", post_id, {"job": str(job_id)})


@router.get("/publishing/controls")
async def controls(user: User) -> Controls:
    async with transaction(org_id=user.org_id) as conn:
        rows = {
            r.scope: r
            for r in await conn.execute(
                text(
                    "SELECT c.scope, c.paused, c.paused_at, u.full_name FROM publishing_controls c"
                    " LEFT JOIN users u ON u.id = c.paused_by WHERE c.scope IN ('global','tenant')"
                )
            )
        }
    own = rows.get("tenant")
    on = own is not None and own.paused
    return Controls(
        paused=on,
        paused_by=own.full_name if own and on else None,
        paused_at=own.paused_at if own and on else None,
        stopped_for_everyone=rows["global"].paused,
    )


@router.put("/publishing/controls", status_code=204)
async def pause(body: Pause, request: Request, user: Pauser) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        if body.account_id and not await conn.scalar(
            text("SELECT 1 FROM social_accounts WHERE id = :a AND deleted_at IS NULL"),
            {"a": body.account_id},
        ):
            raise HTTPException(404, "not_found")
        await conn.execute(
            text(
                "INSERT INTO publishing_controls"
                " (scope, org_id, social_account_id, paused, paused_by, paused_at)"
                " VALUES (:s, :o, :a, :p, :u, now())"
                " ON CONFLICT (scope, org_id, social_account_id) DO UPDATE"
                " SET paused = excluded.paused, paused_by = excluded.paused_by,"
                "  paused_at = excluded.paused_at"
            ),
            {
                "s": "account" if body.account_id else "tenant",
                "o": user.org_id,
                "a": body.account_id,
                "p": body.paused,
                "u": user.user_id,
            },
        )
        await _audit(
            conn,
            request,
            user,
            "publishing.stopped" if body.paused else "publishing.started",
            None,
            body.model_dump(mode="json"),
        )
