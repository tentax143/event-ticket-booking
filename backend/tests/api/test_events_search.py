"""Search and filter: GET /api/events/search (PLAN §3.5, SRCH)."""

from collections.abc import Callable
from datetime import timedelta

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
