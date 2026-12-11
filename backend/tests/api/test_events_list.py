"""List upcoming events: GET /api/events (PLAN §3.4, LIST)."""

from fastapi.testclient import TestClient

from tests.support import EVENTS_URL, auth_header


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
