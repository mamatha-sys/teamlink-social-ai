"""What was spent, how the posts did, and what needs a person."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text

from app.campaigns.routes import spending_caps
from app.core.audit import record_user_action
from app.core.db import transaction
from app.identity.deps import CurrentUser, User, client_ip, require

router = APIRouter(prefix="/api/v1", tags=["insights"])
Viewer = Annotated[CurrentUser, Depends(require("analytics.view"))]
BudgetManager = Annotated[CurrentUser, Depends(require("budget.manage"))]
WARN_AT = Decimal("0.8")


class Share(BaseModel):
    key: str
    inr: float


class CampaignCost(BaseModel):
    id: UUID
    name: str
    month_inr: float
    total_inr: float
    cap_inr: float
    posts: int


class MonthCost(BaseModel):
    month: str
    inr: float


class Costs(BaseModel):
    month_inr: float
    reserved_inr: float  # calls that are running now
    monthly_cap_inr: float
    campaign_cap_inr: float
    warning: bool
    by_category: list[Share]
    by_provider: list[Share]
    campaigns: list[CampaignCost]
    months: list[MonthCost]


class Limits(BaseModel):
    monthly_cap_inr: int = Field(ge=0, le=1_000_000)
    campaign_cap_inr: int = Field(ge=0, le=1_000_000)

    @model_validator(mode="after")
    def campaign_fits_in_month(self) -> "Limits":
        if self.campaign_cap_inr > self.monthly_cap_inr:
            raise ValueError("a campaign cannot have more than the month")
        return self


@router.get("/costs")
async def costs(user: Viewer) -> Costs:
    async with transaction(org_id=user.org_id) as conn:
        campaign_cap, month_cap = await spending_caps(conn)
        spent = await conn.scalar(
            text(
                "SELECT coalesce(sum(amount_inr), 0) FROM cost_transactions t"
                " WHERE t.occurred_at >= month_start()"
            )
        )
        reserved = await conn.scalar(
            text(
                "SELECT coalesce(sum(reserved_inr), 0) FROM agent_executions"
                " WHERE status = 'running'"
            )
        )
        by_category = await conn.execute(
            text(
                "SELECT category AS key, sum(amount_inr) AS inr FROM cost_transactions t"
                " WHERE t.occurred_at >= month_start()"
                " GROUP BY 1 HAVING sum(amount_inr) <> 0 ORDER BY 2 DESC"
            )
        )
        by_provider = await conn.execute(
            text(
                "SELECT coalesce(p.key, 'other') AS key, sum(amount_inr) AS inr"
                " FROM cost_transactions t LEFT JOIN api_providers p ON p.id = t.provider_id"
                " WHERE t.occurred_at >= month_start()"
                " GROUP BY 1 HAVING sum(amount_inr) <> 0 ORDER BY 2 DESC"
            )
        )
        campaigns = await conn.execute(
            text(
                "SELECT c.id, c.name, least(coalesce(c.budget_inr, :cap), :cap) AS cap_inr,"
                " coalesce(sum(t.amount_inr) FILTER (WHERE t.occurred_at >= month_start()), 0)"
                "  AS month_inr,"
                " coalesce(sum(t.amount_inr), 0) AS total_inr,"
                " (SELECT count(*) FROM content_items i WHERE i.campaign_id = c.id) AS posts"
                " FROM campaigns c LEFT JOIN cost_transactions t ON t.campaign_id = c.id"
                " WHERE c.deleted_at IS NULL GROUP BY c.id ORDER BY 4 DESC, 5 DESC, c.id DESC"
                " LIMIT 100"
            ),
            {"cap": campaign_cap},
        )
        months = await conn.execute(
            text(
                "SELECT to_char(m, 'YYYY-MM') AS month, coalesce(sum(t.amount_inr), 0) AS inr"
                " FROM generate_series(date_trunc('month', now() AT TIME ZONE 'Asia/Kolkata')"
                "   - interval '5 months', now() AT TIME ZONE 'Asia/Kolkata', '1 month') m"
                " LEFT JOIN cost_transactions t"
                "  ON date_trunc('month', t.occurred_at AT TIME ZONE 'Asia/Kolkata') = m"
                " GROUP BY m ORDER BY m"
            )
        )
        return Costs(
            month_inr=spent,
            reserved_inr=reserved,
            monthly_cap_inr=month_cap,
            campaign_cap_inr=campaign_cap,
            warning=spent + reserved >= WARN_AT * Decimal(month_cap),
            by_category=[Share(**r) for r in by_category.mappings()],
            by_provider=[Share(**r) for r in by_provider.mappings()],
            campaigns=[CampaignCost(**r) for r in campaigns.mappings()],
            months=[MonthCost(**r) for r in months.mappings()],
        )


@router.put("/costs/limits", status_code=204)
async def set_limits(body: Limits, request: Request, user: BudgetManager) -> None:
    """The database refuses every paid call that does not fit under these."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await conn.execute(
            text(
                "UPDATE organizations SET settings = settings || jsonb_build_object("
                "'monthly_cap_inr', CAST(:m AS int), 'campaign_cap_inr', CAST(:c AS int))"
            ),
            {"m": body.monthly_cap_inr, "c": body.campaign_cap_inr},
        )
        await record_user_action(
            conn,
            org_id=user.org_id,
            user_id=user.user_id,
            action="budget.limits_changed",
            entity_type="organization",
            entity_id=user.org_id,
            after=body.model_dump(),
            ip=client_ip(request),
        )


