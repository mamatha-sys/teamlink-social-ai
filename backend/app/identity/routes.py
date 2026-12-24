import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.audit import record_user_action
from app.core.config import get_settings
from app.core.db import transaction
from app.core.redis import get_redis
from app.identity.deps import (
    ACCESS_COOKIE,
    CSRF_COOKIE,
    REFRESH_COOKIE,
    User,
    check_csrf,
    client_ip,
)
from app.identity.security import (
    MIN_PASSWORD_LENGTH,
    create_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

LOGIN_WINDOW_SECONDS = 15 * 60
MAX_FAILURES_PER_EMAIL = 5
MAX_FAILURES_PER_IP = 30
# Two browser tabs may refresh at the same moment. Inside this window the second one is
# told to retry; after it, a reused token is treated as stolen.
REUSE_GRACE = timedelta(seconds=30)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: SecretStr = Field(max_length=256)


class ChangePasswordRequest(BaseModel):
    current_password: SecretStr = Field(max_length=256)
    new_password: SecretStr = Field(min_length=MIN_PASSWORD_LENGTH, max_length=256)


class MeResponse(BaseModel):
    email: str
    full_name: str
    organization: str
    role: str
    permissions: list[str]


def _failure_keys(email: str, ip: str | None) -> list[tuple[str, int]]:
    digest = hashlib.sha256(email.encode()).hexdigest()
    return [
        (f"login-fail:email:{digest}", MAX_FAILURES_PER_EMAIL),
        (f"login-fail:ip:{ip}", MAX_FAILURES_PER_IP),
    ]


async def _reserve_attempt(email: str, ip: str | None) -> None:
    """Counts the attempt before checking the password, so parallel guesses are counted too."""
    redis = get_redis()
    keys = _failure_keys(email, ip)
    async with redis.pipeline(transaction=True) as pipe:
        for key, _ in keys:
            pipe.incr(key)
            pipe.expire(key, LOGIN_WINDOW_SECONDS, nx=True)
        results = await pipe.execute()
    counts = results[::2]
    if any(count > limit for count, (_, limit) in zip(counts, keys, strict=True)):
        raise HTTPException(429, "too_many_attempts")


async def _release_attempt(email: str, ip: str | None) -> None:
    redis = get_redis()
    (email_key, _), (ip_key, _) = _failure_keys(email, ip)
    async with redis.pipeline(transaction=True) as pipe:
        pipe.delete(email_key)
        pipe.decr(ip_key)
        await pipe.execute()


async def _issue_session(
    conn: AsyncConnection,
    response: Response,
    *,
    user_id: UUID,
    org_id: UUID,
    family_id: UUID,
    expires_at: datetime,
) -> None:
    settings = get_settings()
    refresh = new_refresh_token()
    await conn.execute(
        text(
            "INSERT INTO user_sessions (family_id, user_id, org_id, token_hash, expires_at)"
            " VALUES (:fam, :usr, :org, :hash, :exp)"
        ),
        {
            "fam": family_id,
            "usr": user_id,
            "org": org_id,
            "hash": hash_token(refresh),
            "exp": expires_at,
        },
    )
    access = create_access_token(user_id=user_id, org_id=org_id, family_id=family_id)
    remaining = int((expires_at - datetime.now(UTC)).total_seconds())
    secure = settings.cookie_secure
    response.set_cookie(
        ACCESS_COOKIE,
        access,
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        secure=secure,
        samesite="lax",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        max_age=remaining,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/api/v1/auth",
    )
    # Readable by our own page on purpose: it sends the value back in a header.
    response.set_cookie(
        CSRF_COOKIE,
        secrets.token_urlsafe(32),
        max_age=remaining,
        httponly=False,
        secure=secure,
        samesite="lax",
    )


def _clear_cookies(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE)
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth")
    response.delete_cookie(CSRF_COOKIE)


@router.post("/login", status_code=204)
async def login(body: LoginRequest, request: Request, response: Response) -> None:
    email = body.email.strip().lower()
    ip = client_ip(request)
    await _reserve_attempt(email, ip)

    async with transaction() as conn:
        user = (
            await conn.execute(
                text(
                    "SELECT id, password_hash FROM users"
                    " WHERE lower(email) = :email AND deleted_at IS NULL"
                ),
                {"email": email},
            )
        ).one_or_none()
    if not verify_password(user.password_hash if user else None, body.password.get_secret_value()):
        raise HTTPException(401, "invalid_credentials")
    assert user is not None

    async with transaction(user_id=user.id) as conn:
        org_id = (
            await conn.execute(
                text(
                    "SELECT org_id FROM memberships WHERE user_id = :usr AND status = 'active'"
                    " ORDER BY created_at LIMIT 1"
                ),
                {"usr": user.id},
            )
        ).scalar_one_or_none()
    if org_id is None:
        raise HTTPException(401, "invalid_credentials")

    async with transaction(org_id=org_id, user_id=user.id) as conn:
        await _issue_session(
            conn,
            response,
            user_id=user.id,
            org_id=org_id,
            family_id=uuid4(),
            expires_at=datetime.now(UTC) + timedelta(days=get_settings().session_days),
        )
        await conn.execute(
            text("UPDATE users SET last_login_at = now() WHERE id = :usr"), {"usr": user.id}
        )
        await record_user_action(
            conn,
            org_id=org_id,
            user_id=user.id,
            action="auth.login",
            entity_type="user",
            entity_id=user.id,
            ip=ip,
        )
    await _release_attempt(email, ip)


@router.post("/refresh", status_code=204)
async def refresh(request: Request, response: Response) -> None:
    check_csrf(request)
    token_hash = hash_token(request.cookies.get(REFRESH_COOKIE, ""))
    stolen = False
    async with transaction() as conn:
        session = (
            await conn.execute(
                text("SELECT * FROM user_sessions WHERE token_hash = :hash FOR UPDATE"),
                {"hash": token_hash},
            )
        ).one_or_none()
        now = datetime.now(UTC)
        if session is None or session.revoked_at is not None or session.expires_at <= now:
            raise HTTPException(401, "not_authenticated")
        if session.rotated_at is not None:
            if now - session.rotated_at <= REUSE_GRACE:
                raise HTTPException(409, "already_refreshed")
            stolen = True
            await conn.execute(
                text(
                    "UPDATE user_sessions SET revoked_at = now()"
                    " WHERE family_id = :fam AND revoked_at IS NULL"
                ),
                {"fam": session.family_id},
            )
        else:
            await conn.execute(
                text("UPDATE user_sessions SET rotated_at = now() WHERE id = :id"),
                {"id": session.id},
            )
            await _issue_session(
                conn,
                response,
                user_id=session.user_id,
                org_id=session.org_id,
                family_id=session.family_id,
                expires_at=session.expires_at,
            )
    # Raised after the block so that the revocation above is committed.
    if stolen:
        raise HTTPException(401, "not_authenticated")


@router.post("/logout", status_code=204)
async def logout(user: User, response: Response) -> None:
    async with transaction() as conn:
        await conn.execute(
            text(
                "UPDATE user_sessions SET revoked_at = now()"
                " WHERE family_id = :fam AND revoked_at IS NULL"
            ),
            {"fam": user.family_id},
        )
    _clear_cookies(response)


@router.get("/me")
async def me(user: User) -> MeResponse:
    return MeResponse(
        email=user.email,
        full_name=user.full_name,
        organization=user.org_name,
        role=user.role,
        permissions=sorted(user.permissions),
    )


@router.post("/change-password", status_code=204)
async def change_password(body: ChangePasswordRequest, user: User, request: Request) -> None:
    ip = client_ip(request)
    await _reserve_attempt(user.email.lower(), ip)
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        stored = (
            await conn.execute(
                text("SELECT password_hash FROM users WHERE id = :usr FOR UPDATE"),
                {"usr": user.user_id},
            )
        ).scalar_one()
        if not verify_password(stored, body.current_password.get_secret_value()):
            raise HTTPException(400, "wrong_current_password")
        await conn.execute(
            text("UPDATE users SET password_hash = :hash WHERE id = :usr"),
            {"hash": hash_password(body.new_password.get_secret_value()), "usr": user.user_id},
        )
        # Sign out every other device.
        await conn.execute(
            text(
                "UPDATE user_sessions SET revoked_at = now()"
                " WHERE user_id = :usr AND family_id <> :fam AND revoked_at IS NULL"
            ),
            {"usr": user.user_id, "fam": user.family_id},
        )
        await record_user_action(
            conn,
            org_id=user.org_id,
            user_id=user.user_id,
            action="auth.password_changed",
            entity_type="user",
            entity_id=user.user_id,
            ip=ip,
        )
    await _release_attempt(user.email.lower(), ip)
