"""Brief to approved plan, through the API. The workflow is replaced by a loop that runs the
same steps, so no Temporal server is needed. The real workflow is tested in Docker."""

from datetime import timedelta
from typing import Any

import httpx
import psycopg
import pytest

from app.agents.runner import AgentFailed
from app.campaigns import routes, steps
from app.campaigns.steps import CampaignRef, today_in
from tests.conftest import Tenant, add_member, sign_in

BASE = "/api/v1/campaigns"


@pytest.fixture(autouse=True)
def workflow(monkeypatch: pytest.MonkeyPatch) -> None:
    async def run(ref: CampaignRef) -> None:
        while (step := await steps.next_step(ref)) not in ("wait", "stop"):
            try:
                await getattr(steps, step)(ref)
            except AgentFailed as exc:
                await steps.record_failure(ref, exc.code)

    monkeypatch.setattr(routes, "nudge_campaign", run)


async def new_campaign(
    client: httpx.AsyncClient, brief: str = "Promote our staffing service"
) -> str:
    kit = {"name": f"B {brief[:20]}", "languages": ["te", "en"], "banned_phrases": ["చౌక"]}
    brand = (await client.post("/api/v1/brands", json=kit)).json()["id"]
    made = await client.post(BASE, json={"brand_id": brand, "brief": brief})
    assert made.status_code == 201, made.text
    return f"{BASE}/{made.json()['id']}"


def form(**changes: Any) -> dict[str, Any]:
    start = today_in("Asia/Kolkata") + timedelta(days=1)
    return {
        "name": "January",
        "offer": "staffing",
        "audience": "HR managers",
        "location": "Hyderabad",
        "objective": "leads",
        "languages": ["te", "en"],
        "platforms": ["youtube", "instagram", "facebook"],
        "start_date": start.isoformat(),
        "duration_days": 14,
        "posts_per_week": 3,
        "post_time": "19:00",
        "budget_inr": 2000,
    } | changes


async def test_brief_to_approved_plan(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    path = await new_campaign(client)
    seen = (await client.get(path)).json()
    assert seen["status"] == "brief_review"
    assert "audience" in seen["brief"]["missing"]

    assert (await client.post(f"{path}/plan", json=form())).status_code == 202
    seen = (await client.get(path)).json()
    assert seen["status"] == "plan_review"
    assert seen["spending"]["campaign_cap_inr"] == 2000
    plan = seen["plan"]
    assert plan["is_mock"] and len(plan["ideas"]) == 6
    for idea in plan["ideas"]:
        assert ("youtube" in idea["platforms"]) == (idea["format"] == "short_video")

    idea = plan["ideas"][0]
    edit = {k: idea[k] for k in ("topic", "angle", "planned_date")} | {"skipped": True}
    assert (await client.put(f"{path}/ideas/{idea['id']}", json=edit)).status_code == 204
    assert (await client.post(f"{path}/plan/approve")).status_code == 204
    seen = (await client.get(path)).json()
    assert (seen["status"], seen["plan"]["decision"]) == ("active", "approved")
    items = admin.execute(
        "SELECT status, risk_tier FROM content_items WHERE org_id = %s", [tenant.org_id]
    ).fetchall()
    assert items == [("idea", "standard")] * 5
    jobs = admin.execute(
        "SELECT count(*) FROM publishing_jobs WHERE org_id = %s", [tenant.org_id]
    ).fetchone()
    assert jobs == (0,)  # approving a plan publishes nothing
    assert (await client.post(f"{path}/plan/approve")).status_code == 409


async def test_changes_make_a_new_plan_and_keep_the_old_one(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    path = await new_campaign(client)
    await client.post(f"{path}/plan", json=form())
    assert (
        await client.post(f"{path}/plan/request-changes", json={"comments": " "})
    ).status_code == 422
    r = await client.post(f"{path}/plan/request-changes", json={"comments": "తెలుగు ఎక్కువ"})
    assert r.status_code == 202
    seen = (await client.get(path)).json()
    assert (seen["status"], seen["plan"]["version"], len(seen["plan"]["ideas"])) == (
        "plan_review",
        2,
        6,
    )
    plans = admin.execute(
        "SELECT decision, comments FROM campaign_plans WHERE org_id = %s ORDER BY version",
        [tenant.org_id],
    ).fetchall()
    assert plans == [("changes_requested", "తెలుగు ఎక్కువ"), ("pending", None)]


async def test_a_sensitive_campaign_cannot_be_made_ordinary(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    path = await new_campaign(client, "Digital marketing for doctors in Hyderabad")
    assert (await client.get(path)).json()["risk_tier"] == "sensitive"
    await client.post(f"{path}/plan", json=form(offer="marketing", audience="owners"))
    assert (await client.get(path)).json()["risk_tier"] == "sensitive"


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"budget_inr": 3001}, "budget_above_cap"),
        ({"duration_days": 90, "posts_per_week": 7}, "too_many_posts"),
        ({"start_date": "2026-01-01"}, "start_date_in_past"),
    ],
)
async def test_brief_limits(
    client: httpx.AsyncClient, tenant: Tenant, changes: dict[str, Any], code: str
) -> None:
    await sign_in(client, tenant.email)
    path = await new_campaign(client)
    r = await client.post(f"{path}/plan", json=form(**changes))
    assert (r.status_code, r.json()["detail"]) == (422, code)


