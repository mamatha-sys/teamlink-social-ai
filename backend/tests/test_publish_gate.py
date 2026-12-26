"""Nothing may be scheduled or sent without a person's approval of exactly that content."""

import asyncio

import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.db import transaction
from tests.conftest import Tenant
from tests.content import (
    add_job,
    approve,
    decide,
    make_post,
    one,
    request_approval,
    set_job,
)

SENDING = ["scheduled", "uploading", "processing"]


async def job_status(t: Tenant, job: object) -> str:
    async with transaction(org_id=t.org_id) as c:
        return str(await one(c, "SELECT status FROM publishing_jobs WHERE id = :j", j=job))


async def edit_caption(t: Tenant, variant: object, caption: str = "changed") -> None:
    async with transaction(org_id=t.org_id) as c:
        await c.execute(
            text("UPDATE content_variants SET caption = :c WHERE id = :v"),
            {"c": caption, "v": variant},
        )


@pytest.mark.parametrize("status", SENDING)
async def test_refused_without_approval(tenant: Tenant, status: str) -> None:
    post = await make_post(tenant)
    with pytest.raises(DBAPIError, match="no valid approval"):
        await add_job(tenant, post, status, None)


@pytest.mark.parametrize("decision", ["pending", "rejected", "changes_requested"])
async def test_refused_when_not_approved(tenant: Tenant, decision: str) -> None:
    post = await make_post(tenant)
    approval = await request_approval(tenant, post)
    if decision != "pending":
        await decide(tenant, approval, decision)
    with pytest.raises(DBAPIError, match="no valid approval"):
        await add_job(tenant, post, "scheduled", approval)


async def test_refused_with_the_approval_of_another_post(tenant: Tenant) -> None:
    approved, other = await make_post(tenant), await make_post(tenant)
    approval = await approve(tenant, approved)
    with pytest.raises(DBAPIError, match="no valid approval"):
        await add_job(tenant, other, "scheduled", approval)


async def test_refused_with_the_approval_of_another_tenant(
    tenant: Tenant, other_tenant: Tenant
) -> None:
    post = await make_post(tenant)
    approval = await approve(other_tenant, await make_post(other_tenant))
    with pytest.raises(DBAPIError, match="no valid approval"):
        await add_job(tenant, post, "scheduled", approval)


async def test_approved_post_can_be_sent(tenant: Tenant) -> None:
    post = await make_post(tenant)
    job = await add_job(tenant, post, "scheduled", await approve(tenant, post))
    for status in ("uploading", "processing"):
        await set_job(tenant, job, status)
    assert await job_status(tenant, job) == "processing"


async def test_editing_cancels_the_approval_and_the_schedule(tenant: Tenant) -> None:
    post = await make_post(tenant)
    approval = await approve(tenant, post)
    job = await add_job(tenant, post, "scheduled", approval)
    await edit_caption(tenant, post.variant_id)
    assert await job_status(tenant, job) == "awaiting_approval"
    async with transaction(org_id=tenant.org_id) as c:
        decision = await one(c, "SELECT decision FROM approval_requests WHERE id = :a", a=approval)
    assert decision == "expired"
    with pytest.raises(DBAPIError, match="decision is final"):
        await decide(tenant, approval, "approved")


async def test_content_cannot_change_while_it_is_sent(tenant: Tenant) -> None:
    post = await make_post(tenant)
    job = await add_job(tenant, post, "scheduled", await approve(tenant, post))
    await set_job(tenant, job, "uploading")
    with pytest.raises(DBAPIError, match="cannot be edited"):
        await edit_caption(tenant, post.variant_id)


async def test_edit_and_upload_at_the_same_moment(tenant: Tenant) -> None:
    """The upload starts while an edit is still open. The new text must not go out."""
    post = await make_post(tenant)
    job = await add_job(tenant, post, "scheduled", await approve(tenant, post))
    async with transaction(org_id=tenant.org_id) as c:
        await c.execute(
            text("UPDATE content_variants SET caption = 'late edit' WHERE id = :v"),
            {"v": post.variant_id},
        )
        upload = asyncio.create_task(set_job(tenant, job, "uploading"))
        await asyncio.sleep(0.5)
        assert not upload.done()
    with pytest.raises(DBAPIError, match="no valid approval"):
        await upload
    assert await job_status(tenant, job) == "awaiting_approval"


async def test_approval_needs_a_person(tenant: Tenant) -> None:
    post = await make_post(tenant)
    approval = await request_approval(tenant, post)
    for decision in ("approved", "auto_approved"):
        with pytest.raises(DBAPIError):
            async with transaction(org_id=tenant.org_id) as c:
                await c.execute(
                    text("UPDATE approval_requests SET decision = :d WHERE id = :a"),
                    {"d": decision, "a": approval},
                )


async def test_a_rejection_is_final(tenant: Tenant) -> None:
    post = await make_post(tenant)
    approval = await request_approval(tenant, post)
    await decide(tenant, approval, "rejected")
    with pytest.raises(DBAPIError, match="decision is final"):
        await decide(tenant, approval, "approved")


async def test_only_one_live_job_per_post(tenant: Tenant) -> None:
    post = await make_post(tenant)
    approval = await approve(tenant, post)
    await add_job(tenant, post, "scheduled", approval)
    with pytest.raises(DBAPIError, match="publishing_jobs_one_live_idx"):
        await add_job(tenant, post, "scheduled", approval)


@pytest.mark.parametrize("scope", ["global", "tenant", "account"])
async def test_kill_switch_stops_uploads(
    tenant: Tenant, admin: psycopg.Connection, scope: str
) -> None:
    post = await make_post(tenant)
    job = await add_job(tenant, post, "scheduled", await approve(tenant, post))
    if scope == "global":
        admin.execute("UPDATE publishing_controls SET paused = true WHERE scope = 'global'")
    else:
        admin.execute(
            "INSERT INTO publishing_controls (scope, org_id, social_account_id, paused)"
            " VALUES (%s, %s, %s, true)",
            [scope, tenant.org_id, post.account_id if scope == "account" else None],
        )
    try:
        with pytest.raises(DBAPIError, match="kill switch"):
            await set_job(tenant, job, "uploading")
    finally:
        admin.execute("UPDATE publishing_controls SET paused = false")
    await set_job(tenant, job, "uploading")


@pytest.mark.parametrize("status", SENDING)
async def test_an_approval_of_the_words_cannot_publish(tenant: Tenant, status: str) -> None:
    post = await make_post(tenant)
    approval = await request_approval(tenant, post, covers="words")
    await decide(tenant, approval, "approved")
    with pytest.raises(DBAPIError, match="only the words were approved"):
        await add_job(tenant, post, status, approval)
    with pytest.raises(DBAPIError, match="cannot be changed"):
        async with transaction(org_id=tenant.org_id) as c:
            await c.execute(
                text("UPDATE approval_requests SET covers = 'post' WHERE id = :a"), {"a": approval}
            )


async def test_a_post_without_an_account_cannot_be_sent(tenant: Tenant) -> None:
    post = await make_post(tenant)
    async with transaction(org_id=tenant.org_id) as c:
        await c.execute(
            text("UPDATE content_variants SET social_account_id = NULL WHERE id = :v"),
            {"v": post.variant_id},
        )
    approval = await approve(tenant, post)
    with pytest.raises(DBAPIError, match="account does not match"):
        await add_job(tenant, post, "scheduled", approval)
