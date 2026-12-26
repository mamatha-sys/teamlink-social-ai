"""Connecting an account. The person signs in on the platform's own page, so this application
never sees a password."""

import base64
import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx2

from app.core.config import get_settings
from app.platforms import google, meta
from app.platforms.http import body, call
from app.platforms.vault import Tokens

GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
META_SCOPES = {
    "facebook": [
        "pages_show_list",
        "pages_read_engagement",
        "pages_manage_posts",
        "publish_video",
        "read_insights",
    ],
    "instagram": [
        "pages_show_list",
        "pages_read_engagement",
        "instagram_basic",
        "instagram_content_publish",
        "instagram_manage_insights",
    ],
}


class ConnectFailed(Exception):
    """`code` is shown to the person as a message."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Found:
    """An account the person may use."""

    account_id: str
    name: str
    handle: str | None
    provider: str
    scopes: list[str]
    tokens: Tokens


def redirect_uri(provider: str) -> str:
    return f"{get_settings().web_origin}/api/v1/accounts/callback/{provider}"


def provider_of(platform: str) -> str:
    return "google" if platform == "youtube" else "meta"


def sign_in_url(platform: str, state: str, verifier: str) -> str:
    s = get_settings()
    if platform == "youtube":
        digest = hashlib.sha256(verifier.encode()).digest()
        query = {
            "client_id": s.google_client_id,
            "redirect_uri": redirect_uri("google"),
            "response_type": "code",
            "scope": " ".join(GOOGLE_SCOPES),
            "access_type": "offline",
            "prompt": "consent select_account",
            "state": state,
            "code_challenge": base64.urlsafe_b64encode(digest).decode().rstrip("="),
            "code_challenge_method": "S256",
        }
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(query)}"
    query = {
        "client_id": s.meta_app_id,
        "redirect_uri": redirect_uri("meta"),
        "response_type": "code",
        "scope": ",".join(META_SCOPES[platform]),
        "state": state,
    }
    return f"https://www.facebook.com/{s.meta_graph_version}/dialog/oauth?{urlencode(query)}"


async def accounts_for(
    platform: str, code: str, verifier: str, http: httpx2.AsyncClient | None = None
) -> list[Found]:
    if platform == "youtube":
        return await _youtube(code, verifier, http)
    return await _meta(platform, code, http)


async def _youtube(code: str, verifier: str, http: httpx2.AsyncClient | None) -> list[Found]:
    s = get_settings()
    answer = await call(
        http,
        "POST",
        google.TOKEN,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": s.google_client_id,
            "client_secret": s.google_client_secret.get_secret_value(),
            "redirect_uri": redirect_uri("google"),
        },
    )
    if answer.status_code != 200:
        raise google.failure(answer)
    given = body(answer)
    scopes = str(given.get("scope", "")).split()
    # Google lets people untick single permissions.
    if not set(GOOGLE_SCOPES) <= set(scopes) or not given.get("refresh_token"):
        raise ConnectFailed("missing_permission")
    tokens = Tokens(
        access=given["access_token"],
        refresh=given["refresh_token"],
        access_expires_at=datetime.now(UTC) + timedelta(seconds=int(given["expires_in"])),
    )
    answer = await call(
        http,
        "GET",
        f"{google.API}/channels",
        params={"part": "snippet", "mine": "true"},
        headers={"Authorization": f"Bearer {tokens.access}"},
    )
    if answer.status_code != 200:
        raise google.failure(answer)
    return [
        Found(
            c["id"], c["snippet"]["title"], c["snippet"].get("customUrl"), "google", scopes, tokens
        )
        for c in body(answer).get("items") or []
    ]


async def _meta(platform: str, code: str, http: httpx2.AsyncClient | None) -> list[Found]:
    s = get_settings()
    app = {
        "client_id": s.meta_app_id,
        "client_secret": s.meta_app_secret.get_secret_value(),
    }

    async def ask(path: str, token: str | None = None, **params: str) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        answer = await call(http, "GET", meta.graph(path), params=params, headers=headers)
        if answer.status_code != 200:
            raise meta.failure(answer)
        return body(answer)

    short = await ask("/oauth/access_token", **app, redirect_uri=redirect_uri("meta"), code=code)
    # Page tokens made from a long-lived token do not end after an hour.
    long = await ask(
        "/oauth/access_token",
        **app,
        grant_type="fb_exchange_token",
        fb_exchange_token=short["access_token"],
    )
    token = str(long["access_token"])
    allowed = {
        row.get("permission")
        for row in (await ask("/me/permissions", token)).get("data") or []
        if row.get("status") == "granted"
    }
    if not set(META_SCOPES[platform]) <= allowed:
        raise ConnectFailed("missing_permission")
    pages = await ask(
        "/me/accounts",
        token,
        fields="id,name,access_token,instagram_business_account{id,username,name}",
        limit="100",
    )
    found = []
    for page in pages.get("data") or []:
        if not page.get("access_token"):
            continue
        tokens = Tokens(access=page["access_token"])
        scopes = META_SCOPES[platform]
        if platform == "facebook":
            found.append(Found(page["id"], page["name"], None, "meta", scopes, tokens))
        elif insta := page.get("instagram_business_account"):
            name = insta.get("name") or insta.get("username") or page["name"]
            handle = insta.get("username")
            found.append(Found(insta["id"], name, handle, "meta", scopes, tokens))
    return found
