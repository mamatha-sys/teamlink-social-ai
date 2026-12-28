"""Keys typed into the app are kept encrypted in the database and laid over the settings that
come from environment variables. Every process that uses them reads them again every few seconds,
so nothing has to be restarted.
"""

import asyncio
import json
import logging
from typing import Any

from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.connections.catalog import SERVICES
from app.core.config import get_settings
from app.core.db import transaction
from app.platforms import vault

log = logging.getLogger(__name__)
EVERY_SECONDS = 3

# What the environment said, before anything from the database was laid over it.
_from_environment: dict[str, Any] = {}


def _fields() -> set[str]:
    return {name for service in SERVICES.values() for name in service.settings}


def from_environment(name: str) -> Any:
    if name not in _from_environment:
        _from_environment[name] = getattr(get_settings(), name)
    return _from_environment[name]


def seal(service: str, values: dict[str, str]) -> str:
    return vault.seal_text(f"connection:{service}", json.dumps(values))


def unseal(service: str, sealed: str) -> dict[str, str]:
    found: dict[str, str] = json.loads(vault.unseal_text(f"connection:{service}", sealed))
    return found


async def stored(engine: AsyncEngine | None = None) -> dict[str, dict[str, str]]:
    async with transaction(engine=engine) as conn:
        rows = (await conn.execute(text("SELECT service, sealed FROM service_connections"))).all()
    found = {}
    for row in rows:
        if row.service not in SERVICES:
            continue
        try:
            found[row.service] = unseal(row.service, row.sealed)
        except (vault.CannotOpen, ValueError):
            log.error("the saved keys of %s cannot be opened; enter them again", row.service)
    return found


def apply(saved: dict[str, dict[str, str]]) -> None:
    settings = get_settings()
    values = {name: from_environment(name) for name in _fields()}
    for key, typed in saved.items():
        service = SERVICES[key]
        for field in service.fields:
            value = typed.get(field.name, "")
            values[field.name] = SecretStr(value) if field.secret else value
        values.update(service.switches)
    for name, value in values.items():
        setattr(settings, name, value)


async def refresh(engine: AsyncEngine | None = None) -> None:
    apply(await stored(engine))


async def keep_fresh(engine: AsyncEngine | None = None) -> None:
    while True:
        try:
            await refresh(engine)
        except Exception:
            log.exception("the saved keys could not be read; trying again")
        await asyncio.sleep(EVERY_SECONDS)
