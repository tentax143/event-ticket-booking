"""Persistence for bookings. Queries only; business rules live in the services."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Booking


class BookingRepository:
    """Reads and writes ``Booking`` rows within the caller's session (the caller commits)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, booking_id: int) -> Booking | None:
        """The booking with this id, if any."""
        return self._session.get(Booking, booking_id)

    def list_for_user(self, user_id: int) -> Sequence[Booking]:
        """Every booking the user made, newest first: booked_at, then id, descending (MY-02).

        Each booking's event is loaded in the same query for its summary (MY-03), not one query
        per booking.
        """
        query = (
            select(Booking)
            .options(joinedload(Booking.event))
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
        )
        return self._session.scalars(query).all()

    def add(self, booking: Booking) -> Booking:
        """Stage a new booking and flush so it gets its id."""
        self._session.add(booking)
        self._session.flush()
        return booking
