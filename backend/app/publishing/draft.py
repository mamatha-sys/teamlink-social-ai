"""Turns a stored post into what a platform adapter needs."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.platforms.base import PostDraft, PostFile
from app.registry import get_storage

LINK_SECONDS = 24 * 3600


def _file(row: Any) -> PostFile:
    storage = get_storage()
    return PostFile(
        mime_type=row.mime_type,
        read=lambda: storage.get(row.storage_key),
        public_url=lambda: storage.public_url(row.storage_key, LINK_SECONDS),
    )


async def load_draft(conn: AsyncConnection, variant_id: Any) -> tuple[PostDraft, bool]:
    """The post, and whether any part of it is made by a mock."""
    post = (
        await conn.execute(
            text(
                "SELECT v.title, coalesce(v.caption, v.description, '') AS text, v.tags,"
                " v.media_asset_ids, v.cover_asset_id, i.format, i.contains_synthetic_media,"
                " s.is_mock FROM content_variants v"
                " JOIN content_items i ON i.id = v.content_item_id"
                " LEFT JOIN scripts s ON s.id = v.script_id WHERE v.id = :v"
            ),
            {"v": variant_id},
        )
    ).one()
    rows = {
        r.id: r
        for r in await conn.execute(
            text("SELECT id, mime_type, storage_key, is_mock FROM media_assets WHERE id = ANY(:i)"),
            {"i": [*post.media_asset_ids, *filter(None, [post.cover_asset_id])]},
        )
    }
    draft = PostDraft(
        format=post.format,
        title=post.title or "",
        text=post.text,
        tags=post.tags,
        files=[_file(rows[i]) for i in post.media_asset_ids],
        cover=_file(rows[post.cover_asset_id]) if post.cover_asset_id else None,
        ai_generated=post.contains_synthetic_media,
    )
    return draft, bool(post.is_mock) or any(r.is_mock for r in rows.values())
