"""Persistence for events. Queries only; business rules live in the services."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import Session

from app.models import Booking, Event
from app.schemas.event import EventSearchParams


class EventRepository:
    """Reads and writes ``Event`` rows within the caller's session (the caller commits)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, event_id: int) -> Event | None:
        """The event with this id, if any."""
        return self._session.get(Event, event_id)

    def get_by_code(self, code: str) -> Event | None:
        """The event with this (already upper-cased) code, if any."""
        return self._session.scalar(select(Event).where(Event.code == code))

    def search_starting_after(
        self, moment: datetime, filters: EventSearchParams
    ) -> Sequence[Event]:
        """Events starting strictly after ``moment`` that match every filter given (SRCH-06).

        Soonest first, then by id (LIST-03). The ORDER BY is explicit: SQLite happens to return
        index order, PostgreSQL does not.
        """
        query = (
            select(Event)
            .where(Event.starts_at > moment, *_filter_conditions(filters))
            .order_by(Event.starts_at, Event.id)
        )
        return self._session.scalars(query).all()

    def has_bookings(self, event: Event) -> bool:
        """Whether any booking, confirmed or cancelled, refers to ``event``."""
        query = select(Booking.id).where(Booking.event_id == event.id).limit(1)
        return self._session.scalar(query) is not None

    def delete(self, event: Event) -> None:
        """Stage the removal of ``event``."""
        self._session.delete(event)

    def add(self, event: Event) -> Event:
        """Stage a new event and flush so it gets its id."""
        self._session.add(event)
        self._session.flush()
        return event


def _filter_conditions(filters: EventSearchParams) -> list[ColumnElement[bool]]:
    """One SQL condition per filter given; an absent filter adds none.

    Name and venue are case-insensitive substrings (SRCH-01); category matches exactly (SRCH-03);
    the date range is half-open, date_from <= starts_at < date_to (SRCH-04); the price range
    includes both bounds (SRCH-05).
    """
    conditions: list[ColumnElement[bool]] = []
    if filters.name is not None:
        conditions.append(Event.name.ilike(f"%{filters.name}%"))
    if filters.venue is not None:
        conditions.append(Event.venue.ilike(f"%{filters.venue}%"))
    if filters.category is not None:
        conditions.append(Event.category == filters.category)
    if filters.date_from is not None:
        conditions.append(Event.starts_at >= filters.date_from)
    if filters.date_to is not None:
        conditions.append(Event.starts_at < filters.date_to)
    if filters.price_min is not None:
        conditions.append(Event.ticket_price_paise >= filters.price_min)
    if filters.price_max is not None:
        conditions.append(Event.ticket_price_paise <= filters.price_max)
    return conditions
