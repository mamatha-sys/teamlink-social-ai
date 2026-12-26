"""The approval center. Nothing here can publish: it records what a person decided."""

from datetime import date, datetime, time
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, StringConstraints
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.agents.review import PASS_SCORE
from app.brands.kit import load_kit
from app.campaigns.steps import CampaignRef
from app.core.audit import record_user_action
from app.core.db import transaction
from app.identity.deps import CurrentUser, User, client_ip, require
from app.posts.draft import Content, Draft, content_problems
from app.posts.steps import UNFINISHED, drop_media, latest_script, save_script
from app.workflows.campaign import nudge_campaign

router = APIRouter(prefix="/api/v1/posts", tags=["posts"])
Editor = Annotated[CurrentUser, Depends(require("content.edit"))]
Approver = Annotated[CurrentUser, Depends(require("content.approve"))]


class PostSummary(BaseModel):
    id: UUID
    campaign_id: UUID
    campaign: str
    brand: str
    title: str
    format: str
    language: str
    status: str
    error_code: str | None
    risk_tier: str
    planned_date: date
    post_time: time
    platforms: list[str]
    score: int | None
    open_flags: int
    waiting_for: str | None  # what the person is asked to approve: 'words' or 'post'
    thumb_id: UUID | None  # the first picture, or the cover of the video
    goes_out_at: datetime | None  # the first time on a platform, once a person has chosen it


class MediaFile(BaseModel):
    id: UUID
    kind: str
    is_mock: bool
    cover_id: UUID | None = None


class Credit(BaseModel):
    site: str
    author: str
    page: str


class PlatformPost(BaseModel):
    platform: str
    title: str | None
    text: str
    tags: list[str]
    ai_generated: bool
    account: str | None
    first_post_done: bool  # False: the person is asked once more before the account's first post


class Version(BaseModel):
    version: int
    author: str
    is_mock: bool
    created_at: datetime
    score: int | None


class Report(BaseModel):
    score: int
    pass_score: int
    passed: bool
    is_mock: bool
    scores: dict[str, int]
    problems: list[dict[str, str]]


class FlagOut(BaseModel):
    id: UUID
    kind: str
    quote: str
    reason: str
    confirmed_by: str | None


class DecisionOut(BaseModel):
    decision: str
    by: str
    at: datetime
    comments: str | None


class PostDetail(PostSummary):
    angle: str
    seen: str
    is_mock: bool
    content: Draft | None
    platform_posts: list[PlatformPost]
    media: list[MediaFile]
    media_report: dict[str, Any] | None
    credits: list[Credit]
    report: Report | None
    flags: list[FlagOut]
    versions: list[Version]
    decisions: list[DecisionOut]
    cost_inr: float
    needs_second_person: bool


class Decision(BaseModel):
    """`seen` names the words, files and accounts on the person's screen. Anything newer is never
    approved unseen."""

    seen: str


class Comments(Decision):
    comments: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)
    ]


class Edit(Decision):
    content: Content


class Confirmation(BaseModel):
    confirmed: bool


SUMMARY = """
SELECT i.id, i.campaign_id, c.name AS campaign, b.name AS brand, i.title, i.format, i.language,
  i.status, i.error_code, i.risk_tier, k.planned_date, k.post_time, k.platforms, q.score, i.org_id,
  i.brand_id, c.status AS campaign_status, c.created_by AS campaign_by, n.angle, s.id AS script_id,
  (SELECT count(*) FROM content_flags f
     WHERE f.script_id = s.id AND f.confirmed_by IS NULL) AS open_flags,
  (SELECT min(r.covers) FROM approval_requests r
     WHERE r.content_item_id = i.id AND r.decision = 'pending') AS waiting_for,
  (SELECT coalesce(md5(string_agg(v.content_hash, ',' ORDER BY v.platform)), '')
     FROM content_variants v WHERE v.content_item_id = i.id) AS seen,
  i.media_report,
  (SELECT coalesce(v.cover_asset_id, v.media_asset_ids[1]) FROM content_variants v
     WHERE v.content_item_id = i.id AND v.deleted_at IS NULL ORDER BY v.platform LIMIT 1)
    AS thumb_id,
  (SELECT min(coalesce(j.published_at, j.scheduled_at)) FROM publishing_jobs j
     JOIN content_variants v ON v.id = j.content_variant_id
     WHERE v.content_item_id = i.id AND j.status <> 'cancelled') AS goes_out_at
FROM content_items i
JOIN campaigns c ON c.id = i.campaign_id
JOIN brands b ON b.id = i.brand_id
JOIN content_ideas n ON n.id = i.content_idea_id
JOIN LATERAL (SELECT min(planned_date) AS planned_date, min(slot_time) AS post_time,
    array_agg(platform ORDER BY platform) AS platforms
  FROM content_calendar_items WHERE content_idea_id = n.id) k ON k.planned_date IS NOT NULL
LEFT JOIN LATERAL (SELECT id FROM scripts WHERE content_item_id = i.id
  ORDER BY version DESC LIMIT 1) s ON true
LEFT JOIN qc_reports q ON q.script_id = s.id
WHERE i.deleted_at IS NULL AND c.deleted_at IS NULL
"""


