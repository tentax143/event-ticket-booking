"""Event endpoints."""

from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query, Response, status
from sqlalchemy import select

from app.api.deps import AdminDep, CurrentUserDep, EventId, EventServiceDep, SessionDep
from app.models import Event
from app.schemas.event import EventCreate, EventResponse, EventSearchParams, EventUpdate
from app.services.errors import EventCodeTakenError, EventNotFoundError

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
    event_id: EventId, payload: EventUpdate, session: SessionDep, _admin: AdminDep
) -> Event:
    """UPD-01: replace an event's editable fields."""
    event = session.get(Event, event_id)
    if event is None:
        raise EventNotFoundError()
    holder = session.scalar(select(Event).where(Event.code == payload.code))
    if holder is not None and holder.id != event.id:
        raise EventCodeTakenError()
    for field, value in payload.model_dump().items():
        setattr(event, field, value)
    session.commit()
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: EventId, session: SessionDep, _admin: AdminDep) -> Response:
    """DEL-01: remove an event."""
    event = session.get(Event, event_id)
    if event is None:
        raise EventNotFoundError()
    session.delete(event)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
