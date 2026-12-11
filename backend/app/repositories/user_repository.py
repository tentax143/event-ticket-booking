"""Persistence for users. Queries only; business rules live in the services."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


class UserRepository:
    """Reads and writes ``User`` rows within the caller's session (the caller commits)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: int) -> User | None:
        """The user with this id, if any."""
        return self._session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        """The user with this (already normalised) email, if any."""
        return self._session.scalar(select(User).where(User.email == email))

    def add(self, user: User) -> User:
        """Stage a new user and flush so it gets its id."""
        self._session.add(user)
        self._session.flush()
        return user
