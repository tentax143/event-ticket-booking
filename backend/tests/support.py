"""Helpers shared by the tests.

Requests go through the public HTTP API; ``user_rows`` reads the database directly so tests can
check side-effects the API does not expose (such as the stored password hash).
"""

from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import select, text

from app.models import Booking

# Argon2id at its minimum cost: still a real salted argon2 hash (AUTH-05 checks it), about 1000x
# faster than the production parameters, which would add ~80 ms to every register + login.
FAST_PASSWORD_HASHER = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=8, parallelism=1),))

# The domain "now" of every test (PLAN §3.0): earlier than VALID_EVENT's start, so it is upcoming.
NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


class FixedClock:
    """A Clock that stands still until a test moves it (PLAN §6.1: no test sleeps)."""

    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now

    def set(self, now: datetime) -> None:
        self._now = now

    def advance(self, delta: timedelta) -> None:
        self._now += delta


def iso(moment: datetime) -> str:
    """``moment`` as the API writes it: ISO-8601 in UTC with a Z suffix."""
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


ALICE = {"name": "Alice Smith", "email": "alice@example.com", "password": "correct-horse-42"}
# The account the seed command provisions in tests (ADMIN_EMAIL / ADMIN_PASSWORD).
BOB = {"name": "Bob Jones", "email": "bob@example.com", "password": "battery-staple-42"}

ADMIN = {"name": "Admin", "email": "admin@example.com", "password": "admin-password-42"}

EVENTS_URL = "/api/events"
# A valid POST /api/events body (EVT-01). The code is already upper-case and the start time is in
# UTC, so the stored event reads back exactly like this plus its id.
VALID_EVENT = {
    "code": "ROCK-2027",
    "name": "Rock Night",
    "venue": "City Arena",
    "category": "concert",
    "starts_at": "2027-03-15T14:00:00Z",
    "ticket_price_paise": 150000,
    "seats_available": 100,
}


def register(client: TestClient, user: dict = ALICE) -> dict:
    """Register ``user`` and return the created user's public fields."""
    response = client.post("/api/auth/register", json=user)
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, user: dict = ALICE) -> str:
    """Log ``user`` in and return the access token."""
    response = client.post(
        "/api/auth/login", json={"email": user["email"], "password": user["password"]}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_header(token: str) -> dict[str, str]:
    """The Authorization header carrying ``token`` as a bearer token."""
    return {"Authorization": f"Bearer {token}"}


def user_rows(app: FastAPI) -> list[tuple[str, str, str]]:
    """Every user as (email, role, password_hash), in id order, read straight from the database."""
    with app.state.session_factory() as session:
        return [
            tuple(row)
            for row in session.execute(
                text("SELECT email, role, password_hash FROM users ORDER BY id")
            )
        ]


def event_rows(app: FastAPI) -> list[tuple]:
    """Every event row with all its columns, in id order, read straight from the database."""
    with app.state.session_factory() as session:
        return [tuple(row) for row in session.execute(text("SELECT * FROM events ORDER BY id"))]


def event_count(app: FastAPI) -> int:
    """Number of rows in the events table, read straight from the database."""
    with app.state.session_factory() as session:
        return session.execute(text("SELECT COUNT(*) FROM events")).scalar_one()


def post_event(client: TestClient, token: str, **changes: object) -> Response:
    """POST VALID_EVENT with ``changes`` applied (a value of None removes the field)."""
    body = {**VALID_EVENT, **changes}
    body = {field: value for field, value in body.items() if value is not None}
    return client.post(EVENTS_URL, json=body, headers=auth_header(token))


def list_events(client: TestClient, token: str) -> list[dict]:
    """GET /api/events as the holder of ``token``, asserting 200."""
    response = client.get(EVENTS_URL, headers=auth_header(token))
    assert response.status_code == 200, response.text
    return response.json()


def seats_available(app: FastAPI, event_id: int) -> int:
    """The event's seats_available, read straight from the database."""
    with app.state.session_factory() as session:
        query = text("SELECT seats_available FROM events WHERE id = :id")
        return session.execute(query, {"id": event_id}).scalar_one()


def booking_count(app: FastAPI) -> int:
    """Number of rows in the bookings table, read straight from the database."""
    with app.state.session_factory() as session:
        return session.execute(text("SELECT COUNT(*) FROM bookings")).scalar_one()


def stored_bookings(app: FastAPI) -> list[dict]:
    """Every booking row as a dict of its columns, in id order, read through the ORM."""
    columns = [column.name for column in Booking.__table__.columns]
    with app.state.session_factory() as session:
        return [
            {column: getattr(booking, column) for column in columns}
            for booking in session.scalars(select(Booking).order_by(Booking.id))
        ]


def book_tickets(client: TestClient, token: str, event_id: int, tickets: int = 1) -> dict:
    """Book ``tickets`` for the event as the holder of ``token``, asserting 201; the booking."""
    response = client.post(
        f"{EVENTS_URL}/{event_id}/book", json={"tickets": tickets}, headers=auth_header(token)
    )
    assert response.status_code == 201, response.text
    return response.json()
