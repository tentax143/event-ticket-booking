"""Account use cases."""

from datetime import timedelta

from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import InvalidTokenError, create_access_token, read_access_token
from app.models import Role, User
from app.repositories.user_repository import UserRepository
from app.schemas.text import is_storable
from app.services.errors import EmailTakenError, InvalidCredentialsError, NotAuthenticatedError


class AuthService:
    """Registration, login and token-based identification. Owns each use case's transaction."""

    def __init__(
        self, session: Session, users: UserRepository, settings: Settings, hasher: PasswordHash
    ) -> None:
        self._session = session
        self._users = users
        self._settings = settings
        self._hasher = hasher

    def register(self, name: str, email: str, password: str) -> User:
        """Create a normal user.

        Enforces AUTH-02 (one account per email; the caller passes it normalised) and AUTH-05
        (only a salted hash of the password is stored). Self-registration always yields
        ``Role.USER``; admins come from the seed command (AUTH-04, ROLE-03).
        """
        if self._users.get_by_email(email) is not None:
            raise EmailTakenError()
        user = self._users.add(
            User(name=name, email=email, password_hash=self._hasher.hash(password), role=Role.USER)
        )
        self._session.commit()
        return user

    def login(self, email: str, password: str) -> tuple[str, User]:
        """AUTH-06: exchange correct credentials for a signed access token and the user.

        AUTH-07: an unknown email and a wrong password raise the same error, so the response
        never reveals which emails are registered.
        """
        # Registration refuses text the database cannot store (NUL, lone surrogates), so no
        # account has such an email or password. Neither the lookup nor the hasher could even
        # encode it (PLAN §3.0: never a 500), so it is answered as bad credentials up front.
        if not (is_storable(email) and is_storable(password)):
            raise InvalidCredentialsError()
        user = self._users.get_by_email(email)
        if user is None or not self._hasher.verify(password, user.password_hash):
            raise InvalidCredentialsError()
        token = create_access_token(
            user.id,
            self._settings.jwt_secret,
            timedelta(minutes=self._settings.access_token_expire_minutes),
        )
        return token, user

    def user_for_token(self, token: str) -> User:
        """AUTH-12: the user an access token was issued to.

        AUTH-09: a malformed, wrongly-signed or expired token raises NotAuthenticatedError.
        """
        try:
            user_id = read_access_token(token, self._settings.jwt_secret)
        except InvalidTokenError as exc:
            raise NotAuthenticatedError() from exc
        return self._users.get_by_id(user_id)
