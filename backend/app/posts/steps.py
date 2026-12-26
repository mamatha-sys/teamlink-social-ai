"""The work on one post: write, check, write again if needed, then wait for a person."""

import json
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.agents.post import PostInput, write_task
from app.agents.review import MAX_AUTO_REVISIONS, Review, Verdict, decide, review_task
from app.agents.runner import AgentFailed, run_task
from app.agents.strategy import Strategy
from app.brands.kit import BrandKit, load_kit
from app.campaigns.steps import CampaignRef
from app.core.db import transaction
from app.posts.draft import ASPECT_RATIO, Content, Draft

UNFINISHED = ("idea", "scripting", "qc")


async def posts_to_make(ref: CampaignRef) -> list[str]:
    async with transaction(org_id=ref.org) as conn:
        rows = await conn.execute(
            text(
                "SELECT i.id FROM content_items i JOIN campaigns c ON c.id = i.campaign_id"
                " LEFT JOIN content_calendar_items k ON k.content_idea_id = i.content_idea_id"
                " WHERE i.campaign_id = :c AND c.status = 'active' AND i.error_code IS NULL"
                " AND i.status = ANY(:open) AND i.deleted_at IS NULL"
                " GROUP BY i.id ORDER BY min(k.planned_date), i.id"
            ),
            {"c": ref.campaign, "open": list(UNFINISHED)},
        )
        return [str(r.id) for r in rows]


async def record_post_failure(ref: CampaignRef, post_id: str, code: str) -> None:
    async with transaction(org_id=ref.org) as conn:
        await conn.execute(
            text(
                "UPDATE content_items SET error_code = :code WHERE id = :id AND status = ANY(:open)"
            ),
            {"code": code[:60], "id": UUID(post_id), "open": list(UNFINISHED)},
        )


async def _item(conn: AsyncConnection, item_id: UUID, *, lock: bool = False) -> Any:
    """The post, if there is still work to do on it."""
    sql = (
        "SELECT i.* FROM content_items i JOIN campaigns c ON c.id = i.campaign_id"
        " WHERE i.id = :id AND c.status = 'active' AND i.error_code IS NULL"
        " AND i.status = ANY(:open) AND i.deleted_at IS NULL"
    )
    if lock:
        sql += " FOR UPDATE OF i"
    return (await conn.execute(text(sql), {"id": item_id, "open": list(UNFINISHED)})).one_or_none()


async def latest_script(conn: AsyncConnection, item_id: UUID) -> Any:
    return (
        await conn.execute(
            text("SELECT * FROM scripts WHERE content_item_id = :i ORDER BY version DESC LIMIT 1"),
            {"i": item_id},
        )
    ).one_or_none()


async def load_post(conn: AsyncConnection, item: Any) -> tuple[PostInput, BrandKit, Strategy, str]:
    """The post's input, and `facts`: the only text a claim may use as its source."""
    row = (
        await conn.execute(
            text(
                "SELECT c.brief, n.angle, n.pillar, p.strategy,"
                " (SELECT array_agg(k.platform ORDER BY k.platform) FROM content_calendar_items k"
                "  WHERE k.content_idea_id = n.id) AS platforms"
                " FROM content_items i JOIN campaigns c ON c.id = i.campaign_id"
                " JOIN content_ideas n ON n.id = i.content_idea_id"
                " JOIN campaign_plans p ON p.id = n.plan_id WHERE i.id = :i"
            ),
            {"i": item.id},
        )
    ).one()
    found = await load_kit(conn, item.brand_id)
    if found is None:
        raise AgentFailed("BRAND_MISSING")
    kit = found[0]
    told = {k: row.brief.get(k, "") for k in ("text", "offer", "audience", "location")}
    brief = "\n".join(f"{k}: {v}" for k, v in told.items())
    post = PostInput(
        topic=item.title,
        angle=row.angle,
        pillar=row.pillar,
        format=item.format,
        language=item.language,
        platforms=row.platforms,
        brief=brief,
        # A sensitive brand whose brief names no topic still gets the common rules.
        sensitive_topics=row.brief.get("sensitive_topics")
        or (["sensitive"] if item.risk_tier == "sensitive" else []),
    )
    return post, kit, Strategy(**row.strategy), f"{brief}\n{_plain(kit)}"


