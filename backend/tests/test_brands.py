import httpx
import psycopg

from tests.conftest import Tenant, add_member, sign_in

KIT = {"name": "Teamlink", "languages": ["te", "en"], "tone": "స్నేహంగా", "city": "Hyderabad"}


async def test_brand_kit_keeps_every_version(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    made = (await client.post("/api/v1/brands", json=KIT)).json()
    assert (made["version"], made["kit"]["tone"]) == (1, "స్నేహంగా")
    path = f"/api/v1/brands/{made['id']}"
    changed = await client.put(path, json=KIT | {"banned_phrases": ["చౌక"]})
    assert changed.json()["version"] == 2
    assert (await client.get(path)).json()["kit"]["banned_phrases"] == ["చౌక"]
    kept = admin.execute(
        "SELECT version, is_current FROM brand_guidelines WHERE brand_id = %s ORDER BY version",
        [made["id"]],
    ).fetchall()
    assert kept == [(1, False), (2, True)]


async def test_brand_rules(
    client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant, admin: psycopg.Connection
) -> None:
    await sign_in(client, tenant.email)
    made = (await client.post("/api/v1/brands", json=KIT)).json()
    assert (await client.post("/api/v1/brands", json=KIT)).status_code == 409
    bad = await client.post("/api/v1/brands", json=KIT | {"name": "B", "colours": ["red"]})
    assert bad.status_code == 422

    await sign_in(client, other_tenant.email)
    assert (await client.get("/api/v1/brands")).json() == []
    assert (await client.get(f"/api/v1/brands/{made['id']}")).status_code == 404
    assert (await client.put(f"/api/v1/brands/{made['id']}", json=KIT)).status_code == 404

    await sign_in(client, add_member(admin, tenant.org_id, "viewer").email)
    assert (await client.get("/api/v1/brands")).status_code == 200
    assert (await client.post("/api/v1/brands", json=KIT | {"name": "C"})).status_code == 403
