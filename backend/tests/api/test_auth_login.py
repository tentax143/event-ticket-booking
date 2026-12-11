"""Login: POST /api/auth/login (PLAN §3.1)."""

from fastapi.testclient import TestClient

from tests.support import ALICE, register

LOGIN_URL = "/api/auth/login"


def test_login_with_correct_credentials_returns_a_bearer_token_and_the_user(
    client: TestClient,
) -> None:
    """AUTH-06: valid credentials give an access token plus the user's public fields."""
    alice = register(client)

    response = client.post(LOGIN_URL, json={"email": ALICE["email"], "password": ALICE["password"]})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type", "user"}
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)
    assert body["access_token"]
    assert body["user"] == alice
