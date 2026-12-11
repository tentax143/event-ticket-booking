"""Request and response bodies for bookings."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.core.limits import MAX_SEATS

# BK-04/05/06 + PLAN §8.10: a JSON integer (strict, so 2.0, "2" and true are refused) of at least
# one ticket and at most MAX_SEATS, which no event can exceed.
TicketCount = Annotated[int, Field(strict=True, ge=1, le=MAX_SEATS)]


class BookingCreate(BaseModel):
    """Body of POST /api/events/{id}/book."""

    # Unknown fields (such as a user_id) are an error: the booker is always the caller.
    model_config = ConfigDict(extra="forbid")

    tickets: TicketCount


class EventSummary(BaseModel):
    """The event a booking is for, embedded so the UI needs no extra call (MY-03)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime


class BookingResponse(BaseModel):
    """A booking as the API returns it (BK-01, BK-09)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    user_id: int
    tickets: int
    unit_price_paise: int
    total_price_paise: int
    status: str
    booked_at: datetime
    cancelled_at: datetime | None
    event: EventSummary
