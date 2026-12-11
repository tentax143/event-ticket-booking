"""Provisioning the administrator account (PLAN §3.2, ROLE-03; §8.8)."""

from enum import StrEnum

from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.models import Role, User
from app.repositories.user_repository import UserRepository
from app.services.errors import EmailBelongsToUserError


class AdminOutcome(StrEnum):
    """What ensure_admin did."""

    CREATED = "created"
    ALREADY_ADMIN = "already_admin"


class AdminService:
    """Creates the admin account. Admins never come from self-registration (AUTH-04)."""

    def __init__(self, session: Session, users: UserRepository, hasher: PasswordHash) -> None:
        self._session = session
        self._users = users
        self._hasher = hasher

    def ensure_admin(self, name: str, email: str, password: str) -> AdminOutcome:
        """Make sure an admin with ``email`` (already normalised) exists; safe to repeat.

        - no account: create the admin and commit;
        - an admin already: change nothing (the password is never reset);
        - a normal user: raise EmailBelongsToUserError and change nothing, because promoting
          would hand admin rights to whoever registered that email first.
        """
        existing = self._users.get_by_email(email)
        if existing is not None and existing.role != Role.ADMIN:
            raise EmailBelongsToUserError(email)
        if existing is not None:
            return AdminOutcome.ALREADY_ADMIN
        self._users.add(
            User(name=name, email=email, password_hash=self._hasher.hash(password), role=Role.ADMIN)
        )
        self._session.commit()
        return AdminOutcome.CREATED
