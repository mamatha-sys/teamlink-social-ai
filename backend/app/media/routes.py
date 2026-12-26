"""Shows a stored file to a signed-in person of the same organisation."""

from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, RedirectResponse, Response
from sqlalchemy import text

from app.core.db import transaction
from app.identity.deps import User
from app.registry import get_storage

router = APIRouter(prefix="/api/v1/media", tags=["media"])
# The file behind an id never changes, so the browser may keep it.
HEADERS = {"Cache-Control": "private, max-age=86400, immutable"}


@router.get("/{asset_id}")
async def get_media(asset_id: UUID, user: User) -> Response:
    async with transaction(org_id=user.org_id) as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT storage_key, mime_type FROM media_assets"
                    " WHERE id = :a AND deleted_at IS NULL"
                ),
                {"a": asset_id},
            )
        ).one_or_none()
    if row is None:
        raise HTTPException(404, "not_found")
    storage = get_storage()
    if path := storage.path(row.storage_key):
        if not path.is_file():
            raise HTTPException(404, "not_found")
        return FileResponse(path, media_type=row.mime_type, headers=HEADERS)
    url = await storage.public_url(row.storage_key, 3600)
    assert url is not None
    return RedirectResponse(url, headers={"Cache-Control": "private, max-age=1800"})
