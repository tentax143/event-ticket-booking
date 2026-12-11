"""Shared fixtures: every test gets a fresh app backed by its own database."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app


@pytest.fixture
def app(tmp_path: Path) -> Iterator[FastAPI]:
    """A new app on its own SQLite file, so no state leaks between tests."""
    settings = Settings(database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    application = create_app(settings)
    Base.metadata.create_all(application.state.engine)
    yield application
    application.state.engine.dispose()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """An HTTP client that drives the app in-process."""
    with TestClient(app) as test_client:
        yield test_client
