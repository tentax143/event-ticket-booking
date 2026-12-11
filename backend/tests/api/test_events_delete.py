"""Delete event: DELETE /api/events/{id} (PLAN §3.6, DEL)."""

from collections.abc import Callable

from fastapi.testclient import TestClient
from httpx2 import Response

from tests.support import EVENTS_URL, auth_header, list_events


def delete_event(client: TestClient, token: str, event_id: int) -> Response:
    """DELETE the event with ``event_id`` as the holder of ``token``."""
    return client.delete(f"{EVENTS_URL}/{event_id}", headers=auth_header(token))


def test_an_admin_deletes_an_event_without_bookings(
    client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """DEL-01: 204 with no body; the event leaves list and search, and only it is removed."""
    doomed = make_event(code="GONE-1", name="Rock Night")
    kept = make_event(code="KEEP-1", name="Rock Gala")

    response = delete_event(client, admin_token, doomed["id"])

    assert response.status_code == 204
    assert response.content == b""
    assert list_events(client, admin_token) == [kept]
    search = client.get(f"{EVENTS_URL}/search?name=rock", headers=auth_header(admin_token))
    assert search.json() == [kept]


def test_deleting_an_unknown_event_answers_404(client: TestClient, admin_token: str) -> None:
    """DEL-03: no event has this id."""
    response = delete_event(client, admin_token, 999)

    assert response.status_code == 404
    assert response.json() == {"code": "EVENT_NOT_FOUND", "detail": "No event has this id."}


def test_a_deleted_event_is_gone_for_update_and_delete(
    client: TestClient, admin_token: str, make_event: Callable[..., dict]
) -> None:
    """DEL-01: after the delete, PUT on the event and a second DELETE both answer 404."""
    event = make_event()
    delete_event(client, admin_token, event["id"])
    details = {
        field: value for field, value in event.items() if field not in ("id", "seats_available")
    }

    update = client.put(
        f"{EVENTS_URL}/{event['id']}", json=details, headers=auth_header(admin_token)
    )
    second_delete = delete_event(client, admin_token, event["id"])

    assert (update.status_code, update.json()["code"]) == (404, "EVENT_NOT_FOUND")
    assert (second_delete.status_code, second_delete.json()["code"]) == (404, "EVENT_NOT_FOUND")
