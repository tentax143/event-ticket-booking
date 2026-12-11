"""Shared fixtures: every test gets a fresh app backed by an empty database.

Tests run on their own SQLite file by default. With TEST_DATABASE_URL set (the CI PostgreSQL job),
they run on that database instead, and every table is dropped and recreated before each test.
"""

import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app
from app.repositories.user_repository import UserRepository
from app.services.admin_service import AdminService
from tests.support import (
    ADMIN,
    FAST_PASSWORD_HASHER,
    NOW,
    FixedClock,
    login,
    post_event,
    register,
)

# Test-only signing key (32+ characters, like the real one must be).
TEST_JWT_SECRET = "test-only-jwt-secret-0123456789abcdef"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings for one test: its database (see the module docstring) and a known signing key."""
    database_url = os.environ.get("TEST_DATABASE_URL") or (
        f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    )
    return Settings(database_url=database_url, jwt_secret=TEST_JWT_SECRET)


@pytest.fixture
def clock() -> FixedClock:
    """The domain clock, fixed at NOW; tests move it to make events start or pass."""
    return FixedClock(NOW)


@pytest.fixture
def app(settings: Settings, clock: FixedClock) -> Iterator[FastAPI]:
    """A new app on an empty database with the fixed clock, so no state leaks between tests."""
    application = create_app(settings, password_hasher=FAST_PASSWORD_HASHER, clock=clock)
    # A no-op on a new SQLite file; on a shared PostgreSQL database it clears the previous test.
    Base.metadata.drop_all(application.state.engine)
    Base.metadata.create_all(application.state.engine)
    yield application
    application.state.engine.dispose()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """An HTTP client that drives the app in-process."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_token(app: FastAPI, client: TestClient) -> str:
    """A bearer token for the admin, provisioned as `create-admin` does it (PLAN §6.3, Slice 3)."""
    with app.state.session_factory() as session:
        AdminService(session, UserRepository(session), FAST_PASSWORD_HASHER).ensure_admin(
            ADMIN["name"], ADMIN["email"], ADMIN["password"]
        )
    return login(client, ADMIN)


@pytest.fixture
def user_token(client: TestClient) -> str:
    """A bearer token for Alice, a registered normal user."""
    register(client)
    return login(client)


@pytest.fixture
def make_event(client: TestClient, admin_token: str) -> Callable[..., dict]:
    """Create an event through the API as the admin and return it.

    Keyword arguments override VALID_EVENT's fields; each call needs its own ``code``.
    """

    def make(**changes: object) -> dict:
        response = post_event(client, admin_token, **changes)
        assert response.status_code == 201, response.text
        return response.json()

    return make
