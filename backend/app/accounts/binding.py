"""An approval names the account a post goes to. So when an account is connected or removed, the
posts that are not published yet need a new approval."""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.posts.steps import ask_for_approval


async def bind_waiting_posts(conn: AsyncConnection, brand_id: UUID, platform: str) -> None:
    items = (
        await conn.execute(
            text(
                "SELECT i.* FROM content_items i JOIN campaigns c ON c.id = i.campaign_id"
                " WHERE i.brand_id = :b AND i.deleted_at IS NULL AND c.status = 'active'"
                " AND (i.status = 'approved' OR (i.status = 'awaiting_approval'"
                "  AND i.media_report IS NOT NULL))"
                " AND EXISTS (SELECT 1 FROM content_variants v WHERE v.content_item_id = i.id"
                "  AND v.platform = :p AND v.social_account_id IS NULL"
                "  AND cardinality(v.media_asset_ids) > 0) FOR UPDATE OF i"
            ),
            {"b": brand_id, "p": platform},
        )
    ).all()
    for item in items:
        await ask_for_approval(conn, item)


async def unbind_account(conn: AsyncConnection, account_id: UUID) -> bool:
    """False when a post is being sent to it at this moment."""
    sending = await conn.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM publishing_jobs WHERE social_account_id = :a"
            " AND status IN ('uploading','processing'))"
        ),
        {"a": account_id},
    )
    if sending:
        return False
    await conn.execute(
        text(
            "UPDATE publishing_jobs SET status = 'cancelled' WHERE social_account_id = :a"
            " AND status IN ('pending','awaiting_approval','scheduled','paused','failed')"
        ),
        {"a": account_id},
    )
    items = (
        await conn.execute(
            text(
                "SELECT i.* FROM content_items i WHERE i.id IN ("
                " SELECT v.content_item_id FROM content_variants v WHERE v.social_account_id = :a"
                " AND NOT EXISTS (SELECT 1 FROM publishing_jobs j"
                "  WHERE j.content_variant_id = v.id AND j.status = 'published'))"
                " ORDER BY i.id FOR UPDATE"
            ),
            {"a": account_id},
        )
    ).all()
    for item in items:
        await conn.execute(
            text(
                "UPDATE content_variants SET social_account_id = NULL"
                " WHERE content_item_id = :i AND social_account_id = :a"
            ),
            {"i": item.id, "a": account_id},
        )
        if item.status == "awaiting_approval":
            await ask_for_approval(conn, item)
        elif item.status == "scheduled":
            await settle(conn, item.id)
    return True


async def settle(conn: AsyncConnection, item_id: UUID) -> None:
    """A scheduled post without open jobs is either published or only approved again."""
    await conn.execute(
        text(
            "UPDATE content_items i SET status = CASE WHEN EXISTS ("
            "  SELECT 1 FROM publishing_jobs j JOIN content_variants v"
            "  ON v.id = j.content_variant_id WHERE v.content_item_id = i.id"
            "  AND j.status = 'published') THEN 'published' ELSE 'approved' END"
            " WHERE i.id = :i AND i.status = 'scheduled' AND NOT EXISTS ("
            "  SELECT 1 FROM publishing_jobs j JOIN content_variants v"
            "  ON v.id = j.content_variant_id WHERE v.content_item_id = i.id"
            "  AND j.status NOT IN ('published','cancelled'))"
        ),
        {"i": item_id},
    )
