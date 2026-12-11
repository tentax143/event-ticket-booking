"""List upcoming events: GET /api/events (PLAN §3.4, LIST)."""

from collections.abc import Callable
from datetime import timedelta

from fastapi.testclient import TestClient

from tests.support import EVENTS_URL, FixedClock, auth_header, iso


def test_listing_events_without_a_token_answers_401(client: TestClient) -> None:
    """LIST-01: every event endpoint is protected, so no token means 401."""
    response = client.get(EVENTS_URL)

    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"


def test_no_upcoming_events_is_an_empty_list(client: TestClient, user_token: str) -> None:
    """LIST-05: with nothing to show, the answer is 200 and []."""
    response = client.get(EVENTS_URL, headers=auth_header(user_token))

    assert response.status_code == 200
    assert response.json() == []


def test_an_admin_can_list_events_like_any_user(client: TestClient, admin_token: str) -> None:
    """ROLE-04 (list): admins can use every user endpoint."""
    response = client.get(EVENTS_URL, headers=auth_header(admin_token))

    assert response.status_code == 200


def list_events(client: TestClient, token: str) -> list[dict]:
    """GET /api/events as the holder of ``token``, asserting 200."""
    response = client.get(EVENTS_URL, headers=auth_header(token))
    assert response.status_code == 200, response.text
    return response.json()


def test_only_events_starting_after_now_are_listed(
    client: TestClient, user_token: str, clock: FixedClock, make_event: Callable[..., dict]
) -> None:
    """LIST-02: past events and an event starting exactly now are not upcoming.

    Past events are made the PLAN §3.0 way: created through the API, then the clock moves on.
    """
    make_event(code="PAST-1", starts_at=iso(clock.now() + timedelta(minutes=30)))
    make_event(code="NOW-1", starts_at=iso(clock.now() + timedelta(hours=1)))
    upcoming = make_event(code="SOON-1", starts_at=iso(clock.now() + timedelta(hours=2)))

    clock.advance(timedelta(hours=1))

    assert list_events(client, user_token) == [upcoming]


def test_a_sold_out_upcoming_event_is_still_listed(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """LIST-04: an event with 0 seats left is listed, so the UI can show it as sold out."""
    sold_out = make_event(code="FULL-1", seats_available=0)

    assert list_events(client, user_token) == [sold_out]


def test_events_are_ordered_by_start_then_by_id(
    client: TestClient, user_token: str, clock: FixedClock, make_event: Callable[..., dict]
) -> None:
    """LIST-03: soonest first; events starting at the same moment keep their creation order."""
    at = {hours: iso(clock.now() + timedelta(hours=hours)) for hours in (1, 2, 3)}
    late = make_event(code="LATE-1", starts_at=at[3])
    early_first = make_event(code="EARLY-1", starts_at=at[1])
    middle = make_event(code="MID-1", starts_at=at[2])
    early_second = make_event(code="EARLY-2", starts_at=at[1])

    assert list_events(client, user_token) == [early_first, early_second, middle, late]
