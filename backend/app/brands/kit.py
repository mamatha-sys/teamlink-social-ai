import json
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

Language = Literal["te", "en"]
Line = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Phrase = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Colour = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


class BrandKit(BaseModel):
    """What a person fills in on the brand page."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    industry: Line = ""
    city: Line = ""
    languages: list[Language] = Field(min_length=1, max_length=2)
    is_sensitive: bool = False
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ""
    audience: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    tone: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    call_to_action: Line = ""
    website: Line = ""
    phone: Line = ""
    voice: Literal["female", "male"] = "female"
    colours: list[Colour] = Field(default=[], max_length=5)
    do: list[Phrase] = Field(default=[], max_length=20)
    dont: list[Phrase] = Field(default=[], max_length=20)
    banned_phrases: list[Phrase] = Field(default=[], max_length=50)

    def for_prompt(self) -> str:
        return self.model_dump_json(exclude={"colours", "phone", "website", "voice"})


BRAND_COLUMNS = {"name", "industry", "city", "languages", "tone"}


async def load_kit(conn: AsyncConnection, brand_id: UUID) -> tuple[BrandKit, int] | None:
    row = (
        await conn.execute(
            text(
                "SELECT b.name, b.industry, b.city, b.languages, b.is_sensitive_category,"
                " g.tone, g.guidelines, g.version"
                " FROM brands b JOIN brand_guidelines g ON g.brand_id = b.id AND g.is_current"
                " WHERE b.id = :id AND b.deleted_at IS NULL"
            ),
            {"id": brand_id},
        )
    ).one_or_none()
    if row is None:
        return None
    kit = BrandKit(
        name=row.name,
        industry=row.industry or "",
        city=row.city or "",
        languages=row.languages,
        is_sensitive=row.is_sensitive_category,
        tone=row.tone,
        **row.guidelines,
    )
    return kit, row.version


async def save_guidelines(
    conn: AsyncConnection, *, org_id: UUID, brand_id: UUID, user_id: UUID, kit: BrandKit
) -> int:
    """Adds a new version. Old versions stay, so it is clear what a campaign was written from."""
    await conn.execute(
        text("UPDATE brand_guidelines SET is_current = false WHERE brand_id = :b AND is_current"),
        {"b": brand_id},
    )
    version: int = (
        await conn.execute(
            text(
                "INSERT INTO brand_guidelines"
                " (org_id, brand_id, version, is_current, tone, guidelines, created_by)"
                " SELECT :org, :b, coalesce(max(version), 0) + 1, true, :tone,"
                "  CAST(:rules AS jsonb), :usr FROM brand_guidelines WHERE brand_id = :b"
                " RETURNING version"
            ),
            {
                "org": org_id,
                "b": brand_id,
                "tone": kit.tone,
                "usr": user_id,
                "rules": json.dumps(kit.model_dump(exclude=BRAND_COLUMNS | {"is_sensitive"})),
            },
        )
    ).scalar_one()
    return version
