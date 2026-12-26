import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import timedelta
from uuid import uuid4

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import get_engine
from app.core.redis import ALIVE_KEY, get_redis
from app.core.temporal import get_temporal
from app.identity.deps import User
from app.media.render import renderer_works
from app.registry import configured
from app.workflows.system_check import SystemCheckWorkflow

router = APIRouter()
log = logging.getLogger(__name__)
CHECK_TIMEOUT = 12


class Integration(BaseModel):
    key: str
    adapter: str
    is_mock: bool


class SystemStatus(BaseModel):
    environment: str
    checks: dict[str, bool]
    integrations: list[Integration]


async def _database() -> None:
    async with get_engine().connect() as conn:
        await conn.execute(text("SELECT 1"))


async def _redis() -> None:
    await get_redis().ping()


async def _publisher() -> None:
    if not await get_redis().exists(ALIVE_KEY):
        raise RuntimeError("the publisher is not running")


async def _workflows() -> None:
    settings = get_settings()
    client = await get_temporal()
    await client.execute_workflow(
        SystemCheckWorkflow.run,
        id=f"system-check-{uuid4()}",
        task_queue=settings.temporal_task_queue,
        execution_timeout=timedelta(seconds=10),
    )


async def _passes(name: str, check: Callable[[], Awaitable[None]]) -> bool:
    try:
        async with asyncio.timeout(CHECK_TIMEOUT):
            await check()
    except Exception:
        log.exception("health check failed: %s", name)
        return False
    return True


@router.get("/health/live", tags=["health"])
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready", tags=["health"])
async def ready(response: Response) -> dict[str, bool]:
    database, redis = await asyncio.gather(_passes("database", _database), _passes("redis", _redis))
    if not (database and redis):
        response.status_code = 503
    return {"database": database, "redis": redis}


def _integrations() -> list[Integration]:
    return [
        Integration(key=key, adapter=name, is_mock=name == "mock")
        for key, name in configured().items()
    ]


@router.get("/api/v1/system/integrations", tags=["system"])
async def integrations(_: User) -> list[Integration]:
    return _integrations()


@router.get("/api/v1/system/status", tags=["system"])
async def status(user: User) -> SystemStatus:
    checks: dict[str, Callable[[], Awaitable[None]]] = {
        "database": _database,
        "redis": _redis,
        "workflows": _workflows,
        "renderer": renderer_works,
        "publisher": _publisher,
    }
    results = await asyncio.gather(*(_passes(name, check) for name, check in checks.items()))
    return SystemStatus(
        environment=get_settings().app_env,
        checks=dict(zip(checks, results, strict=True)),
        integrations=_integrations(),
    )
