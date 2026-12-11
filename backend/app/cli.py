"""Command-line tasks, run as ``python -m app.cli <command>``.

``create-admin`` provisions the administrator account from ``ADMIN_EMAIL`` and ``ADMIN_PASSWORD``
(PLAN §3.2, ROLE-03): admins never come from self-registration.
"""

import argparse
import sys
from collections.abc import Sequence
from typing import Annotated

from pydantic import AfterValidator, EmailStr, ValidationError

from app.core.config import DatabaseSettings
from app.core.security import hash_password
from app.db.session import create_db_engine, create_session_factory
from app.models import Role, User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import Password, PersonName, normalise_email


class AdminSettings(DatabaseSettings):
    """What ``create-admin`` reads. It needs no JWT secret, so it can run before the API starts.

    The values obey the registration rules (AUTH-03), so the admin can never get a weak password.
    The email is normalised like a registration email, so a case variant finds the same account.
    """

    admin_email: Annotated[EmailStr, AfterValidator(normalise_email)]
    admin_password: Password
    admin_name: PersonName = "Admin"


def main(argv: Sequence[str] | None = None, env_file: str | None = ".env") -> int:
    """Run the command named in ``argv`` and return the process exit code.

    ``env_file`` is the dotenv file to read besides the environment; tests pass ``None``.
    """
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create-admin", help="create the admin account from ADMIN_EMAIL")
    parser.parse_args(argv)
    try:
        settings = AdminSettings(_env_file=env_file)
    except ValidationError as exc:
        _report_invalid_settings(exc)
        return 2
    return _create_admin(settings)


def _report_invalid_settings(exc: ValidationError) -> None:
    """Explain each bad setting on stderr by its environment variable, e.g. ``ADMIN_EMAIL``."""
    for error in exc.errors():
        variable = str(error["loc"][0]).upper() if error["loc"] else "settings"
        print(f"Invalid configuration: {variable}: {error['msg']}", file=sys.stderr)


def _create_admin(settings: AdminSettings) -> int:
    """Create the admin account, or do nothing if it already exists (safe to re-run).

    Exits 1 without writing anything if the email belongs to a normal user: the command never
    promotes an account that someone registered (PLAN §8.8).
    """
    engine = create_db_engine(settings.database_url)
    try:
        with create_session_factory(engine)() as session:
            existing = UserRepository(session).get_by_email(settings.admin_email)
            if existing is not None and existing.role != Role.ADMIN:
                print(
                    f"Refusing: {settings.admin_email} belongs to an existing normal user, "
                    "and create-admin never promotes accounts. Choose another ADMIN_EMAIL.",
                    file=sys.stderr,
                )
                return 1
            if existing is not None:
                print(f"Admin {settings.admin_email} already exists; nothing to do.")
                return 0
            session.add(
                User(
                    name=settings.admin_name,
                    email=settings.admin_email,
                    password_hash=hash_password(settings.admin_password),
                    role=Role.ADMIN,
                )
            )
            session.commit()
    finally:
        engine.dispose()
    print(f"Created admin {settings.admin_email}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
