"""Request and response bodies for bookings."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BookingCreate(BaseModel):
    """Body of POST /api/events/{id}/book."""

    tickets: int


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
    event: EventSummary
