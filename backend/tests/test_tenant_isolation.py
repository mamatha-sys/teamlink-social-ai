import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.audit import record_user_action
from app.core.db import get_engine, transaction
from tests.conftest import Tenant
from tests.content import add_job, approve, make_post, one

# user_sessions is read before the tenant is known. Everything else needs a policy.
WITHOUT_POLICY = {"user_sessions"}


def test_every_tenant_table_enforces_rls(admin: psycopg.Connection) -> None:
    rows = admin.execute(
        "SELECT c.relname, c.relrowsecurity AND c.relforcerowsecurity FROM pg_class c"
        " JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'org_id'"
        " WHERE c.relnamespace = 'public'::regnamespace AND c.relkind IN ('r','p')"
        " AND NOT c.relispartition"
    ).fetchall()
    assert len(rows) > 15
    assert {name for name, protected in rows if not protected} == WITHOUT_POLICY


def test_app_role_cannot_bypass_rls(admin: psycopg.Connection) -> None:
    assert admin.execute(
        "SELECT rolsuper, rolbypassrls, rolcreaterole, rolcreatedb FROM pg_roles"
        " WHERE rolname = 'teamlink_app'"
    ).fetchone() == (False, False, False, False)
    owned = admin.execute(
        "SELECT count(*) FROM pg_class WHERE relowner = 'teamlink_app'::regrole"
    ).fetchone()
    assert owned == (0,)


def test_partitions_cannot_be_read_directly(admin: psycopg.Connection) -> None:
    exposed = admin.execute(
        "SELECT relname FROM pg_class WHERE relispartition AND relkind = 'r'"
        " AND has_table_privilege('teamlink_app', oid, 'SELECT')"
    ).fetchall()
    assert exposed == []


async def test_no_tenant_context_means_no_rows(tenant: Tenant) -> None:
    await make_post(tenant)
    async with transaction() as c:
        for table in ("organizations", "brands", "campaigns", "content_variants", "memberships"):
            assert await one(c, f"SELECT count(*) FROM {table}") == 0, table


async def test_other_tenants_rows_are_invisible(tenant: Tenant, other_tenant: Tenant) -> None:
    post = await make_post(tenant)
    await add_job(tenant, post, "scheduled", await approve(tenant, post))
    tables = [
        "brands",
        "social_accounts",
        "campaigns",
        "content_items",
        "content_variants",
        "approval_requests",
        "publishing_jobs",
    ]
    async with transaction(org_id=tenant.org_id) as c:
        for table in tables:
            assert await one(c, f"SELECT count(*) FROM {table}") == 1, table
    async with transaction(org_id=other_tenant.org_id) as c:
        for table in tables:
            assert await one(c, f"SELECT count(*) FROM {table}") == 0, table
        changed = await c.execute(text("UPDATE brands SET name = 'stolen'"))
        assert changed.rowcount == 0


async def test_cannot_write_into_another_tenant(tenant: Tenant, other_tenant: Tenant) -> None:
    with pytest.raises(DBAPIError, match="row-level security"):
        async with transaction(org_id=tenant.org_id) as c:
            await c.execute(
                text("INSERT INTO brands (org_id, name) VALUES (:o, 'x')"),
                {"o": other_tenant.org_id},
            )


async def test_cannot_reference_another_tenants_brand(tenant: Tenant, other_tenant: Tenant) -> None:
    theirs = await make_post(other_tenant)
    with pytest.raises(DBAPIError, match="foreign key"):
        async with transaction(org_id=tenant.org_id) as c:
            await c.execute(
                text(
                    "INSERT INTO campaigns"
                    " (org_id, brand_id, name, brief, objective, start_date, end_date)"
                    " VALUES (:o, :b, 'x', '{}', 'x', '2027-01-01', '2027-01-02')"
                ),
                {"o": tenant.org_id, "b": theirs.brand_id},
            )


async def test_context_does_not_leak_through_the_pool(tenant: Tenant) -> None:
    await make_post(tenant)
    async with get_engine().connect() as c:
        first = await one(c, "SELECT pg_backend_pid()")
        await c.execute(
            text("SELECT set_config('app.current_org_id', :o, true)"), {"o": str(tenant.org_id)}
        )
        assert await one(c, "SELECT count(*) FROM brands") == 1
        await c.commit()
        assert await one(c, "SELECT pg_backend_pid()") == first
        assert await one(c, "SELECT count(*) FROM brands") == 0


async def test_shared_rows_are_read_only(tenant: Tenant) -> None:
    async with transaction(org_id=tenant.org_id) as c:
        assert await one(c, "SELECT count(*) FROM roles") == 5
        changed = await c.execute(
            text("UPDATE publishing_controls SET paused = true WHERE scope = 'global'")
        )
        assert changed.rowcount == 0


async def test_audit_log_is_append_only_and_chained(
    tenant: Tenant, admin: psycopg.Connection
) -> None:
    for action in ("one", "two", "three"):
        async with transaction(org_id=tenant.org_id) as c:
            await record_user_action(
                c,
                org_id=tenant.org_id,
                user_id=tenant.user_id,
                action=action,
                entity_type="test",
                after={"text": "తెలుగు"},
                ip="10.0.0.1",
            )
    rows = admin.execute(
        "SELECT prev_hash, row_hash, audit_row_hash(l) FROM audit_logs l"
        " WHERE org_id = %s ORDER BY seq",
        [tenant.org_id],
    ).fetchall()
    assert [r[0] for r in rows] == [None, rows[0][1], rows[1][1]]
    assert all(stored == recomputed for _, stored, recomputed in rows)

    for statement in ("UPDATE audit_logs SET action = 'x'", "DELETE FROM audit_logs"):
        with pytest.raises(DBAPIError, match="permission denied"):
            async with transaction(org_id=tenant.org_id) as c:
                await c.execute(text(statement))
        with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
            admin.execute(statement)


async def test_cost_ledger_is_append_only(tenant: Tenant, admin: psycopg.Connection) -> None:
    async with transaction(org_id=tenant.org_id) as c:
        await c.execute(
            text(
                "INSERT INTO cost_transactions (org_id, category, amount_inr) VALUES (:o,'llm',5)"
            ),
            {"o": tenant.org_id},
        )
    with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
        admin.execute("UPDATE cost_transactions SET amount_inr = 0")
