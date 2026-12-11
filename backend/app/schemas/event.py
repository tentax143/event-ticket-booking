"""Request and response bodies for the event endpoints."""

from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

# EVT-02: 3-20 ASCII letters, digits or hyphens, not starting with a hyphen. The format is checked
# on the trimmed input *before* upper-casing ("ß-rock".upper() would become "SS-ROCK"), then the
# code is upper-cased because codes are case-insensitive.
EventCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{2,19}$"),
    AfterValidator(str.upper),
]


class EventCreate(BaseModel):
    """Body of POST /api/events."""

    # EVT-03: unknown fields (such as a client-supplied id) are an error, never silently dropped.
    model_config = ConfigDict(extra="forbid")

    code: EventCode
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
