"""Admin role guard (PLAN §3.2, ROLE-01/ROLE-02).

ADMIN_ENDPOINTS lists every admin endpoint: create, update, delete and add-seats. Each body is
one the endpoint would accept from an admin, so a refusal can only come from the guard, never
from input validation. "{id}" is the id of an event that exists.
"""

from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.support import VALID_EVENT, auth_header, event_rows, login, register

EVENT_DETAILS = {field: value for field, value in VALID_EVENT.items() if field != "seats_available"}

ADMIN_ENDPOINTS = [
    pytest.param("POST", "/api/events", VALID_EVENT, id="create-event"),
    pytest.param("PUT", "/api/events/{id}", EVENT_DETAILS, id="update-event"),
    pytest.param("DELETE", "/api/events/{id}", None, id="delete-event"),
    pytest.param("POST", "/api/events/{id}/add-seats", {"seats": 5}, id="add-seats"),
]


@pytest.fixture
def existing_event(make_event: Callable[..., dict]) -> dict:
    """An event for the {id} endpoints, with a code that VALID_EVENT does not clash with."""
    return make_event(code="KEEP-1")


@pytest.mark.parametrize(("method", "path", "body"), ADMIN_ENDPOINTS)
def test_admin_endpoints_without_a_token_answer_401(
    app: FastAPI,
    client: TestClient,
    existing_event: dict,
    method: str,
    path: str,
    body: dict | None,
) -> None:
    """ROLE-02: authentication is checked before the role, so no token means 401, not 403."""
    before = event_rows(app)

    response = client.request(method, path.format(id=existing_event["id"]), json=body)

    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert event_rows(app) == before


@pytest.mark.parametrize(("method", "path", "body"), ADMIN_ENDPOINTS)
def test_admin_endpoints_refuse_a_normal_user_with_403(
    app: FastAPI,
    client: TestClient,
    existing_event: dict,
    method: str,
    path: str,
    body: dict | None,
) -> None:
    """ROLE-01: a logged-in normal user gets 403 ADMIN_REQUIRED, and nothing changes."""
    register(client)
    token = login(client)
    before = event_rows(app)

    response = client.request(
        method, path.format(id=existing_event["id"]), json=body, headers=auth_header(token)
    )

    assert response.status_code == 403
    assert response.json() == {
        "code": "ADMIN_REQUIRED",
        "detail": "Only administrators can do this.",
    }
    assert event_rows(app) == before
