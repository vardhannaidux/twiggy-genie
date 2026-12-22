"""Password hashing and access tokens."""

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_hasher = PasswordHasher()
# Checked when an email is unknown, so both failures take about the same time and
# response speed does not reveal which emails have accounts.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def password_matches(password: str, password_hash: str | None) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except VerifyMismatchError:
        return False


def new_token() -> str:
    return "twg_" + secrets.token_urlsafe(32)


def hash_token(token: str) -> bytes:
    # Plain SHA-256 is enough: tokens are 256 random bits, so they cannot be
    # guessed the way passwords can.
    return hashlib.sha256(token.encode()).digest()
