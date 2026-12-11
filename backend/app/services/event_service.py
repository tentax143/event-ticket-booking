"""Event use cases. Owns the transaction of each one."""

from collections.abc import Sequence

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.core.limits import MAX_YEARS_AHEAD, latest_event_start
from app.models import Event
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventDetails, EventSearchParams, EventUpdate
from app.services.errors import (
    EventCodeTakenError,
    EventHasBookingsError,
    EventNotFoundError,
    InvalidInputError,
)


class EventService:
    """Creating events (and, from later slices, listing, searching, updating and deleting them)."""

    def __init__(self, session: Session, events: EventRepository, clock: Clock) -> None:
        self._session = session
        self._events = events
        self._clock = clock

    def create(self, data: EventCreate) -> Event:
        """EVT-01: store a new event.

        The input checks against the clock (EVT-03) run before the database lookup for the code
        (EVT-02), so an invalid request is a 400 whatever is stored (PLAN §3.0 precedence).
        """
        self._check_start(data)
        if self._events.get_by_code(data.code) is not None:
            raise EventCodeTakenError()
        event = self._events.add(Event(**data.model_dump()))
        self._session.commit()
        return event

    def update(self, event_id: int, data: EventUpdate) -> Event:
        """UPD-01: replace an event's editable fields.

        As for create, the clock checks (UPD-04) run before any lookup, so an invalid request is a
        400 whatever is stored; then an unknown id is a 404 (UPD-05) and a code held by another
        event a 409 (UPD-02). An event never conflicts with its own code (UPD-03).
        """
        self._check_start(data)
        event = require_event(self._events, event_id)
        holder = self._events.get_by_code(data.code)
        if holder is not None and holder.id != event.id:
            raise EventCodeTakenError()
        for field, value in data.model_dump().items():
            setattr(event, field, value)
        self._session.commit()
        return event

    def delete(self, event_id: int) -> None:
        """DEL-01: remove an event; an unknown id is a 404 (DEL-03).

        A started event may be deleted (DEL-04): only editing is blocked once it starts.
        """
        event = require_event(self._events, event_id)
        if self._events.has_bookings(event):
            raise EventHasBookingsError()
        self._events.delete(event)
        self._session.commit()

    def add_seats(self, event_id: int, seats: int) -> Event:
        """SEAT-01: grow the event's seats_available by ``seats``.

        CONC-03: one statement adds to the stored count, so concurrent bookings and cancels are
        never overwritten; RETURNING gives back the updated event.
        """
        add = (
            update(Event)
            .where(Event.id == event_id)
            .values(seats_available=Event.seats_available + seats)
            .returning(Event)
        )
        event = self._session.scalars(add).one_or_none()
        if event is None:
            raise EventNotFoundError()
        self._session.commit()
        return event

    def list_upcoming(self) -> Sequence[Event]:
        """LIST-02: events that have not started, so ``now < starts_at`` (PLAN §3.0)."""
        return self.search(EventSearchParams())

    def search(self, filters: EventSearchParams) -> Sequence[Event]:
        """SRCH-07: the upcoming events that match every filter given.

        With no filters this is exactly the list (SRCH-06): both run the same query.
        """
        return self._events.search_starting_after(self._clock.now(), filters)

    def _check_start(self, data: EventDetails) -> None:
        """EVT-03: the start is after "now" and at most MAX_YEARS_AHEAD years ahead."""
        now = self._clock.now()
        if data.starts_at <= now:
            raise InvalidInputError("starts_at", "Must be after the current time.")
        if data.starts_at > latest_event_start(now):
            raise InvalidInputError("starts_at", f"Must be at most {MAX_YEARS_AHEAD} years ahead.")


def require_event(events: EventRepository, event_id: int) -> Event:
    """The event with this id; EVENT_NOT_FOUND (404) when there is none (UPD-05, DEL-03, BK-08)."""
    event = events.get(event_id)
    if event is None:
        raise EventNotFoundError()
    return event
