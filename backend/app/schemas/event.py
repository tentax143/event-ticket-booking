"""Request and response bodies for the event endpoints."""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.core.limits import MAX_PRICE_PAISE, MAX_SEATS
from app.models import Category
from app.schemas.text import NoNul

# EVT-02: 3-20 ASCII letters, digits or hyphens, not starting with a hyphen. The format is checked
# on the trimmed input *before* upper-casing ("ß-rock".upper() would become "SS-ROCK"), then the
# code is upper-cased because codes are case-insensitive.
EventCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{2,19}$"),
    AfterValidator(str.upper),
]


# EVT-03: 1 to 200 characters once surrounding spaces are trimmed.
EventText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200), NoNul
]


def to_utc(moment: datetime) -> datetime:
    """The same instant in UTC; a moment UTC cannot hold (before year 1, after 9999) is invalid."""
    try:
        return moment.astimezone(UTC)
    except OverflowError:
        raise PydanticCustomError(
            "datetime_out_of_range", "Must be between years 1 and 9999 in UTC."
        ) from None


# EVT-03, SRCH-04 + PLAN §8.1: an explicit offset (Z or +05:30) is required, so each value is one
# exact instant; it is then converted to UTC, the zone every stored and returned time uses.
UTCInstant = Annotated[AwareDatetime, AfterValidator(to_utc)]


# PLAN §8.10: only JSON integers (strict), so 2.0, "2" and true are refused, within the bounds.
PricePaise = Annotated[int, Field(strict=True, ge=0, le=MAX_PRICE_PAISE)]
SeatCount = Annotated[int, Field(strict=True, ge=0, le=MAX_SEATS)]


class EventDetails(BaseModel):
    """The fields an admin sets when creating an event and may replace later (UPD-01)."""

    # EVT-03: unknown fields (such as a client-supplied id) are an error, never silently dropped.
    model_config = ConfigDict(extra="forbid")

    code: EventCode
    name: EventText
    venue: EventText
    category: Category
    starts_at: UTCInstant
    ticket_price_paise: PricePaise


class EventCreate(EventDetails):
    """Body of POST /api/events: the details plus the initial number of seats."""

    seats_available: SeatCount


class EventUpdate(EventDetails):
    """Body of PUT /api/events/{id}.

    There is no seats_available: seats change only by booking, cancelling and add-seats
    (PLAN §8.5), so sending it is an unknown field (400).
    """


# SEAT-02: a JSON integer from 1 to MAX_SEATS, as strict as a ticket count (BK-05).
SeatsToAdd = Annotated[int, Field(strict=True, ge=1, le=MAX_SEATS)]


class SeatsAdd(BaseModel):
    """Body of POST /api/events/{id}/add-seats."""

    model_config = ConfigDict(extra="forbid")

    seats: SeatsToAdd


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


# Search text is trimmed (SRCH-01); a value that is only spaces never gets here (SRCH-06).
SearchText = Annotated[str, StringConstraints(strip_whitespace=True), NoNul]


# Price filters share the create bound (PLAN §3.0). Lax, unlike PricePaise: query values are text.
PriceFilter = Annotated[int, Field(ge=0, le=MAX_PRICE_PAISE)]


class EventSearchParams(BaseModel):
    """Query parameters of GET /api/events/search. Every filter is optional (SRCH-06).

    The range checks read the lower bound from ``info.data``, so each lower bound must stay
    declared before its upper bound.
    """

    model_config = ConfigDict(extra="forbid")

    name: SearchText | None = None
    venue: SearchText | None = None
    category: Category | None = None
    date_from: UTCInstant | None = None
    date_to: UTCInstant | None = None
    price_min: PriceFilter | None = None
    price_max: PriceFilter | None = None

    @field_validator("date_to")
    @classmethod
    def date_to_after_date_from(cls, date_to: datetime | None, info: ValidationInfo) -> object:
        """SRCH-08: the half-open range [date_from, date_to) must not be empty."""
        date_from = info.data.get("date_from")
        if date_to is not None and date_from is not None and date_to <= date_from:
            raise PydanticCustomError("empty_range", "Must be after date_from.")
        return date_to

    @field_validator("price_max")
    @classmethod
    def price_max_not_below_price_min(cls, price_max: int | None, info: ValidationInfo) -> object:
        """SRCH-08: the inclusive range [price_min, price_max] must not be empty."""
        price_min = info.data.get("price_min")
        if price_max is not None and price_min is not None and price_max < price_min:
            raise PydanticCustomError("empty_range", "Must not be less than price_min.")
        return price_max

    @model_validator(mode="before")
    @classmethod
    def ignore_blank_values(cls, values: object) -> object:
        """SRCH-06: an empty or all-spaces value means the filter is not used.

        Only known filters are dropped; an unknown parameter is left for ``extra="forbid"``.
        """
        if isinstance(values, dict):
            return {
                key: value
                for key, value in values.items()
                if key not in cls.model_fields or not (isinstance(value, str) and not value.strip())
            }
        return values
