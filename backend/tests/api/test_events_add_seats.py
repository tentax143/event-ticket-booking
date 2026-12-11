"""Add seats: POST /api/events/{id}/add-seats (PLAN §3.8, SEAT)."""

from collections.abc import Callable

import pytest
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


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"seats": 0}, id="zero"),
        pytest.param({"seats": -1}, id="negative"),
        pytest.param({"seats": 2.0}, id="float"),
        pytest.param({"seats": "2"}, id="string"),
        pytest.param({"seats": True}, id="boolean"),
        pytest.param({"seats": 2.5}, id="fraction"),
        pytest.param({"seats": None}, id="null"),
        pytest.param({}, id="missing"),
        pytest.param({"seats": 100_001}, id="above-max-seats"),
        pytest.param({"seats": 2, "event_id": 1}, id="unknown-field"),
    ],
)
def test_seats_to_add_must_be_a_whole_number_from_1_to_the_seat_limit(
    app: FastAPI,
    client: TestClient,
    admin_token: str,
    make_event: Callable[..., dict],
    body: dict,
) -> None:
    """SEAT-02: a 400 for anything else (the same strictness as BK-05); seats are unchanged."""
    event = make_event(seats_available=10)

    response = add_seats(client, admin_token, event["id"], body)

    assert response.status_code == 400, response.text
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert seats_available(app, event["id"]) == 10


def test_adding_the_seat_limit_at_once_is_allowed(
    client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """SEAT-02: the bound itself, MAX_SEATS, is valid input."""
    event = make_event(seats_available=0)

    response = add_seats(client, admin_token, event["id"], {"seats": 100_000})

    assert (response.status_code, response.json()["seats_available"]) == (200, 100_000)


def test_adding_seats_makes_a_sold_out_event_bookable_again(
    client: TestClient,
    admin_token: str,
    user_token: str,
    make_event: Callable[..., dict],
) -> None:
    """SEAT-04: a sold-out event refuses a booking; after add-seats the same booking succeeds."""
    event = make_event(seats_available=0)

    def book_two() -> Response:
        return client.post(
            f"{EVENTS_URL}/{event['id']}/book", json={"tickets": 2}, headers=auth_header(user_token)
        )

    assert book_two().status_code == 409
    add_seats(client, admin_token, event["id"], {"seats": 2})
    assert book_two().status_code == 201
