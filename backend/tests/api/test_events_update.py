"""Update event: PUT /api/events/{id} (PLAN §3.6, UPD)."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.support import EVENTS_URL, NOW, auth_header, event_rows, iso, list_events

# Every editable field, each different from VALID_EVENT's. starts_at is 13:00 UTC.
UPDATE = {
    "code": "JAZZ-2027",
    "name": "Jazz Night",
    "venue": "Blue Hall",
    "category": "theatre",
    "starts_at": "2027-04-01T18:30:00+05:30",
    "ticket_price_paise": 99_900,
}


def put_event(client: TestClient, token: str, event_id: int, **changes: object) -> Response:
    """PUT UPDATE with ``changes`` applied (a value of None removes the field)."""
    body = {**UPDATE, **changes}
    body = {field: value for field, value in body.items() if value is not None}
    return client.put(f"{EVENTS_URL}/{event_id}", json=body, headers=auth_header(token))


def test_an_admin_replaces_the_editable_fields(
    client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """UPD-01: 200 with the updated event, which is stored; seats_available is kept."""
    event = make_event(seats_available=42)
    expected = {
        **UPDATE,
        "id": event["id"],
        "starts_at": "2027-04-01T13:00:00Z",
        "seats_available": 42,
    }

    response = put_event(client, admin_token, event["id"])

    assert response.status_code == 200
    assert response.json() == expected
    assert list_events(client, admin_token) == [expected]


def test_seats_cannot_be_set_through_put(
    client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """UPD-01 + PLAN §8.5: the update body has no seats_available, so sending it is a 400.

    Seats change only through bookings, cancellations and add-seats.
    """
    event = make_event()

    response = put_event(client, admin_token, event["id"], seats_available=500)

    assert response.status_code == 400
    assert "seats_available" in [error["field"] for error in response.json()["errors"]]
    assert list_events(client, admin_token) == [event]


def test_updating_an_unknown_event_answers_404(client: TestClient, admin_token: str) -> None:
    """UPD-05: no event has this id."""
    response = put_event(client, admin_token, 999)

    assert response.status_code == 404
    assert response.json() == {"code": "EVENT_NOT_FOUND", "detail": "No event has this id."}


def test_taking_another_events_code_answers_409_and_changes_nothing(
    app: FastAPI, client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """UPD-02: codes stay unique, compared case-insensitively."""
    make_event(code="ROCK-1")
    other = make_event(code="JAZZ-1")
    before = event_rows(app)

    response = put_event(client, admin_token, other["id"], code="rock-1")

    assert response.status_code == 409
    assert response.json()["code"] == "EVENT_CODE_TAKEN"
    assert event_rows(app) == before


@pytest.mark.parametrize("code", ["ROCK-1", "rock-1", "  Rock-1 "])
def test_an_event_can_keep_its_own_code(
    client: TestClient, admin_token: str, make_event: Callable[..., dict], code: str
) -> None:
    """UPD-03: saving with its own code, as stored or in another case, is not a conflict."""
    event = make_event(code="ROCK-1")

    response = put_event(client, admin_token, event["id"], code=code, name="Rock Night II")

    assert response.status_code == 200
    assert (response.json()["code"], response.json()["name"]) == ("ROCK-1", "Rock Night II")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("starts_at", iso(NOW), id="starts-exactly-now"),
        pytest.param("starts_at", iso(NOW - timedelta(days=1)), id="starts-in-the-past"),
        pytest.param("starts_at", "2032-01-01T12:00:01Z", id="more-than-5-years-ahead"),
        pytest.param("starts_at", "2027-04-01T18:30:00", id="no-offset"),
        pytest.param("code", "ab", id="code-too-short"),
        pytest.param("name", "   ", id="blank-name"),
        pytest.param("venue", "x" * 201, id="venue-too-long"),
        pytest.param("category", "jazz", id="unknown-category"),
        pytest.param("ticket_price_paise", 10_000_001, id="price-above-max"),
        pytest.param("ticket_price_paise", "2", id="price-as-text"),
    ],
)
def test_an_invalid_update_answers_400_and_changes_nothing(
    app: FastAPI,
    client: TestClient,
    admin_token: str,
    make_event: Callable[..., dict],
    field: str,
    value: object,
) -> None:
    """UPD-04: the create rules (EVT-02, EVT-03) apply to updates too (NOW: 2027-01-01 12:00Z)."""
    event = make_event()
    before = event_rows(app)

    response = put_event(client, admin_token, event["id"], **{field: value})

    assert response.status_code == 400, response.text
    assert field in [error["field"] for error in response.json()["errors"]]
    assert event_rows(app) == before
