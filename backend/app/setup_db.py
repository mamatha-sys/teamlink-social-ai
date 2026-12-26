"""Prepares the database: app role, migrations, and the first owner. Safe to run repeatedly."""

import os
import re

import psycopg
from alembic import command
from alembic.config import Config
from email_validator import validate_email
from psycopg import sql

from app.core.config import get_settings
from app.identity.security import MIN_PASSWORD_LENGTH, hash_password


def _connect() -> psycopg.Connection:
    url = get_settings().admin_database_url
    return psycopg.connect(url.set(drivername="postgresql").render_as_string(hide_password=False))


def ensure_roles() -> None:
    """Neither role can bypass row-level security. Only the publisher may publish."""
    settings = get_settings()
    publisher = settings.db_publisher_password.get_secret_value()
    if not publisher:
        raise SystemExit("DB_PUBLISHER_PASSWORD is empty")
    passwords = {
        "teamlink_app": settings.db_app_password.get_secret_value(),
        "teamlink_publisher": publisher,
    }
    with _connect() as conn:
        for role, password in passwords.items():
            exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [role]).fetchone()
            conn.execute(
                sql.SQL("{} ROLE {} LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD {}").format(
                    sql.SQL("ALTER" if exists else "CREATE"),
                    sql.Identifier(role),
                    sql.Literal(password),
                )
            )


def ensure_owner(*, org_name: str, email: str, full_name: str, password: str) -> bool:
    """Creates the organisation and its owner if there are no users yet."""
    with _connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('teamlink-first-owner'))")
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return False
        email = validate_email(email, check_deliverability=False).normalized.lower()
        if len(password) < MIN_PASSWORD_LENGTH:
            raise SystemExit(f"OWNER_PASSWORD needs at least {MIN_PASSWORD_LENGTH} characters")
        slug = re.sub(r"[^a-z0-9]+", "-", org_name.lower()).strip("-") or "org"
        org = conn.execute("SELECT uuidv7()").fetchone()
        assert org is not None
        org_id = org[0]
        conn.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])
        conn.execute(
            "INSERT INTO organizations (id, name, slug) VALUES (%s, %s, %s)",
            [org_id, org_name, slug],
        )
        user = conn.execute(
            "INSERT INTO users (email, full_name, password_hash) VALUES (%s, %s, %s) RETURNING id",
            [email, full_name, hash_password(password)],
        ).fetchone()
        assert user is not None
        conn.execute(
            "INSERT INTO memberships (org_id, user_id, role_id, status)"
            " SELECT %s, %s, id, 'active' FROM roles WHERE org_id IS NULL AND key = 'owner'",
            [org_id, user[0]],
        )
    return True


def main() -> None:
    ensure_roles()
    command.upgrade(Config("alembic.ini"), "head")
    created = ensure_owner(
        org_name=os.environ.get("OWNER_ORG_NAME") or "Teamlink",
        email=os.environ.get("OWNER_EMAIL", ""),
        full_name=os.environ.get("OWNER_NAME") or "Owner",
        password=os.environ.get("OWNER_PASSWORD", ""),
    )
    print("Database ready." + (" Owner account created." if created else ""))


if __name__ == "__main__":
    main()
