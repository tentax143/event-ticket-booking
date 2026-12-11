"""Account use cases."""

from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.models import Role, User
from app.repositories.user_repository import UserRepository
from app.services.errors import EmailTakenError, InvalidCredentialsError, NotAuthenticatedError


class AuthService:
    """Registration (and, from Slice 2, login). Owns the transaction of each use case."""

    def __init__(self, session: Session, users: UserRepository, settings: Settings) -> None:
        self._session = session
        self._users = users
        self._settings = settings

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

    def login(self, email: str, password: str) -> tuple[str, User]:
        """AUTH-06: exchange correct credentials for a signed access token and the user.

        AUTH-07: an unknown email and a wrong password raise the same error, so the response
        never reveals which emails are registered.
        """
        user = self._users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()
        expires_at = datetime.now(UTC) + timedelta(
            minutes=self._settings.access_token_expire_minutes
        )
        token = jwt.encode(
            {"sub": str(user.id), "exp": expires_at}, self._settings.jwt_secret, algorithm="HS256"
        )
        return token, user

    def user_for_token(self, token: str) -> User:
        """AUTH-12: the user an access token was issued to.

        AUTH-09: a malformed, wrongly-signed or expired token raises NotAuthenticatedError.
        """
        try:
            claims = jwt.decode(token, self._settings.jwt_secret, algorithms=["HS256"])
        except jwt.InvalidTokenError as exc:
            raise NotAuthenticatedError() from exc
        return self._users.get_by_id(int(claims["sub"]))
