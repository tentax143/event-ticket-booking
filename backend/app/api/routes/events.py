"""Event endpoints."""

from fastapi import APIRouter, status

from app.api.deps import AdminDep, EventServiceDep
from app.models import Event
from app.schemas.event import EventCreate, EventResponse

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=EventResponse)
def create_event(payload: EventCreate, events: EventServiceDep, _admin: AdminDep) -> Event:
    """EVT-01: an admin creates an event."""
    return events.create(payload)
