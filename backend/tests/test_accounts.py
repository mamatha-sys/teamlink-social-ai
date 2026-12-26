"""Connecting real accounts: the way through the platform's own sign-in page and back."""

from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import httpx2
import psycopg
import pytest
from pydantic import SecretStr

from app import registry
from app.accounts import routes
from app.core.config import get_settings
from app.platforms import oauth
from app.platforms.google import YouTube
from app.platforms.meta import Facebook
from app.platforms.oauth import META_SCOPES, ConnectFailed, Found
from app.platforms.vault import Tokens
from tests.conftest import Tenant, sign_in

ACCOUNTS = "/api/v1/accounts"


@pytest.fixture(autouse=True)
def real_platforms(monkeypatch: pytest.MonkeyPatch) -> None:
    def platform(name: str) -> Any:
        return YouTube() if name == "youtube" else Facebook()

    monkeypatch.setattr(routes, "get_platform", platform)
    monkeypatch.setattr(registry, "get_platform", platform)
    monkeypatch.setattr(get_settings(), "google_client_id", "google-id")
    monkeypatch.setattr(get_settings(), "meta_app_id", "meta-id")
    monkeypatch.setattr(get_settings(), "meta_app_secret", SecretStr("meta-secret"))


def account(n: int) -> Found:
    return Found(f"x{n}", f"Page {n}", None, "meta", ["pages_show_list"], Tokens(f"secret-{n}"))


async def new_brand(client: httpx.AsyncClient) -> str:
    kit = {"name": "Teamlink", "languages": ["te"]}
    return str((await client.post("/api/v1/brands", json=kit)).json()["id"])


async def begin(client: httpx.AsyncClient, brand: str, platform: str) -> dict[str, str]:
    r = await client.post(f"{ACCOUNTS}/connect", json={"brand_id": brand, "platform": platform})
    assert r.status_code == 200, r.text
    url = urlsplit(r.json()["url"])
    assert url.hostname in ("accounts.google.com", "www.facebook.com")
    return {k: v[0] for k, v in parse_qs(url.query).items()}


def coming_back(monkeypatch: pytest.MonkeyPatch, *found: Found) -> None:
    async def accounts_for(*_: Any) -> list[Found]:
        return list(found)

    monkeypatch.setattr(routes, "accounts_for", accounts_for)


async def back(client: httpx.AsyncClient, provider: str, **query: str) -> str:
    r = await client.get(f"{ACCOUNTS}/callback/{provider}", params=query)
    assert r.status_code == 303
    target: str = r.headers["location"]
    assert target.startswith(f"{get_settings().web_origin}/accounts")
    return urlsplit(target).query


