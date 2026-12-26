"""Connecting social accounts. Tokens go in here, encrypted, and never come out again."""

import json
import logging
import secrets
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from app.accounts.binding import bind_waiting_posts, unbind_account
from app.core.audit import record_user_action
from app.core.config import get_settings
from app.core.db import transaction
from app.core.redis import get_redis
from app.identity.deps import CurrentUser, User, client_ip, require
from app.platforms.base import PlatformError
from app.platforms.oauth import ConnectFailed, Found, accounts_for, provider_of, sign_in_url
from app.platforms.vault import CannotOpen, Tokens, seal, seal_text, unseal_text
from app.registry import get_platform

router = APIRouter(prefix="/api/v1/accounts", tags=["accounts"])
Connector = Annotated[CurrentUser, Depends(require("accounts.connect"))]
log = logging.getLogger(__name__)

STATE_COOKIE = "tl_connect"
MINUTES_10 = 600


class Account(BaseModel):
    id: UUID
    brand_id: UUID
    brand: str
    platform: str
    name: str
    handle: str | None
    status: str
    is_mock: bool
    paused: bool
    first_post_done: bool
    connected_at: datetime
    connected_by: str | None


class Connect(BaseModel):
    brand_id: UUID
    platform: Literal["youtube", "instagram", "facebook"]


class Started(BaseModel):
    url: str | None  # where to sign in; None when a test account was connected at once


class Choice(BaseModel):
    account_id: str
    name: str
    handle: str | None


class Choose(BaseModel):
    account_id: str


@router.get("")
async def list_accounts(user: User) -> list[Account]:
    async with transaction(org_id=user.org_id) as conn:
        rows = await conn.execute(
            text(
                "SELECT a.id, a.brand_id, b.name AS brand, a.platform, a.display_name AS name,"
                " a.handle, a.status, a.is_mock, coalesce(c.paused, false) AS paused,"
                " a.first_publish_approved_at IS NOT NULL AS first_post_done,"
                " o.created_at AS connected_at, u.full_name AS connected_by"
                " FROM social_accounts a JOIN brands b ON b.id = a.brand_id"
                " JOIN oauth_connections o ON o.social_account_id = a.id AND o.status = 'active'"
                " LEFT JOIN users u ON u.id = o.connected_by"
                " LEFT JOIN publishing_controls c ON c.social_account_id = a.id"
                " WHERE a.deleted_at IS NULL ORDER BY lower(b.name), a.platform"
            )
        )
        return [Account(**r) for r in rows.mappings()]


async def _brand_exists(conn: AsyncConnection, brand_id: UUID) -> None:
    found = await conn.scalar(
        text("SELECT 1 FROM brands WHERE id = :b AND deleted_at IS NULL"), {"b": brand_id}
    )
    if not found:
        raise HTTPException(404, "not_found")


async def _save(
    conn: AsyncConnection,
    *,
    org_id: UUID,
    user_id: UUID,
    brand_id: UUID,
    platform: str,
    found: Found,
    is_mock: bool,
    ip: str | None,
) -> None:
    now = (
        await conn.execute(
            text(
                "SELECT id, platform_account_id FROM social_accounts"
                " WHERE brand_id = :b AND platform = :p AND deleted_at IS NULL FOR UPDATE"
            ),
            {"b": brand_id, "p": platform},
        )
    ).one_or_none()
    if now is not None and now.platform_account_id != found.account_id:
        # Scheduled posts belong to the other account, so this is never a silent swap.
        raise ConnectFailed("other_account_connected")
    account: UUID = now.id if now else uuid4()
    values = {
        "id": account,
        "o": org_id,
        "b": brand_id,
        "p": platform,
        "x": found.account_id,
        "n": found.name,
        "h": found.handle,
        "m": is_mock,
    }
    if now:
        sql = (
            "UPDATE social_accounts SET status = 'connected', display_name = :n, handle = :h"
            " WHERE id = :id"
        )
    else:
        sql = (
            "INSERT INTO social_accounts (id, org_id, brand_id, platform, platform_account_id,"
            " display_name, handle, is_mock) VALUES (:id, :o, :b, :p, :x, :n, :h, :m)"
        )
    await conn.execute(text(sql), values)
    await conn.execute(
        text("DELETE FROM oauth_connections WHERE social_account_id = :id"), {"id": account}
    )
    sealed = seal(account, found.tokens)
    await conn.execute(
        text(
            "INSERT INTO oauth_connections (org_id, social_account_id, provider,"
            " access_token_ciphertext, refresh_token_ciphertext, wrapped_dek, kms_key_id, scopes,"
            " access_expires_at, connected_by)"
            " VALUES (:o, :a, :provider, :access, :refresh, :key, :key_id, :scopes, :ends, :u)"
        ),
        {
            "o": org_id,
            "a": account,
            "provider": found.provider,
            "access": sealed.access,
            "refresh": sealed.refresh,
            "key": sealed.wrapped_key,
            "key_id": sealed.key_id,
            "scopes": found.scopes,
            "ends": found.tokens.access_expires_at,
            "u": user_id,
        },
    )
    await bind_waiting_posts(conn, brand_id, platform)
    await record_user_action(
        conn,
        org_id=org_id,
        user_id=user_id,
        action="account.reconnected" if now else "account.connected",
        entity_type="social_account",
        entity_id=account,
        after={"platform": platform, "name": found.name, "is_mock": is_mock},
        ip=ip,
    )