def _plain(kit: BrandKit) -> str:
    values = kit.model_dump(exclude={"colours", "banned_phrases", "is_sensitive", "dont"}).values()
    return "\n".join("\n".join(v) if isinstance(v, list) else str(v) for v in values)


async def save_script(
    conn: AsyncConnection,
    item: Any,
    draft: Draft,
    *,
    is_mock: bool,
    user_id: UUID | None = None,
) -> UUID:
    """Adds a version. Changing the variants cancels any approval of the older words."""
    script_id: UUID = (
        await conn.execute(
            text(
                "INSERT INTO scripts (org_id, content_item_id, version, language, body, is_mock,"
                " created_by, created_by_agent_id)"
                " SELECT :org, :i, 1 + (SELECT count(*) FROM scripts WHERE content_item_id = :i),"
                "  :lang, CAST(:body AS jsonb), :mock, CAST(:usr AS uuid),"
                "  CASE WHEN CAST(:usr AS uuid) IS NULL THEN id END"
                " FROM ai_agents WHERE code = 'A05' RETURNING id"
            ),
            {
                "org": item.org_id,
                "i": item.id,
                "lang": item.language,
                "body": draft.model_dump_json(),
                "mock": is_mock,
                "usr": user_id,
            },
        )
    ).scalar_one()
    for post in draft.posts:
        youtube = post.platform == "youtube"
        await conn.execute(
            text(
                "INSERT INTO content_variants (org_id, content_item_id, platform, title, caption,"
                " description, tags, aspect_ratio, platform_options, script_id, content_hash)"
                " VALUES (:org, :i, :platform, :title, :caption, :description, :tags, :ratio,"
                "  CAST(:options AS jsonb), :script, '')"
                " ON CONFLICT (content_item_id, platform) WHERE social_account_id IS NULL"
                " DO UPDATE SET title = excluded.title, caption = excluded.caption,"
                "  description = excluded.description, tags = excluded.tags,"
                "  platform_options = excluded.platform_options, script_id = excluded.script_id"
            ),
            {
                "org": item.org_id,
                "i": item.id,
                "platform": post.platform,
                "title": post.title if youtube else None,
                "caption": None if youtube else post.full_caption,
                "description": post.full_caption if youtube else None,
                "tags": post.tags,
                "ratio": ASPECT_RATIO[item.format],
                # The words are written by AI, and the pictures and voice will be too.
                "options": json.dumps({"ai_generated": True}),
                "script": script_id,
            },
        )
    await conn.execute(
        text("UPDATE content_items SET status = 'qc', feedback = NULL WHERE id = :i"),
        {"i": item.id},
    )
    return script_id


async def make_post(ref: CampaignRef, post_id: str) -> None:
    """Runs until the post waits for a person. Finished paid work is never bought again."""
    item_id = UUID(post_id)
    while True:
        async with transaction(org_id=ref.org) as conn:
            item = await _item(conn, item_id)
            if item is None:
                return
            script = await latest_script(conn, item_id)
            loaded = await load_post(conn, item)
            if item.status == "idea":
                await conn.execute(
                    text("UPDATE content_items SET status = 'scripting' WHERE id = :i"),
                    {"i": item_id},
                )
        if item.status == "qc":
            await _check(ref, item, script, loaded)
        else:
            await _write(ref, item, script, loaded)


type Loaded = tuple[PostInput, BrandKit, Strategy, str]


async def _write(ref: CampaignRef, item: Any, last: Any, loaded: Loaded) -> None:
    post, kit, strategy, _ = loaded
    version = last.version + 1 if last else 1
    result = await run_task(
        ref.org,
        ref.campaign,
        f"write:{item.id}:{version}:{item.run_no}",
        write_task(
            post,
            kit,
            strategy,
            Content.model_validate(_content(last.body)) if last else None,
            item.feedback,
        ),
        item.id,
    )
    async with transaction(org_id=ref.org) as conn:
        now = await _item(conn, item.id, lock=True)
        if now is None or (now.status, now.run_no) != ("scripting", item.run_no):
            return
        newest = await latest_script(conn, item.id)
        if (newest.version if newest else 0) != version - 1:
            return
        await save_script(conn, now, result.output, is_mock=result.is_mock)


