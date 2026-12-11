"""Command-line tasks, run as ``python -m app.cli <command>``.

``create-admin`` provisions the administrator account from ``ADMIN_EMAIL`` and ``ADMIN_PASSWORD``
(PLAN §3.2, ROLE-03): admins never come from self-registration.
"""

import argparse
import sys
from collections.abc import Sequence
from typing import Annotated

from pydantic import AfterValidator

from app.core.config import DatabaseSettings
from app.core.security import hash_password
from app.db.session import create_db_engine, create_session_factory
from app.models import Role, User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import normalise_email


class AdminSettings(DatabaseSettings):
    """What ``create-admin`` reads. It needs no JWT secret, so it can run before the API starts."""

    # Normalised like a registration email, so a case variant still finds the same account.
    admin_email: Annotated[str, AfterValidator(normalise_email)]
    admin_password: str
    admin_name: str = "Admin"


def main(argv: Sequence[str] | None = None, env_file: str | None = ".env") -> int:
    """Run the command named in ``argv`` and return the process exit code.

    ``env_file`` is the dotenv file to read besides the environment; tests pass ``None``.
    """
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create-admin", help="create the admin account from ADMIN_EMAIL")
    parser.parse_args(argv)
    return _create_admin(AdminSettings(_env_file=env_file))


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