async def _connect(user_id: UUID, asked: dict[str, str], found: Found, ip: str | None) -> None:
    org_id = UUID(asked["org"])
    try:
        async with transaction(org_id=org_id, user_id=user_id) as conn:
            await _save(
                conn,
                org_id=org_id,
                user_id=user_id,
                brand_id=UUID(asked["brand"]),
                platform=asked["platform"],
                found=found,
                is_mock=False,
                ip=ip,
            )
    except IntegrityError as exc:
        raise ConnectFailed("account_taken") from exc


@router.post("/connect")
async def connect(body: Connect, request: Request, response: Response, user: Connector) -> Started:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await _brand_exists(conn, body.brand_id)
        if get_platform(body.platform).is_mock:
            name = f"TEST {body.platform}"
            made = Found(
                f"test-{body.brand_id}", name, None, provider_of(body.platform), [], Tokens("mock")
            )
            try:
                await _save(
                    conn,
                    org_id=user.org_id,
                    user_id=user.user_id,
                    brand_id=body.brand_id,
                    platform=body.platform,
                    found=made,
                    is_mock=True,
                    ip=client_ip(request),
                )
            except ConnectFailed as exc:
                raise HTTPException(409, exc.code) from exc
            return Started(url=None)
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    asked = {
        "org": str(user.org_id),
        "user": str(user.user_id),
        "brand": str(body.brand_id),
        "platform": body.platform,
        "verifier": verifier,
    }
    await get_redis().set(f"connect:{state}", json.dumps(asked), ex=MINUTES_10)
    response.set_cookie(
        STATE_COOKIE,
        state,
        max_age=MINUTES_10,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="lax",
        path="/api/v1/accounts/callback",
    )
    return Started(url=sign_in_url(body.platform, state, verifier))


def _back(**query: str) -> RedirectResponse:
    page = f"{get_settings().web_origin}/accounts"
    extra = "&".join(f"{k}={v}" for k, v in query.items())
    return RedirectResponse(f"{page}?{extra}" if extra else page, status_code=303)


