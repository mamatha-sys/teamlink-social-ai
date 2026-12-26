"""Buys one picture or recording. Safe to run again: a finished one is reused, not bought twice."""

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import text

from app.agents.runner import (
    AgentFailed,
    Provider,
    close_interrupted,
    finish_call,
    history,
    start_call,
)
from app.core.config import get_settings
from app.core.db import transaction
from app.providers.base import ErrorKind, MediaResult, ProviderError
from app.registry import get_storage

EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "audio/wav": "wav",
    "video/mp4": "mp4",
}
AI_LICENCE = "Made by AI for this post"


@dataclass(frozen=True)
class Asset:
    id: UUID
    storage_key: str
    mime_type: str
    is_mock: bool
    duration_ms: int | None = None

    @property
    def extension(self) -> str:
        return EXTENSIONS[self.mime_type]

    async def read(self) -> bytes:
        return await get_storage().get(self.storage_key)


async def save_asset(
    org_id: UUID,
    content_item_id: UUID | None,
    data: bytes,
    mime_type: str,
    *,
    kind: str,
    source: str,
    licence: str,
    is_mock: bool = False,
    provider: str | None = None,
    model: str | None = None,
    width: int | None = None,
    height: int | None = None,
    duration_ms: int | None = None,
    cost_inr: Decimal = Decimal(0),
    origin: dict[str, Any] | None = None,
) -> Asset:
    key = f"{org_id}/{uuid4()}.{EXTENSIONS[mime_type]}"
    await get_storage().put(key, data, mime_type)
    async with transaction(org_id=org_id) as conn:
        asset_id: UUID = (
            await conn.execute(
                text(
                    "INSERT INTO media_assets (org_id, content_item_id, asset_type, storage_key,"
                    " mime_type, size_bytes, checksum_sha256, duration_ms, width, height, source,"
                    " licence, provider_id, model, cost_inr, is_mock, origin)"
                    " VALUES (:org, :item, :kind, :key, :mime, :size, :sum, :ms, :w, :h, :source,"
                    "  :licence, (SELECT id FROM api_providers WHERE key = :provider), :model,"
                    "  :cost, :mock, CAST(:origin AS jsonb)) RETURNING id"
                ),
                {
                    "org": org_id,
                    "item": content_item_id,
                    "kind": kind,
                    "key": key,
                    "mime": mime_type,
                    "size": len(data),
                    "sum": sha256(data).hexdigest(),
                    "ms": duration_ms,
                    "w": width,
                    "h": height,
                    "source": source,
                    "licence": licence,
                    "provider": provider,
                    "model": model,
                    "cost": cost_inr,
                    "mock": is_mock,
                    "origin": json.dumps(origin or {}),
                },
            )
        ).scalar_one()
    return Asset(asset_id, key, mime_type, is_mock, duration_ms)


async def load_asset(org_id: UUID, asset_id: UUID) -> Asset:
    async with transaction(org_id=org_id) as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT id, storage_key, mime_type, is_mock, duration_ms FROM media_assets"
                    " WHERE id = :a"
                ),
                {"a": asset_id},
            )
        ).one()
    return Asset(row.id, row.storage_key, row.mime_type, row.is_mock, row.duration_ms)


async def buy(
    org_id: UUID,
    campaign_id: UUID,
    content_item_id: UUID,
    node_key: str,
    *,
    agent: str,
    version: str,
    provider: Provider,
    worst_usd: Decimal,
    kind: str,
    unit_name: str,
    origin: dict[str, Any],
    call: Callable[[], Awaitable[MediaResult]],
) -> Asset:
    category = "tts" if kind == "audio" else kind
    await close_interrupted(org_id, campaign_id, node_key, category, unit_name)
    done, _, _ = await history(org_id, campaign_id, node_key)
    if done is not None:
        return await load_asset(org_id, UUID(done.output["asset_id"]))
    started = await start_call(
        org_id,
        campaign_id,
        node_key,
        agent=agent,
        version=version,
        provider=provider,
        worst_usd=worst_usd,
        content_item_id=content_item_id,
    )
    try:
        result = await call()
    except ProviderError as exc:
        await finish_call(
            started,
            error=exc.kind,
            message=str(exc),
            model=exc.model,
            units=exc.units,
            cost_usd=exc.cost_usd,
            category=category,
            unit_name=unit_name,
        )
        raise AgentFailed(
            exc.kind,
            retry=exc.kind in (ErrorKind.TRANSIENT, ErrorKind.RATE_LIMIT),
            retry_after=exc.retry_after,
        ) from exc
    asset = await save_asset(
        org_id,
        content_item_id,
        result.data,
        result.mime_type,
        kind=kind,
        source="generated",
        licence=AI_LICENCE,
        is_mock=result.is_mock,
        provider=result.provider,
        model=result.model,
        duration_ms=result.duration_ms,
        cost_inr=result.cost_usd * get_settings().usd_inr,
        origin=origin,
    )
    await finish_call(
        started,
        error=None,
        message=None,
        model=result.model,
        units=result.units,
        cost_usd=result.cost_usd,
        output={"asset_id": str(asset.id)},
        category=category,
        unit_name=unit_name,
    )
    return asset
