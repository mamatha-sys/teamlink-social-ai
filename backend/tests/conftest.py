"""Tests run against a real PostgreSQL 18 and Redis, because the rules under test live there."""

import base64
import os
import secrets
import tempfile
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from uuid import UUID, uuid4

import psycopg
import pytest

os.environ["DB_HOST"] = os.environ.get("TEST_DB_HOST", "localhost")
os.environ["DB_PORT"] = os.environ.get("TEST_DB_PORT", "55432")
os.environ["DB_NAME"] = "teamlink_test"
os.environ["DB_ADMIN_USER"] = "postgres"
os.environ["DB_ADMIN_PASSWORD"] = os.environ.get("TEST_DB_PASSWORD", "test")
os.environ["DB_APP_PASSWORD"] = "app-test-password"
os.environ["DB_PUBLISHER_PASSWORD"] = "publisher-test-password"
os.environ["TOKEN_KEY"] = base64.b64encode(secrets.token_bytes(32)).decode()
os.environ["REDIS_URL"] = os.environ.get("TEST_REDIS_URL", "redis://localhost:56379/15")
os.environ["JWT_SECRET"] = secrets.token_urlsafe(48)
os.environ["LLM_PROVIDER"] = "mock"
os.environ["MEDIA_DIR"] = tempfile.mkdtemp(prefix="teamlink-test-media-")
os.environ["ANTHROPIC_API_KEY"] = "test-key"

import httpx  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.db import get_engine  # noqa: E402
from app.core.redis import get_redis  # noqa: E402
from app.identity.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.publishing.engine import get_publisher_engine  # noqa: E402
from app.setup_db import ensure_roles  # noqa: E402

PASSWORD = "correct horse battery"
PASSWORD_HASH = hash_password(PASSWORD)


def dsn(database: str = "teamlink_test") -> str:
    url = get_settings().admin_database_url.set(drivername="postgresql", database=database)
    return url.render_as_string(hide_password=False)


@pytest.fixture(scope="session", autouse=True)
def database() -> None:
    with psycopg.connect(dsn("postgres"), autocommit=True) as conn:
        conn.execute("DROP DATABASE IF EXISTS teamlink_test WITH (FORCE)")
        conn.execute("CREATE DATABASE teamlink_test")
    ensure_roles()
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(scope="session", autouse=True)
async def connections() -> AsyncIterator[None]:
    yield
    await get_engine().dispose()
    await get_publisher_engine().dispose()
    await get_redis().aclose()


@pytest.fixture(autouse=True)
async def clean_redis() -> None:
    await get_redis().flushdb()


@pytest.fixture
def admin() -> Iterator[psycopg.Connection]:
    """Bypasses row-level security. For arranging data and checking results only."""
    with psycopg.connect(dsn(), autocommit=True) as conn:
        yield conn


@dataclass(frozen=True)
class Tenant:
    org_id: UUID
    user_id: UUID
    email: str


def add_member(admin: psycopg.Connection, org_id: UUID, role: str) -> Tenant:
    email = f"{role}-{uuid4().hex[:10]}@example.com"
    user_id = admin.execute(
        "INSERT INTO users (email, full_name, password_hash) VALUES (%s, %s, %s) RETURNING id",
        [email, role.title(), PASSWORD_HASH],
    ).fetchone()[0]
    admin.execute(
        "INSERT INTO memberships (org_id, user_id, role_id, status)"
        " SELECT %s, %s, id, 'active' FROM roles WHERE key = %s AND org_id IS NULL",
        [org_id, user_id, role],
    )
    return Tenant(org_id, user_id, email)


def make_tenant(admin: psycopg.Connection) -> Tenant:
    slug = f"org-{uuid4().hex[:10]}"
    org_id = admin.execute(
        "INSERT INTO organizations (name, slug) VALUES (%s, %s) RETURNING id", [slug, slug]
    ).fetchone()[0]
    return add_member(admin, org_id, "owner")


@pytest.fixture
def tenant(admin: psycopg.Connection) -> Tenant:
    return make_tenant(admin)


@pytest.fixture
def other_tenant(admin: psycopg.Connection) -> Tenant:
    return make_tenant(admin)


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as c:
        yield c


async def sign_in(client: httpx.AsyncClient, email: str, password: str = PASSWORD) -> None:
    r = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 204, r.text
    client.headers["X-CSRF-Token"] = client.cookies["tl_csrf"]