async def test_idea_edits_follow_the_rules(client: httpx.AsyncClient, tenant: Tenant) -> None:
    await sign_in(client, tenant.email)
    path = await new_campaign(client)
    await client.post(f"{path}/plan", json=form())
    first, second = (await client.get(path)).json()["plan"]["ideas"][:2]
    url = f"{path}/ideas/{first['id']}"
    good = {"topic": "T", "angle": "A", "planned_date": first["planned_date"], "skipped": False}

    async def error(**changes: Any) -> str:
        return str((await client.put(url, json=good | changes)).json()["detail"])

    assert await error(topic="చౌక ధర") == "banned_phrase"
    assert await error(planned_date="2030-01-01") == "date_outside_campaign"
    assert await error(planned_date=second["planned_date"]) == "date_taken"


async def test_failure_is_shown_and_can_be_tried_again(
    client: httpx.AsyncClient, tenant: Tenant, monkeypatch: pytest.MonkeyPatch
) -> None:
    await sign_in(client, tenant.email)
    path = await new_campaign(client)

    async def broken(*_: object) -> None:
        raise AgentFailed("POLICY")

    with monkeypatch.context() as patch:
        patch.setattr(steps, "run_task", broken)
        await client.post(f"{path}/plan", json=form())
    seen = (await client.get(path)).json()
    assert (seen["status"], seen["error_code"]) == ("planning", "POLICY")
    assert (await client.post(f"{path}/retry")).status_code == 202
    seen = (await client.get(path)).json()
    assert (seen["status"], seen["error_code"]) == ("plan_review", None)


async def test_who_may_do_what(
    client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    path = await new_campaign(client)
    await client.post(f"{path}/plan", json=form())

    await sign_in(client, add_member(admin, tenant.org_id, "editor").email)
    assert (await client.post(f"{path}/plan/approve")).status_code == 403
    await sign_in(client, add_member(admin, tenant.org_id, "viewer").email)
    assert (await client.get(path)).status_code == 200
    assert (await client.post(f"{path}/cancel")).status_code == 403

    await sign_in(client, other_tenant.email)
    assert (await client.get(BASE)).json() == []
    assert (await client.get(path)).status_code == 404
    for action in ("plan/approve", "cancel", "retry"):
        assert (await client.post(f"{path}/{action}")).status_code == 404

    await sign_in(client, tenant.email)
    assert (await client.post(f"{path}/cancel")).status_code == 204
    assert (await client.get(path)).json()["status"] == "cancelled"
