"""Shared fixtures: every test gets a fresh app backed by its own database."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app
from app.repositories.user_repository import UserRepository
from app.services.admin_service import AdminService
from tests.support import ADMIN, FAST_PASSWORD_HASHER, login

# Test-only signing key (32+ characters, like the real one must be).
TEST_JWT_SECRET = "test-only-jwt-secret-0123456789abcdef"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings for one test: its own SQLite file and a known signing key."""
    return Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}", jwt_secret=TEST_JWT_SECRET
    )


@pytest.fixture
def app(settings: Settings) -> Iterator[FastAPI]:
    """A new app on its own database, so no state leaks between tests."""
    application = create_app(settings, password_hasher=FAST_PASSWORD_HASHER)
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
