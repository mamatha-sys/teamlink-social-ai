import secrets
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import text

from app.core.db import transaction
from app.identity.security import decode_access_token

ACCESS_COOKIE = "tl_access"
REFRESH_COOKIE = "tl_refresh"
CSRF_COOKIE = "tl_csrf"
CSRF_HEADER = "x-csrf-token"


@dataclass(frozen=True)
class CurrentUser:
    user_id: UUID
    org_id: UUID
    family_id: UUID
    email: str
    full_name: str
    org_name: str
    role: str
    permissions: frozenset[str]


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def check_csrf(request: Request) -> None:
    """A page on another site can send our cookies but cannot read them into a header."""
    cookie = request.cookies.get(CSRF_COOKIE, "")
    header = request.headers.get(CSRF_HEADER, "")
    if not cookie or not secrets.compare_digest(cookie.encode(), header.encode()):
        raise HTTPException(403, "csrf_failed")


async def current_user(request: Request) -> CurrentUser:
    try:
        user_id, org_id, family_id = decode_access_token(request.cookies.get(ACCESS_COOKIE, ""))
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise HTTPException(401, "not_authenticated") from exc
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        check_csrf(request)

    # Role and membership are read on every request, so removing someone works at once.
    async with transaction(org_id=org_id, user_id=user_id) as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT u.email, u.full_name, o.name AS org_name, r.key AS role,"
                    " array(SELECT p.key FROM role_permissions rp"
                    "       JOIN permissions p ON p.id = rp.permission_id"
                    "       WHERE rp.role_id = r.id) AS permissions"
                    " FROM memberships m"
                    " JOIN users u ON u.id = m.user_id AND u.deleted_at IS NULL"
                    " JOIN organizations o ON o.id = m.org_id AND o.status = 'active'"
                    " JOIN roles r ON r.id = m.role_id"
                    " WHERE m.org_id = :org AND m.user_id = :usr AND m.status = 'active'"
                    " AND EXISTS (SELECT 1 FROM user_sessions s WHERE s.family_id = :fam"
                    "   AND s.user_id = :usr AND s.revoked_at IS NULL)"
                ),
                {"org": org_id, "usr": user_id, "fam": family_id},
            )
        ).one_or_none()
    if row is None:
        raise HTTPException(401, "not_authenticated")
    return CurrentUser(
        user_id=user_id,
        org_id=org_id,
        family_id=family_id,
        email=row.email,
        full_name=row.full_name,
        org_name=row.org_name,
        role=row.role,
        permissions=frozenset(row.permissions),
    )


User = Annotated[CurrentUser, Depends(current_user)]


def require(permission: str) -> Callable[[CurrentUser], Awaitable[CurrentUser]]:
    async def check(user: User) -> CurrentUser:
        if permission not in user.permissions:
            raise HTTPException(403, "permission_denied")
        return user

    return check
