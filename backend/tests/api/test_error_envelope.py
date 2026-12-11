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
