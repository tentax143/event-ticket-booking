"""Booking use cases. Owns the transaction of each one."""

from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.models import Booking, BookingStatus, User
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.services.errors import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    EventAlreadyStartedError,
    InsufficientSeatsError,
    NotBookingOwnerError,
)
from app.services.event_service import require_event


class BookingService:
    """Booking tickets (and, from later slices, listing and cancelling bookings)."""

    def __init__(
        self,
        session: Session,
        events: EventRepository,
        bookings: BookingRepository,
        clock: Clock,
    ) -> None:
        self._session = session
        self._events = events
        self._bookings = bookings
        self._clock = clock

    def list_mine(self, user: User) -> Sequence[Booking]:
        """MY-01: the caller's bookings and no one else's."""
        return self._bookings.list_for_user(user.id)

    def cancel(self, booking_id: int, user: User) -> Booking:
        """CAN-01: cancel the whole booking and give its seats back to the event."""
        booking = self._bookings.get(booking_id)
        if booking is None:
            raise BookingNotFoundError()
        if booking.user_id != user.id:
            raise NotBookingOwnerError()
        if booking.status == BookingStatus.CANCELLED:
            raise BookingAlreadyCancelledError()
        now = self._clock.now()
        if booking.event.has_started(now):
            raise EventAlreadyStartedError()
        # CONC-03: the status flips only from confirmed, and the seats are added to the stored
        # count, each in one statement, so a cancel never overwrites a concurrent change.
        if not self._bookings.mark_cancelled(booking, now):
            raise BookingAlreadyCancelledError()  # another cancel of it committed first
        self._events.add_seats(booking.event_id, booking.tickets)
        self._session.commit()
        return booking

    def book(self, event_id: int, user: User, tickets: int) -> Booking:
        """BK-01: take ``tickets`` seats and record a confirmed booking at today's price.

        The seats are taken by one conditional statement (CONC-01/03), so concurrent bookings
        never oversell. Only when it takes nothing is the event re-read, to answer in the order
        PLAN §3.11 gives: unknown event 404 (BK-08), then started 409, which wins over sold out
        (BK-07), then too few seats 409 (BK-02/03). The seats and the booking commit together.
        """
        now = self._clock.now()
        price = self._events.try_reserve_seats(event_id, tickets, now)
        if price is None:  # nothing reserved: re-read the event to say why
            event = require_event(self._events, event_id)
            if event.has_started(now):
                raise EventAlreadyStartedError()
            raise InsufficientSeatsError()
        booking = self._bookings.add(
            Booking(
                user_id=user.id,
                event_id=event_id,
                tickets=tickets,
                unit_price_paise=price,
                total_price_paise=price * tickets,
                status=BookingStatus.CONFIRMED,
                booked_at=now,
            )
        )
        self._session.commit()
        return booking
