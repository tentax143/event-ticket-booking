"""Persistence for bookings. Queries only; business rules live in the services."""

from sqlalchemy.orm import Session

from app.models import Booking


class BookingRepository:
    """Reads and writes ``Booking`` rows within the caller's session (the caller commits)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, booking: Booking) -> Booking:
        """Stage a new booking and flush so it gets its id."""
        self._session.add(booking)
        self._session.flush()
        return booking
