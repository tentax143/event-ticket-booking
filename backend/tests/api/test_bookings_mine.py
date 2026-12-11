"""My bookings: GET /api/bookings/me (PLAN §3.9, MY)."""

from fastapi.testclient import TestClient

from tests.support import auth_header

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
