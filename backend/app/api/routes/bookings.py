"""Booking endpoints that are not under an event: the caller's list, and cancelling."""

from fastapi import APIRouter

from app.api.deps import CurrentUserDep
from app.models import Booking
from app.schemas.booking import BookingResponse

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/me", response_model=list[BookingResponse])
def my_bookings(_user: CurrentUserDep) -> list[Booking]:
    """MY-04: the caller's bookings."""
    return []
