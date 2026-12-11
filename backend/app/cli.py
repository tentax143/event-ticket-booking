"""Command-line tasks, run as ``python -m app.cli <command>``.

``create-admin`` provisions the administrator account from ``ADMIN_EMAIL`` and ``ADMIN_PASSWORD``
(PLAN §3.2, ROLE-03): admins never come from self-registration.

``seed-demo`` adds six upcoming demo events, one sold out, for screenshots and for trying the app
(PLAN §9). It needs only ``DATABASE_URL`` and skips every demo code that already exists.
"""

import argparse
import sys
from collections.abc import Sequence
from typing import Annotated

from pwdlib import PasswordHash
from pydantic import AfterValidator, EmailStr, ValidationError

from app.core.clock import Clock, SystemClock
from app.core.config import DatabaseSettings
from app.core.security import default_password_hasher
from app.db.session import create_db_engine, create_session_factory
from app.repositories.event_repository import EventRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import Password, PersonName, normalise_email
from app.services.admin_service import AdminOutcome, AdminService
from app.services.demo_service import DemoService
from app.services.errors import EmailBelongsToUserError
from app.services.event_service import EventService


class AdminSettings(DatabaseSettings):
    """What ``create-admin`` reads. It needs no JWT secret, so it can run before the API starts.

    The values obey the registration rules (AUTH-03), so the admin can never get a weak password.
    The email is normalised like a registration email, so a case variant finds the same account.
    """

    admin_email: Annotated[EmailStr, AfterValidator(normalise_email)]
    admin_password: Password
    admin_name: PersonName = "Admin"


def main(
    argv: Sequence[str] | None = None,
    env_file: str | None = ".env",
    password_hasher: PasswordHash | None = None,
    clock: Clock | None = None,
) -> int:
    """Run the command named in ``argv`` and return the process exit code.

    ``env_file`` is the dotenv file to read besides the environment; tests pass ``None``, a
    cheap ``password_hasher`` and a fixed ``clock``.
    """
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create-admin", help="create the admin account from ADMIN_EMAIL")
    commands.add_parser("seed-demo", help="add demo events (safe to re-run)")
    arguments = parser.parse_args(argv)
    if arguments.command == "seed-demo":
        return _seed_demo(DatabaseSettings(_env_file=env_file), clock or SystemClock())
    try:
        settings = AdminSettings(_env_file=env_file)
    except ValidationError as exc:
        _report_invalid_settings(exc)
        return 2
    return _create_admin(settings, password_hasher or default_password_hasher())


def _report_invalid_settings(exc: ValidationError) -> None:
    """Explain each bad setting on stderr by its environment variable, e.g. ``ADMIN_EMAIL``."""
    for error in exc.errors():
        variable = str(error["loc"][0]).upper() if error["loc"] else "settings"
        print(f"Invalid configuration: {variable}: {error['msg']}", file=sys.stderr)


def _create_admin(settings: AdminSettings, hasher: PasswordHash) -> int:
    """Run AdminService.ensure_admin and turn its outcome into a message and an exit code.

    0: created, or already an admin (safe to re-run). 1: the email belongs to a normal user, so
    nothing was written and a deploy's ``&&`` chain stops.
    """
    engine = create_db_engine(settings.database_url)
    try:
        with create_session_factory(engine)() as session:
            outcome = AdminService(session, UserRepository(session), hasher).ensure_admin(
                settings.admin_name, settings.admin_email, settings.admin_password
            )
    except EmailBelongsToUserError as exc:
        print(f"Refusing: {exc.message} Choose another ADMIN_EMAIL.", file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    if outcome is AdminOutcome.ALREADY_ADMIN:
        print(f"Admin {settings.admin_email} already exists; nothing to do.")
    else:
        print(f"Created admin {settings.admin_email}.")
    return 0


def _seed_demo(settings: DatabaseSettings, clock: Clock) -> int:
    """Run DemoService.seed and list what it did; always 0, since skipping is not a failure."""
    engine = create_db_engine(settings.database_url)
    try:
        with create_session_factory(engine)() as session:
            events = EventService(session, EventRepository(session), clock)
            report = DemoService(events).seed(clock.now())
    finally:
        engine.dispose()
    for code in report.created:
        print(f"Created demo event {code}.")
    for code in report.skipped:
        print(f"Skipped demo event {code}: the code already exists.")
    print(f"Demo events: {len(report.created)} created, {len(report.skipped)} skipped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
