"""From an approved plan to approved words, through the API."""

from decimal import Decimal
from typing import Any

import httpx
import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.agents import runner
from app.core.config import get_settings
from app.core.db import transaction
from app.providers.base import ErrorKind, LLMRequest, LLMResult, ProviderError
from app.providers.mock import MockLLM
from tests.conftest import Tenant, add_member, sign_in
from tests.content import one
from tests.flow import POSTS, form, new_campaign, renderer, workflow  # noqa: F401

FX = get_settings().usd_inr


class Reviewer(MockLLM):
    """A paid reviewer that gives the scores and findings it was told to give."""

    key = "gemini"
    is_mock = False

    def __init__(self, *changes: dict[str, Any] | Exception) -> None:
        self.changes = list(changes)
        self.asked: list[LLMRequest] = []

    def worst_case_cost_usd(self, request: LLMRequest) -> Decimal:
        return Decimal("0.02")

    async def complete(self, request: LLMRequest) -> LLMResult:
        self.asked.append(request)
        change = self.changes.pop(0) if self.changes else {}
        if isinstance(change, Exception):
            raise change
        assert request.sample
        return LLMResult("gemini", "g", Decimal("0.01"), output=request.sample() | change)


class Writer(MockLLM):
    key = "anthropic"
    is_mock = False

    def __init__(self) -> None:
        self.asked: list[LLMRequest] = []

    def worst_case_cost_usd(self, request: LLMRequest) -> Decimal:
        return Decimal("0.20")

    async def complete(self, request: LLMRequest) -> LLMResult:
        self.asked.append(request)
        assert request.sample
        return LLMResult("anthropic", "c", Decimal("0.05"), output=request.sample())


def scores(total: int) -> dict[str, Any]:
    top = [("brief_fit", 20), ("factual", 20), ("brand_voice", 15), ("platform_fit", 15)]
    top += [("language", 15), ("originality", 10), ("technical", 5)]
    out, left = {}, total
    for name, most in top:
        out[name] = min(most, left)
        left -= out[name]
    problem = {"where": "scene 1", "what": "Slow start.", "fix": "Ask a question."}
    return {"scores": out, "problems": [problem]}


async def approved_plan(client: httpx.AsyncClient, brief: str = "Our staffing", **f: Any) -> str:
    """One week, so one post of each format. Returns the campaign path."""
    path = await new_campaign(client, f"{brief} service for local shops")
    r = await client.post(f"{path}/plan", json=form(duration_days=7, **f))
    assert r.status_code == 202, r.text
    assert (await client.post(f"{path}/plan/approve")).status_code == 204
    return path


async def posts(client: httpx.AsyncClient, path: str) -> dict[str, dict[str, Any]]:
    """Every post of the campaign in full, by format."""
    listed = (await client.get(POSTS, params={"campaign_id": path.rsplit("/", 1)[1]})).json()
    return {p["format"]: (await client.get(f"{POSTS}/{p['id']}")).json() for p in listed}


async def act(client: httpx.AsyncClient, post: dict[str, Any], action: str, **body: Any) -> Any:
    r = await client.post(f"{POSTS}/{post['id']}/{action}", json={"seen": post["seen"]} | body)
    return r.status_code if r.status_code < 300 else r.json()["detail"]


async def confirm_all(client: httpx.AsyncClient, post: dict[str, Any]) -> None:
    for flag in post["flags"]:
        r = await client.put(f"{POSTS}/{post['id']}/flags/{flag['id']}", json={"confirmed": True})
        assert r.status_code == 204, r.text


async def finished(client: httpx.AsyncClient, post: dict[str, Any]) -> dict[str, Any]:
    """Approves the words and returns the post with its picture or video."""
    await confirm_all(client, post)
    assert await act(client, post, "approve") == 204
    made: dict[str, Any] = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert made["waiting_for"] == "post", made["error_code"]
    return made


def actions(admin: psycopg.Connection, tenant: Tenant) -> list[Any]:
    return admin.execute(
        "SELECT action, after_data FROM audit_logs WHERE org_id = %s"
        " AND entity_type = 'content_item' ORDER BY seq",
        [tenant.org_id],
    ).fetchall()


