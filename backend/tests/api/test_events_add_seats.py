"""Add seats: POST /api/events/{id}/add-seats (PLAN §3.8, SEAT)."""

from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.support import EVENTS_URL, auth_header, seats_available


def add_seats(client: TestClient, token: str, event_id: int, body: object) -> Response:
    """POST ``body`` to the event's add-seats endpoint as the holder of ``token``."""
    return client.post(f"{EVENTS_URL}/{event_id}/add-seats", json=body, headers=auth_header(token))


def test_an_admin_adds_seats_to_an_event(
    app: FastAPI, client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """SEAT-01: 200 with the updated event; seats_available grows by exactly n."""
    event = make_event(seats_available=10)

    response = add_seats(client, admin_token, event["id"], {"seats": 5})

    assert response.status_code == 200, response.text
    assert response.json() == {**event, "seats_available": 15}
    assert seats_available(app, event["id"]) == 15


def test_adding_seats_to_an_unknown_event_answers_404(client: TestClient, admin_token: str) -> None:
    """SEAT-03: no event has this id."""
    response = add_seats(client, admin_token, 999, {"seats": 5})

    assert (response.status_code, response.json()["code"]) == (404, "EVENT_NOT_FOUND")
