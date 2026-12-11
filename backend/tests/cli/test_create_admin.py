"""Seed command: python -m app.cli create-admin (PLAN §3.2, ROLE-03)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.cli import main
from app.core.config import Settings
from tests.support import (
    ADMIN,
    ALICE,
    FAST_PASSWORD_HASHER,
    auth_header,
    login,
    register,
    user_rows,
)

BACKEND_DIR = Path(__file__).resolve().parents[2]


@pytest.fixture
def admin_env(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> pytest.MonkeyPatch:
    """Environment for the seed command: the test's database and the ADMIN credentials."""
    monkeypatch.setenv("DATABASE_URL", settings.database_url)
    monkeypatch.setenv("ADMIN_EMAIL", ADMIN["email"])
    monkeypatch.setenv("ADMIN_PASSWORD", ADMIN["password"])
    monkeypatch.delenv("ADMIN_NAME", raising=False)
    return monkeypatch


def create_admin() -> int:
    """Run ``create-admin`` in-process, reading only the environment (never a local .env file)."""
    return main(["create-admin"], env_file=None, password_hasher=FAST_PASSWORD_HASHER)


def test_create_admin_creates_an_admin_who_can_log_in(
    client: TestClient, admin_env: pytest.MonkeyPatch
) -> None:
    """ROLE-03: with no user for ADMIN_EMAIL, the command creates an admin and exits 0.

    The admin then logs in like anyone else and /me reports the admin role (ROLE-04).
    """
    assert create_admin() == 0

    token = login(client, ADMIN)
    me = client.get("/api/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json() == {
        "id": me.json()["id"],
        "name": "Admin",
        "email": ADMIN["email"],
        "role": "admin",
    }


def test_create_admin_runs_as_a_module_from_the_command_line(
    client: TestClient, settings: Settings
) -> None:
    """ROLE-03: `python -m app.cli create-admin` works as the deploy start command runs it."""
    environment = {
        **os.environ,
        "DATABASE_URL": settings.database_url,
        "ADMIN_EMAIL": ADMIN["email"],
        "ADMIN_PASSWORD": ADMIN["password"],
        "ADMIN_NAME": ADMIN["name"],
    }

    result = subprocess.run(
        [sys.executable, "-m", "app.cli", "create-admin"],
        cwd=BACKEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert ADMIN["email"] in result.stdout
    assert login(client, ADMIN)


def test_rerunning_for_an_existing_admin_changes_nothing_and_exits_0(
    app: FastAPI, client: TestClient, admin_env: pytest.MonkeyPatch
) -> None:
    """ROLE-03: the command is safe to re-run; it never resets the admin's password."""
    assert create_admin() == 0
    before = user_rows(app)
    admin_env.setenv("ADMIN_PASSWORD", "a-different-password-7")

    assert create_admin() == 0

    assert user_rows(app) == before
    assert login(client, ADMIN)


def test_create_admin_refuses_to_promote_an_existing_normal_user(
    app: FastAPI,
    client: TestClient,
    admin_env: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """ROLE-03: an email that belongs to a normal user aborts with exit 1 and changes nothing.

    Otherwise whoever registered that email first would silently become an admin.
    """
    register(client)
    before = user_rows(app)
    admin_env.setenv("ADMIN_EMAIL", ALICE["email"])

    exit_code = create_admin()

    assert exit_code == 1
    assert user_rows(app) == before
    assert ALICE["email"] in capsys.readouterr().err


def test_admin_email_is_stored_trimmed_and_lower_cased(
    app: FastAPI, client: TestClient, admin_env: pytest.MonkeyPatch
) -> None:
    """ROLE-03 + AUTH-02: ADMIN_EMAIL is normalised exactly like a registration email."""
    admin_env.setenv("ADMIN_EMAIL", "  Admin@Example.COM ")

    assert create_admin() == 0

    assert [email for email, _role, _hash in user_rows(app)] == [ADMIN["email"]]


def test_a_case_variant_of_a_normal_users_email_is_still_refused(
    app: FastAPI, client: TestClient, admin_env: pytest.MonkeyPatch
) -> None:
    """ROLE-03: "  ALICE@example.COM " is Alice's account, so it cannot become a second admin."""
    register(client)
    before = user_rows(app)
    admin_env.setenv("ADMIN_EMAIL", "  ALICE@example.COM ")

    assert create_admin() == 1
    assert user_rows(app) == before


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        pytest.param("ADMIN_EMAIL", None, id="email-missing"),
        pytest.param("ADMIN_EMAIL", "", id="email-blank"),
        pytest.param("ADMIN_EMAIL", "not-an-email", id="email-invalid"),
        pytest.param("ADMIN_PASSWORD", None, id="password-missing"),
        pytest.param("ADMIN_PASSWORD", "x" * 7, id="password-too-short"),
        pytest.param("ADMIN_PASSWORD", "x" * 129, id="password-too-long"),
        pytest.param("ADMIN_NAME", "   ", id="name-blank"),
    ],
)
def test_invalid_admin_settings_exit_2_naming_the_variable_and_create_nothing(
    app: FastAPI,
    client: TestClient,
    admin_env: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    variable: str,
    value: str | None,
) -> None:
    """ROLE-03 + AUTH-03: the admin's credentials obey the registration rules.

    A missing or invalid value is a configuration error (exit 2) that names the variable, so the
    admin can never get a weak password or an address nobody can log in with.
    """
    if value is None:
        admin_env.delenv(variable)
    else:
        admin_env.setenv(variable, value)

    exit_code = create_admin()

    assert exit_code == 2
    assert user_rows(app) == []
    assert variable in capsys.readouterr().err
