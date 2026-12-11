"""Helpers shared by the tests.

Requests go through the public HTTP API; ``user_rows`` reads the database directly so tests can
check side-effects the API does not expose (such as the stored password hash).
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

ALICE = {"name": "Alice Smith", "email": "alice@example.com", "password": "correct-horse-42"}
# The account the seed command provisions in tests (ADMIN_EMAIL / ADMIN_PASSWORD).
ADMIN = {"name": "Admin", "email": "admin@example.com", "password": "admin-password-42"}


def register(client: TestClient, user: dict = ALICE) -> dict:
    """Register ``user`` and return the created user's public fields."""
    response = client.post("/api/auth/register", json=user)
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, user: dict = ALICE) -> str:
    """Log ``user`` in and return the access token."""
    response = client.post(
        "/api/auth/login", json={"email": user["email"], "password": user["password"]}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_header(token: str) -> dict[str, str]:
    """The Authorization header carrying ``token`` as a bearer token."""
    return {"Authorization": f"Bearer {token}"}


def user_rows(app: FastAPI) -> list[tuple[str, str, str]]:
    """Every user as (email, role, password_hash), in id order, read straight from the database."""
    with app.state.session_factory() as session:
        return [
            tuple(row)
            for row in session.execute(
                text("SELECT email, role, password_hash FROM users ORDER BY id")
            )
        ]
