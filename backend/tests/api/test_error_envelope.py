"""The shared error envelope (PLAN §3.12, §5.5)."""

from fastapi.testclient import TestClient


def test_invalid_request_body_returns_400_with_field_level_errors(client: TestClient) -> None:
    """ERR-01: validation failures answer 400 (not FastAPI's default 422) in the envelope."""
    response = client.post(
        "/api/auth/register", json={"name": "Alice Smith", "password": "correct-horse-42"}
    )

    assert response.status_code == 400
    body = response.json()
    assert set(body) == {"code", "detail", "errors"}
    assert body["code"] == "VALIDATION_ERROR"
    assert isinstance(body["detail"], str)
    assert {"field", "message"} <= set(body["errors"][0])
    assert "email" in [error["field"] for error in body["errors"]]


def test_an_unknown_route_answers_404_not_found_in_the_envelope(client: TestClient) -> None:
    """ERR-01: a missing route uses its own code, so it can never pass for a missing resource."""
    response = client.get("/api/no-such-route")

    assert response.status_code == 404
    assert set(response.json()) == {"code", "detail"}
    assert response.json()["code"] == "NOT_FOUND"


def test_a_wrong_method_answers_405_in_the_envelope_and_keeps_its_headers(
    client: TestClient,
) -> None:
    """ERR-01: 405 METHOD_NOT_ALLOWED, with the framework's Allow header preserved."""
    response = client.delete("/api/health")

    assert response.status_code == 405
    assert response.json()["code"] == "METHOD_NOT_ALLOWED"
    assert "GET" in response.headers["Allow"]