@router.get("/callback/{provider}")
async def callback(
    provider: Literal["google", "meta"],
    request: Request,
    state: str = "",
    code: str = "",
    error: str = "",
) -> RedirectResponse:
    """The platform sends the person back here. The state must match the cookie of the browser
    that started it, so nobody can be tricked into connecting a stranger's account. The sign-in
    session is not asked for: it can end while the person reads the platform's questions."""
    cookie = request.cookies.get(STATE_COOKIE, "")
    if not state or not secrets.compare_digest(cookie.encode(), state.encode()):
        return _back(problem="connect_expired")
    stored = await get_redis().getdel(f"connect:{state}")
    if stored is None:
        return _back(problem="connect_expired")
    asked: dict[str, str] = json.loads(stored)
    if provider_of(asked["platform"]) != provider:
        return _back(problem="connect_expired")
    user_id = UUID(asked["user"])
    if error or not code:
        return _back(problem="connect_cancelled")
    try:
        found = await accounts_for(asked["platform"], code, asked["verifier"])
        if not found:
            raise ConnectFailed(f"no_{asked['platform']}_account")
        if len(found) == 1:
            await _connect(user_id, asked, found[0], client_ip(request))
            return _back(connected=asked["platform"])
    except ConnectFailed as exc:
        return _back(problem=exc.code)
    except PlatformError as exc:
        log.warning("connecting %s failed: %s %s", asked["platform"], exc.code, exc)
        return _back(problem="connect_failed")
    choice = secrets.token_urlsafe(24)
    kept = [{**f.__dict__, "tokens": f.tokens.access} for f in found]
    await get_redis().set(
        f"choice:{user_id}:{choice}",
        seal_text(f"choice:{user_id}", json.dumps({"asked": asked, "found": kept})),
        ex=MINUTES_10,
    )
    return _back(choose=choice)


async def _choices(user: CurrentUser, choice: str) -> tuple[dict[str, str], list[Any]]:
    stored = await get_redis().get(f"choice:{user.user_id}:{choice}")
    if stored is None:
        raise HTTPException(404, "connect_expired")
    try:
        opened = json.loads(unseal_text(f"choice:{user.user_id}", str(stored)))
    except CannotOpen as exc:
        raise HTTPException(404, "connect_expired") from exc
    if opened["asked"]["org"] != str(user.org_id):
        raise HTTPException(404, "connect_expired")
    return opened["asked"], opened["found"]


@router.get("/choices/{choice}")
async def choices(choice: str, user: Connector) -> list[Choice]:
    _, found = await _choices(user, choice)
    return [Choice(account_id=f["account_id"], name=f["name"], handle=f["handle"]) for f in found]


@router.post("/choices/{choice}", status_code=204)
async def choose(choice: str, body: Choose, request: Request, user: Connector) -> None:
    asked, found = await _choices(user, choice)
    chosen = next((f for f in found if f["account_id"] == body.account_id), None)
    if chosen is None:
        raise HTTPException(404, "not_found")
    # Only Meta offers a choice, and its Page tokens have no end date and no refresh token.
    account = Found(**{**chosen, "tokens": Tokens(chosen["tokens"])})
    try:
        await _connect(user.user_id, asked, account, client_ip(request))
    except ConnectFailed as exc:
        raise HTTPException(409, exc.code) from exc
    await get_redis().delete(f"choice:{user.user_id}:{choice}")


@router.delete("/{account_id}", status_code=204)
async def disconnect(account_id: UUID, request: Request, user: Connector) -> None:
    """Deletes the tokens at once. YouTube's rules also ask us to delete its numbers and names."""
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT id, platform, display_name FROM social_accounts"
                    " WHERE id = :a AND deleted_at IS NULL FOR UPDATE"
                ),
                {"a": account_id},
            )
        ).one_or_none()
        if row is None:
            raise HTTPException(404, "not_found")
        if not await unbind_account(conn, account_id):
            raise HTTPException(409, "publishing_now")
        await conn.execute(
            text("DELETE FROM oauth_connections WHERE social_account_id = :a"), {"a": account_id}
        )
        await conn.execute(
            text("UPDATE social_accounts SET status = 'revoked', deleted_at = now() WHERE id = :a"),
            {"a": account_id},
        )
        if row.platform == "youtube":
            await conn.execute(
                text(
                    "DELETE FROM analytics_snapshots WHERE publishing_job_id IN"
                    " (SELECT id FROM publishing_jobs WHERE social_account_id = :a)"
                ),
                {"a": account_id},
            )
            await conn.execute(
                text(
                    "UPDATE social_accounts SET display_name = 'YouTube', handle = NULL,"
                    " platform_account_id = 'removed-' || id WHERE id = :a"
                ),
                {"a": account_id},
            )
        await record_user_action(
            conn,
            org_id=user.org_id,
            user_id=user.user_id,
            action="account.disconnected",
            entity_type="social_account",
            entity_id=account_id,
            after={"platform": row.platform},
            ip=client_ip(request),
        )
