"""Password hashing and signed access tokens: the formats, not the business rules."""

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

# Argon2id with pwdlib's recommended parameters; each hash carries its own random salt.
_password_hasher = PasswordHash.recommended()

# The only algorithm accepted when decoding, so a token cannot choose a weaker one.
JWT_ALGORITHM = "HS256"

# Raised by read_access_token for a malformed, wrongly-signed or expired token. Re-exported so
# callers can catch it without importing the JWT library themselves.
InvalidTokenError = jwt.InvalidTokenError


def hash_password(password: str) -> str:
    """Return a salted Argon2 hash of ``password`` (AUTH-05: never store the plain password)."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Whether ``password`` matches the stored ``password_hash``."""
    return _password_hasher.verify(password, password_hash)


def create_access_token(user_id: int, secret: str, expires_in: timedelta) -> str:
    """A token naming ``user_id`` (as the string ``sub`` claim) that expires after ``expires_in``.

    Expiry uses real UTC time, never the domain clock (PLAN §3.0).
    """
    claims = {"sub": str(user_id), "exp": datetime.now(UTC) + expires_in}
    return jwt.encode(claims, secret, algorithm=JWT_ALGORITHM)


def read_access_token(token: str, secret: str) -> int:
    """The user id in ``token``; raises InvalidTokenError if it is not one we issued and valid."""
    claims = jwt.decode(token, secret, algorithms=[JWT_ALGORITHM])
    return int(claims["sub"])
