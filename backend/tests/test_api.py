from pathlib import Path

from fastapi.testclient import TestClient

from app.core.settings import get_settings
from app.main import create_app


def build_client(monkeypatch, tmp_path: Path) -> TestClient:
    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setenv("AUDIT_LOG_ENABLED", "true")
    monkeypatch.setenv("AUDIT_LOG_PATH", str(audit_path))
    get_settings.cache_clear()
    return TestClient(create_app())


def test_health_endpoint(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["weather_provider_configured"] is False


def test_schema_endpoint(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path)
    response = client.get("/api/v1/schema")

    assert response.status_code == 200
    body = response.json()
    assert "request_schema" in body
    assert "example_request" in body


def test_ingest_endpoint_normalizes_payload(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path)
    response = client.post(
        "/api/v1/ingest",
        json={
            "source": " Weather Station SP ",
            "timestamp": "2026-03-24T12:00:00Z",
            "data": {
                "Station Name": "  Estacao Central  ",
                "Readings": [{"Humidity Pct": 71}],
            },
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["normalized_data"]["source"] == "weather-station-sp"
    assert body["normalized_data"]["data"]["station_name"] == "Estacao Central"
    assert body["normalized_data"]["data"]["readings"][0]["humidity_pct"] == 71
    assert (tmp_path / "audit.jsonl").exists()


def test_ingest_endpoint_rejects_invalid_payload(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path)
    response = client.post(
        "/api/v1/ingest",
        json={
            "timestamp": "2026-03-24T12:00:00Z",
            "data": {"temperature_c": 28.5},
        },
    )

    assert response.status_code == 422
