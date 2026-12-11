"""Book tickets: POST /api/events/{id}/book (PLAN §3.7, BK)."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select

from app.models import Booking
from tests.support import (
    EVENTS_URL,
    FixedClock,
    auth_header,
    booking_count,
    iso,
    list_events,
    seats_available,
)


def book(client: TestClient, token: str, event_id: int, tickets: object = 2) -> Response:
    """POST a booking of ``tickets`` for the event as the holder of ``token``."""
    return client.post(
        f"{EVENTS_URL}/{event_id}/book", json={"tickets": tickets}, headers=auth_header(token)
    )


def stored_bookings(app: FastAPI) -> list[dict]:
    """Every booking row as a dict of its columns, in id order, read through the ORM."""
    columns = [column.name for column in Booking.__table__.columns]
    with app.state.session_factory() as session:
        return [
            {column: getattr(booking, column) for column in columns}
            for booking in session.scalars(select(Booking).order_by(Booking.id))
        ]


def test_booking_creates_a_confirmed_booking_and_takes_the_seats(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    clock: FixedClock,
    make_event: Callable[..., dict],
) -> None:
    """BK-01 + BK-09: 201 with the booking record; seats_available drops by exactly n.

    The price is the event's at booking time, the total is price x tickets, the user is the
    caller, and booked_at is the injected clock's now, never the client's, in UTC with Z.
    """
    event = make_event(seats_available=10, ticket_price_paise=150_000)
    alice_id = client.get("/api/auth/me", headers=auth_header(user_token)).json()["id"]
    clock.advance(timedelta(minutes=5))

    response = book(client, user_token, event["id"], tickets=3)

    assert response.status_code == 201, response.text
    body = response.json()
    assert isinstance(body["id"], int)
    assert body == {
        "id": body["id"],
        "event_id": event["id"],
        "user_id": alice_id,
        "tickets": 3,
        "unit_price_paise": 150_000,
        "total_price_paise": 450_000,
        "status": "confirmed",
        "booked_at": "2027-01-01T12:05:00Z",
        "event": {
            field: event[field]
            for field in ("id", "code", "name", "venue", "category", "starts_at")
        },
    }
    assert [e["seats_available"] for e in list_events(client, user_token)] == [7]
    stored = stored_bookings(app)
    assert len(stored) == 1
    assert stored[0] | {"booked_at": iso(stored[0]["booked_at"])} == {
        key: value for key, value in body.items() if key != "event"
    }


def assert_insufficient_seats(response: Response) -> None:
    """409 INSUFFICIENT_SEATS."""
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "INSUFFICIENT_SEATS"


def test_booking_every_seat_sells_out_the_event(
    app: FastAPI, client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """BK-02: n equal to the seats left is allowed and leaves 0; any later booking is a 409."""
    event = make_event(seats_available=5)

    assert book(client, user_token, event["id"], tickets=5).status_code == 201
    assert seats_available(app, event["id"]) == 0

    assert_insufficient_seats(book(client, user_token, event["id"], tickets=1))
    assert seats_available(app, event["id"]) == 0
    assert booking_count(app) == 1


def test_booking_one_seat_more_than_is_left_changes_nothing(
    app: FastAPI, client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """BK-03: n = seats left + 1 is a 409; seats are unchanged and no booking is stored."""
    event = make_event(seats_available=5)

    assert_insufficient_seats(book(client, user_token, event["id"], tickets=6))
    assert seats_available(app, event["id"]) == 5
    assert booking_count(app) == 0


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"tickets": 0}, id="zero"),
        pytest.param({"tickets": -1}, id="negative"),
        pytest.param({"tickets": 2.0}, id="float"),
        pytest.param({"tickets": "2"}, id="string"),
        pytest.param({"tickets": True}, id="boolean"),
        pytest.param({"tickets": 2.5}, id="fraction"),
        pytest.param({"tickets": None}, id="null"),
        pytest.param({}, id="missing"),
        pytest.param({"tickets": 100_001}, id="above-max-seats"),
        pytest.param({"tickets": 2, "user_id": 1}, id="unknown-field"),
    ],
)
def test_tickets_must_be_a_whole_number_from_1_to_the_seat_limit(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    make_event: Callable[..., dict],
    body: dict,
) -> None:
    """BK-04/05/06: a 400 for anything else; seats are unchanged and no booking is stored.

    100 001 can never succeed, as no event holds more than MAX_SEATS (100 000), so it is a 400
    rather than an INSUFFICIENT_SEATS 409. An unknown field such as user_id is refused too.
    """
    event = make_event(seats_available=100_000)

    response = client.post(
        f"{EVENTS_URL}/{event['id']}/book", json=body, headers=auth_header(user_token)
    )

    assert response.status_code == 400, response.text
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert seats_available(app, event["id"]) == 100_000
    assert booking_count(app) == 0


def test_booking_the_seat_limit_at_once_is_allowed(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """BK-06: the bound itself, MAX_SEATS tickets, is valid input."""
    event = make_event(seats_available=100_000)

    assert book(client, user_token, event["id"], tickets=100_000).status_code == 201


@pytest.mark.parametrize(
    ("seats", "elapsed"),
    [
        pytest.param(10, timedelta(hours=1), id="starting-exactly-now"),
        pytest.param(10, timedelta(hours=2), id="started-an-hour-ago"),
        pytest.param(0, timedelta(hours=2), id="started-and-sold-out"),
    ],
)
def test_a_started_event_cannot_be_booked(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    clock: FixedClock,
    make_event: Callable[..., dict],
    seats: int,
    elapsed: timedelta,
) -> None:
    """BK-07: 409 EVENT_ALREADY_STARTED from the start time on, even when also sold out."""
    event = make_event(seats_available=seats, starts_at=iso(clock.now() + timedelta(hours=1)))
    clock.advance(elapsed)

    response = book(client, user_token, event["id"], tickets=1)

    assert response.status_code == 409, response.text
    assert response.json()["code"] == "EVENT_ALREADY_STARTED"
    assert seats_available(app, event["id"]) == seats
    assert booking_count(app) == 0


def test_booking_an_unknown_or_deleted_event_answers_404(
    client: TestClient, admin_token: str, user_token: str, make_event: Callable[..., dict]
) -> None:
    """BK-08: no event has the id, whether it never existed or was deleted."""
    deleted = make_event()
    client.delete(f"{EVENTS_URL}/{deleted['id']}", headers=auth_header(admin_token))

    for event_id in (999, deleted["id"]):
        response = book(client, user_token, event_id)
        assert (response.status_code, response.json()["code"]) == (404, "EVENT_NOT_FOUND")


def test_booking_without_a_token_answers_401(
    app: FastAPI, client: TestClient, make_event: Callable[..., dict]
) -> None:
    """BK-08: booking needs a logged-in user; nothing changes."""
    event = make_event(seats_available=5)

    response = client.post(f"{EVENTS_URL}/{event['id']}/book", json={"tickets": 1})

    assert (response.status_code, response.json()["code"]) == (401, "NOT_AUTHENTICATED")
    assert seats_available(app, event["id"]) == 5
    assert booking_count(app) == 0


def test_the_price_is_captured_when_booking(
    app: FastAPI,
    client: TestClient,
    admin_token: str,
    user_token: str,
    make_event: Callable[..., dict],
) -> None:
    """BK-10: a later price change does not touch earlier bookings, only new ones."""
    event = make_event(ticket_price_paise=1_000)
    first = book(client, user_token, event["id"], tickets=2).json()
    details = {key: event[key] for key in ("code", "name", "venue", "category", "starts_at")}
    updated = client.put(
        f"{EVENTS_URL}/{event['id']}",
        json={**details, "ticket_price_paise": 1_500},
        headers=auth_header(admin_token),
    )
    assert updated.status_code == 200

    second = book(client, user_token, event["id"], tickets=2).json()

    assert (first["total_price_paise"], second["total_price_paise"]) == (2_000, 3_000)
    stored = [(b["unit_price_paise"], b["total_price_paise"]) for b in stored_bookings(app)]
    assert stored == [(1_000, 2_000), (1_500, 3_000)]


def test_a_user_may_book_the_same_event_again(
    app: FastAPI, client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """BK-12: each booking is its own record, and each one takes its seats."""
    event = make_event(seats_available=10)

    first = book(client, user_token, event["id"], tickets=2)
    second = book(client, user_token, event["id"], tickets=3)

    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json()["id"] != second.json()["id"]
    assert booking_count(app) == 2
    assert seats_available(app, event["id"]) == 5


def test_an_admin_can_book_like_any_user(
    client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """ROLE-04 (book): admins can use every user endpoint (PLAN §8.8)."""
    event = make_event()

    assert book(client, admin_token, event["id"]).status_code == 201
