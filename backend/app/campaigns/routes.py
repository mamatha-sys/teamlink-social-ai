import json
from datetime import date, time, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from app.agents.strategy import Strategy
from app.brands.kit import Language, load_kit
from app.campaigns.rules import (
    MAX_PIECES,
    Platform,
    allowed_formats,
    banned_found,
    estimate_inr,
    schedule,
    sensitive_topics,
)
from app.campaigns.steps import DEFAULT_DAYS, CampaignRef, today_in
from app.core.audit import record_user_action
from app.core.db import transaction
from app.identity.deps import CurrentUser, User, client_ip, require
from app.workflows.campaign import nudge_campaign

router = APIRouter(prefix="/api/v1/campaigns", tags=["campaigns"])
Creator = Annotated[CurrentUser, Depends(require("campaign.create"))]
Editor = Annotated[CurrentUser, Depends(require("content.edit"))]
Approver = Annotated[CurrentUser, Depends(require("content.approve"))]

DEFAULT_CAMPAIGN_CAP = 3000
DEFAULT_MONTHLY_CAP = 10000
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class NewCampaign(BaseModel):
    brand_id: UUID
    brief: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=2000)]


class BriefForm(BaseModel):
    """The brief after a person has checked it."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    offer: Text
    audience: Text
    location: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""
    objective: Literal["awareness", "leads", "engagement"]
    languages: list[Language] = Field(min_length=1, max_length=2)
    platforms: list[Platform] = Field(min_length=1, max_length=3)
    start_date: date
    duration_days: int = Field(ge=1, le=90)
    posts_per_week: int = Field(ge=1, le=7)
    post_time: time
    budget_inr: int = Field(ge=1)

    @property
    def end_date(self) -> date:
        return self.start_date + timedelta(days=self.duration_days - 1)


class Estimate(BaseModel):
    """What making the posts may cost. The low figure is all cheapest, the high one all video."""

    posts: int
    max_posts: int
    low_inr: int
    high_inr: int


class IdeaEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    angle: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
    planned_date: date
    skipped: bool


class ChangeRequest(BaseModel):
    comments: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)
    ]


class CampaignSummary(BaseModel):
    id: UUID
    name: str
    brand: str
    status: str
    error_code: str | None
    start_date: date
    end_date: date


class CampaignRow(CampaignSummary):
    posts: int
    waiting: int  # for a person's approval
    published: int


class Spending(BaseModel):
    campaign_inr: float
    campaign_cap_inr: float
    month_inr: float
    month_cap_inr: float


class AgentRun(BaseModel):
    agent: str
    name: str
    step: str
    status: str
    is_mock: bool
    cost_inr: float


class Idea(BaseModel):
    id: UUID
    topic: str
    angle: str
    pillar: str
    format: str
    language: str
    skipped: bool
    planned_date: date
    post_time: time
    platforms: list[str]


class Plan(BaseModel):
    version: int
    is_mock: bool
    decision: str
    strategy: Strategy
    ideas: list[Idea]
    estimate_inr: int


class CampaignDetail(CampaignSummary):
    brand_id: UUID
    brief: dict[str, Any]
    objective: str
    languages: list[str]
    platforms: list[str]
    posts_per_week: int
    post_time: time
    risk_tier: str
    spending: Spending
    runs: list[AgentRun]
    plan: Plan | None


def _ref(user: CurrentUser, campaign_id: UUID) -> CampaignRef:
    return CampaignRef(str(user.org_id), str(campaign_id))


async def _locked(conn: AsyncConnection, campaign_id: UUID, *allowed: str) -> Any:
    """The campaign, locked so that two people cannot act on it at once."""
    row = (
        await conn.execute(
            text("SELECT * FROM campaigns WHERE id = :id AND deleted_at IS NULL FOR UPDATE"),
            {"id": campaign_id},
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(404, "not_found")
    if row.status not in allowed:
        raise HTTPException(409, "campaign_moved_on")
    return row


async def _audit(
    conn: AsyncConnection,
    request: Request,
    user: CurrentUser,
    action: str,
    campaign_id: UUID,
    after: dict[str, Any] | None = None,
) -> None:
    await record_user_action(
        conn,
        org_id=user.org_id,
        user_id=user.user_id,
        action=action,
        entity_type="campaign",
        entity_id=campaign_id,
        after=after,
        ip=client_ip(request),
    )


async def spending_caps(conn: AsyncConnection) -> tuple[float, float]:
    row = (
        await conn.execute(
            text(
                "SELECT coalesce((settings->>'campaign_cap_inr')::numeric, :campaign) AS campaign,"
                " coalesce((settings->>'monthly_cap_inr')::numeric, :month) AS month"
                " FROM organizations"
            ),
            {"campaign": DEFAULT_CAMPAIGN_CAP, "month": DEFAULT_MONTHLY_CAP},
        )
    ).one()
    return float(row.campaign), float(row.month)


def _estimate(form: BriefForm) -> Estimate:
    posts = len(schedule(form.start_date, form.end_date, form.posts_per_week))
    formats = allowed_formats(form.platforms)
    totals = [round(estimate_inr([f] * posts)) for f in formats]
    return Estimate(posts=posts, max_posts=MAX_PIECES, low_inr=min(totals), high_inr=max(totals))


@router.get("")
async def list_campaigns(user: User) -> list[CampaignRow]:
    async with transaction(org_id=user.org_id) as conn:
        rows = await conn.execute(
            text(
                "SELECT c.id, c.name, b.name AS brand, c.status, c.error_code,"
                " c.start_date, c.end_date, count(i.id) AS posts,"
                " count(i.id) FILTER (WHERE i.status = 'awaiting_approval') AS waiting,"
                " count(i.id) FILTER (WHERE i.status = 'published') AS published"
                " FROM campaigns c JOIN brands b ON b.id = c.brand_id"
                " LEFT JOIN content_items i ON i.campaign_id = c.id AND i.deleted_at IS NULL"
                "  AND i.status <> 'rejected'"
                " WHERE c.deleted_at IS NULL GROUP BY c.id, b.name"
                " ORDER BY c.created_at DESC LIMIT 200"
            )
        )
        return [CampaignRow(**row) for row in rows.mappings()]


@router.post("", status_code=201)
async def create_campaign(body: NewCampaign, request: Request, user: Creator) -> dict[str, UUID]:
    campaign_id = uuid4()
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        if await load_kit(conn, body.brand_id) is None:
            raise HTTPException(404, "not_found")
        run_id = (
            await conn.execute(
                text(
                    "INSERT INTO workflow_executions"
                    " (org_id, workflow_id, brand_id, temporal_workflow_id, started_by)"
                    " SELECT :org, id, :brand, :wid, :usr FROM workflows"
                    " WHERE key = 'campaign' AND org_id IS NULL AND status = 'published'"
                    " ORDER BY version DESC LIMIT 1 RETURNING id"
                ),
                {
                    "org": user.org_id,
                    "brand": body.brand_id,
                    "wid": f"campaign-{campaign_id}",
                    "usr": user.user_id,
                },
            )
        ).scalar_one()
        # Dates and objective are placeholders until the brief has been read.
        today = today_in("Asia/Kolkata")
        await conn.execute(
            text(
                "INSERT INTO campaigns (id, org_id, brand_id, name, brief, objective, start_date,"
                " end_date, status, workflow_execution_id, created_by)"
                " VALUES (:id, :org, :brand, :name, CAST(:brief AS jsonb), 'awareness', :start,"
                " :end, 'reading_brief', :run, :usr)"
            ),
            {
                "id": campaign_id,
                "org": user.org_id,
                "brand": body.brand_id,
                "name": body.brief[:60],
                "brief": json.dumps({"text": body.brief}),
                "start": today + timedelta(days=1),
                "end": today + timedelta(days=DEFAULT_DAYS),
                "run": run_id,
                "usr": user.user_id,
            },
        )
        await _audit(conn, request, user, "campaign.created", campaign_id, {"brief": body.brief})
    await nudge_campaign(_ref(user, campaign_id))
    return {"id": campaign_id}


@router.get("/{campaign_id}")
async def get_campaign(campaign_id: UUID, user: User) -> CampaignDetail:
    async with transaction(org_id=user.org_id) as conn:
        row = (
            (
                await conn.execute(
                    text(
                        "SELECT c.*, b.name AS brand FROM campaigns c"
                        " JOIN brands b ON b.id = c.brand_id"
                        " WHERE c.id = :id AND c.deleted_at IS NULL"
                    ),
                    {"id": campaign_id},
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise HTTPException(404, "not_found")
        campaign_cap, month_cap = await spending_caps(conn)
        spent = (
            await conn.execute(
                text(
                    "SELECT coalesce(sum(amount_inr) FILTER (WHERE campaign_id = :id), 0) AS c,"
                    " coalesce(sum(amount_inr) FILTER (WHERE occurred_at >="
                    "  date_trunc('month', now(), 'Asia/Kolkata')), 0) AS m"
                    " FROM cost_transactions"
                ),
                {"id": campaign_id},
            )
        ).one()
        runs = await conn.execute(
            text(
                "SELECT a.code AS agent, a.name, e.node_key AS step, e.status, e.is_mock,"
                " coalesce((SELECT sum(t.amount_inr) FROM cost_transactions t"
                "  WHERE t.agent_execution_id = e.id), 0) AS cost_inr"
                " FROM agent_executions e JOIN ai_agents a ON a.id = e.agent_id"
                " WHERE e.campaign_id = :id ORDER BY e.started_at, e.attempt"
            ),
            {"id": campaign_id},
        )
        budget = float(row["budget_inr"]) if row["budget_inr"] is not None else campaign_cap
        return CampaignDetail(
            **{k: v for k, v in row.items() if k in CampaignDetail.model_fields},
            spending=Spending(
                campaign_inr=spent.c,
                campaign_cap_inr=min(budget, campaign_cap),
                month_inr=spent.m,
                month_cap_inr=month_cap,
            ),
            runs=[AgentRun(**r) for r in runs.mappings()],
            plan=await _latest_plan(conn, campaign_id),
        )


async def _latest_plan(conn: AsyncConnection, campaign_id: UUID) -> Plan | None:
    plan = (
        await conn.execute(
            text(
                "SELECT id, version, is_mock, decision, strategy FROM campaign_plans"
                " WHERE campaign_id = :c ORDER BY version DESC LIMIT 1"
            ),
            {"c": campaign_id},
        )
    ).one_or_none()
    if plan is None:
        return None
    rows = await conn.execute(
        text(
            "SELECT i.id, i.topic, i.angle, i.pillar, i.format, i.language,"
            " i.status = 'skipped' AS skipped, k.planned_date, k.slot_time AS post_time,"
            " array_agg(k.platform ORDER BY k.platform) AS platforms"
            " FROM content_ideas i JOIN content_calendar_items k ON k.content_idea_id = i.id"
            " WHERE i.plan_id = :p GROUP BY i.id, k.planned_date, k.slot_time"
            " ORDER BY k.planned_date, k.slot_time, i.id"
        ),
        {"p": plan.id},
    )
    ideas = [Idea(**r) for r in rows.mappings()]
    return Plan(
        version=plan.version,
        is_mock=plan.is_mock,
        decision=plan.decision,
        strategy=plan.strategy,
        ideas=ideas,
        estimate_inr=round(estimate_inr(i.format for i in ideas if not i.skipped)),
    )


@router.post("/estimate")
async def estimate(form: BriefForm, _: Creator) -> Estimate:
    return _estimate(form)


@router.post("/{campaign_id}/plan", status_code=202)
async def start_planning(
    campaign_id: UUID, form: BriefForm, request: Request, user: Creator
) -> None:
    """The person has checked the brief. Work on the strategy and calendar starts."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await _locked(conn, campaign_id, "brief_review")
        if form.start_date < today_in(row.timezone):
            raise HTTPException(422, "start_date_in_past")
        if _estimate(form).posts > MAX_PIECES:
            raise HTTPException(422, "too_many_posts")
        campaign_cap, _month = await spending_caps(conn)
        if form.budget_inr > campaign_cap:
            raise HTTPException(422, "budget_above_cap")
        # A topic that was found sensitive stays sensitive. Editing can only add more.
        topics = sorted(
            {
                *row.brief["sensitive_topics"],
                *sensitive_topics(form.name, form.offer, form.audience),
            }
        )
        brief = {
            "text": row.brief["text"],
            "offer": form.offer,
            "audience": form.audience,
            "location": form.location,
            "sensitive_topics": topics,
            "missing": [],
        }
        await conn.execute(
            text(
                "UPDATE campaigns SET status = 'planning', name = :name,"
                " brief = CAST(:brief AS jsonb), objective = :objective, languages = :languages,"
                " platforms = :platforms, start_date = :start_date, end_date = :end_date,"
                " posts_per_week = :posts_per_week, post_time = :post_time,"
                " budget_inr = :budget_inr,"
                " risk_tier = CASE WHEN :sensitive THEN 'sensitive' ELSE risk_tier END"
                " WHERE id = :id"
            ),
            {
                **form.model_dump(exclude={"offer", "audience", "location", "duration_days"}),
                "languages": list(dict.fromkeys(form.languages)),
                "platforms": list(dict.fromkeys(form.platforms)),
                "end_date": form.end_date,
                "brief": json.dumps(brief),
                "sensitive": bool(topics),
                "id": campaign_id,
            },
        )
        await _audit(
            conn,
            request,
            user,
            "campaign.brief_confirmed",
            campaign_id,
            form.model_dump(mode="json"),
        )
    await nudge_campaign(_ref(user, campaign_id))


