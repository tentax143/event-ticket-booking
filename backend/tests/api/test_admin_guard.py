"""Admin role guard (PLAN §3.2, ROLE-01/ROLE-02).

ADMIN_ENDPOINTS grows as admin endpoints are built: PUT and DELETE /api/events/{id} (Slice 7),
POST /api/events/{id}/add-seats (Slice 9). Each body is one the endpoint would accept from an
admin, so a refusal can only come from the guard, never from input validation.
"""

import pytest
from fastapi.testclient import TestClient

from tests.support import auth_header, login, register

# A valid event for POST /api/events (EVT-01, Slice 4).
VALID_EVENT = {
    "code": "ROCK-2027",
    "name": "Rock Night",
    "venue": "City Arena",
    "category": "concert",
    "starts_at": "2027-03-15T19:30:00+05:30",
    "ticket_price_paise": 150000,
    "seats_available": 100,
}

ADMIN_ENDPOINTS = [
    pytest.param("POST", "/api/events", VALID_EVENT, id="create-event"),
]


@pytest.mark.parametrize(("method", "path", "body"), ADMIN_ENDPOINTS)
def test_admin_endpoints_without_a_token_answer_401(
    client: TestClient, method: str, path: str, body: dict
) -> None:
    """ROLE-02: authentication is checked before the role, so no token means 401, not 403."""
    response = client.request(method, path, json=body)

    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(("method", "path", "body"), ADMIN_ENDPOINTS)
def test_admin_endpoints_refuse_a_normal_user_with_403(
    client: TestClient, method: str, path: str, body: dict
) -> None:
    """ROLE-01: a logged-in normal user gets 403 ADMIN_REQUIRED.

    "Nothing changes" is asserted per endpoint once it changes something: from Slice 4, no event
    may be created.
    """
    register(client)
    token = login(client)

    response = client.request(method, path, json=body, headers=auth_header(token))

    assert response.status_code == 403
    assert response.json() == {
        "code": "ADMIN_REQUIRED",
        "detail": "Only administrators can do this.",
    }
