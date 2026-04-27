import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from app.core.settings import Settings
from app.services.forecast_export_smoke import (
    SMOKE_TEST_SNAPSHOT,
    build_expected_export_document,
    collect_json_differences,
    parse_gs_uri,
    run_forecast_export_smoke_test,
)


class FakeResponse:
    def __init__(self, status_code: int, payload: dict[str, object]) -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self) -> dict[str, object]:
        return self._payload


class FakeBlob:
    def __init__(self, payload_by_name: dict[str, str], object_name: str) -> None:
        self._payload_by_name = payload_by_name
        self._object_name = object_name

    def exists(self, client) -> bool:
        return self._object_name in self._payload_by_name

    def download_as_text(self) -> str:
        return self._payload_by_name[self._object_name]


class FakeBucket:
    def __init__(self, payload_by_name: dict[str, str]) -> None:
        self._payload_by_name = payload_by_name

    def blob(self, object_name: str) -> FakeBlob:
        return FakeBlob(self._payload_by_name, object_name)


class FakeStorageClient:
    def __init__(self, payload_by_name: dict[str, str]) -> None:
        self._payload_by_name = payload_by_name

    def bucket(self, bucket_name: str) -> FakeBucket:
        return FakeBucket(self._payload_by_name)


def build_settings(credentials_path: Path) -> Settings:
    return Settings(
        app_name="Modular Ingest API",
        app_env="test",
        api_prefix="/api/v1",
        cors_origins=("http://localhost:3000",),
        audit_log_enabled=True,
        audit_log_path=credentials_path.parent / "audit.jsonl",
        forecast_export_dir=credentials_path.parent / "exports",
        gcs_export_bucket="ct-ai-dataset",
        gcs_export_prefix="weather/exports",
        google_application_credentials=str(credentials_path),
        gcs_service_account_info=None,
        capitals_path=credentials_path.parent / "capitals.json",
        climatempo_api_key=None,
        climatempo_period_url="https://example.com/weather/forecast/period",
        climatempo_timeout_seconds=15.0,
    )


def test_build_expected_export_document_orders_rows_and_normalizes_values() -> None:
    snapshot = deepcopy(SMOKE_TEST_SNAPSHOT)
    saved_at = datetime(2026, 4, 27, 11, 32, 19, 400224, tzinfo=timezone.utc)

    document = build_expected_export_document(snapshot, saved_at=saved_at)

    capital_data = document["locations"]["Cuiaba - Mato Grosso"]["data"]
    assert [row["date"] for row in capital_data] == ["2026-04-16", "2026-04-17", "2026-04-18"]
    assert capital_data[0]["tmin"] == 21
    assert capital_data[1]["rain"] == 0
    assert capital_data[2]["night"] == "2rn"
    assert document["metadata"]["datetime"] == "2026-04-27T11:32:19.400Z"


def test_parse_gs_uri_and_collect_json_differences() -> None:
    bucket_name, object_name = parse_gs_uri("gs://ct-ai-dataset/weather/exports/weather-export.json")

    assert bucket_name == "ct-ai-dataset"
    assert object_name == "weather/exports/weather-export.json"
    assert collect_json_differences({"a": 1}, {"a": 2}) == ["$.a: expected 1, got 2"]


def test_run_forecast_export_smoke_test_validates_uploaded_document(tmp_path: Path) -> None:
    credentials_path = tmp_path / "service-account.json"
    credentials_path.write_text("{}", encoding="utf-8")
    settings = build_settings(credentials_path)
    saved_at = datetime(2026, 4, 27, 11, 32, 19, 400224, tzinfo=timezone.utc)
    expected_document = build_expected_export_document(SMOKE_TEST_SNAPSHOT, saved_at=saved_at)
    object_name = "weather/exports/weather-export-20260427T113219Z.json"
    payload_by_name = {
        object_name: json.dumps(expected_document, ensure_ascii=True),
    }

    def fake_http_post(url: str, payload: dict[str, object], timeout_seconds: float) -> FakeResponse:
        assert url == "http://localhost:8000/api/v1/weather/export"
        assert timeout_seconds == 30.0
        assert payload == SMOKE_TEST_SNAPSHOT
        return FakeResponse(
            200,
            {
                "status": "saved",
                "file_name": "weather-export-20260427T113219Z.json",
                "file_path": "gs://ct-ai-dataset/weather/exports/weather-export-20260427T113219Z.json",
                "gcs_uri": "gs://ct-ai-dataset/weather/exports/weather-export-20260427T113219Z.json",
                "saved_at": "2026-04-27T11:32:19.400224Z",
                "cities_count": 1,
            },
        )

    result = run_forecast_export_smoke_test(
        base_url="http://localhost:8000",
        settings=settings,
        http_post=fake_http_post,
        storage_client_factory=lambda _: FakeStorageClient(payload_by_name),
    )

    assert result.file_name == "weather-export-20260427T113219Z.json"
    assert result.gcs_uri == "gs://ct-ai-dataset/weather/exports/weather-export-20260427T113219Z.json"
    assert result.saved_at == saved_at
    assert result.export_document == expected_document