@router.put("/{campaign_id}/ideas/{idea_id}", status_code=204)
async def edit_idea(
    campaign_id: UUID, idea_id: UUID, body: IdeaEdit, request: Request, user: Editor
) -> None:
    try:
        async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
            row = await _locked(conn, campaign_id, "plan_review")
            kit = await load_kit(conn, row.brand_id)
            if kit and banned_found(f"{body.topic} {body.angle}", kit[0].banned_phrases):
                raise HTTPException(422, "banned_phrase")
            if not row.start_date <= body.planned_date <= row.end_date:
                raise HTTPException(422, "date_outside_campaign")
            changed = await conn.execute(
                text(
                    "UPDATE content_ideas SET topic = :topic, angle = :angle,"
                    " status = CASE WHEN :skipped THEN 'skipped' ELSE 'proposed' END"
                    " WHERE id = :id AND campaign_id = :c AND status IN ('proposed','skipped')"
                ),
                {
                    "topic": body.topic,
                    "angle": body.angle,
                    "skipped": body.skipped,
                    "id": idea_id,
                    "c": campaign_id,
                },
            )
            if changed.rowcount == 0:
                raise HTTPException(404, "not_found")
            await conn.execute(
                text(
                    "UPDATE content_calendar_items SET planned_date = :day"
                    " WHERE content_idea_id = :id"
                ),
                {"day": body.planned_date, "id": idea_id},
            )
            await _audit(
                conn,
                request,
                user,
                "campaign.idea_edited",
                campaign_id,
                {"idea_id": str(idea_id), **body.model_dump(mode="json")},
            )
    except IntegrityError as exc:
        raise HTTPException(409, "date_taken") from exc


