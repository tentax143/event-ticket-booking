"""Concurrent seat changes (PLAN §3.11, CONC).

The threads call the service directly, each with its own session (so its own connection), and a
barrier releases them together. The database is the real one for the run: a SQLite file with a
busy timeout locally, PostgreSQL in CI.
"""

import threading
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.models import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.booking_service import BookingService
from app.services.errors import InsufficientSeatsError
from app.services.event_service import EventService
from tests.support import ALICE, book_tickets, register, seats_available


@dataclass
class Services:
    """The services one thread uses, all on that thread's own session."""

    bookings: BookingService
    events: EventService


def user_with_email(app: FastAPI, email: str) -> User:
    """The registered user with this email, loaded from the database."""
    with app.state.session_factory() as session:
        return UserRepository(session).get_by_email(email)


def run_together(app: FastAPI, actions: list[Callable[[Services], object]]) -> Counter[str]:
    """Run each action in its own thread, all released at once; count "ok", "409" and errors."""
    barrier = threading.Barrier(len(actions))

    def one(action: Callable[[Services], object]) -> str:
        with app.state.session_factory() as session:
            events = EventRepository(session)
            clock = app.state.clock
            services = Services(
                bookings=BookingService(session, events, BookingRepository(session), clock),
                events=EventService(session, events, clock),
            )
            barrier.wait()
            try:
                action(services)
            except InsufficientSeatsError:
                return "409"
            except Exception as exc:  # anything else would reach the client as a 500
                return f"error: {type(exc).__name__}: {exc}"
            return "ok"

    with ThreadPoolExecutor(max_workers=len(actions)) as pool:
        return Counter(pool.map(one, actions))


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
    app: FastAPI, client: TestClient, make_event: Callable[..., dict]
) -> None:
    """CONC-01: 30 simultaneous 1-ticket bookings for 10 seats: exactly 10 succeed, no errors."""
    event = make_event(seats_available=10)
    register(client)
    booker = user_with_email(app, ALICE["email"])

    outcomes = run_together(
        app, [lambda s: s.bookings.book(event["id"], booker, 1) for _ in range(30)]
    )

    assert outcomes == {"ok": 10, "409": 20}
    assert seats_available(app, event["id"]) == 0
    assert confirmed_tickets(app, event["id"]) == (10, 10)


def test_concurrent_cancels_additions_and_bookings_lose_no_seat(
    app: FastAPI, client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """CONC-03: cancel and add-seats also change the count in one statement, so none is lost.

    100 seats, 10 one-ticket bookings made first (90 left). Then, all at once: those 10 are
    cancelled, 10 seats are added and 10 new one-ticket bookings are made. Every change succeeds,
    and the count must be 90 + 10 + 10 - 10 = 100, with 10 confirmed tickets.
    """
    event = make_event(seats_available=100)
    earlier = [book_tickets(client, user_token, event["id"])["id"] for _ in range(10)]
    booker = user_with_email(app, ALICE["email"])

    outcomes = run_together(
        app,
        [lambda s, b=booking_id: s.bookings.cancel(b, booker) for booking_id in earlier]
        + [lambda s: s.events.add_seats(event["id"], 1) for _ in range(10)]
        + [lambda s: s.bookings.book(event["id"], booker, 1) for _ in range(10)],
    )

    assert outcomes == {"ok": 30}
    assert seats_available(app, event["id"]) == 100
    assert confirmed_tickets(app, event["id"]) == (10, 10)
