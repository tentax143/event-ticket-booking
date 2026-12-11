"""Registration: POST /api/auth/register (PLAN §3.1)."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.security import default_password_hasher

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
    assert default_password_hasher().verify(VALID_USER["password"], password_hash)


def test_registering_an_existing_email_is_rejected_with_409(
    app: FastAPI, client: TestClient
) -> None:
    """AUTH-02: an email can only be registered once; no second user is created."""
    client.post(REGISTER_URL, json=VALID_USER)

    response = client.post(REGISTER_URL, json={**VALID_USER, "name": "Someone Else"})

    assert response.status_code == 409
    assert response.json()["code"] == "EMAIL_TAKEN"
    assert count_users(app) == 1


def test_email_is_trimmed_and_lower_cased_so_case_variants_count_as_duplicates(
    app: FastAPI, client: TestClient
) -> None:
    """AUTH-02: the whole address is normalised before storing and comparing."""
    first = client.post(REGISTER_URL, json={**VALID_USER, "email": "  Alice@Example.COM "})
    second = client.post(REGISTER_URL, json={**VALID_USER, "email": "alice@example.com"})

    assert first.status_code == 201
    assert first.json()["email"] == "alice@example.com"
    assert second.status_code == 409
    assert second.json()["code"] == "EMAIL_TAKEN"
    assert count_users(app) == 1


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        pytest.param({"name": "   "}, "name", id="blank-name"),
        pytest.param({"name": "x" * 101}, "name", id="name-over-100-chars"),
        pytest.param({"email": "not-an-email"}, "email", id="invalid-email"),
        pytest.param({"password": "short-7"}, "password", id="password-under-8-chars"),
        pytest.param({"password": "p" * 129}, "password", id="password-over-128-chars"),
    ],
)
def test_invalid_registration_fields_are_rejected_with_400(
    app: FastAPI, client: TestClient, overrides: dict, field: str
) -> None:
    """AUTH-03: an invalid field answers 400 VALIDATION_ERROR naming it; no user is created."""
    response = client.post(REGISTER_URL, json={**VALID_USER, **overrides})

    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert field in [error["field"] for error in response.json()["errors"]]
    assert count_users(app) == 0


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"name": "x" * 100}, id="name-of-100-chars"),
        pytest.param({"password": "p" * 8}, id="password-of-8-chars"),
        pytest.param({"password": "p" * 128}, id="password-of-128-chars"),
    ],
)
def test_registration_fields_at_their_limits_are_accepted(
    client: TestClient, overrides: dict
) -> None:
    """AUTH-03: the limits are inclusive."""
    response = client.post(REGISTER_URL, json={**VALID_USER, **overrides})

    assert response.status_code == 201


@pytest.mark.parametrize(
    "privileged_field",
    [pytest.param({"role": "admin"}, id="role"), pytest.param({"is_admin": True}, id="is_admin")],
)
def test_registration_cannot_create_an_admin(
    app: FastAPI, client: TestClient, privileged_field: dict
) -> None:
    """AUTH-04: unknown fields such as role/is_admin are rejected outright; no user is created."""
    response = client.post(REGISTER_URL, json={**VALID_USER, **privileged_field})

    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert count_users(app) == 0
