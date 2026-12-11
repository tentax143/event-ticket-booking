"""Current user: GET /api/auth/me (PLAN §3.1)."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from tests.support import auth_header, login, register

ME_URL = "/api/auth/me"


def test_me_returns_the_user_the_token_was_issued_to(client: TestClient) -> None:
    """AUTH-12: a valid bearer token identifies its user (the SPA restores sessions with it)."""
    alice = register(client)
    token = login(client)

    response = client.get(ME_URL, headers=auth_header(token))

    assert response.status_code == 200
    assert response.json() == alice


def _signed(secret: str, user_id: int, expires_in: timedelta) -> str:
    """An HS256 token for ``user_id`` signed with ``secret``, expiring ``expires_in`` from now."""
    claims = {"sub": str(user_id), "exp": datetime.now(UTC) + expires_in}
    return jwt.encode(claims, secret, algorithm="HS256")


@pytest.mark.parametrize(
    "make_headers",
    [
        pytest.param(lambda settings, user_id: {}, id="missing"),
        pytest.param(lambda settings, user_id: auth_header("not-a-jwt"), id="malformed"),
        pytest.param(
            lambda settings, user_id: auth_header(
                _signed("another-secret-that-is-32-chars-long", user_id, timedelta(minutes=5))
            ),
            id="wrongly-signed",
        ),
        pytest.param(
            lambda settings, user_id: auth_header(
                _signed(settings.jwt_secret, user_id, timedelta(minutes=-1))
            ),
            id="expired",
        ),
    ],
)
def test_a_protected_endpoint_rejects_a_missing_or_invalid_token_with_401(
    client: TestClient, settings: Settings, make_headers: Callable[[Settings, int], dict]
) -> None:
    """AUTH-09: every token failure gets the same 401 envelope and a Bearer challenge."""
    alice = register(client)

    response = client.get(ME_URL, headers=make_headers(settings, alice["id"]))

    assert response.status_code == 401
    assert response.json() == {
        "code": "NOT_AUTHENTICATED",
        "detail": "Missing or invalid access token.",
    }
    assert response.headers["WWW-Authenticate"] == "Bearer"
