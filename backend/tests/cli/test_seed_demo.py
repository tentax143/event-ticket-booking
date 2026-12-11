"""Demo data command: python -m app.cli seed-demo (PLAN §9).

It adds about six upcoming events, across every category and with one sold out, for screenshots
and for evaluators trying the app. Start times are relative to "now", so the events are upcoming
whenever it runs, and it is safe to re-run.
"""

import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.cli import main
from app.core.config import Settings
from tests.support import (
    EVENTS_URL,
    NOW,
    FixedClock,
    auth_header,
    event_count,
    event_rows,
    list_events,
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
CATEGORIES = {"concert", "conference", "sports", "theatre", "other"}
EDITABLE = ("code", "name", "venue", "category", "starts_at", "ticket_price_paise")


@pytest.fixture
def database_env(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> pytest.MonkeyPatch:
    """Environment for the command: just the test's database (it needs no secrets)."""
    monkeypatch.setenv("DATABASE_URL", settings.database_url)
    return monkeypatch


def seed_demo(clock: FixedClock) -> int:
    """Run ``seed-demo`` in-process on ``clock``, reading only the environment (never .env)."""
    return main(["seed-demo"], env_file=None, clock=clock)


def test_seed_demo_adds_six_upcoming_events_in_every_category_one_sold_out(
    client: TestClient, user_token: str, clock: FixedClock, database_env: pytest.MonkeyPatch
) -> None:
    """seed-demo: six events the list shows (so all upcoming), one per category at least.

    Exactly one is sold out with 0 seats, so the disabled Book button can be seen; prices are
    whole paise (PLAN §5.3).
    """
    assert seed_demo(clock) == 0

    events = list_events(client, user_token)
    assert len(events) == 6
    assert {event["category"] for event in events} == CATEGORIES
    assert [event["seats_available"] for event in events].count(0) == 1
    assert all(
        isinstance(event["ticket_price_paise"], int) and event["ticket_price_paise"] > 0
        for event in events
    )


def test_demo_events_start_within_a_month_of_whenever_it_runs(
    client: TestClient, user_token: str, clock: FixedClock, database_env: pytest.MonkeyPatch
) -> None:
    """seed-demo: start times are relative to now, so a later run still makes upcoming events."""
    later = NOW + timedelta(days=400)
    clock.set(later)

    assert seed_demo(clock) == 0

    events = list_events(client, user_token)
    starts = [datetime.fromisoformat(event["starts_at"]) for event in events]
    assert len(starts) == 6
    assert all(later < start <= later + timedelta(days=30) for start in starts)


def test_rerunning_seed_demo_adds_nothing_and_exits_0(
    app: FastAPI,
    client: TestClient,
    clock: FixedClock,
    database_env: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """seed-demo is safe to re-run: every demo code already exists, so every event is skipped."""
    assert seed_demo(clock) == 0
    before = event_rows(app)
    capsys.readouterr()

    assert seed_demo(clock) == 0

    assert event_rows(app) == before
    assert "0 created, 6 skipped" in capsys.readouterr().out


def test_a_rerun_recreates_only_missing_demo_events_and_keeps_edited_ones(
    app: FastAPI,
    client: TestClient,
    admin_token: str,
    clock: FixedClock,
    database_env: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """seed-demo skips by event code: an admin's edits to a demo event are never overwritten.

    A demo event the admin deleted is created again, since its code is free.
    """
    assert seed_demo(clock) == 0
    edited, deleted, *_ = list_events(client, admin_token)
    renamed = {**{field: edited[field] for field in EDITABLE}, "name": "Renamed by the admin"}
    headers = auth_header(admin_token)
    put = client.put(f"{EVENTS_URL}/{edited['id']}", json=renamed, headers=headers)
    assert put.status_code == 200
    assert client.delete(f"{EVENTS_URL}/{deleted['id']}", headers=headers).status_code == 204
    kept = event_rows(app)
    capsys.readouterr()

    assert seed_demo(clock) == 0

    rows = event_rows(app)
    assert rows[: len(kept)] == kept
    assert len(rows) == 6
    assert [event["code"] for event in list_events(client, admin_token)].count(deleted["code"]) == 1
    assert "1 created, 5 skipped" in capsys.readouterr().out


def test_seed_demo_runs_as_a_module_from_the_command_line(app: FastAPI, settings: Settings) -> None:
    """seed-demo: `python -m app.cli seed-demo` works with only DATABASE_URL set.

    It needs no JWT secret or admin credentials, so it can run right after the migrations.
    """
    environment = {**os.environ, "DATABASE_URL": settings.database_url}
    for variable in ("JWT_SECRET", "ADMIN_EMAIL", "ADMIN_PASSWORD"):
        environment.pop(variable, None)

    result = subprocess.run(
        [sys.executable, "-m", "app.cli", "seed-demo"],
        cwd=BACKEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert event_count(app) == 6
