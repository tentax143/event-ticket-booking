"""Cross-origin access: CORS_ORIGINS lists the web origins allowed to call the API (PLAN §4).

The deployed app is served from one origin (host nginx sends /api/ to the API), so the default is
no cross-origin access at all. A frontend on another origin must be listed explicitly.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

APP_ORIGIN = "https://app.example.com"
ADMIN_ORIGIN = "https://admin.example.com"


def preflight(client: TestClient, origin: str, method: str = "PUT") -> dict[str, str]:
    """The headers of a browser's preflight for an authorised JSON ``method`` from ``origin``."""
    response = client.options(
        "/api/events/1",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    return dict(response.headers)


@pytest.fixture
def cors_client(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> Iterator[TestClient]:
    """An app configured from the environment, with two origins in CORS_ORIGINS."""
    monkeypatch.setenv("DATABASE_URL", settings.database_url)
    monkeypatch.setenv("JWT_SECRET", settings.jwt_secret)
    monkeypatch.setenv("CORS_ORIGINS", f" {APP_ORIGIN} ,{ADMIN_ORIGIN}")
    application = create_app(Settings(_env_file=None))
    with TestClient(application) as client:
        yield client
    application.state.engine.dispose()


def test_no_origin_may_call_the_api_cross_origin_by_default(client: TestClient) -> None:
    """Without CORS_ORIGINS, no response carries Access-Control-Allow-Origin."""
    assert "access-control-allow-origin" not in preflight(client, APP_ORIGIN)
    response = client.get("/api/health", headers={"Origin": APP_ORIGIN})
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("origin", [APP_ORIGIN, ADMIN_ORIGIN])
def test_each_origin_in_cors_origins_may_call_the_api(cors_client: TestClient, origin: str) -> None:
    """CORS_ORIGINS is a comma-separated list; spaces around each origin are ignored.

    A listed origin passes the preflight for authorised JSON requests with any method the API
    uses, and its responses name it in Access-Control-Allow-Origin.
    """
    headers = preflight(cors_client, origin, "DELETE")
    assert headers.get("access-control-allow-origin") == origin
    assert {"authorization", "content-type"} <= set(
        headers.get("access-control-allow-headers", "").lower().replace(" ", "").split(",")
    )
    response = cors_client.get("/api/health", headers={"Origin": origin})
    assert response.headers.get("access-control-allow-origin") == origin


def test_an_origin_not_in_cors_origins_gets_no_access(cors_client: TestClient) -> None:
    """Only the listed origins are allowed: never a wildcard."""
    other = "https://evil.example.com"
    assert "access-control-allow-origin" not in preflight(cors_client, other)
    response = cors_client.get("/api/health", headers={"Origin": other})
    assert "access-control-allow-origin" not in response.headers
