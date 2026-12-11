"""Registration: POST /api/auth/register (PLAN §3.1)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import text

REGISTER_URL = "/api/auth/register"
VALID_USER = {"name": "Alice Smith", "email": "alice@example.com", "password": "correct-horse-42"}


def count_users(app: FastAPI) -> int:
    """Number of rows in the users table, read straight from the database."""
    with app.state.session_factory() as session:
        return session.execute(text("SELECT COUNT(*) FROM users")).scalar_one()


def test_register_returns_201_with_only_the_public_user_fields(client: TestClient) -> None:
    """AUTH-01: a valid registration creates a normal user and never echoes the password."""
    response = client.post(REGISTER_URL, json=VALID_USER)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "name", "email", "role"}
    assert isinstance(body["id"], int)
    assert body["name"] == "Alice Smith"
    assert body["email"] == "alice@example.com"
    assert body["role"] == "user"


def test_password_is_stored_only_as_a_salted_argon2_hash(app: FastAPI, client: TestClient) -> None:
    """AUTH-05: the stored row never contains the plain password, only a verifiable hash."""
    client.post(REGISTER_URL, json=VALID_USER)

    with app.state.session_factory() as session:
        row = (
            session.execute(
                text("SELECT * FROM users WHERE email = :email"), {"email": VALID_USER["email"]}
            )
            .mappings()
            .one()
        )
    stored = dict(row)

    assert VALID_USER["password"] not in stored.values()
    password_hash = stored.get("password_hash") or ""
    assert password_hash.startswith("$argon2")
    assert PasswordHash.recommended().verify(VALID_USER["password"], password_hash)


def test_registering_an_existing_email_is_rejected_with_409(
    app: FastAPI, client: TestClient
) -> None:
    """AUTH-02: an email can only be registered once; no second user is created."""
    client.post(REGISTER_URL, json=VALID_USER)

    response = client.post(REGISTER_URL, json={**VALID_USER, "name": "Someone Else"})

    assert response.status_code == 409
    assert response.json()["code"] == "EMAIL_TAKEN"
    assert count_users(app) == 1
