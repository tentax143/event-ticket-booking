"""Create event: POST /api/events (PLAN §3.3, EVT)."""

from fastapi.testclient import TestClient

from tests.support import EVENTS_URL, VALID_EVENT, auth_header


def test_an_admin_creates_an_event_and_gets_it_back_with_an_id(
    client: TestClient, admin_token: str
) -> None:
    """EVT-01: 201 with every stored field and a server-generated integer id."""
    response = client.post(EVENTS_URL, json=VALID_EVENT, headers=auth_header(admin_token))

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body.get("id"), int)
    assert body == {"id": body["id"], **VALID_EVENT}
