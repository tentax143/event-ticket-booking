"""Helpers shared by the API tests: they only use the public HTTP API."""

from fastapi.testclient import TestClient

ALICE = {"name": "Alice Smith", "email": "alice@example.com", "password": "correct-horse-42"}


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
