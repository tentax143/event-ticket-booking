"""Concurrent seat changes (PLAN §3.11, CONC).

The threads call the service directly, each with its own session (so its own connection), and a
barrier releases them together. The database is the real one for the run: a SQLite file with a
busy timeout locally, PostgreSQL in CI.
"""

import threading
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.models import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.booking_service import BookingService
from app.services.errors import InsufficientSeatsError
from tests.support import ALICE, FixedClock, register, seats_available

THREADS = 30


def alice(app: FastAPI, client: TestClient) -> User:
    """Alice, registered through the API and loaded as a User."""
    register(client)
    with app.state.session_factory() as session:
        return UserRepository(session).get_by_email(ALICE["email"])


def run_together(app: FastAPI, action: Callable[[BookingService], None]) -> Counter[str]:
    """Run ``action`` in THREADS threads released at once; count "ok", "409" and errors."""
    barrier = threading.Barrier(THREADS)

    def one(_: int) -> str:
        with app.state.session_factory() as session:
            service = BookingService(
                session, EventRepository(session), BookingRepository(session), app.state.clock
            )
            barrier.wait()
            try:
                action(service)
            except InsufficientSeatsError:
                return "409"
            except Exception as exc:  # anything else would reach the client as a 500
                return f"error: {type(exc).__name__}: {exc}"
            return "ok"

    with ThreadPoolExecutor(max_workers=THREADS) as pool:
        return Counter(pool.map(one, range(THREADS)))


def confirmed_tickets(app: FastAPI, event_id: int) -> tuple[int, int]:
    """(number of confirmed bookings, total confirmed tickets) for the event."""
    query = text(
        "SELECT COUNT(*), COALESCE(SUM(tickets), 0) FROM bookings"
        " WHERE event_id = :id AND status = 'confirmed'"
    )
    with app.state.session_factory() as session:
        count, tickets = session.execute(query, {"id": event_id}).one()
    return count, tickets


def test_concurrent_bookings_never_oversell(
    app: FastAPI, client: TestClient, clock: FixedClock, make_event: Callable[..., dict]
) -> None:
    """CONC-01: 30 simultaneous 1-ticket bookings for 10 seats: exactly 10 succeed, no errors."""
    event = make_event(seats_available=10)
    booker = alice(app, client)

    outcomes = run_together(app, lambda service: service.book(event["id"], booker, 1))

    assert outcomes == {"ok": 10, "409": 20}
    assert seats_available(app, event["id"]) == 0
    assert confirmed_tickets(app, event["id"]) == (10, 10)