@router.get("")
async def list_posts(
    user: User, campaign_id: UUID | None = None, todo: bool = False
) -> list[PostSummary]:
    sql = SUMMARY
    if campaign_id:
        sql += " AND i.campaign_id = :c ORDER BY k.planned_date, i.id LIMIT 200"
    elif not todo:
        sql += " AND c.status <> 'cancelled' ORDER BY k.planned_date DESC, i.id LIMIT 500"
    else:
        # Waiting first, then the ones that need the most care, then the earliest.
        sql += (
            " AND (i.status IN ('awaiting_approval', 'approved') OR i.error_code IS NOT NULL)"
            " AND c.status = 'active' ORDER BY i.status <> 'awaiting_approval',"
            " i.risk_tier <> 'sensitive', k.planned_date, i.id LIMIT 200"
        )
    async with transaction(org_id=user.org_id) as conn:
        rows = await conn.execute(text(sql), {"c": campaign_id} if campaign_id else {})
        return [PostSummary(**_fields(PostSummary, r)) for r in rows.mappings()]


def _fields(model: type[BaseModel], row: Any) -> dict[str, Any]:
    return {k: v for k, v in row.items() if k in model.model_fields}


@router.get("/waiting-count")
async def waiting_count(user: User) -> int:
    async with transaction(org_id=user.org_id) as conn:
        found: int = (
            await conn.execute(
                text(
                    "SELECT count(*) FROM content_items i"
                    " JOIN campaigns c ON c.id = i.campaign_id AND c.status = 'active'"
                    " WHERE i.status = 'awaiting_approval' AND i.deleted_at IS NULL"
                )
            )
        ).scalar_one()
        return found


async def _needs_second_person(conn: AsyncConnection, user: CurrentUser, row: Any) -> bool:
    """On a sensitive topic, the person who made the content does not approve it alone. Someone
    who is the only approver in the organisation may, and the audit log says so."""
    return await _made_it(conn, user, row) and await _another_approver(conn, user)


async def _made_it(conn: AsyncConnection, user: CurrentUser, row: Any) -> bool:
    if row["risk_tier"] != "sensitive":
        return False
    if row["campaign_by"] == user.user_id:
        return True
    wrote: bool = (
        await conn.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM scripts"
                " WHERE content_item_id = :i AND created_by = :u)"
            ),
            {"i": row["id"], "u": user.user_id},
        )
    ).scalar_one()
    return wrote


async def _another_approver(conn: AsyncConnection, user: CurrentUser) -> bool:
    other: bool = (
        await conn.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM memberships m"
                " JOIN role_permissions rp ON rp.role_id = m.role_id"
                " JOIN permissions p ON p.id = rp.permission_id AND p.key = 'content.approve'"
                " WHERE m.org_id = :o AND m.status = 'active' AND m.user_id <> :u)"
            ),
            {"o": user.org_id, "u": user.user_id},
        )
    ).scalar_one()
    return other