async def test_youtube_sign_in_asks_for_little_and_uses_pkce(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    await sign_in(client, tenant.email)
    asked = await begin(client, await new_brand(client), "youtube")
    assert asked["code_challenge_method"] == "S256" and asked["access_type"] == "offline"
    assert asked["scope"].split() == oauth.GOOGLE_SCOPES
    assert asked["redirect_uri"].endswith("/api/v1/accounts/callback/google")


async def test_one_account_is_connected_and_its_token_is_encrypted(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await sign_in(client, tenant.email)
    coming_back(monkeypatch, account(int(tenant.org_id.int % 10**9)))
    asked = await begin(client, await new_brand(client), "facebook")
    assert await back(client, "meta", state=asked["state"], code="c") == "connected=facebook"
    [shown] = (await client.get(ACCOUNTS)).json()
    assert (shown["status"], shown["is_mock"], shown["first_post_done"]) == (
        "connected",
        False,
        False,
    )
    assert "secret" not in str(shown)
    stored = admin.execute(
        "SELECT access_token_ciphertext FROM oauth_connections WHERE org_id = %s", [tenant.org_id]
    ).fetchone()
    assert stored and b"secret" not in stored[0]
    # The same answer cannot be used a second time.
    assert await back(client, "meta", state=asked["state"], code="c") == "problem=connect_expired"


async def test_a_strangers_link_connects_nothing(
    client: httpx.AsyncClient, tenant: Tenant, monkeypatch: pytest.MonkeyPatch
) -> None:
    await sign_in(client, tenant.email)
    coming_back(monkeypatch, account(1))
    brand = await new_brand(client)
    asked = await begin(client, brand, "facebook")
    for state in ("", "invented", asked["state"][:-1]):
        assert await back(client, "meta", state=state, code="c") == "problem=connect_expired"
    # Started for Facebook, but answered at Google's address.
    wrong = await back(client, "google", state=asked["state"], code="c")
    assert wrong == "problem=connect_expired"
    asked = await begin(client, brand, "facebook")
    client.cookies.delete(routes.STATE_COOKIE)
    other = await back(client, "meta", state=asked["state"], code="c")
    assert other == "problem=connect_expired"
    assert (await client.get(ACCOUNTS)).json() == []


async def test_several_pages_are_a_choice(
    client: httpx.AsyncClient,
    tenant: Tenant,
    other_tenant: Tenant,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await sign_in(client, tenant.email)
    base = tenant.org_id.int % 10**9
    coming_back(monkeypatch, account(base), account(base + 1))
    asked = await begin(client, await new_brand(client), "facebook")
    query = await back(client, "meta", state=asked["state"], code="c")
    choice = query.removeprefix("choose=")
    listed = (await client.get(f"{ACCOUNTS}/choices/{choice}")).json()
    assert [c["account_id"] for c in listed] == [f"x{base}", f"x{base + 1}"]
    assert "secret" not in str(listed)

    url = f"{ACCOUNTS}/choices/{choice}"
    assert (await client.post(url, json={"account_id": "somebody-else"})).status_code == 404
    assert (await client.post(url, json={"account_id": f"x{base + 1}"})).status_code == 204
    assert (await client.get(url)).status_code == 404
    [shown] = (await client.get(ACCOUNTS)).json()
    assert shown["name"] == f"Page {base + 1}"

    # One Page belongs to one organisation only.
    await sign_in(client, other_tenant.email)
    coming_back(monkeypatch, account(base + 1))
    asked = await begin(client, await new_brand(client), "facebook")
    taken = await back(client, "meta", state=asked["state"], code="c")
    assert taken == "problem=account_taken"


async def test_reconnecting_keeps_the_account_and_never_swaps_it(
    client: httpx.AsyncClient,
    tenant: Tenant,
    admin: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await sign_in(client, tenant.email)
    base, brand = tenant.org_id.int % 10**9, await new_brand(client)

    async def connect(found: Found) -> str:
        coming_back(monkeypatch, found)
        asked = await begin(client, brand, "facebook")
        return await back(client, "meta", state=asked["state"], code="c")

    assert await connect(account(base)) == "connected=facebook"
    [before] = (await client.get(ACCOUNTS)).json()
    admin.execute(
        "UPDATE social_accounts SET status = 'needs_reauth' WHERE org_id = %s", [tenant.org_id]
    )
    assert await connect(account(base + 1)) == "problem=other_account_connected"
    assert await connect(account(base)) == "connected=facebook"
    [after] = (await client.get(ACCOUNTS)).json()
    assert (after["id"], after["status"]) == (before["id"], "connected")


async def test_meta_pages_and_missing_permissions() -> None:
    granted = META_SCOPES["instagram"]

    def handle(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.split("/", 2)[2]
        if path == "oauth/access_token":
            long = "fb_exchange_token" in request.url.params
            return httpx2.Response(200, json={"access_token": "long" if long else "short"})
        assert request.headers["authorization"] == "Bearer long"
        if path == "me/permissions":
            rows = [{"permission": p, "status": "granted"} for p in granted]
            return httpx2.Response(200, json={"data": rows})
        insta = {"id": "ig", "username": "teamlink"}
        pages = [
            {"id": "1", "name": "With", "access_token": "p1", "instagram_business_account": insta},
            {"id": "2", "name": "Without", "access_token": "p2"},
        ]
        return httpx2.Response(200, json={"data": pages})

    http = httpx2.AsyncClient(transport=httpx2.MockTransport(handle))
    [found] = await oauth.accounts_for("instagram", "code", "", http)
    assert (found.account_id, found.handle, found.tokens.access) == ("ig", "teamlink", "p1")
    with pytest.raises(ConnectFailed, match="missing_permission"):
        await oauth.accounts_for("facebook", "code", "", http)


async def test_google_needs_every_permission_it_asked_for() -> None:
    scopes = [oauth.GOOGLE_SCOPES[0]]

    def handle(request: httpx2.Request) -> httpx2.Response:
        if request.method == "POST":
            tokens = {"access_token": "a", "refresh_token": "r", "expires_in": 3600}
            return httpx2.Response(200, json=tokens | {"scope": " ".join(scopes)})
        item = {"id": "UC1", "snippet": {"title": "Teamlink", "customUrl": "@teamlink"}}
        return httpx2.Response(200, json={"items": [item]})

    http = httpx2.AsyncClient(transport=httpx2.MockTransport(handle))
    with pytest.raises(ConnectFailed, match="missing_permission"):
        await oauth.accounts_for("youtube", "code", "v", http)
    scopes.append(oauth.GOOGLE_SCOPES[1])
    [found] = await oauth.accounts_for("youtube", "code", "v", http)
    assert (found.account_id, found.name, found.tokens.refresh) == ("UC1", "Teamlink", "r")
