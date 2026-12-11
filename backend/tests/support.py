"""Helpers shared by the API tests: they only use the public HTTP API."""

from fastapi.testclient import TestClient

ALICE = {"name": "Alice Smith", "email": "alice@example.com", "password": "correct-horse-42"}


def register(client: TestClient, user: dict = ALICE) -> dict:
    """Register ``user`` and return the created user's public fields."""
    response = client.post("/api/auth/register", json=user)
    assert response.status_code == 201, response.text
    return response.json()
