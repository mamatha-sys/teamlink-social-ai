"""Encrypts account tokens before they are stored.

Each account has its own random key, which is itself encrypted with TOKEN_KEY. The account id is
part of the encryption, so a token copied to another account's row cannot be opened there.
"""

import base64
import hashlib
import os
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings


class CannotOpen(Exception):
    """TOKEN_KEY changed, or the stored token was altered."""


@dataclass(frozen=True)
class Tokens:
    access: str
    refresh: str | None = None
    access_expires_at: datetime | None = None

    def __repr__(self) -> str:  # never in a log or an error message
        return "Tokens(hidden)"


@dataclass(frozen=True)
class Sealed:
    access: bytes
    refresh: bytes | None
    wrapped_key: bytes
    key_id: str


def _master() -> bytes:
    return base64.b64decode(get_settings().token_key.get_secret_value())


def _key_id() -> str:
    return "env:" + hashlib.sha256(b"key id" + _master()).hexdigest()[:12]


def _lock(key: bytes, data: bytes, bound_to: str) -> bytes:
    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce, data, bound_to.encode())


def _open(key: bytes, data: bytes, bound_to: str) -> bytes:
    try:
        return AESGCM(key).decrypt(data[:12], data[12:], bound_to.encode())
    except (InvalidTag, ValueError) as exc:
        raise CannotOpen from exc


def seal(account: UUID, tokens: Tokens) -> Sealed:
    key = AESGCM.generate_key(256)
    return Sealed(
        access=_lock(key, tokens.access.encode(), f"{account}:access"),
        refresh=_lock(key, tokens.refresh.encode(), f"{account}:refresh")
        if tokens.refresh
        else None,
        wrapped_key=_lock(_master(), key, f"{account}:key"),
        key_id=_key_id(),
    )


def unseal(account: UUID, sealed: Sealed, access_expires_at: datetime | None = None) -> Tokens:
    if sealed.key_id != _key_id():
        raise CannotOpen
    key = _open(_master(), bytes(sealed.wrapped_key), f"{account}:key")
    return Tokens(
        access=_open(key, bytes(sealed.access), f"{account}:access").decode(),
        refresh=_open(key, bytes(sealed.refresh), f"{account}:refresh").decode()
        if sealed.refresh
        else None,
        access_expires_at=access_expires_at,
    )


def seal_text(purpose: str, value: str) -> str:
    """For the few minutes in which a person chooses between several accounts."""
    return base64.b64encode(_lock(_master(), value.encode(), purpose)).decode()


def unseal_text(purpose: str, value: str) -> str:
    return _open(_master(), base64.b64decode(value), purpose).decode()
