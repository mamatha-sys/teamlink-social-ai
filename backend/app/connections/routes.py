"""The Connections page: which services are connected, and saving their keys."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, SecretStr
from sqlalchemy import text

from app.connections import store
from app.connections.catalog import SERVICES, Service
from app.connections.check import Answer, check
from app.core.audit import record_user_action
from app.core.config import get_settings
from app.core.db import transaction
from app.identity.deps import CurrentUser, User, client_ip
from app.platforms.oauth import redirect_uri

router = APIRouter(prefix="/api/v1/connections", tags=["connections"])


class FieldState(BaseModel):
    name: str
    secret: bool
    filled: bool
    shown: str  # the value itself, or only the last four characters of a secret


class Connection(BaseModel):
    service: str
    source: Literal["app", "env", "off"]
    fields: list[FieldState]


class Connections(BaseModel):
    can_edit: bool
    redirect_google: str
    redirect_meta: str
    services: list[Connection]


class Typed(BaseModel):
    values: dict[str, SecretStr]


class Saved(BaseModel):
    checked: Answer


def _plain(value: object) -> str:
    return value.get_secret_value() if isinstance(value, SecretStr) else str(value)


async def _is_installation_owner(user: CurrentUser) -> bool:
    if user.role != "owner":
        return False
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        first = (await conn.execute(text("SELECT installation_org()"))).scalar_one()
    return bool(first == user.org_id)


async def installation_owner(user: User) -> CurrentUser:
    if not await _is_installation_owner(user):
        raise HTTPException(403, "permission_denied")
    return user


Owner = Annotated[CurrentUser, Depends(installation_owner)]


def _known(key: str) -> Service:
    if key not in SERVICES:
        raise HTTPException(404, "not_found")
    return SERVICES[key]


def _state(key: str, service: Service, saved: dict[str, dict[str, str]]) -> Connection:
    settings = get_settings()
    in_use = all(getattr(settings, n) == v for n, v in service.switches.items())
    fields = []
    for field in service.fields:
        value = _plain(getattr(settings, field.name))
        shown = (value[-4:] if len(value) > 8 else "") if field.secret else value
        fields.append(
            FieldState(name=field.name, secret=field.secret, filled=bool(value), shown=shown)
        )
    source: Literal["app", "env", "off"] = "app" if key in saved else "env" if in_use else "off"
    return Connection(service=key, source=source, fields=fields)


@router.get("")
async def connections(user: User) -> Connections:
    can_edit = await _is_installation_owner(user)
    saved = await store.stored()
    store.apply(saved)
    return Connections(
        can_edit=can_edit,
        redirect_google=redirect_uri("google"),
        redirect_meta=redirect_uri("meta"),
        services=[
            _state(key, service, saved) if can_edit else _without_values(key, service, saved)
            for key, service in SERVICES.items()
        ],
    )


def _without_values(key: str, service: Service, saved: dict[str, dict[str, str]]) -> Connection:
    state = _state(key, service, saved)
    return Connection(service=key, source=state.source, fields=[])


async def _audit(user: CurrentUser, request: Request, action: str, service: str) -> None:
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await record_user_action(
            conn,
            org_id=user.org_id,
            user_id=user.user_id,
            action=action,
            entity_type="connection",
            after={"service": service},
            ip=client_ip(request),
        )


@router.put("/{key}")
async def save(key: str, typed: Typed, request: Request, user: Owner) -> Saved:
    service = _known(key)
    store.apply(await store.stored())
    values = {}
    for field in service.fields:
        given = typed.values.get(field.name)
        value = given.get_secret_value().strip() if given else ""
        # A field left empty keeps what is there, so one value can be changed alone.
        value = value or _plain(getattr(get_settings(), field.name))
        if not value:
            raise HTTPException(422, "field_missing")
        if len(value) > 500 or not value.isascii() or any(c.isspace() for c in value):
            raise HTTPException(422, "value_not_usable")
        if field.name == "s3_endpoint_url" and not value.startswith("https://"):
            raise HTTPException(422, "address_needs_https")
        values[field.name] = value
    answer = await check(key, values)
    if answer == "rejected":
        raise HTTPException(422, "key_rejected")
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await conn.execute(
            text(
                "INSERT INTO service_connections (service, sealed, updated_by)"
                " VALUES (:service, :sealed, :user)"
                " ON CONFLICT (service) DO UPDATE SET sealed = excluded.sealed,"
                " updated_by = excluded.updated_by, updated_at = now()"
            ),
            {"service": key, "sealed": store.seal(key, values), "user": user.user_id},
        )
    await _audit(user, request, "connection.saved", key)
    await store.refresh()
    return Saved(checked=answer)


@router.delete("/{key}", status_code=204)
async def remove(key: str, request: Request, user: Owner) -> None:
    _known(key)
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await conn.execute(
            text("DELETE FROM service_connections WHERE service = :service"), {"service": key}
        )
    await _audit(user, request, "connection.removed", key)
    await store.refresh()
