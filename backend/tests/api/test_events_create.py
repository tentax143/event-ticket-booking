"""Create event: POST /api/events (PLAN §3.3, EVT)."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.support import (
    EVENTS_URL,
    VALID_EVENT,
    FixedClock,
    auth_header,
    event_count,
    iso,
    post_event,
)


def test_an_admin_creates_an_event_and_gets_it_back_with_an_id(
    client: TestClient, admin_token: str
) -> None:
    """EVT-01: 201 with every stored field and a server-generated integer id."""
    response = client.post(EVENTS_URL, json=VALID_EVENT, headers=auth_header(admin_token))

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body.get("id"), int)
    assert body == {"id": body["id"], **VALID_EVENT}


def test_an_event_code_is_stored_in_upper_case(client: TestClient, admin_token: str) -> None:
    """EVT-02: codes are case-insensitive, so they are stored (and returned) upper-cased."""
    response = post_event(client, admin_token, code="rock-2027")

    assert response.status_code == 201
    assert response.json()["code"] == "ROCK-2027"


def test_a_code_differing_only_in_case_is_taken(
    app: FastAPI, client: TestClient, admin_token: str
) -> None:
    """EVT-02: "rock-2027" when ROCK-2027 exists -> 409 EVENT_CODE_TAKEN, no event created."""
    assert post_event(client, admin_token, code="ROCK-2027").status_code == 201

    response = post_event(client, admin_token, code="rock-2027", name="Another Night")

    assert response.status_code == 409
    assert response.json()["code"] == "EVENT_CODE_TAKEN"
    assert event_count(app) == 1


@pytest.mark.parametrize(
    "code",
    [
        pytest.param("ß-rock", id="non-ascii"),
        pytest.param("---", id="only-hyphens"),
        pytest.param("-abc", id="leading-hyphen"),
        pytest.param("ab", id="2-chars"),
        pytest.param("a" * 21, id="21-chars"),
        pytest.param("ro ck", id="inner-space"),
        pytest.param("rock_1", id="underscore"),
        pytest.param("", id="empty"),
    ],
)
def test_a_malformed_code_is_rejected_with_400(
    app: FastAPI, client: TestClient, admin_token: str, code: str
) -> None:
    """EVT-02: the trimmed code must match ^[A-Za-z0-9][A-Za-z0-9-]{2,19}$ (ASCII only)."""
    response = post_event(client, admin_token, code=code)

    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert "code" in [error["field"] for error in response.json()["errors"]]
    assert event_count(app) == 0


@pytest.mark.parametrize(
    ("code", "stored"),
    [
        pytest.param("abc", "ABC", id="3-chars"),
        pytest.param("a" * 20, "A" * 20, id="20-chars"),
        pytest.param("  rock-1  ", "ROCK-1", id="trimmed"),
    ],
)
def test_a_well_formed_code_is_accepted_trimmed(
    client: TestClient, admin_token: str, code: str, stored: str
) -> None:
    """EVT-02: the length limits are allowed, and surrounding spaces are not part of the code."""
    response = post_event(client, admin_token, code=code)

    assert response.status_code == 201
    assert response.json()["code"] == stored


def assert_rejected(app: FastAPI, response: Response, field: str) -> None:
    """400 VALIDATION_ERROR naming ``field``, and no event was created (EVT-03)."""
    assert response.status_code == 400, response.text
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert field in [error["field"] for error in response.json()["errors"]]
    assert event_count(app) == 0


@pytest.mark.parametrize("field", list(VALID_EVENT))
def test_a_missing_field_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, field: str
) -> None:
    """EVT-03: every field is required."""
    assert_rejected(app, post_event(client, admin_token, **{field: None}), field)


@pytest.mark.parametrize(
    ("field", "value"),
    [pytest.param("id", 99, id="client-supplied-id"), pytest.param("featured", True, id="other")],
)
def test_an_unknown_field_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, field: str, value: object
) -> None:
    """EVT-03: unknown fields, such as a client-supplied id, are an error, never dropped."""
    assert_rejected(app, post_event(client, admin_token, **{field: value}), field)


@pytest.mark.parametrize("field", ["name", "venue"])
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("", id="empty"),
        pytest.param("   ", id="blank"),
        pytest.param("x" * 201, id="201"),
    ],
)
def test_a_blank_or_too_long_name_or_venue_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, field: str, value: str
) -> None:
    """EVT-03: name and venue hold 1 to 200 characters after trimming."""
    assert_rejected(app, post_event(client, admin_token, **{field: value}), field)


@pytest.mark.parametrize("field", ["name", "venue"])
@pytest.mark.parametrize(
    ("value", "stored"),
    [
        pytest.param("x" * 200, "x" * 200, id="200"),
        pytest.param("  Rock Night  ", "Rock Night", id="trimmed"),
    ],
)
def test_a_name_or_venue_is_stored_trimmed_up_to_200_characters(
    client: TestClient, admin_token: str, field: str, value: str, stored: str
) -> None:
    """EVT-03: the 200-character limit itself is allowed; surrounding spaces are dropped."""
    response = post_event(client, admin_token, **{field: value})

    assert response.status_code == 201
    assert response.json()[field] == stored


@pytest.mark.parametrize("category", ["jazz", "Concert", "", "concerts"])
def test_an_unknown_category_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, category: str
) -> None:
    """EVT-03: the category is one of a fixed list, matched exactly (PLAN §8.12)."""
    assert_rejected(app, post_event(client, admin_token, category=category), "category")


@pytest.mark.parametrize("category", ["concert", "conference", "sports", "theatre", "other"])
def test_every_listed_category_is_accepted(
    client: TestClient, admin_token: str, category: str
) -> None:
    """EVT-03: concert, conference, sports, theatre and other."""
    response = post_event(client, admin_token, category=category)

    assert response.status_code == 201
    assert response.json()["category"] == category


@pytest.mark.parametrize(
    "starts_at",
    [
        pytest.param("2027-03-15T14:00:00", id="no-offset"),
        pytest.param("2027-03-15", id="date-only"),
        pytest.param("next friday", id="not-a-date"),
    ],
)
def test_a_start_time_without_an_offset_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, starts_at: str
) -> None:
    """EVT-03: starts_at needs an explicit offset (Z or +05:30), so it is one exact instant."""
    assert_rejected(app, post_event(client, admin_token, starts_at=starts_at), "starts_at")


def test_a_start_time_with_an_offset_is_returned_as_the_same_instant_in_utc(
    client: TestClient, admin_token: str
) -> None:
    """EVT-01 + PLAN §8.1: 19:30 at +05:30 is stored and returned as 14:00Z, the same instant."""
    response = post_event(client, admin_token, starts_at="2027-03-15T19:30:00+05:30")

    assert response.status_code == 201
    assert response.json()["starts_at"] == "2027-03-15T14:00:00Z"


@pytest.mark.parametrize(
    "offset",
    [pytest.param(timedelta(0), id="exactly-now"), pytest.param(-timedelta(minutes=1), id="past")],
)
def test_a_start_time_not_after_now_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, clock: FixedClock, offset: timedelta
) -> None:
    """EVT-03: a new event must start after the domain "now"; starting exactly now is too late."""
    response = post_event(client, admin_token, starts_at=iso(clock.now() + offset))

    assert_rejected(app, response, "starts_at")


def test_a_start_one_second_after_now_is_accepted(
    client: TestClient, admin_token: str, clock: FixedClock
) -> None:
    """EVT-03: the boundary — one second after "now" is in the future."""
    response = post_event(client, admin_token, starts_at=iso(clock.now() + timedelta(seconds=1)))

    assert response.status_code == 201


def test_a_start_exactly_five_years_ahead_is_accepted(
    client: TestClient, admin_token: str, clock: FixedClock
) -> None:
    """EVT-03 (bound, PLAN §3.0): the same calendar moment five years after "now" is allowed."""
    five_years_ahead = clock.now().replace(year=clock.now().year + 5)

    response = post_event(client, admin_token, starts_at=iso(five_years_ahead))

    assert response.status_code == 201


def test_a_start_more_than_five_years_ahead_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, clock: FixedClock
) -> None:
    """EVT-03 (bound + 1, PLAN §3.0): one second past five years ahead is too far."""
    too_far = clock.now().replace(year=clock.now().year + 5) + timedelta(seconds=1)

    assert_rejected(app, post_event(client, admin_token, starts_at=iso(too_far)), "starts_at")


# PLAN §3.0 bounds, written out here so the test states the contract independently of the app.
INTEGER_BOUNDS = [
    pytest.param("ticket_price_paise", 10_000_000, id="price"),
    pytest.param("seats_available", 100_000, id="seats"),
]


@pytest.mark.parametrize(("field", "maximum"), INTEGER_BOUNDS)
@pytest.mark.parametrize(
    "bad",
    [
        pytest.param(lambda maximum: -1, id="negative"),
        pytest.param(lambda maximum: maximum + 1, id="max+1"),
        pytest.param(lambda maximum: 2.5, id="fraction"),
        pytest.param(lambda maximum: 2.0, id="float"),
        pytest.param(lambda maximum: "2", id="string"),
        pytest.param(lambda maximum: True, id="boolean"),
    ],
)
def test_a_price_or_seat_count_that_is_not_a_whole_number_in_range_is_rejected(
    app: FastAPI,
    client: TestClient,
    admin_token: str,
    field: str,
    maximum: int,
    bad: Callable[[int], object],
) -> None:
    """EVT-03 + PLAN §8.10: a JSON integer from 0 to the bound; 2.0, "2" and true are refused."""
    assert_rejected(app, post_event(client, admin_token, **{field: bad(maximum)}), field)


@pytest.mark.parametrize(("field", "maximum"), INTEGER_BOUNDS)
@pytest.mark.parametrize("pick", [pytest.param(min, id="zero"), pytest.param(max, id="max")])
def test_zero_and_the_maximum_are_accepted(
    client: TestClient, admin_token: str, field: str, maximum: int, pick: Callable
) -> None:
    """EVT-03: both ends are allowed; zero seats lets an event be announced before it sells."""
    value = pick(0, maximum)

    response = post_event(client, admin_token, **{field: value})

    assert response.status_code == 201
    assert response.json()[field] == value


@pytest.mark.parametrize("starts_at", ["0001-01-01T00:00:00+05:30", "9999-12-31T23:59:59-05:00"])
def test_a_start_time_outside_the_utc_range_is_rejected(
    app: FastAPI, client: TestClient, admin_token: str, starts_at: str
) -> None:
    """PLAN §3.0: a start that UTC cannot represent is a 400, never a 500."""
    assert_rejected(app, post_event(client, admin_token, starts_at=starts_at), "starts_at")
