"""Keys typed into the app: who may save them, how they are kept, and that they take effect."""

from collections.abc import Iterator
from pathlib import Path

import httpx
import psycopg
import pytest

from app.connections import routes, store
from app.connections.check import check
from app.core.config import get_settings
from app.media.storage import S3Storage
from app.registry import get_llm
from tests.conftest import Tenant, add_member, sign_in

URL = "/api/v1/connections"
KEY = "sk-test-0123456789abcdefWXYZ"


@pytest.fixture(autouse=True)
def nothing_saved(admin: psycopg.Connection, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    async def accepted(service: str, values: dict[str, str]) -> str:
        return "rejected" if "wrong" in "".join(values.values()) else "accepted"

    monkeypatch.setattr(routes, "check", accepted)
    admin.execute("DELETE FROM service_connections")
    yield
    admin.execute("DELETE FROM service_connections")
    store.apply({})


def owner_of_installation(admin: psycopg.Connection, tenant: Tenant) -> None:
    admin.execute(
        "UPDATE organizations SET created_at = (SELECT min(created_at) FROM organizations)"
        " - interval '1 second' WHERE id = %s",
        [tenant.org_id],
    )


async def test_the_owner_saves_a_key_and_it_is_used_and_kept_secret(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    owner_of_installation(admin, tenant)
    await sign_in(client, tenant.email)
    saved = await client.put(f"{URL}/claude", json={"values": {"anthropic_api_key": KEY}})
    assert saved.status_code == 200, saved.text
    assert saved.json() == {"checked": "accepted"}
    assert get_settings().llm_provider == "anthropic"
    assert get_llm().is_mock is False

    seen = await client.get(URL)
    assert KEY not in seen.text
    [claude] = [s for s in seen.json()["services"] if s["service"] == "claude"]
    assert claude["source"] == "app" and claude["fields"][0]["shown"] == "WXYZ"
    [sealed] = admin.execute("SELECT sealed FROM service_connections").fetchone()
    assert KEY not in sealed
    logged = admin.execute(
        "SELECT after_data FROM audit_logs WHERE org_id = %s AND action = 'connection.saved'",
        [tenant.org_id],
    ).fetchall()
    assert logged == [({"service": "claude"},)]

    assert (await client.delete(f"{URL}/claude")).status_code == 204
    assert get_settings().llm_provider == "mock" and get_llm().is_mock


async def test_a_wrong_or_missing_key_is_not_saved(
    client: httpx.AsyncClient, tenant: Tenant, admin: psycopg.Connection
) -> None:
    owner_of_installation(admin, tenant)
    await sign_in(client, tenant.email)
    for values, code in (
        ({"anthropic_api_key": "wrong-key-123456"}, "key_rejected"),
        ({"anthropic_api_key": "two words"}, "value_not_usable"),
    ):
        answer = await client.put(f"{URL}/claude", json={"values": values})
        assert (answer.status_code, answer.json()["detail"]) == (422, code)
    answer = await client.put(f"{URL}/meta", json={"values": {"meta_app_id": "123"}})
    assert answer.json()["detail"] == "field_missing"
    assert admin.execute("SELECT count(*) FROM service_connections").fetchone() == (0,)


async def test_only_the_owner_of_this_installation_may_change_keys(
    client: httpx.AsyncClient, tenant: Tenant, other_tenant: Tenant, admin: psycopg.Connection
) -> None:
    owner_of_installation(admin, tenant)
    admin_user = add_member(admin, tenant.org_id, "admin")
    for email in (other_tenant.email, admin_user.email):
        await sign_in(client, email)
        body = {"values": {"anthropic_api_key": KEY}}
        assert (await client.put(f"{URL}/claude", json=body)).status_code == 403
        assert (await client.delete(f"{URL}/claude")).status_code == 403
        seen = (await client.get(URL)).json()
        assert seen["can_edit"] is False
        assert all(s["fields"] == [] for s in seen["services"])


async def test_a_refusal_from_the_service_is_told_apart_from_no_answer() -> None:
    def answer(status: int):  # type: ignore[no-untyped-def]
        import httpx2

        return httpx2.AsyncClient(transport=httpx2.MockTransport(lambda _: httpx2.Response(status)))

    values = {"anthropic_api_key": KEY}
    for status, expected in ((200, "accepted"), (401, "rejected"), (500, "not_checked")):
        async with answer(status) as http:
            assert await check("claude", values, http) == expected


async def test_files_made_before_the_bucket_are_still_found(tmp_path: Path) -> None:
    class Empty:
        def __init__(self) -> None:
            self.sent: list[str] = []

        def get_object(self, **_: object) -> None:
            raise KeyError("NoSuchKey")

        def head_object(self, **_: object) -> None:
            raise KeyError("NoSuchKey")

        def put_object(self, Key: str, **_: object) -> None:  # noqa: N803
            self.sent.append(Key)

        def generate_presigned_url(self, *_: object, **__: object) -> str:
            return "https://example.invalid/x"

    bucket = Empty()
    storage = S3Storage(client=bucket)
    old = Path(get_settings().media_dir) / "old" / "a.png"
    old.parent.mkdir(parents=True, exist_ok=True)
    old.write_bytes(b"picture")
    assert await storage.get("old/a.png") == b"picture"
    await storage.public_url("old/a.png", 60)
    assert bucket.sent == ["old/a.png"]
    with pytest.raises(KeyError):
        await storage.get("never/made.png")
