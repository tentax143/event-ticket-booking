"""PLAN §3.0: no request may ever return 500, whatever text arrives.

The database can only store valid UTF-8 without NUL. psycopg refuses to send a string containing
NUL (``DataError``), and neither sqlite3 nor psycopg can encode a lone surrogate such as the JSON
escape ``\\ud800``. Text that reached a query unchecked was therefore a 500. SQLite stores NUL,
so there that bug showed as accepted input instead.
"""

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.support import (
    ALICE,
    EVENTS_URL,
    auth_header,
    event_count,
    post_event,
    register,
    user_rows,
)

NUL = "\x00"


def assert_names_field(response, field: str) -> None:
    """400 VALIDATION_ERROR naming ``field``."""
    assert response.status_code == 400, response.text
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert field in [error["field"] for error in response.json()["errors"]]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("name", f"Ali{NUL}ce", id="name"),
        pytest.param("email", f"alice{NUL}@example.com", id="email"),
    ],
)
def test_registration_refuses_nul_characters(
    app: FastAPI, client: TestClient, field: str, value: str
) -> None:
    """AUTH-03: a name or email with NUL is invalid input, and no account is created."""
    response = client.post("/api/auth/register", json={**ALICE, field: value})

    assert_names_field(response, field)
    assert user_rows(app) == []


def test_logging_in_with_a_nul_in_the_email_is_bad_credentials(client: TestClient) -> None:
    """AUTH-07: no account can have such an email, so it is the usual 401, not a 500."""
    register(client)

    response = client.post(
        "/api/auth/login", json={"email": f"alice@example.com{NUL}", "password": ALICE["password"]}
    )

    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"


@pytest.mark.parametrize("field", ["name", "venue"])
def test_creating_an_event_refuses_nul_characters(
    app: FastAPI, client: TestClient, admin_token: str, field: str
) -> None:
    """EVT-03: name and venue with NUL are invalid, and no event is created."""
    assert_names_field(post_event(client, admin_token, **{field: f"Rock{NUL}Night"}), field)
    assert event_count(app) == 0


@pytest.mark.parametrize("field", ["name", "venue"])
def test_searching_refuses_nul_characters(client: TestClient, user_token: str, field: str) -> None:
    """SRCH-08: a search text with NUL (%00) is invalid input."""
    response = client.get(f"{EVENTS_URL}/search?{field}=ro%00ck", headers=auth_header(user_token))

    assert_names_field(response, field)


# JSON text may escape a lone UTF-16 surrogate, which is not a character and has no UTF-8 form.
LONE_SURROGATE = "\\ud800"


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"email": "al$@example.com", "password": ALICE["password"]}, id="email"),
        pytest.param({"email": ALICE["email"], "password": "correct-$-42"}, id="password"),
    ],
)
def test_logging_in_with_a_lone_surrogate_is_bad_credentials(
    client: TestClient, body: dict
) -> None:
    """AUTH-07: no account can have such an email or password, so it is the usual 401."""
    register(client)
    raw_json = json.dumps(body).replace("$", LONE_SURROGATE)

    response = client.post(
        "/api/auth/login", content=raw_json, headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"
