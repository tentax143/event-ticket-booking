"""Booking endpoints that are not under an event: the caller's list, and cancelling."""

from collections.abc import Sequence

from fastapi import APIRouter

from app.api.deps import BookingId, BookingServiceDep, CurrentUserDep
from app.models import Booking
from app.schemas.booking import BookingResponse

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/me", response_model=list[BookingResponse])
def my_bookings(bookings: BookingServiceDep, user: CurrentUserDep) -> Sequence[Booking]:
    """MY-01/04: the caller's bookings, each with its event summary (MY-03)."""
    return bookings.list_mine(user)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: BookingId, bookings: BookingServiceDep, user: CurrentUserDep
) -> Booking:
    """CAN-01: cancel a booking."""
    return bookings.cancel(booking_id, user)
