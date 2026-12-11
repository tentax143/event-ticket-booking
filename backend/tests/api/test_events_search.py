"""Search and filter: GET /api/events/search (PLAN §3.5, SRCH)."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from tests.support import EVENTS_URL, FixedClock, auth_header, iso

SEARCH_URL = f"{EVENTS_URL}/search"


def search(client: TestClient, token: str, query: str = "") -> list[dict]:
    """GET the search URL with a raw ``query`` string (so encoding is the server's job)."""
    response = client.get(
        f"{SEARCH_URL}?{query}" if query else SEARCH_URL, headers=auth_header(token)
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_searching_without_a_token_answers_401(client: TestClient) -> None:
    """SRCH-09: search is protected like every event endpoint."""
    response = client.get(SEARCH_URL)

    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"


def test_no_events_is_an_empty_result(client: TestClient, user_token: str) -> None:
    """SRCH-09: nothing to find is 200 []."""
    assert search(client, user_token) == []


def test_a_search_without_filters_returns_the_upcoming_list(
    client: TestClient, user_token: str, clock: FixedClock, make_event: Callable[..., dict]
) -> None:
    """SRCH-06/07: no filters gives exactly the list endpoint's answer: upcoming only, in order."""
    make_event(code="PAST-1", starts_at=iso(clock.now() + timedelta(minutes=30)))
    later = make_event(code="LATER-1", starts_at=iso(clock.now() + timedelta(hours=3)))
    sooner = make_event(code="SOONER-1", starts_at=iso(clock.now() + timedelta(hours=2)))
    clock.advance(timedelta(hours=1))

    assert search(client, user_token) == [sooner, later]


def codes(events: list[dict]) -> list[str]:
    """The codes of ``events``, in order."""
    return [event["code"] for event in events]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        pytest.param("name=%20%20rOcK%20", ["ROCK-1", "HARD-1"], id="name"),
        pytest.param("venue=%20aReNa%20", ["ROCK-1"], id="venue"),
    ],
)
def test_name_and_venue_match_trimmed_case_insensitive_substrings(
    client: TestClient,
    user_token: str,
    make_event: Callable[..., dict],
    query: str,
    expected: list[str],
) -> None:
    """SRCH-01: "  rOcK " finds "Rock Night" and "Hard ROCK Live" (ASCII test data, PLAN §3.5)."""
    make_event(code="ROCK-1", name="Rock Night", venue="City Arena")
    make_event(code="JAZZ-1", name="Jazz Evening", venue="Rock Garden")
    make_event(code="HARD-1", name="Hard ROCK Live", venue="Blue Hall")

    assert codes(search(client, user_token, query)) == expected


def test_category_matches_exactly(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """SRCH-03: category=sports finds only sports events."""
    make_event(code="ROCK-1", category="concert")
    make_event(code="MATCH-1", category="sports")
    make_event(code="PLAY-1", category="theatre")

    assert codes(search(client, user_token, "category=sports")) == ["MATCH-1"]


@pytest.mark.parametrize(
    "query",
    [
        pytest.param("date_from=2027-02-01T00:00:00Z&date_to=2027-02-02T00:00:00Z", id="utc"),
        pytest.param(
            "date_from=2027-02-01T05:30:00%2B05:30&date_to=2027-02-02T05:30:00%2B05:30",
            id="ist-url-encoded",
        ),
    ],
)
def test_the_date_range_is_half_open_and_compared_as_instants(
    client: TestClient, user_token: str, make_event: Callable[..., dict], query: str
) -> None:
    """SRCH-04: date_from <= starts_at < date_to, whatever offset each value is written in.

    23:30 at +05:30 on 1 February is 18:00Z, inside the day; the end bound itself is excluded.
    """
    make_event(code="BEFORE-1", starts_at="2027-01-31T23:59:59Z")
    make_event(code="FROM-1", starts_at="2027-02-01T00:00:00Z")
    make_event(code="LATE-1", starts_at="2027-02-01T23:30:00+05:30")
    make_event(code="TO-1", starts_at="2027-02-02T00:00:00Z")

    assert codes(search(client, user_token, query)) == ["FROM-1", "LATE-1"]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        pytest.param("price_min=2000&price_max=3000", ["P2-1", "P3-1"], id="both-inclusive"),
        pytest.param("price_min=3000", ["P3-1", "P4-1"], id="min-only"),
        pytest.param("price_max=1000", ["P1-1"], id="max-only"),
    ],
)
def test_the_price_range_includes_both_bounds(
    client: TestClient,
    user_token: str,
    make_event: Callable[..., dict],
    query: str,
    expected: list[str],
) -> None:
    """SRCH-05: price_min <= ticket_price_paise <= price_max."""
    for price in (1000, 2000, 3000, 4000):
        make_event(code=f"P{price // 1000}-1", ticket_price_paise=price)

    assert codes(search(client, user_token, query)) == expected


