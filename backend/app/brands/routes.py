import asyncio
import io
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from PIL import Image, ImageOps
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.brands.kit import BrandKit, load_kit, save_guidelines
from app.core.audit import record_user_action
from app.core.db import transaction
from app.identity.deps import CurrentUser, User, client_ip, require
from app.media.paid import save_asset

router = APIRouter(prefix="/api/v1/brands", tags=["brands"])
Editor = Annotated[CurrentUser, Depends(require("brand.edit"))]


class BrandSummary(BaseModel):
    id: UUID
    name: str
    industry: str | None
    city: str | None
    logo_id: UUID | None
    colours: list[str]


class BrandDetail(BaseModel):
    id: UUID
    version: int
    kit: BrandKit
    logo_id: UUID | None


@router.get("")
async def list_brands(user: User) -> list[BrandSummary]:
    async with transaction(org_id=user.org_id) as conn:
        rows = await conn.execute(
            text(
                "SELECT b.id, b.name, b.industry, b.city, b.logo_asset_id AS logo_id,"
                " coalesce(g.guidelines->'colours', '[]') AS colours FROM brands b"
                " JOIN brand_guidelines g ON g.brand_id = b.id AND g.is_current"
                " WHERE b.deleted_at IS NULL ORDER BY lower(b.name)"
            )
        )
        return [BrandSummary(**row) for row in rows.mappings()]


@router.get("/{brand_id}")
async def get_brand(brand_id: UUID, user: User) -> BrandDetail:
    async with transaction(org_id=user.org_id) as conn:
        found = await load_kit(conn, brand_id)
        if found is None:
            raise HTTPException(404, "not_found")
        logo = await conn.scalar(
            text("SELECT logo_asset_id FROM brands WHERE id = :id"), {"id": brand_id}
        )
    return BrandDetail(id=brand_id, kit=found[0], version=found[1], logo_id=logo)


async def _save(brand_id: UUID | None, kit: BrandKit, user: CurrentUser, ip: str | None) -> UUID:
    values: dict[str, Any] = {
        "name": kit.name,
        "industry": kit.industry or None,
        "city": kit.city or None,
        "languages": kit.languages,
        "primary": kit.languages[0],
        "sensitive": kit.is_sensitive,
    }
    if brand_id is None:
        sql = (
            "INSERT INTO brands (org_id, name, industry, city, languages, primary_language,"
            " is_sensitive_category)"
            " VALUES (:org, :name, :industry, :city, :languages, :primary, :sensitive)"
            " RETURNING id"
        )
        values["org"] = user.org_id
    else:
        sql = (
            "UPDATE brands SET name = :name, industry = :industry, city = :city,"
            " languages = :languages, primary_language = :primary,"
            " is_sensitive_category = :sensitive"
            " WHERE id = :id AND deleted_at IS NULL RETURNING id"
        )
        values["id"] = brand_id
    try:
        async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
            saved: UUID | None = (await conn.execute(text(sql), values)).scalar_one_or_none()
            if saved is None:
                raise HTTPException(404, "not_found")
            version = await save_guidelines(
                conn, org_id=user.org_id, brand_id=saved, user_id=user.user_id, kit=kit
            )
            await record_user_action(
                conn,
                org_id=user.org_id,
                user_id=user.user_id,
                action="brand.created" if brand_id is None else "brand.updated",
                entity_type="brand",
                entity_id=saved,
                after={"name": kit.name, "version": version},
                ip=ip,
            )
    except IntegrityError as exc:
        raise HTTPException(409, "brand_name_taken") from exc
    return saved


@router.post("", status_code=201)
async def create_brand(kit: BrandKit, request: Request, user: Editor) -> BrandDetail:
    return await get_brand(await _save(None, kit, user, client_ip(request)), user)


@router.put("/{brand_id}")
async def update_brand(
    brand_id: UUID, kit: BrandKit, request: Request, user: Editor
) -> BrandDetail:
    return await get_brand(await _save(brand_id, kit, user, client_ip(request)), user)


MAX_LOGO = 5 * 1024 * 1024


def _clean_logo(data: bytes) -> tuple[bytes, int, int]:
    """Draws the picture again as PNG, which also removes anything hidden in the file."""
    with Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as picture:
        if picture.width * picture.height > 40_000_000:
            raise ValueError("too many pixels")
        logo = ImageOps.exif_transpose(picture).convert("RGBA")
    logo.thumbnail((1200, 1200))
    made = io.BytesIO()
    logo.save(made, "PNG")
    return made.getvalue(), logo.width, logo.height


@router.put("/{brand_id}/logo")
async def upload_logo(brand_id: UUID, request: Request, user: Editor) -> BrandDetail:
    """The body is the file itself."""
    await get_brand(brand_id, user)
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_LOGO:
            raise HTTPException(413, "logo_too_large")
    try:
        logo, width, height = await asyncio.to_thread(_clean_logo, bytes(data))
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "logo_unreadable") from exc
    asset = await save_asset(
        user.org_id,
        None,
        logo,
        "image/png",
        kind="image",
        source="uploaded",
        licence="Uploaded by the brand",
        width=width,
        height=height,
    )
    async with transaction(org_id=user.org_id, user_id=user.user_id) as conn:
        await conn.execute(
            text("UPDATE brands SET logo_asset_id = :a WHERE id = :b"),
            {"a": asset.id, "b": brand_id},
        )
        await record_user_action(
            conn,
            org_id=user.org_id,
            user_id=user.user_id,
            action="brand.logo_changed",
            entity_type="brand",
            entity_id=brand_id,
            after={"asset_id": str(asset.id)},
            ip=client_ip(request),
        )
    return await get_brand(brand_id, user)
