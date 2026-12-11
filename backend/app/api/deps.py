"""FastAPI dependencies shared by the routes (all overridable in tests)."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Path, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.core.limits import MAX_ID
from app.models import Role, User
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.errors import AdminRequiredError, NotAuthenticatedError
from app.services.event_service import EventService


def get_session(request: Request) -> Iterator[Session]:
    """Open one database session per request and always close it (rolling back if uncommitted)."""
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


SessionDep = Annotated[Session, Depends(get_session)]


def get_clock(request: Request) -> Clock:
    """The domain clock the app was built with (a FixedClock in tests)."""
    return request.app.state.clock


ClockDep = Annotated[Clock, Depends(get_clock)]


def get_auth_service(request: Request, session: SessionDep) -> AuthService:
    """The account service, wired to this request's session and the app's settings and hasher."""
    state = request.app.state
    return AuthService(session, UserRepository(session), state.settings, state.password_hasher)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_event_service(session: SessionDep, clock: ClockDep) -> EventService:
    """The event service, wired to this request's session and the domain clock."""
    return EventService(session, EventRepository(session), clock)


EventServiceDep = Annotated[EventService, Depends(get_event_service)]


def get_booking_service(session: SessionDep, clock: ClockDep) -> BookingService:
    """The booking service, wired to this request's session and the domain clock."""
    return BookingService(session, EventRepository(session), BookingRepository(session), clock)


BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]

# auto_error=False: a missing header raises our own error, so every authentication failure
# gets the same envelope (PLAN §5.5) instead of FastAPI's built-in {"detail": ...} body.
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    auth_service: AuthServiceDep,
) -> User:
    """The user identified by the request's bearer token (AUTH-09: 401 if there is none)."""
    if credentials is None:
        raise NotAuthenticatedError()
    return auth_service.user_for_token(credentials.credentials)


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def require_admin(current_user: CurrentUserDep) -> User:
    """The current user if they are an admin (ROLE-01), otherwise AdminRequiredError.

    It depends on get_current_user, so a missing or invalid token is refused first (ROLE-02).
    """
    if current_user.role != Role.ADMIN:
        raise AdminRequiredError()
    return current_user


AdminDep = Annotated[User, Depends(require_admin)]


# A path id the database could hold (PLAN §3.0); anything else is a 400, never a lookup.
EventId = Annotated[int, Path(ge=1, le=MAX_ID)]
BookingId = Annotated[int, Path(ge=1, le=MAX_ID)]