def _content(body: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in body.items() if k != "claims"}


async def _check(ref: CampaignRef, item: Any, script: Any, loaded: Loaded) -> None:
    post, kit, _, facts = loaded
    draft = Draft.model_validate(script.body)
    result = await run_task(
        ref.org,
        ref.campaign,
        f"review:{item.id}:{script.version}:{item.run_no}",
        review_task(post, kit, draft, draft.claims),
        item.id,
    )
    verdict = decide(
        result.output,
        draft,
        draft.claims,
        facts=facts,
        topics=post.sensitive_topics,
        # A person's own words are never rewritten without asking.
        may_rewrite=item.auto_revisions < MAX_AUTO_REVISIONS and script.created_by is None,
    )
    async with transaction(org_id=ref.org) as conn:
        now = await _item(conn, item.id, lock=True)
        if now is None or (now.status, now.run_no) != ("qc", item.run_no):
            return
        if (await latest_script(conn, item.id)).id != script.id:
            return
        await _save_verdict(conn, now, script.id, result.output, verdict, is_mock=result.is_mock)


async def _save_verdict(
    conn: AsyncConnection,
    item: Any,
    script_id: UUID,
    review: Review,
    verdict: Verdict,
    *,
    is_mock: bool,
) -> None:
    ids = {"org": item.org_id, "i": item.id, "s": script_id}
    await conn.execute(
        text(
            "INSERT INTO qc_reports (org_id, content_item_id, script_id, score, passed, report,"
            " is_mock) VALUES (:org, :i, :s, :score, :passed, CAST(:report AS jsonb), :mock)"
        ),
        {
            **ids,
            "score": verdict.score,
            "passed": verdict.passed,
            "report": review.model_dump_json(include={"scores", "problems"}),
            "mock": is_mock,
        },
    )
    for flag in verdict.flags:
        # A person who confirmed these exact words in an earlier version is not asked again.
        await conn.execute(
            text(
                "INSERT INTO content_flags (org_id, content_item_id, script_id, kind, quote,"
                " reason, confirmed_by, confirmed_at)"
                " SELECT :org, :i, :s, :kind, :quote, :reason, o.confirmed_by, o.confirmed_at"
                " FROM (SELECT 1) one LEFT JOIN LATERAL ("
                "  SELECT confirmed_by, confirmed_at FROM content_flags"
                "  WHERE content_item_id = :i AND kind = :kind AND quote = :quote"
                "  AND confirmed_by IS NOT NULL ORDER BY confirmed_at DESC LIMIT 1) o ON true"
            ),
            {**ids, "kind": flag.kind, "quote": flag.quote, "reason": flag.reason},
        )
    if verdict.decision == "rewrite":
        await conn.execute(
            text(
                "UPDATE content_items SET status = 'scripting', feedback = :f,"
                " auto_revisions = auto_revisions + 1 WHERE id = :i"
            ),
            {**ids, "f": verdict.feedback},
        )
        return
    reasons = [f"unconfirmed_{f.kind}" for f in verdict.flags]
    if item.risk_tier == "sensitive":
        reasons.append("sensitive")
    if not verdict.passed:
        reasons.append("checks_not_passed")
    await conn.execute(
        text(
            "INSERT INTO approval_requests (org_id, content_item_id, content_variant_id,"
            " content_hash, risk_tier, reasons, requested_by_agent_id, covers)"
            " SELECT v.org_id, v.content_item_id, v.id, v.content_hash, :risk, :reasons, a.id,"
            "  'words' FROM content_variants v, ai_agents a"
            " WHERE v.content_item_id = :i AND v.script_id = :s AND a.code = 'A17'"
        ),
        {**ids, "risk": item.risk_tier, "reasons": sorted(set(reasons))},
    )
    await conn.execute(
        text("UPDATE content_items SET status = 'awaiting_approval' WHERE id = :i"), ids
    )
