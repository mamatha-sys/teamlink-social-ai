from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from app.core.config import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    """Connects as teamlink_app, which cannot bypass row-level security."""
    return create_async_engine(get_settings().app_database_url, pool_pre_ping=True)


@asynccontextmanager
async def transaction(
    *,
    org_id: UUID | None = None,
    user_id: UUID | None = None,
    engine: AsyncEngine | None = None,
) -> AsyncIterator[AsyncConnection]:
    """One transaction, limited to a tenant.

    Both settings last only until the transaction ends, so a pooled connection never
    carries one tenant's context into another request. Without org_id, tenant tables
    return no rows.
    """
    async with (engine or get_engine()).begin() as conn:
        await conn.execute(
            text(
                "SELECT set_config('app.current_org_id', :org, true),"
                " set_config('app.current_user_id', :usr, true)"
            ),
            {"org": str(org_id or ""), "usr": str(user_id or "")},
        )
        yield conn
