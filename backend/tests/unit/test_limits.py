"""Named bounds (PLAN §3.0) that are computed rather than constant."""

from datetime import UTC, datetime

from app.core.limits import latest_event_start


def test_five_years_after_29_february_is_28_february() -> None:
    """EVT-03: on a leap day the 5-year bound falls on 28 February instead of failing."""
    leap_day = datetime(2028, 2, 29, 9, 30, tzinfo=UTC)

    assert latest_event_start(leap_day) == datetime(2033, 2, 28, 9, 30, tzinfo=UTC)
