import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.adapters.gcs_export import UploadedForecastExport
from app.core.settings import get_settings
from app.core.errors import StorageUploadError
from app.main import create_app
from app.services.forecast_export import EXPORT_PRESETS, ForecastExportService


SAMPLE_EXPORT_SNAPSHOT = {
    "period": {
        "start_date": "2026-04-16T00:00:00",
        "final_date": "2026-04-18T23:59:59",
    },
    "capitals": [
        {
            "capital": "Cuiaba - Mato Grosso",
            "utcOffset": -4,
            "coordinates": {"latitude": -15.596, "longitude": -56.097},
            "rows": [
                {
                    "date": "2026-04-16",
                    "tmin": "21",
                    "tmax": "30",
                    "rain": "0",
                    "dawn": "1",
                    "morning": "2",
                    "afternoon": "7",
                    "night": "4n",
                    "minima_invertida": "Tarde",
                },
                {
                    "date": "2026-04-17",
                    "tmin": "22",
                    "tmax": "31",
                    "rain": "",
                    "dawn": "3",
                    "morning": "4t",
                    "afternoon": "4t",
                    "night": "4n",
                    "minima_invertida": "",
                },
                {
                    "date": "2026-04-18",
                    "tmin": "23",
                    "tmax": "32",
                    "rain": "4",
                    "dawn": "4",
                    "morning": "4t",
                    "afternoon": "4",
                    "night": "2rn",
                    "minima_invertida": "Noite",
                },
            ],
        }
    ],
}


class FakeGcsUploader:
    uploads: list[dict[str, str]] = []

    def __init__(self, *, bucket_name: str, object_prefix: str, credentials_path: Path) -> None:
        self.bucket_name = bucket_name
        self.object_prefix = object_prefix
        self.credentials_path = credentials_path

    def upload_json(self, *, base_file_name: str, payload: str) -> UploadedForecastExport:
        object_name = f"{self.object_prefix}/{base_file_name}" if self.object_prefix else base_file_name
        self.__class__.uploads.append(
            {
                "bucket_name": self.bucket_name,
                "object_prefix": self.object_prefix,
                "credentials_path": str(self.credentials_path),
                "base_file_name": base_file_name,
                "payload": payload,
            }
        )
        return UploadedForecastExport(
            file_name=base_file_name,
            gcs_uri=f"gs://{self.bucket_name}/{object_name}",
        )


class FailingGcsUploader:
    def __init__(self, *, bucket_name: str, object_prefix: str, credentials_path: Path) -> None:
        self.bucket_name = bucket_name

    def upload_json(self, *, base_file_name: str, payload: str) -> UploadedForecastExport:
        raise StorageUploadError(f"Failed to upload weather export to gs://{self.bucket_name}/{base_file_name}")


def build_client(monkeypatch, tmp_path: Path, uploader_class=FakeGcsUploader) -> TestClient:
    audit_path = tmp_path / "audit.jsonl"
    export_dir = tmp_path / "exports"
    credentials_path = tmp_path / "gcp-export.json"
    credentials_path.write_text("{}", encoding="utf-8")
    monkeypatch.setattr("app.core.settings._candidate_env_paths", lambda backend_root: ())
    monkeypatch.setenv("AUDIT_LOG_ENABLED", "true")
    monkeypatch.setenv("AUDIT_LOG_PATH", str(audit_path))
    monkeypatch.setenv("FORECAST_EXPORT_DIR", str(export_dir))
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(credentials_path))
    monkeypatch.setenv("GCS_EXPORT_BUCKET", "ct-ai-dataset")
    monkeypatch.setenv("GCS_EXPORT_PREFIX", "weather/exports")
    monkeypatch.setattr("app.main.GcsForecastExportUploader", uploader_class)
    FakeGcsUploader.uploads = []
    get_settings.cache_clear()
    return TestClient(create_app())


def test_forecast_export_service_saves_locations_with_ordered_data_list(tmp_path: Path) -> None:
    uploads: list[dict[str, str]] = []

    class FakeUploader:
        def upload_json(self, *, base_file_name: str, payload: str) -> UploadedForecastExport:
            uploads.append({"base_file_name": base_file_name, "payload": payload})
            return UploadedForecastExport(
                file_name=base_file_name,
                gcs_uri=f"gs://ct-ai-dataset/weather/exports/{base_file_name}",
            )

    service = ForecastExportService(
        output_dir=tmp_path,
        now_provider=lambda: datetime(2026, 4, 16, 14, 22, 33, tzinfo=timezone.utc),
        gcs_export_uploader_factory=lambda: FakeUploader(),
    )
    payload = deepcopy(SAMPLE_EXPORT_SNAPSHOT)
    payload["capitals"][0]["rows"] = list(reversed(payload["capitals"][0]["rows"]))

    result = service.export_snapshot(payload)

    assert result.status == "saved"
    assert result.file_name == "weather-export-20260416T142233Z.json"
    assert result.file_path == "gs://ct-ai-dataset/weather/exports/weather-export-20260416T142233Z.json"
    assert result.gcs_uri == result.file_path
    assert uploads[0]["base_file_name"] == result.file_name
    saved_payload = json.loads(uploads[0]["payload"])
    assert saved_payload == {
        "metadata": {
            "datetime": "2026-04-16T14:22:33.000Z",
            "presets": EXPORT_PRESETS,
        },
        "period": {
            "start_date": "2026-04-16T00:00:00",
            "final_date": "2026-04-18T23:59:59",
        },
        "locations": {
            "Cuiaba - Mato Grosso": {
                "utcOffset": -4,
                "coordinates": {"latitude": -15.596, "longitude": -56.097},
                "data": [
                    {
                        "date": "2026-04-16",
                        "tmin": 21,
                        "tmax": 30,
                        "rain": 0,
                        "dawn": "1",
                        "morning": "2",
                        "afternoon": "7",
                        "night": "4n",
                        "minima_invertida": "Tarde",
                    },
                    {
                        "date": "2026-04-17",
                        "tmin": 22,
                        "tmax": 31,
                        "rain": 0,
                        "dawn": "3",
                        "morning": "4t",
                        "afternoon": "4t",
                        "night": "4n",
                        "minima_invertida": "",
                    },
                    {
                        "date": "2026-04-18",
                        "tmin": 23,
                        "tmax": 32,
                        "rain": 4,
                        "dawn": "4",
                        "morning": "4t",
                        "afternoon": "4",
                        "night": "2rn",
                        "minima_invertida": "Noite",
                    },
                ],
            }
        }
    }


