"""Column types shared by the models."""

from datetime import UTC, datetime

from sqlalchemy.engine import Dialect
from sqlalchemy.types import DateTime, TypeDecorator


class UTCDateTime(TypeDecorator[datetime]):
    """A timezone-aware timestamp, always stored and returned in UTC (PLAN §5.3).

    SQLite has no timezone support: a plain ``DateTime(timezone=True)`` drops the offset on write
    without converting, so 19:30+05:30 would come back as a naive 19:30. This type converts to UTC
    before writing (stored without an offset on SQLite) and marks values read back as UTC.
    Naive datetimes are refused, because their zone would be a guess. NULL stays None.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.utcoffset() is None:
            raise ValueError(f"UTCDateTime needs a timezone-aware datetime, got {value!r}")
        utc_value = value.astimezone(UTC)
        return utc_value.replace(tzinfo=None) if dialect.name == "sqlite" else utc_value

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.utcoffset() is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
