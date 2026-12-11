"""Create event: POST /api/events (PLAN §3.3, EVT)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.support import EVENTS_URL, VALID_EVENT, auth_header, event_count


def test_an_admin_creates_an_event_and_gets_it_back_with_an_id(
    client: TestClient, admin_token: str
) -> None:
    """EVT-01: 201 with every stored field and a server-generated integer id."""
    response = client.post(EVENTS_URL, json=VALID_EVENT, headers=auth_header(admin_token))

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body.get("id"), int)
    assert body == {"id": body["id"], **VALID_EVENT}


def post_event(client: TestClient, token: str, **changes: object) -> Response:
    """POST VALID_EVENT with ``changes`` applied (a value of None removes the field)."""
    body = {**VALID_EVENT, **changes}
    body = {field: value for field, value in body.items() if value is not None}
    return client.post(EVENTS_URL, json=body, headers=auth_header(token))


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