async def _decide(
    conn: AsyncConnection, campaign_id: UUID, user: CurrentUser, decision: str, comments: str | None
) -> int:
    version: int = (
        await conn.execute(
            text(
                "UPDATE campaign_plans SET decision = :d, comments = :m, decided_by = :u,"
                " decided_at = now() WHERE campaign_id = :c AND decision = 'pending'"
                " RETURNING version"
            ),
            {"d": decision, "m": comments, "u": user.user_id, "c": campaign_id},
        )
    ).scalar_one()
    return version


@router.post("/{campaign_id}/plan/approve", status_code=204)
async def approve_plan(campaign_id: UUID, request: Request, user: Approver) -> None:
    """Approves the plan only. Each post still needs its own approval before publishing."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await _locked(conn, campaign_id, "plan_review")
        version = await _decide(conn, campaign_id, user, "approved", None)
        chosen = await conn.execute(
            text(
                "WITH picked AS (UPDATE content_ideas SET status = 'selected'"
                "  WHERE campaign_id = :c AND status = 'proposed' RETURNING *)"
                " INSERT INTO content_items"
                " (org_id, campaign_id, brand_id, content_idea_id, title, format, language,"
                "  risk_tier)"
                " SELECT org_id, campaign_id, :brand, id, topic, format, language, :risk"
                " FROM picked"
            ),
            {"c": campaign_id, "brand": row.brand_id, "risk": row.risk_tier},
        )
        if chosen.rowcount == 0:
            raise HTTPException(422, "no_posts_left")
        await conn.execute(
            text("UPDATE campaigns SET status = 'active' WHERE id = :c"), {"c": campaign_id}
        )
        await _audit(
            conn,
            request,
            user,
            "campaign.plan_approved",
            campaign_id,
            {"version": version, "posts": chosen.rowcount},
        )
    await nudge_campaign(_ref(user, campaign_id))


@router.post("/{campaign_id}/plan/request-changes", status_code=202)
async def request_changes(
    campaign_id: UUID, body: ChangeRequest, request: Request, user: Approver
) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await _locked(conn, campaign_id, "plan_review")
        version = await _decide(conn, campaign_id, user, "changes_requested", body.comments)
        await conn.execute(
            text("UPDATE campaigns SET status = 'planning', run_no = run_no + 1 WHERE id = :c"),
            {"c": campaign_id},
        )
        await _audit(
            conn,
            request,
            user,
            "campaign.plan_changes_requested",
            campaign_id,
            {"version": version, "comments": body.comments},
        )
    await nudge_campaign(_ref(user, campaign_id))


@router.post("/{campaign_id}/retry", status_code=202)
async def retry(campaign_id: UUID, request: Request, user: Creator) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = await _locked(conn, campaign_id, "reading_brief", "planning", "active")
        # Without a recorded error the work may still be running, so only wake the workflow.
        if row.error_code:
            new_run = row.error_code != "WORKFLOW_UNAVAILABLE"
            await conn.execute(
                text("UPDATE campaigns SET error_code = NULL, run_no = run_no + :n WHERE id = :c"),
                {"c": campaign_id, "n": int(new_run)},
            )
            await _audit(conn, request, user, "campaign.retried", campaign_id)
        if row.status == "active":
            failed = await conn.execute(
                text(
                    "UPDATE content_items SET error_code = NULL, run_no = run_no + 1"
                    " WHERE campaign_id = :c AND error_code IS NOT NULL"
                ),
                {"c": campaign_id},
            )
            if failed.rowcount:
                await _audit(
                    conn,
                    request,
                    user,
                    "campaign.posts_retried",
                    campaign_id,
                    {"posts": failed.rowcount},
                )
    await nudge_campaign(_ref(user, campaign_id))


@router.post("/{campaign_id}/cancel", status_code=204)
async def cancel(campaign_id: UUID, request: Request, user: Creator) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await _locked(
            conn, campaign_id, "reading_brief", "brief_review", "planning", "plan_review", "active"
        )
        await conn.execute(
            text("UPDATE campaigns SET status = 'cancelled', error_code = NULL WHERE id = :c"),
            {"c": campaign_id},
        )
        # A post that is being sent at this moment cannot be called back.
        await conn.execute(
            text(
                "UPDATE publishing_jobs j SET status = 'cancelled' FROM content_variants v"
                " JOIN content_items i ON i.id = v.content_item_id"
                " WHERE v.id = j.content_variant_id AND i.campaign_id = :c AND j.status IN"
                " ('pending','awaiting_approval','scheduled','paused','failed')"
            ),
            {"c": campaign_id},
        )
        await _audit(conn, request, user, "campaign.cancelled", campaign_id)
    await nudge_campaign(_ref(user, campaign_id))
