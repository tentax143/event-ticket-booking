"""Booking use cases. Owns the transaction of each one."""

from collections.abc import Sequence

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.models import Booking, BookingStatus, Event, User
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
        flip = (
            update(Booking)
            .where(Booking.id == booking.id, Booking.status == BookingStatus.CONFIRMED)
            .values(status=BookingStatus.CANCELLED, cancelled_at=now)
        )
        if self._session.execute(flip).rowcount == 0:
            raise BookingAlreadyCancelledError()  # another cancel of it committed first
        give_back = (
            update(Event)
            .where(Event.id == booking.event_id)
            .values(seats_available=Event.seats_available + booking.tickets)
        )
        self._session.execute(give_back)
        self._session.commit()
        return booking

    def book(self, event_id: int, user: User, tickets: int) -> Booking:
        """BK-01: take ``tickets`` seats and record a confirmed booking at today's price.

        Checks run in the order PLAN §3.0 gives: unknown event 404 (BK-08), then started 409,
        which wins over sold out (BK-07), then too few seats 409 (BK-02/03). The seat count and
        the booking change in one commit.

        This is the plain read-check-write the Slice 8 plan asks for; two concurrent bookings can
        both pass the check. Slice 12 (CONC-01) replaces it with one conditional UPDATE.
        """
        now = self._clock.now()
        # CONC-03: one conditional statement takes the seats, so two bookings can never both
        # spend the same seat; RETURNING gives the price from the same row version.
        reserve = (
            update(Event)
            .where(Event.id == event_id, Event.seats_available >= tickets, Event.starts_at > now)
            .values(seats_available=Event.seats_available - tickets)
            .returning(Event.ticket_price_paise)
        )
        price = self._session.execute(reserve).scalar_one_or_none()
        if price is None:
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
