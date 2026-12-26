from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.brands.kit import BrandKit, load_kit, save_guidelines
from app.core.audit import record_user_action
from app.core.db import transaction
from app.identity.deps import CurrentUser, User, client_ip, require

router = APIRouter(prefix="/api/v1/brands", tags=["brands"])
Editor = Annotated[CurrentUser, Depends(require("brand.edit"))]


class BrandSummary(BaseModel):
    id: UUID
    name: str
    industry: str | None
    city: str | None


class BrandDetail(BaseModel):
    id: UUID
    version: int
    kit: BrandKit


@router.get("")
async def list_brands(user: User) -> list[BrandSummary]:
    async with transaction(org_id=user.org_id) as conn:
        rows = await conn.execute(
            text(
                "SELECT id, name, industry, city FROM brands"
                " WHERE deleted_at IS NULL ORDER BY lower(name)"
            )
        )
        return [BrandSummary(**row) for row in rows.mappings()]


@router.get("/{brand_id}")
async def get_brand(brand_id: UUID, user: User) -> BrandDetail:
    async with transaction(org_id=user.org_id) as conn:
        found = await load_kit(conn, brand_id)
    if found is None:
        raise HTTPException(404, "not_found")
    return BrandDetail(id=brand_id, kit=found[0], version=found[1])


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
