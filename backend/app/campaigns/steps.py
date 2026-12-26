"""The work the campaign workflow does. The database says what is next, so every step here
can run again after a crash without repeating paid work or overwriting a person's decision."""

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.agents.brief import ParsedBrief, brief_task
from app.agents.runner import AgentFailed, run_task
from app.agents.strategy import Calendar, PlanInput, Strategy, calendar_task, strategy_task
from app.brands.kit import BrandKit, load_kit
from app.campaigns.rules import platforms_for, schedule, sensitive_topics
from app.core.db import transaction

DEFAULT_DAYS = 30
Step = Literal["read_brief", "write_plan", "make_posts", "wait", "stop"]
WORKING: dict[str, Step] = {"reading_brief": "read_brief", "planning": "write_plan"}


@dataclass(frozen=True)
class CampaignRef:
    org_id: str
    campaign_id: str

    @property
    def org(self) -> UUID:
        return UUID(self.org_id)

    @property
    def campaign(self) -> UUID:
        return UUID(self.campaign_id)


async def _campaign(conn: AsyncConnection, campaign_id: UUID, *, lock: bool = False) -> Any:
    sql = "SELECT * FROM campaigns WHERE id = :id AND deleted_at IS NULL"
    if lock:
        sql += " FOR UPDATE"
    return (await conn.execute(text(sql), {"id": campaign_id})).one_or_none()


async def _set_run_status(conn: AsyncConnection, campaign_id: UUID, status: str) -> None:
    await conn.execute(
        text(
            "UPDATE workflow_executions w SET status = :s,"
            " started_at = coalesce(started_at, now()),"
            " finished_at = CASE WHEN :s IN ('succeeded','cancelled') THEN now() END"
            " FROM campaigns c WHERE c.workflow_execution_id = w.id AND c.id = :c"
        ),
        {"s": status, "c": campaign_id},
    )


async def next_step(ref: CampaignRef) -> Step:
    async with transaction(org_id=ref.org) as conn:
        row = await _campaign(conn, ref.campaign)
        if row is None:
            return "stop"
        if row.status in WORKING:
            if row.error_code:
                await _set_run_status(conn, ref.campaign, "failed")
                return "wait"
            await _set_run_status(conn, ref.campaign, "running")
            return WORKING[row.status]
        if row.status in ("brief_review", "plan_review"):
            await _set_run_status(conn, ref.campaign, "waiting_approval")
            return "wait"
        if row.status == "active":
            await conn.execute(
                text("UPDATE campaigns SET error_code = NULL WHERE id = :c AND error_code <> ''"),
                {"c": ref.campaign},
            )
            # Unfinished posts without an error are work; the rest waits for a person.
            work, waiting = (
                await conn.execute(
                    text(
                        "SELECT count(*) FILTER (WHERE error_code IS NULL"
                        "  AND status IN ('idea','scripting','qc','producing')),"
                        " count(*) FILTER (WHERE status IN"
                        "  ('idea','scripting','qc','producing','awaiting_approval'))"
                        " FROM content_items WHERE campaign_id = :c AND deleted_at IS NULL"
                    ),
                    {"c": ref.campaign},
                )
            ).one()
            if work:
                await _set_run_status(conn, ref.campaign, "running")
                return "make_posts"
            if waiting:
                await _set_run_status(conn, ref.campaign, "waiting_approval")
                return "wait"
        ended = "cancelled" if row.status == "cancelled" else "succeeded"
        await _set_run_status(conn, ref.campaign, ended)
        return "stop"


async def record_failure(ref: CampaignRef, code: str) -> None:
    async with transaction(org_id=ref.org) as conn:
        await conn.execute(
            text(
                "UPDATE campaigns SET error_code = :code"
                " WHERE id = :id AND status IN ('reading_brief','planning','active')"
            ),
            {"code": code[:60], "id": ref.campaign},
        )


async def _load(ref: CampaignRef, status: str) -> tuple[Any, BrandKit] | None:
    async with transaction(org_id=ref.org) as conn:
        row = await _campaign(conn, ref.campaign)
        if row is None or row.status != status:
            return None
        found = await load_kit(conn, row.brand_id)
    if found is None:
        raise AgentFailed("BRAND_MISSING")
    return row, found[0]


async def read_brief(ref: CampaignRef) -> None:
    loaded = await _load(ref, "reading_brief")
    if loaded is None:
        return
    row, kit = loaded
    brief: str = row.brief["text"]
    result = await run_task(ref.org, ref.campaign, f"brief:{row.run_no}", brief_task(brief, kit))
    fields = brief_fields(brief, result.output, kit, today_in(row.timezone))
    async with transaction(org_id=ref.org) as conn:
        now = await _campaign(conn, ref.campaign, lock=True)
        # Someone cancelled or restarted it while the model was working.
        if now.status != "reading_brief" or now.run_no != row.run_no:
            return
        await conn.execute(
            text(
                "UPDATE campaigns SET status = 'brief_review', name = :name,"
                " brief = CAST(:brief AS jsonb), objective = :objective, languages = :languages,"
                " platforms = :platforms, start_date = :start_date, end_date = :end_date,"
                " risk_tier = :risk_tier WHERE id = :id"
            ),
            {**fields, "brief": json.dumps(fields["brief"]), "id": ref.campaign},
        )


