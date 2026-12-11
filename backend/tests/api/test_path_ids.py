"""Path ids (PLAN §3.0 limits): 1 to 2 147 483 647, the range of the INTEGER id columns.

Anything else is a 400 naming the id, so it can never reach the database (where 2**63 was a 500).
"""

import pytest
from fastapi.testclient import TestClient

from tests.support import EVENTS_URL, VALID_EVENT, auth_header

MAX_ID = 2_147_483_647
EVENT_DETAILS = {field: value for field, value in VALID_EVENT.items() if field != "seats_available"}

# (method, path suffix, body): every endpoint with an event id in its path.
EVENT_ID_ENDPOINTS = [
    pytest.param("PUT", "", EVENT_DETAILS, id="update-event"),
    pytest.param("DELETE", "", None, id="delete-event"),
    pytest.param("POST", "/book", {"tickets": 1}, id="book"),
    pytest.param("POST", "/add-seats", {"seats": 1}, id="add-seats"),
]


@pytest.mark.parametrize(("method", "suffix", "body"), EVENT_ID_ENDPOINTS)
@pytest.mark.parametrize(
    "event_id",
    [
        pytest.param("0", id="zero"),
        pytest.param("-1", id="negative"),
        pytest.param(str(MAX_ID + 1), id="max+1"),
        pytest.param(str(2**63), id="beyond-bigint"),
        pytest.param("abc", id="not-a-number"),
        pytest.param("1.5", id="fraction"),
    ],
)
def test_an_event_id_outside_the_range_answers_400(
    client: TestClient,
    admin_token: str,
    method: str,
    suffix: str,
    body: dict | None,
    event_id: str,
) -> None:
    """§3.0 / §5.5: an id that cannot exist is invalid input, not a missing event."""
    response = client.request(
        method, f"{EVENTS_URL}/{event_id}{suffix}", json=body, headers=auth_header(admin_token)
    )

    assert response.status_code == 400, response.text
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert "event_id" in [error["field"] for error in response.json()["errors"]]


@pytest.mark.parametrize(("method", "suffix", "body"), EVENT_ID_ENDPOINTS)
@pytest.mark.parametrize("event_id", [pytest.param(1, id="one"), pytest.param(MAX_ID, id="max")])
def test_an_event_id_inside_the_range_is_looked_up(
    client: TestClient,
    admin_token: str,
    method: str,
    suffix: str,
    body: dict | None,
    event_id: int,
) -> None:
    """Both ends of the range are valid ids; with no such event the answer is 404."""
    response = client.request(
        method, f"{EVENTS_URL}/{event_id}{suffix}", json=body, headers=auth_header(admin_token)
    )

    assert (response.status_code, response.json()["code"]) == (404, "EVENT_NOT_FOUND")
