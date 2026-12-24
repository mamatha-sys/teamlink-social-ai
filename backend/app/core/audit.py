import json
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


async def record_user_action(
    conn: AsyncConnection,
    *,
    org_id: UUID,
    user_id: UUID,
    action: str,
    entity_type: str,
    entity_id: UUID | None = None,
    after: dict[str, Any] | None = None,
    ip: str | None = None,
) -> None:
    """Write to the append-only audit log, in the same transaction as the action itself."""
    await conn.execute(
        text(
            "INSERT INTO audit_logs (org_id, actor_type, actor_user_id, action, entity_type,"
            " entity_id, after_data, ip_address)"
            " VALUES (:org_id, 'user', :user_id, :action, :entity_type, :entity_id,"
            " CAST(:after AS jsonb), CAST(:ip AS inet))"
        ),
        {
            "org_id": org_id,
            "user_id": user_id,
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "after": json.dumps(after) if after is not None else None,
            "ip": ip,
        },
    )