def today_in(timezone: str) -> date:
    return datetime.now(ZoneInfo(timezone)).date()


def brief_fields(brief: str, parsed: ParsedBrief, kit: BrandKit, today: date) -> dict[str, Any]:
    """Fills gaps with safe defaults, and says which ones, so the person can check them."""
    missing = [
        name
        for name, value in {
            "offer": parsed.offer,
            "audience": parsed.audience,
            "location": parsed.location,
            "languages": parsed.languages,
            "platforms": parsed.platforms,
            "objective": parsed.objective != "unknown",
            "duration_days": parsed.duration_days,
        }.items()
        if not value
    ]
    topics = sorted(
        {
            *parsed.sensitive_topics,
            *sensitive_topics(brief, parsed.offer, parsed.audience, kit.industry, kit.description),
        }
    )
    start = today + timedelta(days=1)
    return {
        "name": parsed.name,
        "objective": "awareness" if parsed.objective == "unknown" else parsed.objective,
        "languages": list(dict.fromkeys(parsed.languages)) or kit.languages,
        "platforms": list(dict.fromkeys(parsed.platforms)) or ["youtube", "instagram", "facebook"],
        "start_date": start,
        "end_date": start + timedelta(days=(min(parsed.duration_days, 90) or DEFAULT_DAYS) - 1),
        "risk_tier": "sensitive" if topics or kit.is_sensitive else "standard",
        "brief": {
            "text": brief,
            "offer": parsed.offer,
            "audience": parsed.audience,
            "location": parsed.location,
            "sensitive_topics": topics,
            "missing": missing,
        },
    }


async def write_plan(ref: CampaignRef) -> None:
    loaded = await _load(ref, "planning")
    if loaded is None:
        return
    row, kit = loaded
    async with transaction(org_id=ref.org) as conn:
        change_request: str | None = (
            await conn.execute(
                text(
                    "SELECT comments FROM campaign_plans WHERE campaign_id = :c"
                    " ORDER BY version DESC LIMIT 1"
                ),
                {"c": ref.campaign},
            )
        ).scalar_one_or_none()

    plan = PlanInput(
        name=row.name,
        offer=row.brief["offer"],
        audience=row.brief["audience"],
        location=row.brief["location"],
        objective=row.objective,
        languages=row.languages,
        platforms=row.platforms,
        sensitive_topics=row.brief["sensitive_topics"],
    )
    slots = schedule(row.start_date, row.end_date, row.posts_per_week)
    strategy = await run_task(
        ref.org,
        ref.campaign,
        f"strategy:{row.run_no}",
        strategy_task(plan, kit, change_request),
    )
    calendar = await run_task(
        ref.org,
        ref.campaign,
        f"calendar:{row.run_no}",
        calendar_task(plan, kit, strategy.output, slots, change_request),
    )
    async with transaction(org_id=ref.org) as conn:
        now = await _campaign(conn, ref.campaign, lock=True)
        if now.status != "planning" or now.run_no != row.run_no:
            return
        await _save_plan(
            conn,
            row,
            strategy.output,
            calendar.output,
            slots,
            is_mock=strategy.is_mock or calendar.is_mock,
        )


async def _save_plan(
    conn: AsyncConnection,
    campaign: Any,
    strategy: Strategy,
    calendar: Calendar,
    slots: list[date],
    *,
    is_mock: bool,
) -> None:
    ids = {"org": campaign.org_id, "c": campaign.id}
    await conn.execute(text("DELETE FROM content_calendar_items WHERE campaign_id = :c"), ids)
    await conn.execute(
        text("UPDATE content_ideas SET status = 'replaced' WHERE campaign_id = :c"), ids
    )
    plan_id = (
        await conn.execute(
            text(
                "INSERT INTO campaign_plans (org_id, campaign_id, version, strategy, is_mock)"
                " SELECT :org, :c, coalesce(max(version), 0) + 1, CAST(:strategy AS jsonb), :mock"
                " FROM campaign_plans WHERE campaign_id = :c RETURNING id"
            ),
            {**ids, "strategy": strategy.model_dump_json(), "mock": is_mock},
        )
    ).scalar_one()
    for piece in calendar.pieces:
        idea_id = (
            await conn.execute(
                text(
                    "INSERT INTO content_ideas (org_id, campaign_id, plan_id, topic, angle,"
                    " pillar, format, language, source_agent_id)"
                    " SELECT :org, :c, :plan, :topic, :angle, :pillar, :format, :language, id"
                    " FROM ai_agents WHERE code = 'A04' RETURNING id"
                ),
                {**ids, "plan": plan_id, **piece.model_dump(exclude={"slot"})},
            )
        ).scalar_one()
        for platform in platforms_for(piece.format, campaign.platforms):
            await conn.execute(
                text(
                    "INSERT INTO content_calendar_items"
                    " (org_id, campaign_id, content_idea_id, planned_date, slot_time, platform)"
                    " VALUES (:org, :c, :idea, :day, :time, :platform)"
                ),
                {
                    **ids,
                    "idea": idea_id,
                    "day": slots[piece.slot - 1],
                    "time": campaign.post_time,
                    "platform": platform,
                },
            )
    await conn.execute(text("UPDATE campaigns SET status = 'plan_review' WHERE id = :c"), ids)
