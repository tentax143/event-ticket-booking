"""Request and response bodies for the event endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventCreate(BaseModel):
    """Body of POST /api/events."""

    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price_paise: int
    seats_available: int


class EventResponse(BaseModel):
    """An event as the API returns it."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price_paise: int
    seats_available: int
