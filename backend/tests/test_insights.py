"""Costs, limits, results and the list of things that need a person."""

from typing import Any

import httpx
import psycopg
import pytest

from app.publishing import engine
from tests.conftest import Tenant, add_member, sign_in
from tests.flow import new_campaign, renderer, workflow  # noqa: F401
from tests.test_publishing_flow import (
    JOBS,
    hurry,
    jobs,
    nothing_left_over,  # noqa: F401
    ready_post,
    real_job,
    schedule,
)

COSTS = "/api/v1/costs"
LIMITS = "/api/v1/costs/limits"
RESULTS = "/api/v1/results"
ATTENTION = "/api/v1/attention"


def spend(admin: psycopg.Connection, t: Tenant, amount: float, campaign: str | None = None) -> None:
    admin.execute(
        "INSERT INTO cost_transactions (org_id, campaign_id, category, amount_inr, provider_id)"
        " SELECT %s, %s, 'llm', %s, id FROM api_providers WHERE key = 'anthropic'",
        [t.org_id, campaign, amount],
    )


async def kinds(client: httpx.AsyncClient) -> dict[str, int]:
    return {a["kind"]: a["count"] for a in (await client.get(ATTENTION)).json()}


async def test_costs_by_campaign_kind_and_company(
    client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    campaign = (await new_campaign(client)).rsplit("/", 1)[1]
    spend(admin, tenant, 120, campaign)
    spend(admin, tenant, 30)
    spend(admin, other_tenant, 999)
    found = (await client.get(COSTS)).json()
    assert (found["month_inr"], found["monthly_cap_inr"], found["warning"]) == (150, 10000, False)
    assert found["by_category"] == [{"key": "llm", "inr": 150}]
    assert found["by_provider"] == [{"key": "anthropic", "inr": 150}]
    [row] = found["campaigns"]
    assert (row["id"], row["total_inr"], row["cap_inr"]) == (campaign, 120, 3000)
    assert len(found["months"]) == 6 and found["months"][-1]["inr"] == 150


async def test_limits_can_be_changed_only_with_the_right(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    limits = {"monthly_cap_inr": 200, "campaign_cap_inr": 100}
    assert (await client.put(LIMITS, json=limits)).status_code == 204
    spend(admin, tenant, 165)
    found = (await client.get(COSTS)).json()
    assert (found["monthly_cap_inr"], found["campaign_cap_inr"], found["warning"]) == (
        200,
        100,
        True,
    )
    assert (await kinds(client))["budget"] == 1
    # The database itself now refuses a call that does not fit.
    with pytest.raises(psycopg.Error, match="monthly budget cap"):
        admin.execute(
            "INSERT INTO agent_executions (org_id, agent_id, node_key, status, reserved_inr)"
            " SELECT %s, id, 'x', 'running', 40 FROM ai_agents LIMIT 1",
            [tenant.org_id],
        )
    too_much = {"monthly_cap_inr": 100, "campaign_cap_inr": 200}
    assert (await client.put(LIMITS, json=too_much)).status_code == 422
    await sign_in(client, add_member(admin, tenant.org_id, "editor").email)
    assert (await client.put(LIMITS, json=limits)).status_code == 403


async def test_results_keep_missing_numbers_empty(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    post, real = await real_job(client, tenant, admin, monkeypatch)
    await engine.publish_due()
    assert (await client.get(RESULTS)).json()["posts"][0]["views"] is None
    admin.execute("SET session_replication_role = replica")
    admin.execute(
        "UPDATE publishing_jobs SET published_at = now() - interval '2 hours' WHERE org_id = %s",
        [tenant.org_id],
    )
    admin.execute("SET session_replication_role = origin")
    await engine.collect_metrics()
    found = (await client.get(RESULTS)).json()
    [row] = found["posts"]
    assert (row["views"], row["likes"], row["comments"], row["reach"]) == (10, 2, None, None)
    assert row["interactions_per_view"] == 0.2
    assert found["has_mock"] is False
    assert found["platforms"][0]["platform"] == real.platform
    assert row["post_id"] == post["id"]


async def test_attention_list_empties_itself(
    client: httpx.AsyncClient,
    tenant: Tenant,
    other_tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    post, _ = await real_job(client, tenant, admin, monkeypatch)
    await engine.publish_due()
    assert (await kinds(client))["manual"] == 1
    [job] = await jobs(client, post)
    assert (await client.post(f"{JOBS}/{job['id']}/manual-done")).status_code == 204
    assert "manual" not in await kinds(client)
    assert (await jobs(client, post))[0]["manual_step"] is None
    stop: dict[str, Any] = {"paused": True}
    assert (await client.put("/api/v1/publishing/controls", json=stop)).status_code == 204
    assert (await kinds(client))["stopped"] == 1
    await sign_in(client, other_tenant.email)
    assert await kinds(client) == {}


async def test_test_accounts_are_marked_in_the_results(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    assert (await kinds(client))["unscheduled"] == 1
    assert (await schedule(client, post, *post["platforms"])).status_code == 204
    await engine.publish_due()
    hurry(admin, tenant)
    await engine.publish_due()
    found = (await client.get(RESULTS)).json()
    assert found["has_mock"] is True and len(found["posts"]) == 3
