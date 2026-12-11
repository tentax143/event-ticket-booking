"""Event endpoints."""

from fastapi import APIRouter, status
from sqlalchemy import select

from app.api.deps import AdminDep, SessionDep
from app.models import Event
from app.schemas.event import EventCreate, EventResponse
from app.services.errors import EventCodeTakenError

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=EventResponse)
def create_event(payload: EventCreate, session: SessionDep, _admin: AdminDep) -> Event:
    """EVT-01: an admin creates an event. EVT-02: its (upper-cased) code must be free."""
    if session.scalar(select(Event).where(Event.code == payload.code)) is not None:
        raise EventCodeTakenError()
    event = Event(**payload.model_dump())
    session.add(event)
    session.commit()
    return event
