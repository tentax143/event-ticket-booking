"""Persistence for events. Queries only; business rules live in the services."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Event


class EventRepository:
    """Reads and writes ``Event`` rows within the caller's session (the caller commits)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_code(self, code: str) -> Event | None:
        """The event with this (already upper-cased) code, if any."""
        return self._session.scalar(select(Event).where(Event.code == code))

    def list_starting_after(self, moment: datetime) -> Sequence[Event]:
        """Events whose start is strictly after ``moment``, soonest first, then by id (LIST-03).

        The ORDER BY is explicit: SQLite happens to return index order, PostgreSQL does not.
        """
        query = select(Event).where(Event.starts_at > moment).order_by(Event.starts_at, Event.id)
        return self._session.scalars(query).all()

    def search_starting_after(
        self,
        moment: datetime,
        name: str | None,
        venue: str | None,
        category: str | None,
        date_from: datetime | None,
        date_to: datetime | None,
        price_min: int | None,
        price_max: int | None,
    ) -> Sequence[Event]:
        """Upcoming events matching every filter given.

        Name and venue are case-insensitive substrings (SRCH-01); category matches exactly
        (SRCH-03); the date range is half-open, date_from <= starts_at < date_to (SRCH-04); the
        price range includes both bounds (SRCH-05).
        """
        query = select(Event).where(Event.starts_at > moment)
        if name:
            query = query.where(Event.name.ilike(f"%{name}%"))
        if venue:
            query = query.where(Event.venue.ilike(f"%{venue}%"))
        if category:
            query = query.where(Event.category == category)
        if date_from:
            query = query.where(Event.starts_at >= date_from)
        if date_to:
            query = query.where(Event.starts_at < date_to)
        if price_min is not None:
            query = query.where(Event.ticket_price_paise >= price_min)
        if price_max is not None:
            query = query.where(Event.ticket_price_paise <= price_max)
        return self._session.scalars(query.order_by(Event.starts_at, Event.id)).all()

    def add(self, event: Event) -> Event:
        """Stage a new event and flush so it gets its id."""
        self._session.add(event)
        self._session.flush()
        return event
