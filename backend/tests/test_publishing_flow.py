"""From a finished post to the platform: accounts, schedule, publisher, failures, kill switch."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import psycopg
import pytest

from app import registry
from app.platforms.base import (
    Access,
    BeforeSending,
    Metrics,
    PlatformError,
    PostDraft,
    Progress,
    Published,
    Trouble,
)
from app.platforms.mock import MockPlatform
from app.platforms.vault import Tokens
from app.publishing import engine
from tests.conftest import Tenant, add_member, sign_in
from tests.flow import POSTS, renderer, workflow  # noqa: F401
from tests.test_post_flow import act, approved_plan, finished, posts

ACCOUNTS = "/api/v1/accounts"
JOBS = "/api/v1/publishing/jobs"
CONTROLS = "/api/v1/publishing/controls"


@pytest.fixture(autouse=True)
def nothing_left_over(admin: psycopg.Connection) -> None:
    """The publisher works for every tenant, so earlier tests must not leave it anything."""
    admin.execute("SET session_replication_role = replica")
    admin.execute("UPDATE publishing_jobs SET status = 'cancelled'")
    admin.execute("SET session_replication_role = origin")


class FakePlatform(MockPlatform):
    """Behaves as a real platform. `troubles` happen at the moment of sending."""

    is_mock = False

    def __init__(self, platform: str = "youtube", *troubles: PlatformError) -> None:
        super().__init__(platform)
        self.troubles = list(troubles)
        self.sent: list[tuple[Access, PostDraft]] = []
        self.during: Callable[[], None] = lambda: None

    async def advance(
        self, access: Access, post: PostDraft, state: dict[str, Any], before_sending: BeforeSending
    ) -> Progress:
        self.during()
        state = {**state, "sending": True}
        await before_sending(state)
        if self.troubles:
            raise self.troubles.pop(0)
        self.sent.append((access, post))
        return Progress(
            state, done=Published("real-1", "https://example.com/1", "FACEBOOK_AI_LABEL")
        )

    async def metrics(self, access: Access, post_id: str, format: str) -> Metrics:
        return Metrics(views=10, likes=2)


async def connect(client: httpx.AsyncClient, brand_id: str, *platforms: str) -> None:
    for platform in platforms:
        made = await client.post(
            f"{ACCOUNTS}/connect", json={"brand_id": brand_id, "platform": platform}
        )
        assert made.status_code == 200, made.text
        assert made.json() == {"url": None}


async def brand(client: httpx.AsyncClient) -> str:
    return str((await client.get("/api/v1/brands")).json()[0]["id"])


async def ready_post(client: httpx.AsyncClient, *platforms: str) -> dict[str, Any]:
    """A finished and approved post, with test accounts for these platforms."""
    url = await approved_plan(client)
    await connect(client, await brand(client), *platforms)
    post = await finished(client, (await posts(client, url))["short_video"])
    assert await act(client, post, "approve") == 204
    return await read(client, post)


async def read(client: httpx.AsyncClient, post: dict[str, Any]) -> dict[str, Any]:
    found: dict[str, Any] = (await client.get(f"{POSTS}/{post['id']}")).json()
    return found


async def schedule(
    client: httpx.AsyncClient, post: dict[str, Any], *platforms: str, at: datetime | None = None
) -> httpx.Response:
    return await client.post(
        f"{POSTS}/{post['id']}/schedule",
        json={
            "seen": post["seen"],
            "slots": [{"platform": p, "at": at.isoformat() if at else None} for p in platforms],
            "first_posts": list(platforms),
        },
    )


async def jobs(client: httpx.AsyncClient, post: dict[str, Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = (await client.get(JOBS, params={"post_id": post["id"]})).json()
    return found


def hurry(admin: psycopg.Connection, tenant: Tenant) -> None:
    """Ends every waiting time."""
    admin.execute("SET session_replication_role = replica")
    admin.execute(
        "UPDATE publishing_jobs SET next_retry_at = now() WHERE org_id = %s"
        " AND next_retry_at IS NOT NULL",
        [tenant.org_id],
    )
    admin.execute("SET session_replication_role = origin")


def make_real(admin: psycopg.Connection, tenant: Tenant) -> None:
    admin.execute("UPDATE social_accounts SET is_mock = false WHERE org_id = %s", [tenant.org_id])
    admin.execute("UPDATE media_assets SET is_mock = false WHERE org_id = %s", [tenant.org_id])
    admin.execute("SET session_replication_role = replica")
    admin.execute("UPDATE scripts SET is_mock = false WHERE org_id = %s", [tenant.org_id])
    admin.execute("SET session_replication_role = origin")


async def test_a_post_goes_out_on_every_platform(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    everywhere = post["platforms"]
    assert {p["platform"] for p in post["platform_posts"] if p["account"]} == set(everywhere)
    assert (await schedule(client, post, *everywhere)).status_code == 204
    assert (await read(client, post))["status"] == "scheduled"

    await engine.publish_due()
    assert {j["status"] for j in await jobs(client, post)} == {"processing"}
    hurry(admin, tenant)
    await engine.publish_due()
    done = await jobs(client, post)
    assert {j["status"] for j in done} == {"published"}
    assert all(j["is_mock"] and j["url"] is None for j in done)
    assert (await read(client, post))["status"] == "published"
    history = admin.execute(
        "SELECT to_status FROM publishing_history h JOIN publishing_jobs j"
        " ON j.id = h.publishing_job_id WHERE j.id = %s ORDER BY h.occurred_at, h.id",
        [done[0]["id"]],
    ).fetchall()
    assert [h[0] for h in history] == ["uploading", "processing", "published"]
    # Nothing is left to do, and nothing goes out twice.
    assert await engine.publish_due() == 0


async def test_it_waits_for_its_time_and_can_be_moved_or_cancelled(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    platform = post["platforms"][0]
    later = datetime.now(UTC) + timedelta(days=1)
    yesterday = datetime.now(UTC) - timedelta(days=1)
    assert (await schedule(client, post, platform, at=yesterday)).json()["detail"] == "time_in_past"
    assert (await schedule(client, post, platform, at=later)).status_code == 204
    again = await schedule(client, post, platform, at=later)
    assert again.json()["detail"] == "already_scheduled"
    await engine.publish_due()
    job = (await jobs(client, post))[0]
    assert job["status"] == "scheduled"
    moved = later + timedelta(hours=2)
    r = await client.put(f"{JOBS}/{job['id']}", json={"at": moved.isoformat()})
    assert r.status_code == 204, r.text
    assert datetime.fromisoformat((await jobs(client, post))[0]["scheduled_at"]) == moved
    assert (await client.delete(f"{JOBS}/{job['id']}")).status_code == 204
    assert await jobs(client, post) == []
    assert (await read(client, post))["status"] == "approved"


async def test_schedule_needs_approval_an_account_and_a_yes_to_the_first_post(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    url = await approved_plan(client)
    post = await finished(client, (await posts(client, url))["short_video"])
    platform = post["platforms"][0]
    assert (await schedule(client, post, platform)).status_code == 409
    assert await act(client, post, "approve") == 204
    post = await read(client, post)
    assert (await schedule(client, post, platform)).json()["detail"] == "account_missing"

    # The approval was for a post without an account, so connecting one asks again.
    await connect(client, await brand(client), platform)
    post = await read(client, post)
    assert (post["status"], post["waiting_for"]) == ("awaiting_approval", "post")
    assert await act(client, post, "approve") == 204
    post = await read(client, post)
    body = {"seen": post["seen"], "slots": [{"platform": platform, "at": None}]}
    refused = await client.post(f"{POSTS}/{post['id']}/schedule", json=body)
    assert refused.json()["detail"] == "FIRST_POST"
    assert (await schedule(client, post, platform)).status_code == 204


async def test_editing_a_scheduled_post_takes_it_off_the_schedule(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    assert (await schedule(client, post, post["platforms"][0])).status_code == 204
    content = {k: v for k, v in post["content"].items() if k != "claims"}
    r = await client.put(
        f"{POSTS}/{post['id']}/content", json={"seen": post["seen"], "content": content}
    )
    assert r.status_code == 202, r.text
    assert await jobs(client, post) == []
    assert (await read(client, post))["status"] == "awaiting_approval"
    await engine.publish_due()
    assert await jobs(client, post) == []


async def test_a_published_post_cannot_be_edited(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    later = datetime.now(UTC) + timedelta(days=1)
    first, *rest = post["platforms"]
    assert (await schedule(client, post, first)).status_code == 204
    if rest:
        assert (await schedule(client, post, *rest, at=later)).status_code == 204
    await engine.publish_due()
    for call in ("new-media",):
        r = await client.post(f"{POSTS}/{post['id']}/{call}", json={"seen": post["seen"]})
        assert r.json()["detail"] == "already_sent"


async def test_cancelling_the_campaign_cancels_the_schedule(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    assert (await schedule(client, post, *post["platforms"])).status_code == 204
    r = await client.post(f"/api/v1/campaigns/{post['campaign_id']}/cancel")
    assert r.status_code == 204
    await engine.publish_due()
    assert await jobs(client, post) == []


async def test_mock_content_never_reaches_a_real_account(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    platform = post["platforms"][0]
    assert (await schedule(client, post, platform)).status_code == 204
    admin.execute("UPDATE social_accounts SET is_mock = false WHERE org_id = %s", [tenant.org_id])
    real = FakePlatform(platform)
    monkeypatch.setattr(registry, "get_platform", lambda _: real)
    await engine.publish_due()
    job = (await jobs(client, post))[0]
    assert (job["status"], job["error_code"]) == ("failed", "MOCK_CONTENT")
    assert real.sent == []


async def real_job(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
    *troubles: PlatformError,
) -> tuple[dict[str, Any], FakePlatform]:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    platform = post["platforms"][0]
    make_real(admin, tenant)
    real = FakePlatform(platform, *troubles)
    monkeypatch.setattr(registry, "get_platform", lambda _: real)
    assert (await schedule(client, post, platform)).status_code == 204
    return post, real


async def test_a_real_post_carries_the_token_the_text_and_the_ai_flag(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    post, real = await real_job(client, tenant, admin, monkeypatch)
    await engine.publish_due()
    job = (await jobs(client, post))[0]
    assert (job["status"], job["url"]) == ("published", "https://example.com/1")
    assert job["manual_step"] == "FACEBOOK_AI_LABEL"
    [(access, sent)] = real.sent
    assert access.token == "mock" and sent.ai_generated
    shown = next(p for p in post["platform_posts"] if p["platform"] == real.platform)
    assert sent.text == shown["text"]
    assert len(sent.files) == len(post["media"])
    assert await sent.files[0].read()


async def test_a_short_problem_is_tried_again_and_then_given_up(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    busy = [PlatformError(Trouble.RETRY, "PLATFORM_BUSY") for _ in range(5)]
    post, real = await real_job(client, tenant, admin, monkeypatch, *busy)
    seen = []
    for _ in range(6):
        await engine.publish_due()
        seen.append((await jobs(client, post))[0]["status"])
        hurry(admin, tenant)
    assert seen == ["processing"] * 4 + ["failed"] * 2
    job = (await jobs(client, post))[0]
    assert (await client.put(f"{JOBS}/{job['id']}", json={"at": None})).status_code == 204
    await engine.publish_due()
    assert (await jobs(client, post))[0]["status"] == "published"
    assert len(real.sent) == 1


async def test_when_it_may_be_posted_already_only_a_person_tries_again(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unsure = PlatformError(Trouble.UNSURE, "UNSURE")
    post, real = await real_job(client, tenant, admin, monkeypatch, unsure)
    for _ in range(3):
        await engine.publish_due()
        hurry(admin, tenant)
    job = (await jobs(client, post))[0]
    assert (job["status"], job["error_code"]) == ("failed", "UNSURE")
    assert real.sent == []
    url = f"{JOBS}/{job['id']}"
    assert (await client.put(url, json={"at": None})).json()["detail"] == "UNSURE"
    assert (await client.put(url, json={"at": None, "checked": True})).status_code == 204


async def test_a_lost_permission_pauses_the_job_and_marks_the_account(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lost = PlatformError(Trouble.REAUTH, "NEEDS_REAUTH")
    post, _ = await real_job(client, tenant, admin, monkeypatch, lost)
    await engine.publish_due()
    job = (await jobs(client, post))[0]
    assert (job["status"], job["error_code"]) == ("paused", "NEEDS_REAUTH")
    states = {a["platform"]: a["status"] for a in (await client.get(ACCOUNTS)).json()}
    assert states[post["platforms"][0]] == "needs_reauth"
    r = await client.put(f"{JOBS}/{job['id']}", json={"at": None})
    assert r.json()["detail"] == "NEEDS_REAUTH"


async def test_the_kill_switch_stops_everything_until_it_is_turned_off(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    post, real = await real_job(client, tenant, admin, monkeypatch)
    assert (await client.put(CONTROLS, json={"paused": True})).status_code == 204
    assert (await client.get(CONTROLS)).json()["paused"] is True
    await engine.publish_due()
    assert (await jobs(client, post))[0]["status"] == "scheduled"
    assert (await client.put(CONTROLS, json={"paused": False})).status_code == 204

    # Turned on while the files are already on their way: still nothing becomes public.
    def pull() -> None:
        admin.execute(
            "UPDATE publishing_controls SET paused = true WHERE org_id = %s", [tenant.org_id]
        )

    real.during = pull
    await engine.publish_due()
    assert (await jobs(client, post))[0]["status"] == "scheduled"
    assert real.sent == []
    real.during = lambda: None
    assert (await client.put(CONTROLS, json={"paused": False})).status_code == 204
    await engine.publish_due()
    assert (await jobs(client, post))[0]["status"] == "published"


async def test_one_account_can_be_stopped(client: httpx.AsyncClient, tenant: Tenant) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    assert (await schedule(client, post, *post["platforms"])).status_code == 204
    accounts = (await client.get(ACCOUNTS)).json()
    stopped = next(a for a in accounts if a["platform"] == post["platforms"][0])
    r = await client.put(CONTROLS, json={"paused": True, "account_id": stopped["id"]})
    assert r.status_code == 204
    await engine.publish_due()
    states = {j["platform"]: j["status"] for j in await jobs(client, post)}
    assert states.pop(stopped["platform"]) == "scheduled"
    assert set(states.values()) <= {"processing"}


async def test_a_post_that_is_hours_late_waits_for_a_person(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    assert (await schedule(client, post, post["platforms"][0])).status_code == 204
    admin.execute(
        "UPDATE publishing_jobs SET scheduled_at = now() - interval '5 hours' WHERE org_id = %s",
        [tenant.org_id],
    )
    await engine.publish_due()
    job = (await jobs(client, post))[0]
    assert (job["status"], job["error_code"]) == ("paused", "MISSED")
    assert (await client.put(f"{JOBS}/{job['id']}", json={"at": None})).status_code == 204
    await engine.publish_due()
    assert (await jobs(client, post))[0]["status"] == "processing"


async def test_results_are_collected_and_a_missing_number_stays_empty(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await real_job(client, tenant, admin, monkeypatch)
    await engine.publish_due()
    assert await engine.collect_metrics() == 0  # too early
    admin.execute("SET session_replication_role = replica")
    admin.execute(
        "UPDATE publishing_jobs SET published_at = now() - interval '2 hours' WHERE org_id = %s",
        [tenant.org_id],
    )
    admin.execute("SET session_replication_role = origin")
    await engine.collect_metrics()
    rows = admin.execute(
        "SELECT views, likes, reach, is_mock FROM analytics_snapshots WHERE org_id = %s",
        [tenant.org_id],
    ).fetchall()
    assert rows == [(10, 2, None, False)]
    assert await engine.collect_metrics() == 0


async def test_disconnecting_deletes_the_token_and_cancels_the_schedule(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    later = datetime.now(UTC) + timedelta(days=1)
    platform = post["platforms"][0]
    assert (await schedule(client, post, platform, at=later)).status_code == 204
    account = next(a for a in (await client.get(ACCOUNTS)).json() if a["platform"] == platform)
    assert (await client.delete(f"{ACCOUNTS}/{account['id']}")).status_code == 204
    left = admin.execute(
        "SELECT count(*) FROM oauth_connections WHERE social_account_id = %s", [account["id"]]
    ).fetchone()
    assert left == (0,)
    assert await jobs(client, post) == []
    assert (await read(client, post))["status"] == "approved"
    assert platform not in [a["platform"] for a in (await client.get(ACCOUNTS)).json()]


async def test_rights_and_other_tenants(
    client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    post = await ready_post(client, "youtube", "instagram", "facebook")
    assert (await schedule(client, post, *post["platforms"])).status_code == 204
    job, account = (await jobs(client, post))[0], (await client.get(ACCOUNTS)).json()[0]

    await sign_in(client, add_member(admin, tenant.org_id, "editor").email)
    assert (await client.put(CONTROLS, json={"paused": True})).status_code == 403
    assert (await client.delete(f"{JOBS}/{job['id']}")).status_code == 403
    assert (await client.delete(f"{ACCOUNTS}/{account['id']}")).status_code == 403

    await sign_in(client, other_tenant.email)
    assert (await client.get(ACCOUNTS)).json() == []
    assert (await client.get(JOBS)).json() == []
    assert (await client.delete(f"{JOBS}/{job['id']}")).status_code == 404
    assert (await client.delete(f"{ACCOUNTS}/{account['id']}")).status_code == 404
    r = await client.put(CONTROLS, json={"paused": True, "account_id": account["id"]})
    assert r.status_code == 404
    # Their own switch does not stop somebody else's posts.
    assert (await client.put(CONTROLS, json={"paused": True})).status_code == 204
    await engine.publish_due()
    status = admin.execute(
        "SELECT DISTINCT status FROM publishing_jobs WHERE org_id = %s", [tenant.org_id]
    ).fetchall()
    assert status == [("processing",)]


async def test_an_expired_token_is_renewed_and_stored_again(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, real = await real_job(client, tenant, admin, monkeypatch)

    async def refresh(tokens: Tokens) -> Tokens | None:
        return Tokens("newer", "refresh") if tokens.access == "mock" else None

    monkeypatch.setattr(real, "refresh", refresh)
    await engine.publish_due()
    assert real.sent[0][0].token == "newer"
    # The next call opens the stored one, which is still encrypted.
    row = admin.execute(
        "SELECT o.social_account_id, a.platform_account_id, o.access_token_ciphertext"
        " FROM oauth_connections o JOIN social_accounts a ON a.id = o.social_account_id"
        " WHERE o.org_id = %s AND o.last_refreshed_at IS NOT NULL",
        [tenant.org_id],
    ).fetchone()
    assert row and b"newer" not in row[2]
    access = await engine.open_account(tenant.org_id, row[0], row[1], real)
    assert access.token == "newer"
