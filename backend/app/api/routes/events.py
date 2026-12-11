"""Event endpoints."""

from collections.abc import Sequence
from datetime import datetime

from fastapi import APIRouter, status

from app.api.deps import AdminDep, CurrentUserDep, EventServiceDep
from app.models import Event
from app.schemas.event import EventCreate, EventResponse

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=EventResponse)
def create_event(payload: EventCreate, events: EventServiceDep, _admin: AdminDep) -> Event:
    """EVT-01: an admin creates an event."""
    return events.create(payload)


# Declared before any "/{event_id}" route (Slice 7), which would otherwise read "search" as an id.
@router.get("/search", response_model=list[EventResponse])
def search_events(
    events: EventServiceDep,
    _user: CurrentUserDep,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    price_min: int | None = None,
    price_max: int | None = None,
) -> Sequence[Event]:
    """SRCH-01/03/04/05/06/07/09: search the upcoming events."""
    return events.search(
        name=name,
        venue=venue,
        category=category,
        date_from=date_from,
        date_to=date_to,
        price_min=price_min,
        price_max=price_max,
    )


@router.get("", response_model=list[EventResponse])
def list_events(events: EventServiceDep, _user: CurrentUserDep) -> Sequence[Event]:
    """LIST-01/05: any logged-in user (admins too, ROLE-04) lists upcoming events."""
    return events.list_upcoming()