def test_filters_combine_with_and(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """SRCH-06: an event must satisfy every filter given."""
    make_event(code="ROCK-1", name="Rock Night", category="concert")
    make_event(code="ROCK-2", name="Rock Cup", category="sports")
    make_event(code="CUP-1", name="Cup Final", category="sports")

    assert codes(search(client, user_token, "name=rock&category=sports")) == ["ROCK-2"]


def test_blank_filter_values_are_ignored(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """SRCH-06: an empty or all-spaces value means "no filter", for every parameter."""
    everything = [make_event(code="ROCK-1"), make_event(code="JAZZ-1")]
    blank = "name=&venue=%20%20&category=&date_from=&date_to=%20&price_min=&price_max=%20"

    assert search(client, user_token, blank) == everything


def assert_bad_search(client: TestClient, token: str, query: str, field: str) -> None:
    """The search answers 400 VALIDATION_ERROR naming ``field``."""
    response = client.get(f"{SEARCH_URL}?{query}", headers=auth_header(token))

    assert response.status_code == 400, response.text
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert field in [error["field"] for error in response.json()["errors"]]


@pytest.mark.parametrize(
    ("query", "field"),
    [
        pytest.param("category=jazz", "category", id="unknown-category"),
        pytest.param("category=Sports", "category", id="category-is-case-sensitive"),
        pytest.param("price_min=10.5", "price_min", id="fractional-price"),
        pytest.param("price_max=abc", "price_max", id="text-price"),
        pytest.param("price_min=-1", "price_min", id="negative-price"),
        pytest.param("date_from=2027-02-01T00:00:00", "date_from", id="date-without-offset"),
        pytest.param("date_to=2027-02-01", "date_to", id="date-only"),
        pytest.param("date_from=tomorrow", "date_from", id="not-a-date"),
    ],
)
def test_an_invalid_filter_value_answers_400_naming_the_field(
    client: TestClient, user_token: str, query: str, field: str
) -> None:
    """SRCH-08: unknown category, a price that is not a whole number >= 0, a date without offset."""
    assert_bad_search(client, user_token, query, field)


@pytest.mark.parametrize(
    ("query", "field"),
    [
        pytest.param("price_min=3001&price_max=3000", "price_max", id="price-min-above-max"),
        pytest.param(
            "date_from=2027-02-02T00:00:00Z&date_to=2027-02-01T00:00:00Z",
            "date_to",
            id="dates-reversed",
        ),
        pytest.param(
            "date_from=2027-02-01T05:30:00%2B05:30&date_to=2027-02-01T00:00:00Z",
            "date_to",
            id="dates-equal-as-instants",
        ),
    ],
)
def test_an_empty_range_answers_400(
    client: TestClient, user_token: str, query: str, field: str
) -> None:
    """SRCH-08: price_min > price_max, or date_from >= date_to (the half-open range is empty)."""
    assert_bad_search(client, user_token, query, field)


def test_a_range_of_one_price_is_allowed(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """SRCH-05/08: price_min == price_max is a valid, inclusive range."""
    make_event(code="EXACT-1", ticket_price_paise=3000)

    assert codes(search(client, user_token, "price_min=3000&price_max=3000")) == ["EXACT-1"]


@pytest.mark.parametrize(
    "query",
    [
        pytest.param("colour=red", id="unknown"),
        pytest.param("Name=rock", id="wrong-case"),
        pytest.param("colour=", id="unknown-and-blank"),
    ],
)
def test_an_unknown_query_parameter_answers_400(
    client: TestClient, user_token: str, query: str
) -> None:
    """SRCH-08: a misspelt filter is reported, never silently ignored (even with a blank value)."""
    parameter = query.split("=")[0]

    assert_bad_search(client, user_token, query, parameter)


@pytest.mark.parametrize("parameter", ["price_min", "price_max"])
@pytest.mark.parametrize(
    "value",
    [
        pytest.param(10_000_001, id="max+1"),
        pytest.param(2**63, id="beyond-bigint"),
        pytest.param(10**20, id="twenty-digits"),
    ],
)
def test_a_price_filter_above_the_maximum_price_answers_400(
    client: TestClient, user_token: str, parameter: str, value: int
) -> None:
    """PLAN §3.0: price filters share the create bound, MAX_PRICE_PAISE (10 000 000).

    Without it a number too big for the database's integer was a 500.
    """
    assert_bad_search(client, user_token, f"{parameter}={value}", parameter)


@pytest.mark.parametrize("parameter", ["price_min", "price_max"])
def test_a_price_filter_at_the_maximum_price_is_accepted(
    client: TestClient, user_token: str, parameter: str
) -> None:
    """PLAN §3.0: the bound itself is allowed."""
    search(client, user_token, f"{parameter}=10000000")


# Moments that exist in their own offset but fall outside year 1..9999 once converted to UTC.
OUT_OF_UTC_RANGE = [
    pytest.param("0001-01-01T00:00:00%2B05:30", id="before-year-1-utc"),
    pytest.param("9999-12-31T23:59:59-05:00", id="after-year-9999-utc"),
]


@pytest.mark.parametrize("parameter", ["date_from", "date_to"])
@pytest.mark.parametrize("value", OUT_OF_UTC_RANGE)
def test_a_date_filter_outside_the_utc_range_answers_400(
    client: TestClient, user_token: str, parameter: str, value: str
) -> None:
    """PLAN §3.0: never a 500, even for a date UTC cannot represent."""
    assert_bad_search(client, user_token, f"{parameter}={value}", parameter)


def test_the_extreme_utc_dates_are_valid_filters(client: TestClient, user_token: str) -> None:
    """Only dates UTC cannot hold are refused: year 1 and year 9999 in UTC are fine."""
    query = "date_from=0001-01-01T00:00:00Z&date_to=9999-12-31T23:59:59Z"

    assert search(client, user_token, query) == []
