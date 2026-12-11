"""My bookings: GET /api/bookings/me (PLAN §3.9, MY)."""

from collections.abc import Callable
from datetime import timedelta

from fastapi.testclient import TestClient

from tests.support import EVENTS_URL, FixedClock, auth_header, login, register

MY_BOOKINGS_URL = "/api/bookings/me"


def my_bookings(client: TestClient, token: str) -> list[dict]:
    """GET the caller's bookings as the holder of ``token``, asserting 200."""
    response = client.get(MY_BOOKINGS_URL, headers=auth_header(token))
    assert response.status_code == 200, response.text
    return response.json()


def test_my_bookings_without_a_token_answers_401(client: TestClient) -> None:
    """MY-04: the list is per user, so it needs a token."""
    response = client.get(MY_BOOKINGS_URL)

    assert (response.status_code, response.json()["code"]) == (401, "NOT_AUTHENTICATED")


def test_no_bookings_is_an_empty_list(client: TestClient, user_token: str) -> None:
    """MY-04: a user who has booked nothing gets 200 []."""
    assert my_bookings(client, user_token) == []


BOB = {"name": "Bob Jones", "email": "bob@example.com", "password": "battery-staple-42"}


def book(client: TestClient, token: str, event_id: int, tickets: int = 1) -> dict:
    """Book ``tickets`` for the event as the holder of ``token``, asserting 201."""
    response = client.post(
        f"{EVENTS_URL}/{event_id}/book", json={"tickets": tickets}, headers=auth_header(token)
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_each_user_sees_only_their_own_bookings(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """MY-01 + MY-03: two users, each sees just theirs, as booked: event summary, stored totals."""
    register(client, BOB)
    bob_token = login(client, BOB)
    event = make_event(ticket_price_paise=2_500)
    alices = book(client, user_token, event["id"], tickets=2)
    bobs = book(client, bob_token, event["id"], tickets=3)

    assert my_bookings(client, user_token) == [alices]
    assert my_bookings(client, bob_token) == [bobs]
    assert bobs["total_price_paise"] == 7_500
    assert set(bobs["event"]) == {"id", "code", "name", "venue", "category", "starts_at"}


def test_bookings_are_newest_first_by_booking_time_not_id(
    client: TestClient,
    user_token: str,
    clock: FixedClock,
    make_event: Callable[..., dict],
) -> None:
    """MY-02 (a): A booked at T+1min, then B at T; A is newer, so first, despite B's higher id."""
    event = make_event()
    clock.advance(timedelta(minutes=1))
    a = book(client, user_token, event["id"])
    clock.advance(timedelta(minutes=-1))
    b = book(client, user_token, event["id"])

    assert b["id"] > a["id"]
    assert my_bookings(client, user_token) == [a, b]


def test_bookings_made_at_the_same_instant_put_the_higher_id_first(
    client: TestClient, user_token: str, make_event: Callable[..., dict]
) -> None:
    """MY-02 (b): with equal booked_at, the later booking (higher id) comes first."""
    event = make_event()
    first = book(client, user_token, event["id"])
    second = book(client, user_token, event["id"])

    assert my_bookings(client, user_token) == [second, first]
