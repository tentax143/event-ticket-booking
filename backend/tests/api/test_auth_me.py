"""Current user: GET /api/auth/me (PLAN §3.1)."""

from fastapi.testclient import TestClient

from tests.support import auth_header, login, register

ME_URL = "/api/auth/me"


def test_me_returns_the_user_the_token_was_issued_to(client: TestClient) -> None:
    """AUTH-12: a valid bearer token identifies its user (the SPA restores sessions with it)."""
    alice = register(client)
    token = login(client)

    response = client.get(ME_URL, headers=auth_header(token))

    assert response.status_code == 200
    assert response.json() == alice
