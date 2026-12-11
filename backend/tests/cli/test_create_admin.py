"""Seed command: python -m app.cli create-admin (PLAN §3.2, ROLE-03)."""

import pytest
from fastapi.testclient import TestClient

from app.cli import main
from app.core.config import Settings
from tests.support import ADMIN, auth_header, login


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
    return main(["create-admin"], env_file=None)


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
