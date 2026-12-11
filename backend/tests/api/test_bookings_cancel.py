"""Cancel a booking: POST /api/bookings/{id}/cancel (PLAN §3.10, CAN)."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.support import FixedClock, auth_header, book_tickets, seats_available, stored_bookings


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
