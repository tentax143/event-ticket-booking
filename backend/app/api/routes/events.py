"""Event endpoints."""

from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.deps import AdminDep, BookingServiceDep, CurrentUserDep, EventId, EventServiceDep
from app.models import Booking, Event
from app.schemas.booking import BookingCreate, BookingResponse
from app.schemas.event import (
    EventCreate,
    EventResponse,
    EventSearchParams,
    EventUpdate,
    SeatsAdd,
)

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=EventResponse)
def create_event(payload: EventCreate, events: EventServiceDep, _admin: AdminDep) -> Event:
    """EVT-01: an admin creates an event."""
    return events.create(payload)


# Declared before any "/{event_id}" route (Slice 7), which would otherwise read "search" as an id.
@router.get("/search", response_model=list[EventResponse])
def search_events(
    params: Annotated[EventSearchParams, Query()],
    events: EventServiceDep,
    _user: CurrentUserDep,
) -> Sequence[Event]:
    """SRCH-01/03/04/05/06/07/09: search the upcoming events."""
    return events.search(params)


@router.get("", response_model=list[EventResponse])
def list_events(events: EventServiceDep, _user: CurrentUserDep) -> Sequence[Event]:
    """LIST-01/05: any logged-in user (admins too, ROLE-04) lists upcoming events."""
    return events.list_upcoming()


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: EventId, payload: EventUpdate, events: EventServiceDep, _admin: AdminDep
) -> Event:
    """UPD-01: an admin replaces an event's editable fields."""
    return events.update(event_id, payload)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: EventId, events: EventServiceDep, _admin: AdminDep) -> Response:
    """DEL-01: an admin removes an event."""
    events.delete(event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{event_id}/book", status_code=status.HTTP_201_CREATED, response_model=BookingResponse
)
def book_event(
    event_id: EventId, payload: BookingCreate, bookings: BookingServiceDep, user: CurrentUserDep
) -> Booking:
    """BK-01: any logged-in user (admins too, ROLE-04) books tickets for an event."""
    return bookings.book(event_id, user, payload.tickets)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: EventId, payload: SeatsAdd, events: EventServiceDep, _admin: AdminDep
) -> Event:
    """SEAT-01: an admin adds seats to an event."""
    return events.add_seats(event_id, payload.seats)
