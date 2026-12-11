"""Cancel a booking: POST /api/bookings/{id}/cancel (PLAN §3.10, CAN)."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.support import (
    FixedClock,
    auth_header,
    book_tickets,
    iso,
    login,
    register,
    seats_available,
    stored_bookings,
)


def cancel(client: TestClient, token: str, booking_id: int) -> Response:
    """POST the booking's cancel endpoint as the holder of ``token``."""
    return client.post(f"/api/bookings/{booking_id}/cancel", headers=auth_header(token))


def test_the_owner_cancels_a_booking_before_the_event_starts(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    clock: FixedClock,
    make_event: Callable[..., dict],
) -> None:
    """CAN-01: 200, status cancelled, cancelled_at = the clock's now; the seats come back."""
    event = make_event(seats_available=10)
    booking = book_tickets(client, user_token, event["id"], tickets=3)
    assert booking["cancelled_at"] is None
    clock.advance(timedelta(minutes=10))

    response = cancel(client, user_token, booking["id"])

    assert response.status_code == 200, response.text
    assert response.json() == {
        **booking,
        "status": "cancelled",
        "cancelled_at": "2027-01-01T12:10:00Z",
    }
    assert seats_available(app, event["id"]) == 10
    [stored] = stored_bookings(app)
    assert (stored["status"], stored["cancelled_at"]) == (
        "cancelled",
        datetime(2027, 1, 1, 12, 10, tzinfo=UTC),
    )


BOB = {"name": "Bob Jones", "email": "bob@example.com", "password": "battery-staple-42"}


@pytest.mark.parametrize("canceller", ["another-user", "admin"])
def test_only_the_owner_can_cancel_a_booking(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    admin_token: str,
    make_event: Callable[..., dict],
    canceller: str,
) -> None:
    """CAN-02: anyone else, an admin included, gets 403 NOT_BOOKING_OWNER; nothing changes."""
    event = make_event(seats_available=10)
    booking = book_tickets(client, user_token, event["id"], tickets=3)
    if canceller == "admin":
        token = admin_token
    else:
        register(client, BOB)
        token = login(client, BOB)
    before = stored_bookings(app)

    response = cancel(client, token, booking["id"])

    assert response.status_code == 403, response.text
    assert response.json()["code"] == "NOT_BOOKING_OWNER"
    assert stored_bookings(app) == before
    assert seats_available(app, event["id"]) == 7


def test_cancelling_twice_answers_409_and_returns_the_seats_once(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    clock: FixedClock,
    make_event: Callable[..., dict],
) -> None:
    """CAN-03: the second cancel is 409 BOOKING_ALREADY_CANCELLED; nothing changes again."""
    event = make_event(seats_available=10)
    booking = book_tickets(client, user_token, event["id"], tickets=3)
    assert cancel(client, user_token, booking["id"]).status_code == 200
    clock.advance(timedelta(minutes=5))
    before = stored_bookings(app)

    response = cancel(client, user_token, booking["id"])

    assert response.status_code == 409, response.text
    assert response.json()["code"] == "BOOKING_ALREADY_CANCELLED"
    assert seats_available(app, event["id"]) == 10
    assert stored_bookings(app) == before


@pytest.mark.parametrize(
    "elapsed",
    [
        pytest.param(timedelta(hours=1), id="starting-exactly-now"),
        pytest.param(timedelta(hours=2), id="started-an-hour-ago"),
    ],
)
def test_a_booking_cannot_be_cancelled_once_the_event_has_started(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    clock: FixedClock,
    make_event: Callable[..., dict],
    elapsed: timedelta,
) -> None:
    """CAN-04: 409 EVENT_ALREADY_STARTED; the booking stays confirmed and seats are unchanged."""
    event = make_event(seats_available=10, starts_at=iso(clock.now() + timedelta(hours=1)))
    booking = book_tickets(client, user_token, event["id"], tickets=3)
    clock.advance(elapsed)
    before = stored_bookings(app)

    response = cancel(client, user_token, booking["id"])

    assert response.status_code == 409, response.text
    assert response.json()["code"] == "EVENT_ALREADY_STARTED"
    assert stored_bookings(app) == before
    assert seats_available(app, event["id"]) == 7


def test_cancelling_an_unknown_booking_answers_404(client: TestClient, user_token: str) -> None:
    """CAN-05: no booking has this id."""
    response = cancel(client, user_token, 999)

    assert response.status_code == 404
    assert response.json() == {"code": "BOOKING_NOT_FOUND", "detail": "No booking has this id."}


def test_cancelling_without_a_token_answers_401(
    app: FastAPI, client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """CAN-05: cancelling needs a logged-in user; nothing changes."""
    event = make_event(seats_available=10)
    booking = book_tickets(client, user_token, event["id"], tickets=3)

    response = client.post(f"/api/bookings/{booking['id']}/cancel")

    assert (response.status_code, response.json()["code"]) == (401, "NOT_AUTHENTICATED")
    assert seats_available(app, event["id"]) == 7


@pytest.mark.parametrize("booking_id", ["0", "-1", "2147483648", str(2**63), "abc"])
def test_a_booking_id_outside_the_range_answers_400(
    client: TestClient, user_token: str, booking_id: str
) -> None:
    """PLAN §3.0 path ids: 1 to 2 147 483 647; anything else is a 400 naming booking_id."""
    response = client.post(f"/api/bookings/{booking_id}/cancel", headers=auth_header(user_token))

    assert response.status_code == 400, response.text
    assert "booking_id" in [error["field"] for error in response.json()["errors"]]


def test_a_cancelled_booking_is_kept_whole(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    make_event: Callable[..., dict],
) -> None:
    """CAN-06 + MY-02 (cancelled): the row stays, with its tickets and total, and is listed."""
    event = make_event(ticket_price_paise=1_000)
    booking = book_tickets(client, user_token, event["id"], tickets=3)

    cancelled = cancel(client, user_token, booking["id"]).json()

    [stored] = stored_bookings(app)
    assert (stored["tickets"], stored["total_price_paise"]) == (3, 3_000)
    mine = client.get("/api/bookings/me", headers=auth_header(user_token)).json()
    assert mine == [cancelled]


def test_an_event_whose_bookings_are_all_cancelled_cannot_be_deleted(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    admin_token: str,
    make_event: Callable[..., dict],
) -> None:
    """DEL-02 (cancelled): a cancelled booking is still a record of the event, so 409."""
    event = make_event()
    booking = book_tickets(client, user_token, event["id"])
    cancel(client, user_token, booking["id"])

    response = client.delete(f"/api/events/{event['id']}", headers=auth_header(admin_token))

    assert (response.status_code, response.json()["code"]) == (409, "EVENT_HAS_BOOKINGS")
    assert len(stored_bookings(app)) == 1


def test_an_admin_can_cancel_their_own_booking(
    client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """ROLE-04 (cancel own): admins book and cancel like any user."""
    event = make_event()
    booking = book_tickets(client, admin_token, event["id"])

    assert cancel(client, admin_token, booking["id"]).status_code == 200
