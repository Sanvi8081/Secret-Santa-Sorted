from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

client = TestClient(app)


def test_health_returns_expected_response() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"status", "service", "version", "environment"}
    assert payload["status"] == "ok"
    assert isinstance(payload["service"], str)
    assert isinstance(payload["version"], str)
    assert isinstance(payload["environment"], str)


def test_unknown_route_returns_404() -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404


def test_cors_allows_configured_origin() -> None:
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 200
    assert response.headers["access-control-Allow-Origin"] == "http://localhost:5173"


def test_cors_rejects_disallowed_origin() -> None:
    response = client.get("/health", headers={"Origin": "http://example.com"})

    assert response.status_code == 200
    assert "access-control-Allow-Origin" not in response.headers


def test_cors_origins_parse_comma_separated_environment(monkeypatch) -> None:
    monkeypatch.setenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173, https://example.com",
    )
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.cors_allowed_origins == [
        "http://localhost:5173",
        "https://example.com",
    ]

    get_settings.cache_clear()
