"""Password hashing and verification."""

from pwdlib import PasswordHash

# Argon2id with pwdlib's recommended parameters; each hash carries its own random salt.
_password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Return a salted Argon2 hash of ``password`` (AUTH-05: never store the plain password)."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Whether ``password`` matches the stored ``password_hash``."""
    return _password_hasher.verify(password, password_hash)