@router.get("/{post_id}")
async def get_post(post_id: UUID, user: User) -> PostDetail:
    async with transaction(org_id=user.org_id) as conn:
        row = (
            (await conn.execute(text(SUMMARY + " AND i.id = :id"), {"id": post_id}))
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise HTTPException(404, "not_found")
        ids = {"i": post_id, "s": row["script_id"]}
        script = await latest_script(conn, post_id)
        variants = await conn.execute(
            text(
                "SELECT v.platform, v.title, coalesce(v.caption, v.description, '') AS text,"
                " v.tags, (v.platform_options->>'ai_generated')::boolean IS TRUE AS ai_generated,"
                " a.display_name AS account,"
                " a.first_publish_approved_at IS NOT NULL AS first_post_done"
                " FROM content_variants v LEFT JOIN social_accounts a ON a.id = v.social_account_id"
                " WHERE v.content_item_id = :i AND v.deleted_at IS NULL ORDER BY v.platform"
            ),
            ids,
        )
        # Every platform gets the same files, so they are listed once.
        media = await conn.execute(
            text(
                "SELECT m.id, m.asset_type AS kind, m.is_mock, v.cover_asset_id AS cover_id"
                " FROM (SELECT * FROM content_variants WHERE content_item_id = :i"
                "  ORDER BY platform LIMIT 1) v"
                " CROSS JOIN LATERAL unnest(v.media_asset_ids) WITH ORDINALITY f(id, place)"
                " JOIN media_assets m ON m.id = f.id ORDER BY f.place"
            ),
            ids,
        )
        credits = await conn.execute(
            text(
                "SELECT DISTINCT origin->>'site' AS site, origin->>'author' AS author,"
                " origin->>'page' AS page FROM media_assets m JOIN content_items i"
                " ON i.id = m.content_item_id AND (m.origin->>'run')::int = i.media_run"
                " WHERE i.id = :i AND m.source = 'stock'"
            ),
            ids,
        )
        report = (
            await conn.execute(text("SELECT * FROM qc_reports WHERE script_id = :s"), ids)
        ).one_or_none()
        flags = await conn.execute(
            text(
                "SELECT f.id, f.kind, f.quote, f.reason, u.full_name AS confirmed_by"
                " FROM content_flags f LEFT JOIN users u ON u.id = f.confirmed_by"
                " WHERE f.script_id = :s ORDER BY f.kind DESC, f.id"
            ),
            ids,
        )
        versions = await conn.execute(
            text(
                "SELECT s.version, coalesce(u.full_name, a.name) AS author, s.is_mock,"
                " s.created_at, q.score FROM scripts s"
                " LEFT JOIN users u ON u.id = s.created_by"
                " LEFT JOIN ai_agents a ON a.id = s.created_by_agent_id"
                " LEFT JOIN qc_reports q ON q.script_id = s.id"
                " WHERE s.content_item_id = :i ORDER BY s.version DESC"
            ),
            ids,
        )
        # One decision covers every platform of the post, so it is shown once.
        decisions = await conn.execute(
            text(
                "SELECT DISTINCT r.decided_at AS at, r.comments, u.full_name AS by,"
                " CASE WHEN r.decision = 'expired' THEN 'approved' ELSE r.decision END AS decision"
                " FROM approval_requests r JOIN users u ON u.id = r.decided_by"
                " WHERE r.content_item_id = :i ORDER BY at DESC"
            ),
            ids,
        )
        cost = (
            await conn.execute(
                text(
                    "SELECT coalesce(sum(amount_inr), 0) FROM cost_transactions"
                    " WHERE content_item_id = :i"
                ),
                ids,
            )
        ).scalar_one()
        return PostDetail(
            **_fields(PostSummary, row),
            angle=row["angle"],
            seen=row["seen"],
            media=[MediaFile(**f) for f in media.mappings()],
            media_report=row["media_report"],
            credits=[Credit(**c) for c in credits.mappings()],
            is_mock=script.is_mock if script else False,
            content=Draft(**script.body) if script else None,
            platform_posts=[PlatformPost(**v) for v in variants.mappings()],
            report=Report(
                score=report.score,
                pass_score=PASS_SCORE,
                passed=report.passed,
                is_mock=report.is_mock,
                scores=report.report["scores"],
                problems=report.report["problems"],
            )
            if report
            else None,
            flags=[FlagOut(**f) for f in flags.mappings()],
            versions=[Version(**v) for v in versions.mappings()],
            decisions=[DecisionOut(**d) for d in decisions.mappings()],
            cost_inr=cost,
            needs_second_person=await _needs_second_person(conn, user, row),
        )


async def locked_post(
    conn: AsyncConnection, post_id: UUID, *allowed: str, seen: str | None = None
) -> Any:
    """The post, locked, and only if it is still what the person saw."""
    # Same order as the campaign routes: the campaign first, so nothing can deadlock.
    campaign = (
        await conn.execute(
            text(
                "SELECT status FROM campaigns WHERE id ="
                " (SELECT campaign_id FROM content_items WHERE id = :i) FOR SHARE"
            ),
            {"i": post_id},
        )
    ).one_or_none()
    if campaign is None:
        raise HTTPException(404, "not_found")
    await conn.execute(text("SELECT 1 FROM content_items WHERE id = :i FOR UPDATE"), {"i": post_id})
    row = (
        (await conn.execute(text(SUMMARY + " AND i.id = :i"), {"i": post_id}))
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404, "not_found")
    if campaign.status != "active" or row["status"] not in allowed:
        raise HTTPException(409, "post_moved_on")
    if seen is not None and row["seen"] != seen:
        raise HTTPException(409, "post_moved_on")
    return row


async def _audit(
    conn: AsyncConnection,
    request: Request,
    user: CurrentUser,
    action: str,
    post_id: UUID,
    after: dict[str, Any] | None = None,
) -> None:
    await record_user_action(
        conn,
        org_id=user.org_id,
        user_id=user.user_id,
        action=action,
        entity_type="content_item",
        entity_id=post_id,
        after=after,
        ip=client_ip(request),
    )


async def _decide(
    conn: AsyncConnection, post_id: UUID, user: CurrentUser, decision: str, comments: str | None
) -> None:
    changed = await conn.execute(
        text(
            "UPDATE approval_requests SET decision = :d, comments = :m, decided_by = :u,"
            " decided_at = now() WHERE content_item_id = :i AND decision = 'pending'"
        ),
        {"d": decision, "m": comments, "u": user.user_id, "i": post_id},
    )
    if changed.rowcount == 0:
        raise HTTPException(409, "post_moved_on")


async def _nothing_sent(conn: AsyncConnection, post_id: UUID) -> None:
    """Words that are already on one platform are not changed for the others."""
    sent = await conn.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM publishing_jobs j JOIN content_variants v"
            " ON v.id = j.content_variant_id WHERE v.content_item_id = :i"
            " AND j.status IN ('uploading','processing','published'))"
        ),
        {"i": post_id},
    )
    if sent:
        raise HTTPException(409, "already_sent")


