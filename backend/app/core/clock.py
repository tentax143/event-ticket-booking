"""The domain clock: where business rules get "now" from (PLAN §3.0).

Rules such as "an event must start in the future" ask an injected Clock, never the wall clock
directly, so tests can fix time and move it. Access-token expiry deliberately uses real time.
"""

from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    """Anything that can say what time it is, as a timezone-aware UTC datetime."""

    def now(self) -> datetime: ...


class SystemClock:
    """The real clock, used in production."""

    def now(self) -> datetime:
        return datetime.now(UTC)