def test_forecast_export_service_rejects_duplicate_dates_per_capital(tmp_path: Path) -> None:
    service = ForecastExportService(
        output_dir=tmp_path,
        gcs_export_uploader_factory=lambda: FakeGcsUploader(
            bucket_name="ct-ai-dataset",
            object_prefix="weather/exports",
            credentials_path=tmp_path / "fake.json",
        ),
    )
    payload = deepcopy(SAMPLE_EXPORT_SNAPSHOT)
    payload["capitals"][0]["rows"][1]["date"] = payload["capitals"][0]["rows"][0]["date"]

    try:
        service.export_snapshot(payload)
    except ValueError as exc:
        assert "Duplicate date" in str(exc)
    else:
        raise AssertionError("Expected duplicate dates to be rejected")


def test_weather_export_endpoint_saves_file(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path)

    response = client.post("/api/v1/weather/export", json=SAMPLE_EXPORT_SNAPSHOT)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "saved"
    assert body["file_name"].startswith("weather-export-")
    assert body["file_name"].endswith(".json")
    assert body["cities_count"] == 1
    assert body["file_path"] == body["gcs_uri"]
    assert body["gcs_uri"].startswith("gs://ct-ai-dataset/weather/exports/")
    saved_payload = json.loads(FakeGcsUploader.uploads[0]["payload"])
    assert saved_payload["metadata"]["presets"] == EXPORT_PRESETS
    assert saved_payload["locations"]["Cuiaba - Mato Grosso"]["data"][0]["tmin"] == 21
    assert saved_payload["locations"]["Cuiaba - Mato Grosso"]["data"][0]["tmax"] == 30
    assert saved_payload["locations"]["Cuiaba - Mato Grosso"]["data"][0]["rain"] == 0
    assert saved_payload["locations"]["Cuiaba - Mato Grosso"]["data"][0]["minima_invertida"] == "Tarde"
    assert saved_payload["locations"]["Cuiaba - Mato Grosso"]["data"][1]["minima_invertida"] == ""
    assert saved_payload["locations"]["Cuiaba - Mato Grosso"]["data"][2]["minima_invertida"] == "Noite"


def test_weather_export_endpoint_rejects_invalid_rain(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path)
    payload = deepcopy(SAMPLE_EXPORT_SNAPSHOT)
    payload["capitals"][0]["rows"][0]["rain"] = "abc"

    response = client.post("/api/v1/weather/export", json=payload)

    assert response.status_code == 422
    assert "rain must be numeric" in response.json()["detail"]


def test_weather_export_endpoint_rejects_invalid_tmin(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path)
    payload = deepcopy(SAMPLE_EXPORT_SNAPSHOT)
    payload["capitals"][0]["rows"][0]["tmin"] = "abc"

    response = client.post("/api/v1/weather/export", json=payload)

    assert response.status_code == 422
    assert "tmin must be numeric" in response.json()["detail"]


def test_weather_export_endpoint_returns_503_when_gcs_credentials_are_missing(monkeypatch, tmp_path: Path) -> None:
    audit_path = tmp_path / "audit.jsonl"
    export_dir = tmp_path / "exports"
    monkeypatch.setattr("app.core.settings._candidate_env_paths", lambda backend_root: ())
    monkeypatch.setenv("AUDIT_LOG_ENABLED", "true")
    monkeypatch.setenv("AUDIT_LOG_PATH", str(audit_path))
    monkeypatch.setenv("FORECAST_EXPORT_DIR", str(export_dir))
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.setenv("GCS_EXPORT_BUCKET", "ct-ai-dataset")
    monkeypatch.setenv("GCS_EXPORT_PREFIX", "weather/exports")
    monkeypatch.delenv("type", raising=False)
    monkeypatch.delenv("project_id", raising=False)
    monkeypatch.delenv("private_key_id", raising=False)
    monkeypatch.delenv("private_key", raising=False)
    monkeypatch.delenv("client_email", raising=False)
    monkeypatch.delenv("client_id", raising=False)
    monkeypatch.delenv("auth_uri", raising=False)
    monkeypatch.delenv("token_uri", raising=False)
    monkeypatch.delenv("auth_provider_x509_cert_url", raising=False)
    monkeypatch.delenv("client_x509_cert_url", raising=False)
    monkeypatch.delenv("universe_domain", raising=False)
    get_settings.cache_clear()
    client = TestClient(create_app())

    response = client.post("/api/v1/weather/export", json=SAMPLE_EXPORT_SNAPSHOT)

    assert response.status_code == 503
    assert "credentials are not configured" in response.json()["detail"]


def test_weather_export_endpoint_returns_502_when_gcs_upload_fails(monkeypatch, tmp_path: Path) -> None:
    client = build_client(monkeypatch, tmp_path, uploader_class=FailingGcsUploader)

    response = client.post("/api/v1/weather/export", json=SAMPLE_EXPORT_SNAPSHOT)

    assert response.status_code == 502
    assert "Failed to upload weather export" in response.json()["detail"]