async def _set_status(conn: AsyncConnection, post_id: UUID, status: str) -> None:
    await conn.execute(
        text("UPDATE content_items SET status = :s WHERE id = :i"), {"s": status, "i": post_id}
    )


def _ref(user: CurrentUser, row: Any) -> CampaignRef:
    return CampaignRef(str(user.org_id), str(row["campaign_id"]))


@router.put("/{post_id}/flags/{flag_id}", status_code=204)
async def confirm_flag(
    post_id: UUID, flag_id: UUID, body: Confirmation, request: Request, user: Approver
) -> None:
    """A person says: I read these words and I can stand behind them."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await locked_post(conn, post_id, "awaiting_approval")
        changed = (
            await conn.execute(
                text(
                    "UPDATE content_flags SET confirmed_by = CASE WHEN :yes THEN :u END,"
                    " confirmed_at = CASE WHEN :yes THEN now() END"
                    " WHERE id = :f AND script_id = :s RETURNING kind, quote"
                ),
                {"yes": body.confirmed, "u": user.user_id, "f": flag_id, "s": row["script_id"]},
            )
        ).one_or_none()
        if changed is None:
            raise HTTPException(404, "not_found")
        await _audit(
            conn,
            request,
            user,
            "post.flag_confirmed" if body.confirmed else "post.flag_reopened",
            post_id,
            {"kind": changed.kind, "quote": changed.quote},
        )


@router.post("/{post_id}/approve", status_code=204)
async def approve(post_id: UUID, body: Decision, request: Request, user: Approver) -> None:
    """First the words, then the finished post with its picture or video. Only the second
    approval can lead to publishing."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await locked_post(conn, post_id, "awaiting_approval", seen=body.seen)
        if row["open_flags"]:
            raise HTTPException(422, "flags_not_confirmed")
        own = await _made_it(conn, user, row)
        if own and await _another_approver(conn, user):
            raise HTTPException(403, "needs_second_person")
        await _decide(conn, post_id, user, "approved", None)
        finished = row["waiting_for"] == "post"
        await _set_status(conn, post_id, "approved" if finished else "producing")
        await _audit(
            conn,
            request,
            user,
            "post.approved" if finished else "post.words_approved",
            post_id,
            {"seen": body.seen, "own_sensitive_content": own},
        )
    await nudge_campaign(_ref(user, row))


