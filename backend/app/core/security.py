"""Password hashing and signed access tokens: the formats, not the business rules."""

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

# The only algorithm accepted when decoding, so a token cannot choose a weaker one.
JWT_ALGORITHM = "HS256"

# Raised by read_access_token for a malformed, wrongly-signed or expired token. Re-exported so
# callers can catch it without importing the JWT library themselves.
InvalidTokenError = jwt.InvalidTokenError


def default_password_hasher() -> PasswordHash:
    """Argon2id with pwdlib's recommended parameters (AUTH-05: only salted hashes are stored).

    Every hash records its own salt and cost parameters, so hashes made with other settings (such
    as the cheap ones the tests inject) still verify.
    """
    return PasswordHash.recommended()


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
