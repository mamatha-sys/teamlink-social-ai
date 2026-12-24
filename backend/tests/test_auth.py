import asyncio

import httpx
import psycopg
import pytest

from app.identity.deps import ACCESS_COOKIE, REFRESH_COOKIE
from tests.conftest import PASSWORD, Tenant, add_member, sign_in

LOGIN, ME, REFRESH = "/api/v1/auth/login", "/api/v1/auth/me", "/api/v1/auth/refresh"


async def test_login_and_me(client: httpx.AsyncClient, tenant: Tenant) -> None:
    assert (await client.get(ME)).status_code == 401
    await sign_in(client, tenant.email.upper())
    me = (await client.get(ME)).json()
    assert me["email"] == tenant.email
    assert me["role"] == "owner"
    assert "content.approve" in me["permissions"]


async def test_session_cookies_are_hidden_from_scripts(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    r = await client.post(LOGIN, json={"email": tenant.email, "password": PASSWORD})
    cookies = {c.split("=")[0]: c.lower() for c in r.headers.get_list("set-cookie")}
    for name in (ACCESS_COOKIE, REFRESH_COOKIE):
        assert "httponly" in cookies[name]
        assert "samesite=lax" in cookies[name]


async def test_wrong_password_and_unknown_email_look_the_same(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    wrong = await client.post(LOGIN, json={"email": tenant.email, "password": "x"})
    unknown = await client.post(LOGIN, json={"email": "nobody@example.com", "password": "x"})
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json())
    assert wrong.status_code == 401


async def test_parallel_guesses_are_limited(client: httpx.AsyncClient, tenant: Tenant) -> None:
    guesses = [client.post(LOGIN, json={"email": tenant.email, "password": "x"}) for _ in range(12)]
    codes = [r.status_code for r in await asyncio.gather(*guesses)]
    assert codes.count(401) == 5
    assert codes.count(429) == 7
    r = await client.post(LOGIN, json={"email": tenant.email, "password": PASSWORD})
    assert r.status_code == 429


async def test_state_changes_need_the_csrf_header(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    del client.headers["X-CSRF-Token"]
    for path in ("/api/v1/auth/logout", REFRESH):
        assert (await client.post(path)).status_code == 403


async def test_removed_member_loses_access_at_once(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    admin.execute("UPDATE memberships SET status = 'disabled' WHERE user_id = %s", [tenant.user_id])
    assert (await client.get(ME)).status_code == 401


async def test_logout_ends_the_session_on_the_server(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    stolen = client.cookies[ACCESS_COOKIE]
    assert (await client.post("/api/v1/auth/logout")).status_code == 204
    client.cookies.clear()
    client.cookies.set(ACCESS_COOKIE, stolen)
    assert (await client.get(ME)).status_code == 401


async def test_refresh_rotates_and_reuse_ends_the_session(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    old = client.cookies[REFRESH_COOKIE]
    csrf = client.cookies["tl_csrf"]
    assert (await client.post(REFRESH)).status_code == 204
    client.headers["X-CSRF-Token"] = client.cookies["tl_csrf"]
    assert client.cookies[REFRESH_COOKIE] != old
    assert (await client.get(ME)).status_code == 200

    async def replay() -> int:
        headers = {"Cookie": f"{REFRESH_COOKIE}={old}; tl_csrf={csrf}", "X-CSRF-Token": csrf}
        async with httpx.AsyncClient(transport=client._transport, base_url="http://t") as thief:
            return (await thief.post(REFRESH, headers=headers)).status_code

    assert await replay() == 409  # two tabs at the same moment
    assert (await client.get(ME)).status_code == 200
    admin.execute(
        "UPDATE user_sessions SET rotated_at = now() - interval '1 minute'"
        " WHERE user_id = %s AND rotated_at IS NOT NULL",
        [tenant.user_id],
    )
    assert await replay() == 401  # an old token used later: everyone is signed out
    assert (await client.get(ME)).status_code == 401
    assert (await client.post(REFRESH)).status_code == 401


async def test_change_password(client: httpx.AsyncClient, tenant: Tenant) -> None:
    await sign_in(client, tenant.email)
    path = "/api/v1/auth/change-password"
    new = "a completely new one"
    r = await client.post(path, json={"current_password": "x", "new_password": new})
    assert r.status_code == 400
    r = await client.post(path, json={"current_password": PASSWORD, "new_password": "tiny-pw"})
    assert r.status_code == 422
    assert "tiny-pw" not in r.text
    r = await client.post(path, json={"current_password": PASSWORD, "new_password": new})
    assert r.status_code == 204
    await sign_in(client, tenant.email, new)


@pytest.mark.parametrize(
    ("role", "allowed", "denied"),
    [
        ("admin", "content.approve", None),
        ("editor", "content.edit", "content.approve"),
        ("approver", "content.approve", "content.edit"),
        ("viewer", "analytics.view", "publish.schedule"),
    ],
)
async def test_role_permissions(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    role: str,
    allowed: str,
    denied: str | None,
) -> None:
    await sign_in(client, add_member(admin, tenant.org_id, role).email)
    permissions = (await client.get(ME)).json()["permissions"]
    assert allowed in permissions
    assert denied not in permissions


async def test_health(client: httpx.AsyncClient) -> None:
    assert (await client.get("/health/live")).status_code == 200
    r = await client.get("/health/ready")
    assert (r.status_code, r.json()) == (200, {"database": True, "redis": True})
