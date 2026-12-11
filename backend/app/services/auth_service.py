"""Account use cases."""

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Role, User
from app.repositories.user_repository import UserRepository
from app.services.errors import EmailTakenError


class AuthService:
    """Registration (and, from Slice 2, login). Owns the transaction of each use case."""

    def __init__(self, session: Session, users: UserRepository) -> None:
        self._session = session
        self._users = users

    def register(self, name: str, email: str, password: str) -> User:
        """Create a normal user.

        Enforces AUTH-02 (one account per email; the caller passes it normalised) and AUTH-05
        (only a salted hash of the password is stored). Self-registration always yields
        ``Role.USER``; admins come from the seed command (AUTH-04, ROLE-03).
        """
        if self._users.get_by_email(email) is not None:
            raise EmailTakenError()
        user = self._users.add(
            User(name=name, email=email, password_hash=hash_password(password), role=Role.USER)
        )
        self._session.commit()
        return user