# ---------------------------------------------------------------- results


class PostResult(BaseModel):
    post_id: UUID
    title: str
    format: str
    language: str
    platform: str
    campaign: str
    published_at: datetime
    url: str | None
    is_mock: bool
    measured_at: datetime | None
    # None: the platform does not give this number. It is never shown as 0.
    views: int | None
    reach: int | None
    likes: int | None
    comments: int | None
    shares: int | None
    saves: int | None
    avg_view_duration_seconds: float | None
    engagement_rate: float | None  # Section 18, as each platform defines it
    interactions_per_view: float | None  # the same formula everywhere, to compare platforms


class PlatformResult(BaseModel):
    platform: str
    posts: int
    views: int | None
    interactions: int | None
    interactions_per_view: float | None


class Results(BaseModel):
    days: int
    has_mock: bool
    platforms: list[PlatformResult]
    posts: list[PostResult]


def _interactions(row: PostResult) -> int | None:
    parts = [n for n in (row.likes, row.comments, row.shares, row.saves) if n is not None]
    return sum(parts) if parts else None


def _rate(part: int | None, whole: int | None) -> float | None:
    return round(part / whole, 4) if part is not None and whole else None


@router.get("/results")
async def results(user: Viewer, days: Annotated[int, Query(ge=1, le=365)] = 30) -> Results:
    async with transaction(org_id=user.org_id) as conn:
        rows = await conn.execute(
            text(
                "SELECT i.id AS post_id, i.title, i.format, i.language, a.platform,"
                " c.name AS campaign, j.published_at, j.external_url AS url, a.is_mock,"
                " s.captured_at AS measured_at, s.views, s.reach, s.likes, s.comments, s.shares,"
                " s.saves, s.avg_view_duration_seconds"
                " FROM publishing_jobs j JOIN social_accounts a ON a.id = j.social_account_id"
                " JOIN content_variants v ON v.id = j.content_variant_id"
                " JOIN content_items i ON i.id = v.content_item_id"
                " JOIN campaigns c ON c.id = i.campaign_id"
                " LEFT JOIN LATERAL (SELECT * FROM analytics_snapshots n"
                "  WHERE n.publishing_job_id = j.id AND NOT (n.raw ? 'error')"
                "  ORDER BY captured_at DESC LIMIT 1) s ON true"
                " WHERE j.status = 'published'"
                " AND j.published_at > now() - make_interval(days => :d)"
                " ORDER BY s.views DESC NULLS LAST, j.published_at DESC LIMIT 500"
            ),
            {"d": days},
        )
        posts = [
            PostResult(**r, engagement_rate=None, interactions_per_view=None)
            for r in rows.mappings()
        ]
    for post in posts:
        done = _interactions(post)
        post.interactions_per_view = _rate(done, post.views)
        # YouTube's own measure (engaged views) needs one more permission, so views are used.
        post.engagement_rate = _rate(done, post.views if post.platform == "youtube" else post.reach)
    platforms = []
    for name in ("youtube", "instagram", "facebook"):
        own = [p for p in posts if p.platform == name]
        if not own:
            continue
        measured = [p for p in own if p.views is not None]
        views = sum(p.views or 0 for p in measured) if measured else None
        done = sum(_interactions(p) or 0 for p in measured) if measured else None
        platforms.append(
            PlatformResult(
                platform=name,
                posts=len(own),
                views=views,
                interactions=done,
                interactions_per_view=_rate(done, views),
            )
        )
    return Results(
        days=days, has_mock=any(p.is_mock for p in posts), platforms=platforms, posts=posts
    )


# ---------------------------------------------------------------- what needs a person


class Attention(BaseModel):
    kind: str
    count: int
    detail: str | None = None


@router.get("/attention")
async def attention(user: User) -> list[Attention]:
    """Counted from the data each time, so a solved problem disappears by itself."""
    async with transaction(org_id=user.org_id) as conn:
        _, month_cap = await spending_caps(conn)
        rows = await conn.execute(
            text(
                "SELECT 'stopped' AS kind, count(*) AS count, NULL AS detail"
                "  FROM publishing_controls WHERE paused"
                " UNION ALL SELECT 'accounts', count(*), string_agg(display_name, ', ')"
                "  FROM social_accounts WHERE status = 'needs_reauth' AND deleted_at IS NULL"
                " UNION ALL SELECT 'publishing', count(*), NULL FROM publishing_jobs"
                "  WHERE status IN ('failed','paused')"
                " UNION ALL SELECT 'manual', count(*), NULL FROM publishing_jobs"
                "  WHERE status = 'published' AND publish_state ? 'manual_step'"
                "  AND NOT manual_done"
                " UNION ALL SELECT 'posts', count(*), NULL FROM content_items i"
                "  JOIN campaigns c ON c.id = i.campaign_id AND c.status = 'active'"
                "  WHERE i.error_code IS NOT NULL AND i.deleted_at IS NULL"
                " UNION ALL SELECT 'unscheduled', count(*), NULL FROM content_items i"
                "  JOIN campaigns c ON c.id = i.campaign_id AND c.status = 'active'"
                "  WHERE i.status = 'approved' AND i.deleted_at IS NULL"
                " UNION ALL SELECT 'budget', (sum(amount_inr) >= :warn)::int, NULL"
                "  FROM cost_transactions WHERE occurred_at >= month_start()"
            ),
            {"warn": WARN_AT * Decimal(month_cap)},
        )
        return [Attention(**r) for r in rows.mappings() if r["count"]]
