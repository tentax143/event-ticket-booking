"""Named bounds on input values (PLAN §3.0): anything beyond them is a 400, never a 500."""

from datetime import datetime

# An event may be announced at most this many calendar years before it starts.
MAX_YEARS_AHEAD = 5
# Ticket prices in paise: at most ₹1,00,000 per ticket.
MAX_PRICE_PAISE = 10_000_000
# Ids are INTEGER columns, so a path id outside 1..MAX_ID cannot exist (PLAN §3.0).
MAX_ID = 2_147_483_647
# Seats an event can hold (and the most add-seats may ever bring it to).
MAX_SEATS = 100_000


def latest_event_start(now: datetime) -> datetime:
    """The latest allowed start: the same calendar moment MAX_YEARS_AHEAD years after ``now``.

    29 February has no counterpart in most years, so it maps to 28 February.
    """
    year = now.year + MAX_YEARS_AHEAD
    try:
        return now.replace(year=year)
    except ValueError:
        return now.replace(year=year, day=28)
