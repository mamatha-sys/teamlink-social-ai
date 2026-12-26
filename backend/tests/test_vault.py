"""Account tokens are encrypted, tied to one account, and unreadable for the web application."""

import base64
from uuid import uuid4

import pytest
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from app.core.db import transaction
from app.platforms.vault import CannotOpen, Tokens, seal, seal_text, unseal, unseal_text
from tests.conftest import Tenant


def test_round_trip_and_nothing_readable() -> None:
    account = uuid4()
    sealed = seal(account, Tokens("access-secret", "refresh-secret"))
    assert unseal(account, sealed) == Tokens("access-secret", "refresh-secret")
    stored = sealed.access + (sealed.refresh or b"") + sealed.wrapped_key
    assert b"secret" not in stored
    assert seal(account, Tokens("access-secret")).access != sealed.access


def test_a_token_cannot_be_moved_or_altered(monkeypatch: pytest.MonkeyPatch) -> None:
    account = uuid4()
    sealed = seal(account, Tokens("a", "b"))
    with pytest.raises(CannotOpen):
        unseal(uuid4(), sealed)
    broken = sealed.__class__(
        sealed.access[:-1] + bytes([sealed.access[-1] ^ 1]), None, sealed.wrapped_key, sealed.key_id
    )
    with pytest.raises(CannotOpen):
        unseal(account, broken)
    swapped = sealed.__class__(sealed.refresh or b"", None, sealed.wrapped_key, sealed.key_id)
    with pytest.raises(CannotOpen):
        unseal(account, swapped)
    other_key = SecretStr(base64.b64encode(b"k" * 32).decode())
    monkeypatch.setattr(get_settings(), "token_key", other_key)
    with pytest.raises(CannotOpen):
        unseal(account, sealed)


def test_tokens_do_not_show_in_logs() -> None:
    assert "secret" not in repr(Tokens("secret", "secret"))
    with pytest.raises(CannotOpen):
        unseal_text("someone else", seal_text("me", "secret"))


async def test_the_web_application_cannot_read_stored_tokens(tenant: Tenant) -> None:
    for column in ("access_token_ciphertext", "refresh_token_ciphertext", "wrapped_dek", "*"):
        with pytest.raises(DBAPIError, match="permission denied"):
            async with transaction(org_id=tenant.org_id) as c:
                await c.execute(text(f"SELECT {column} FROM oauth_connections"))
