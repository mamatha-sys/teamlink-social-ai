"""Drives a campaign through the API. The workflow is replaced by a loop that runs the same
steps, so no Temporal server is needed. The real workflow is checked by running the app."""

from datetime import timedelta
from typing import Any

import httpx
import pytest

from app.agents.runner import AgentFailed
from app.campaigns import routes as campaign_routes
from app.campaigns import steps
from app.campaigns.steps import CampaignRef, today_in
from app.posts import routes as post_routes
from app.posts import steps as post_steps

BASE = "/api/v1/campaigns"
POSTS = "/api/v1/posts"


async def run_campaign(ref: CampaignRef) -> None:
    while (step := await steps.next_step(ref)) not in ("wait", "stop"):
        if step == "make_posts":
            for post_id in await post_steps.posts_to_make(ref):
                try:
                    await post_steps.make_post(ref, post_id)
                except AgentFailed as exc:
                    await post_steps.record_post_failure(ref, post_id, exc.code)
            continue
        try:
            await getattr(steps, step)(ref)
        except AgentFailed as exc:
            await steps.record_failure(ref, exc.code)


@pytest.fixture(autouse=True)
def workflow(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(campaign_routes, "nudge_campaign", run_campaign)
    monkeypatch.setattr(post_routes, "nudge_campaign", run_campaign)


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
