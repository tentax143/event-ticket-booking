"""Event use cases. Owns the transaction of each one."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.core.limits import MAX_YEARS_AHEAD, latest_event_start
from app.models import Event
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate
from app.services.errors import EventCodeTakenError, InvalidInputError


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

    def list_upcoming(self) -> Sequence[Event]:
        """LIST-02: events that have not started, so ``now < starts_at`` (PLAN §3.0)."""
        return self._events.list_starting_after(self._clock.now())

    def search(
        self,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        price_min: int | None = None,
        price_max: int | None = None,
    ) -> Sequence[Event]:
        """SRCH-01/03/04/05/07: upcoming events filtered by every criterion given."""
        return self._events.search_starting_after(
            self._clock.now(),
            name=name.strip() if name else None,
            venue=venue.strip() if venue else None,
            category=category,
            date_from=date_from,
            date_to=date_to,
            price_min=price_min,
            price_max=price_max,
        )

    def _check_start(self, data: EventCreate) -> None:
        """EVT-03: the start is after "now" and at most MAX_YEARS_AHEAD years ahead."""
        now = self._clock.now()
        if data.starts_at <= now:
            raise InvalidInputError("starts_at", "Must be after the current time.")
        if data.starts_at > latest_event_start(now):
            raise InvalidInputError("starts_at", f"Must be at most {MAX_YEARS_AHEAD} years ahead.")
