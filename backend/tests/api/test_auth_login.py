"""Login: POST /api/auth/login (PLAN §3.1)."""

import pytest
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


@pytest.mark.parametrize(
    "credentials",
    [
        pytest.param(
            {"email": ALICE["email"], "password": "wrong-password-1"}, id="wrong-password"
        ),
        pytest.param(
            {"email": "nobody@example.com", "password": ALICE["password"]}, id="unknown-email"
        ),
    ],
)
def test_login_with_bad_credentials_is_rejected_without_revealing_which_part_was_wrong(
    client: TestClient, credentials: dict
) -> None:
    """AUTH-07: a wrong password and an unknown email get the same 401 and the same message."""
    register(client)

    response = client.post(LOGIN_URL, json=credentials)

    assert response.status_code == 401
    assert response.json() == {
        "code": "INVALID_CREDENTIALS",
        "detail": "Incorrect email or password.",
    }


def test_login_email_is_trimmed_and_lower_cased_like_at_registration(client: TestClient) -> None:
    """AUTH-06: the email typed at login is normalised the same way as at registration."""
    register(client, {**ALICE, "email": "Alice@Example.com"})

    response = client.post(
        LOGIN_URL, json={"email": "  ALICE@example.COM ", "password": ALICE["password"]}
    )

    assert response.status_code == 200
    assert response.json()["user"]["email"] == "alice@example.com"