async def test_plan_to_approved_words(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    path = await approved_plan(client)
    made = await posts(client, path)
    assert set(made) == {"short_video", "image", "carousel"}
    assert (await client.get(f"{POSTS}/waiting-count")).json() == 3
    todo = (await client.get(POSTS, params={"todo": True})).json()
    assert len(todo) == 3
    # The content library and the calendar read the same list without a filter.
    library = (await client.get(POSTS)).json()
    assert {p["id"] for p in library} == {p["id"] for p in made.values()}
    assert all(p["thumb_id"] is None and p["goes_out_at"] is None for p in library)
    row = (await client.get("/api/v1/campaigns")).json()[0]
    assert (row["posts"], row["waiting"], row["published"]) == (3, 3, 0)

    video = made["short_video"]
    assert video["status"] == "awaiting_approval" and video["is_mock"]
    assert [p["platform"] for p in video["platform_posts"]] == ["facebook", "instagram", "youtube"]
    assert all(p["ai_generated"] for p in video["platform_posts"])
    assert video["report"]["passed"] and video["score"] == 91
    assert video["waiting_for"] == "words" and video["media"] == []
    assert await act(client, video, "approve") == 204
    assert await act(client, video, "approve") == "post_moved_on"

    seen = (await client.get(f"{POSTS}/{video['id']}")).json()
    assert (seen["status"], seen["waiting_for"]) == ("awaiting_approval", "post")
    assert [d["decision"] for d in seen["decisions"]] == ["approved"]
    rows = admin.execute(
        "SELECT decision, covers, decided_by FROM approval_requests WHERE content_item_id = %s"
        " ORDER BY id",
        [video["id"]],
    ).fetchall()
    # The files changed the content, so the approval of the words can no longer be used.
    assert rows == [("expired", "words", tenant.user_id)] * 3 + [("pending", "post", None)] * 3
    assert actions(admin, tenant)[-1][0] == "post.words_approved"


async def test_an_unproved_claim_blocks_approval_until_a_person_confirms_it(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    post = (await posts(client, await approved_plan(client)))["carousel"]
    # The writer was sent back twice, then the checks gave up and asked a person.
    assert [v["version"] for v in post["versions"]] == [3, 2, 1]
    assert [f["kind"] for f in post["flags"]] == ["claim"] and post["open_flags"] == 1
    assert await act(client, post, "approve") == "flags_not_confirmed"
    # The database refuses too, whatever the code does.
    with pytest.raises(DBAPIError, match="has not been confirmed"):
        async with transaction(org_id=tenant.org_id) as c:
            await c.execute(
                text(
                    "UPDATE approval_requests SET decision = 'approved', decided_by = :u,"
                    " decided_at = now() WHERE content_item_id = :i AND decision = 'pending'"
                ),
                {"u": tenant.user_id, "i": post["id"]},
            )
    await confirm_all(client, post)
    assert await act(client, post, "approve") == 204
    assert "post.flag_confirmed" in [a for a, _ in actions(admin, tenant)]


async def test_changes_make_a_new_version_and_the_old_one_cannot_be_approved(
    client: httpx.AsyncClient, tenant: Tenant, monkeypatch: pytest.MonkeyPatch
) -> None:
    await sign_in(client, tenant.email)
    old = (await posts(client, await approved_plan(client)))["image"]
    writer = Writer()
    monkeypatch.setattr(runner, "get_llm", lambda: writer)
    assert await act(client, old, "request-changes", comments="ఇంకా చిన్నగా రాయండి") == 202
    assert "ఇంకా చిన్నగా రాయండి" in writer.asked[0].prompt and "<last_version>" in writer.asked[0].prompt
    new = (await client.get(f"{POSTS}/{old['id']}")).json()
    assert (new["status"], len(new["versions"])) == ("awaiting_approval", 2)
    assert new["decisions"][0]["comments"] == "ఇంకా చిన్నగా రాయండి"
    assert new["cost_inr"] == float(Decimal("0.05") * FX)
    assert await act(client, old, "approve") == "post_moved_on"
    assert await act(client, new, "reject") == 204
    assert await act(client, new, "approve") == "post_moved_on"


async def test_editing_approved_words_cancels_the_approval(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    path = await approved_plan(client)
    post = await finished(client, (await posts(client, path))["image"])
    assert await act(client, post, "approve") == 204
    content = {k: v for k, v in post["content"].items() if k != "claims"}

    first = content["slides"][0]["text"]
    content["slides"][0]["text"] = "చౌక"
    body = {"seen": post["seen"], "content": content}
    r = await client.put(f"{POSTS}/{post['id']}/content", json=body)
    assert r.status_code == 422 and "not allowed" in str(r.json()["detail"]["problems"])
    assert (await client.get(f"{POSTS}/{post['id']}")).json()["status"] == "approved"

    # Only the words on the picture change. The captions stay the same.
    content["slides"][0]["text"] = first + " నా మాట"
    r = await client.put(f"{POSTS}/{post['id']}/content", json=body)
    assert r.status_code == 202, r.text
    seen = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert seen["status"] == "awaiting_approval"
    assert seen["content"]["slides"][0]["text"].endswith("నా మాట")
    assert seen["versions"][0]["author"] == "Owner"
    states = admin.execute(
        "SELECT decision, count(*) FROM approval_requests WHERE content_item_id = %s"
        " GROUP BY 1 ORDER BY 1",
        [post["id"]],
    ).fetchall()
    assert states == [("expired", 4), ("pending", 2)]
    assert seen["waiting_for"] == "words" and seen["media"] == []


async def test_a_low_score_is_rewritten_twice_and_then_shown(
    client: httpx.AsyncClient,
    tenant: Tenant,
    monkeypatch: pytest.MonkeyPatch,
    admin: psycopg.Connection,
) -> None:
    await sign_in(client, tenant.email)
    reviewer = Reviewer(scores(70), scores(80), scores(84), scores(84))
    monkeypatch.setattr(runner, "get_review_llm", lambda: reviewer)
    path = await approved_plan(client, platforms=["youtube"], posts_per_week=1)
    post = (await posts(client, path))["short_video"]
    assert [v["score"] for v in post["versions"]] == [84, 80, 70]
    assert post["status"] == "awaiting_approval" and not post["report"]["passed"]
    assert post["cost_inr"] == float(3 * Decimal("0.01") * FX)
    reasons = admin.execute(
        "SELECT reasons FROM approval_requests WHERE content_item_id = %s AND decision='pending'",
        [post["id"]],
    ).fetchone()
    assert reasons == (["checks_not_passed"],)

    # A person's words are checked but never rewritten.
    content = {k: v for k, v in post["content"].items() if k != "claims"}
    content["posts"][0]["title"] = "My title"
    r = await client.put(
        f"{POSTS}/{post['id']}/content", json={"seen": post["seen"], "content": content}
    )
    assert r.status_code == 202, r.text
    seen = (await client.get(f"{POSTS}/{post['id']}")).json()
    assert (len(seen["versions"]), seen["platform_posts"][0]["title"]) == (4, "My title")


async def test_policy_problems_go_straight_to_a_person(
    client: httpx.AsyncClient, tenant: Tenant, monkeypatch: pytest.MonkeyPatch
) -> None:
    await sign_in(client, tenant.email)
    finding = {"policy": [{"quote": "[MOCK]", "reason": "fear"}]}
    monkeypatch.setattr(runner, "get_review_llm", lambda: Reviewer(scores(70) | finding))
    path = await approved_plan(client, platforms=["youtube"], posts_per_week=1)
    post = (await posts(client, path))["short_video"]
    assert len(post["versions"]) == 1
    assert [f["kind"] for f in post["flags"]] == ["policy"]
    assert await act(client, post, "approve") == "flags_not_confirmed"


async def test_a_failed_post_is_shown_and_can_be_tried_again(
    client: httpx.AsyncClient, tenant: Tenant, monkeypatch: pytest.MonkeyPatch
) -> None:
    await sign_in(client, tenant.email)
    declined = ProviderError(ErrorKind.POLICY, "declined", cost_usd=Decimal("0.01"))
    reviewer = Reviewer(declined)
    monkeypatch.setattr(runner, "get_review_llm", lambda: reviewer)
    path = await approved_plan(client)
    made = await posts(client, path)
    failed = [p for p in made.values() if p["error_code"]]
    assert [p["error_code"] for p in failed] == ["POLICY"]  # the others went on
    assert sum(p["status"] == "awaiting_approval" for p in made.values()) == 2
    assert (await client.post(f"{POSTS}/{failed[0]['id']}/retry")).status_code == 202
    seen = (await client.get(f"{POSTS}/{failed[0]['id']}")).json()
    assert (seen["status"], seen["error_code"]) == ("awaiting_approval", None)
    assert seen["versions"][-1]["version"] == 1  # the finished text was not written twice


async def test_the_campaign_cap_stops_the_posts(
    client: httpx.AsyncClient,
    tenant: Tenant,
    monkeypatch: pytest.MonkeyPatch,
    admin: psycopg.Connection,
) -> None:
    await sign_in(client, tenant.email)
    writer = Writer()
    path = await new_campaign(client)
    await client.post(f"{path}/plan", json=form(duration_days=7, budget_inr=25))
    monkeypatch.setattr(runner, "get_llm", lambda: writer)
    assert (await client.post(f"{path}/plan/approve")).status_code == 204
    seen = (await client.get(path)).json()
    assert 0 < seen["spending"]["campaign_inr"] <= 25
    codes = [p["error_code"] for p in (await posts(client, path)).values()]
    assert "CAMPAIGN_CAP" in codes
    # One button starts all of them again. The cap still holds.
    assert (await client.post(f"{path}/retry")).status_code == 202
    assert (await client.get(path)).json()["spending"]["campaign_inr"] <= 25


async def test_sensitive_posts_need_a_second_person_when_there_is_one(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    path = await approved_plan(client, "Digital marketing for doctors")
    made = await posts(client, path)
    assert {p["risk_tier"] for p in made.values()} == {"sensitive"}
    for p in made.values():
        await confirm_all(client, p)
    assert not made["image"]["needs_second_person"]
    assert await act(client, made["image"], "approve") == 204  # the only approver there is
    assert actions(admin, tenant)[-1][1]["own_sensitive_content"] is True

    second = add_member(admin, tenant.org_id, "approver")
    video = (await client.get(f"{POSTS}/{made['short_video']['id']}")).json()
    assert video["needs_second_person"]
    assert await act(client, video, "approve") == "needs_second_person"
    await sign_in(client, second.email)
    assert await act(client, video, "approve") == 204


async def test_who_may_do_what(
    client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    path = await approved_plan(client)
    post = (await posts(client, path))["carousel"]
    flag = f"{POSTS}/{post['id']}/flags/{post['flags'][0]['id']}"
    edit = {
        "seen": post["seen"],
        "content": {k: v for k, v in post["content"].items() if k != "claims"},
    }

    await sign_in(client, add_member(admin, tenant.org_id, "editor").email)
    for action in ("approve", "reject"):
        assert await act(client, post, action) == "permission_denied"
    assert (await client.put(flag, json={"confirmed": True})).status_code == 403
    await sign_in(client, add_member(admin, tenant.org_id, "approver").email)
    assert (await client.put(f"{POSTS}/{post['id']}/content", json=edit)).status_code == 403

    await sign_in(client, other_tenant.email)
    assert (await client.get(POSTS)).json() == []
    assert (await client.get(f"{POSTS}/waiting-count")).json() == 0
    assert (await client.get(f"{POSTS}/{post['id']}")).status_code == 404
    assert (await client.put(flag, json={"confirmed": True})).status_code == 404
    assert (await client.put(f"{POSTS}/{post['id']}/content", json=edit)).status_code == 404
    for action in ("approve", "reject", "retry"):
        assert await act(client, post, action) == "not_found"

    await sign_in(client, tenant.email)
    assert (await client.post(f"{path}/cancel")).status_code == 204
    assert await act(client, post, "approve") == "post_moved_on"
    assert (await client.get(f"{POSTS}/waiting-count")).json() == 0


async def test_old_versions_and_reports_cannot_be_changed(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    await approved_plan(client)
    for sql in (
        "UPDATE scripts SET body = '{}'",
        "DELETE FROM qc_reports",
        "UPDATE content_flags SET quote = 'x'",
        "DELETE FROM content_flags",
    ):
        with pytest.raises(DBAPIError, match="permission denied"):
            async with transaction(org_id=tenant.org_id) as c:
                await c.execute(text(sql))
    with pytest.raises(psycopg.Error):
        admin.execute("UPDATE scripts SET body = '{}' WHERE org_id = %s", [tenant.org_id])


async def test_an_edit_during_the_check_wins(
    client: httpx.AsyncClient, tenant: Tenant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The campaign is cancelled while the reviewer works. Its late answer changes nothing."""
    await sign_in(client, tenant.email)
    path = await new_campaign(client)
    await client.post(f"{path}/plan", json=form(platforms=["youtube"], posts_per_week=1))

    class Slow(Reviewer):
        async def complete(self, request: LLMRequest) -> LLMResult:
            r = await client.post(f"{path}/cancel")
            assert r.status_code in (204, 409)
            return await super().complete(request)

    monkeypatch.setattr(runner, "get_review_llm", lambda: Slow())
    await client.post(f"{path}/plan/approve")
    async with transaction(org_id=tenant.org_id) as c:
        assert await one(c, "SELECT count(*) FROM approval_requests") == 0
        assert await one(c, "SELECT count(*) FROM qc_reports") == 0
