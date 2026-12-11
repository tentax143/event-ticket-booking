"""My bookings: GET /api/bookings/me (PLAN §3.9, MY)."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from tests.support import EVENTS_URL, auth_header, login, register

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
