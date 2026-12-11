"""FastAPI dependencies shared by the routes (all overridable in tests)."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.models import User
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.errors import NotAuthenticatedError


def get_session(request: Request) -> Iterator[Session]:
    """Open one database session per request and always close it (rolling back if uncommitted)."""
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


SessionDep = Annotated[Session, Depends(get_session)]


def get_auth_service(request: Request, session: SessionDep) -> AuthService:
    """The account service, wired to this request's session and the app's settings."""
    return AuthService(session, UserRepository(session), request.app.state.settings)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]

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