@router.post("/{post_id}/request-changes", status_code=202)
async def request_changes(post_id: UUID, body: Comments, request: Request, user: Approver) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await locked_post(conn, post_id, "awaiting_approval", seen=body.seen)
        await _decide(conn, post_id, user, "changes_requested", body.comments)
        await conn.execute(
            text(
                "UPDATE content_items SET status = 'scripting', feedback = :f, auto_revisions = 0"
                " WHERE id = :i"
            ),
            {"f": body.comments, "i": post_id},
        )
        await _audit(
            conn, request, user, "post.changes_requested", post_id, {"comments": body.comments}
        )
    await nudge_campaign(_ref(user, row))


@router.post("/{post_id}/reject", status_code=204)
async def reject(post_id: UUID, body: Decision, request: Request, user: Approver) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await locked_post(conn, post_id, "awaiting_approval", seen=body.seen)
        await _decide(conn, post_id, user, "rejected", None)
        await _set_status(conn, post_id, "rejected")
        await _audit(conn, request, user, "post.rejected", post_id)
    await nudge_campaign(_ref(user, row))


@router.put("/{post_id}/content", status_code=202)
async def edit(post_id: UUID, body: Edit, request: Request, user: Editor) -> None:
    """A person's own words become a new version. They are checked again but not rewritten."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await locked_post(
            conn, post_id, "awaiting_approval", "producing", "approved", "scheduled", seen=body.seen
        )
        await _nothing_sent(conn, post_id)
        found = await load_kit(conn, row["brand_id"])
        if found is None:
            raise HTTPException(409, "BRAND_MISSING")
        problems = content_problems(
            body.content,
            fmt=row["format"],
            language=row["language"],
            platforms=row["platforms"],
            kit=found[0],
        )
        if problems:
            raise HTTPException(422, {"code": "content_rules", "problems": problems})
        last = await latest_script(conn, post_id)
        draft = Draft(**body.content.model_dump(), claims=last.body["claims"])
        item = (
            await conn.execute(text("SELECT * FROM content_items WHERE id = :i"), {"i": post_id})
        ).one()
        await conn.execute(
            text("UPDATE content_items SET error_code = NULL WHERE id = :i"), {"i": post_id}
        )
        await save_script(conn, item, draft, is_mock=last.is_mock, user_id=user.user_id)
        await _audit(conn, request, user, "post.edited", post_id, {"version": last.version + 1})
    await nudge_campaign(_ref(user, row))


@router.post("/{post_id}/new-media", status_code=202)
async def new_media(post_id: UUID, body: Decision, request: Request, user: Editor) -> None:
    """The words are fine but the pictures or the voice are not. Buys new ones."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await locked_post(
            conn, post_id, "awaiting_approval", "producing", "approved", "scheduled", seen=body.seen
        )
        await _nothing_sent(conn, post_id)
        failed = row["status"] == "producing" and row["error_code"]
        if not failed and not row["media_report"]:
            raise HTTPException(409, "post_moved_on")
        await drop_media(conn, post_id)
        await conn.execute(
            text(
                "UPDATE content_items SET status = 'producing', error_code = NULL,"
                " media_run = media_run + 1 WHERE id = :i"
            ),
            {"i": post_id},
        )
        await _audit(conn, request, user, "post.new_media", post_id)
    await nudge_campaign(_ref(user, row))


@router.post("/{post_id}/retry", status_code=202)
async def retry(post_id: UUID, request: Request, user: Editor) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await locked_post(conn, post_id, *UNFINISHED)
        # Without a recorded error the work may still be running, so only wake the workflow.
        if row["error_code"]:
            await conn.execute(
                text(
                    "UPDATE content_items SET error_code = NULL, run_no = run_no + 1 WHERE id = :i"
                ),
                {"i": post_id},
            )
            await _audit(conn, request, user, "post.retried", post_id)
    await nudge_campaign(_ref(user, row))
