"""Event endpoints."""

from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.deps import (
    AdminDep,
    ClockDep,
    CurrentUserDep,
    EventId,
    EventServiceDep,
    SessionDep,
)
from app.models import Booking, BookingStatus, Event
from app.schemas.booking import BookingCreate, BookingResponse
from app.schemas.event import EventCreate, EventResponse, EventSearchParams, EventUpdate
from app.services.errors import (
    EventAlreadyStartedError,
    EventNotFoundError,
    InsufficientSeatsError,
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
    event_id: EventId,
    payload: BookingCreate,
    session: SessionDep,
    clock: ClockDep,
    user: CurrentUserDep,
) -> Booking:
    """BK-01: book tickets for an event at its current price."""
    event = session.get(Event, event_id)
    if event is None:
        raise EventNotFoundError()
    if event.starts_at <= clock.now():
        raise EventAlreadyStartedError()
    if event.seats_available < payload.tickets:
        raise InsufficientSeatsError()
    event.seats_available -= payload.tickets
    booking = Booking(
        user_id=user.id,
        event=event,
        tickets=payload.tickets,
        unit_price_paise=event.ticket_price_paise,
        total_price_paise=event.ticket_price_paise * payload.tickets,
        status=BookingStatus.CONFIRMED,
        booked_at=clock.now(),
    )
    session.add(booking)
    session.commit()
    return booking
