"""Registration: POST /api/auth/register (PLAN §3.1)."""

from fastapi.testclient import TestClient

REGISTER_URL = "/api/auth/register"
VALID_USER = {"name": "Alice Smith", "email": "alice@example.com", "password": "correct-horse-42"}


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
