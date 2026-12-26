"""Builds a post that is ready for approval, as the application role."""

from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.db import transaction
from app.publishing.engine import get_publisher_engine
from tests.conftest import Tenant


async def one(conn: AsyncConnection, sql: str, **params: object) -> UUID:
    return (await conn.execute(text(sql), params)).scalar_one()


@dataclass(frozen=True)
class Post:
    brand_id: UUID
    campaign_id: UUID
    account_id: UUID
    item_id: UUID
    variant_id: UUID


async def make_post(t: Tenant) -> Post:
    async with transaction(org_id=t.org_id) as c:
        o = t.org_id
        brand = await one(
            c, "INSERT INTO brands (org_id, name) VALUES (:o, :n) RETURNING id", o=o, n=str(uuid4())
        )
        account = await one(
            c,
            "INSERT INTO social_accounts"
            " (org_id, brand_id, platform, platform_account_id, display_name,"
            "  first_publish_approved_at)"
            " VALUES (:o, :b, 'instagram', :p, 'Test', now()) RETURNING id",
            o=o,
            b=brand,
            p=str(uuid4()),
        )
        campaign = await one(
            c,
            "INSERT INTO campaigns (org_id, brand_id, name, brief, objective, start_date, end_date)"
            " VALUES (:o, :b, 'C', '{}', 'awareness', '2027-01-01', '2027-01-30') RETURNING id",
            o=o,
            b=brand,
        )
        item = await one(
            c,
            "INSERT INTO content_items (org_id, campaign_id, brand_id, title, format)"
            " VALUES (:o, :c, :b, 'T', 'image') RETURNING id",
            o=o,
            c=campaign,
            b=brand,
        )
        asset = await one(
            c,
            "INSERT INTO media_assets (org_id, content_item_id, asset_type, storage_key, mime_type,"
            " size_bytes, checksum_sha256, source, licence)"
            " VALUES (:o, :i, 'image', :k, 'image/jpeg', 1, 'x', 'derived', 'test') RETURNING id",
            o=o,
            i=item,
            k=str(uuid4()),
        )
        variant = await one(
            c,
            "INSERT INTO content_variants (org_id, content_item_id, social_account_id, platform,"
            " caption, aspect_ratio, media_asset_ids, primary_asset_id)"
            " VALUES (:o, :i, :a, 'instagram', 'నమస్తే', '4:5', ARRAY[:m]::uuid[], :m)"
            " RETURNING id",
            m=asset,
            o=o,
            i=item,
            a=account,
        )
    return Post(brand, campaign, account, item, variant)


async def request_approval(t: Tenant, p: Post, covers: str = "post") -> UUID:
    async with transaction(org_id=t.org_id) as c:
        return await one(
            c,
            "INSERT INTO approval_requests"
            " (org_id, content_item_id, content_variant_id, risk_tier, requested_by, covers)"
            " VALUES (:o, :i, :v, 'standard', :u, :c) RETURNING id",
            c=covers,
            o=t.org_id,
            i=p.item_id,
            v=p.variant_id,
            u=t.user_id,
        )


async def decide(t: Tenant, approval: UUID, decision: str) -> None:
    async with transaction(org_id=t.org_id) as c:
        await c.execute(
            text(
                "UPDATE approval_requests SET decision = :d, decided_by = :u, decided_at = now()"
                " WHERE id = :a"
            ),
            {"d": decision, "u": t.user_id, "a": approval},
        )


async def approve(t: Tenant, p: Post) -> UUID:
    approval = await request_approval(t, p)
    await decide(t, approval, "approved")
    return approval


async def add_job(t: Tenant, p: Post, status: str, approval: UUID | None) -> UUID:
    async with transaction(org_id=t.org_id) as c:
        return await one(
            c,
            "INSERT INTO publishing_jobs (org_id, content_variant_id, social_account_id,"
            " approval_request_id, idempotency_key, scheduled_at, status)"
            " VALUES (:o, :v, :s, :a, :k, now(), :st) RETURNING id",
            o=t.org_id,
            v=p.variant_id,
            s=p.account_id,
            a=approval,
            k=str(uuid4()),
            st=status,
        )


async def set_job(t: Tenant, job: UUID, status: str, *, publisher: bool = True) -> None:
    engine = get_publisher_engine() if publisher else None
    async with transaction(org_id=t.org_id, engine=engine) as c:
        await c.execute(
            text("UPDATE publishing_jobs SET status = :s WHERE id = :j"), {"s": status, "j": job}
        )
