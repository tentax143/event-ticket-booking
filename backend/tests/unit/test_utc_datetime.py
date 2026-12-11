"""UTCDateTime: timestamps are stored and read back as UTC instants (PLAN §5.3)."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from sqlalchemy import Column, Integer, MetaData, Table, insert, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import StatementError

from app.db.types import UTCDateTime

IST = timezone(timedelta(hours=5, minutes=30))

_metadata = MetaData()
_moments = Table(
    "utc_datetime_probe",
    _metadata,
    Column("id", Integer, primary_key=True),
    Column("at", UTCDateTime()),
)


@pytest.fixture
def engine(app: FastAPI) -> Iterator[Engine]:
    """The app's database with a throwaway table holding one UTCDateTime column."""
    engine = app.state.engine
    _metadata.create_all(engine)
    yield engine
    _metadata.drop_all(engine)


def test_an_offset_time_reads_back_as_the_same_instant_in_utc(engine: Engine) -> None:
    """19:30 at +05:30 is stored and returned as 14:00 UTC, timezone-aware.

    A plain DateTime(timezone=True) on SQLite drops the offset and returns a naive 19:30.
    """
    with engine.begin() as connection:
        connection.execute(
            insert(_moments).values(id=1, at=datetime(2027, 3, 15, 19, 30, tzinfo=IST))
        )

    with engine.connect() as connection:
        stored = connection.execute(select(_moments.c.at)).scalar_one()

    assert stored == datetime(2027, 3, 15, 14, 0, tzinfo=UTC)
    assert stored.utcoffset() == timedelta(0)


def test_a_naive_time_is_refused_rather_than_guessed(engine: Engine) -> None:
    """A datetime without an offset is ambiguous, so writing one is an error, never a guess."""
    with pytest.raises(StatementError), engine.begin() as connection:
        connection.execute(insert(_moments).values(id=1, at=datetime(2027, 3, 15, 19, 30)))


def test_a_missing_time_is_stored_and_read_back_as_none(engine: Engine) -> None:
    """A nullable UTCDateTime column (such as a booking's cancelled_at) keeps NULL as None."""
    with engine.begin() as connection:
        connection.execute(insert(_moments).values(id=1, at=None))

    with engine.connect() as connection:
        stored = connection.execute(select(_moments.c.at)).scalar_one()

    assert stored is None
