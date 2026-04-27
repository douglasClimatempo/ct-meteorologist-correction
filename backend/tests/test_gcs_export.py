import json
from pathlib import Path

from app.adapters.gcs_export import GcsCredentialResolver, GcsForecastExportUploader
from app.core.errors import StorageConfigurationError


SERVICE_ACCOUNT_INFO = {
    "type": "service_account",
    "project_id": "project-id",
    "private_key_id": "private-key-id",
    "private_key": "-----BEGIN PRIVATE KEY-----\\nabc\\n-----END PRIVATE KEY-----\\n",
    "client_email": "export@example.com",
    "client_id": "123",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_x509_cert_url": "https://example.com/cert",
    "universe_domain": "googleapis.com",
}


class FakeBlob:
    def __init__(self, bucket, name: str) -> None:
        self._bucket = bucket
        self._name = name

    def exists(self, client) -> bool:
        return self._name in self._bucket.existing_names

    def upload_from_string(self, payload: str, content_type: str) -> None:
        self._bucket.uploads[self._name] = {
            "payload": payload,
            "content_type": content_type,
        }


class FakeBucket:
    def __init__(self, existing_names: set[str] | None = None) -> None:
        self.existing_names = existing_names or set()
        self.uploads: dict[str, dict[str, str]] = {}

    def blob(self, name: str) -> FakeBlob:
        return FakeBlob(self, name)


class FakeStorageClient:
    def __init__(self, bucket: FakeBucket) -> None:
        self._bucket = bucket
        self.bucket_name: str | None = None

    def bucket(self, bucket_name: str) -> FakeBucket:
        self.bucket_name = bucket_name
        return self._bucket


def test_gcs_credential_resolver_materializes_service_account_file(tmp_path: Path) -> None:
    credential_path = tmp_path / "service-account.json"
    resolver = GcsCredentialResolver(
        google_application_credentials=None,
        service_account_info=SERVICE_ACCOUNT_INFO,
        temp_path=credential_path,
    )

    resolved_path = resolver.resolve_path()

    assert resolved_path == credential_path
    assert credential_path.exists()
    materialized_payload = json.loads(credential_path.read_text(encoding="utf-8"))
    assert materialized_payload["client_email"] == "export@example.com"
    assert materialized_payload["private_key"] == "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----\n"


def test_gcs_credential_resolver_prefers_existing_credentials_file(tmp_path: Path) -> None:
    credential_path = tmp_path / "existing-service-account.json"
    credential_path.write_text("{}", encoding="utf-8")
    resolver = GcsCredentialResolver(
        google_application_credentials=str(credential_path),
        service_account_info=SERVICE_ACCOUNT_INFO,
    )

    resolved_path = resolver.resolve_path()

    assert resolved_path == credential_path


def test_gcs_credential_resolver_rejects_missing_service_account_fields(tmp_path: Path) -> None:
    resolver = GcsCredentialResolver(
        google_application_credentials=None,
        service_account_info={**SERVICE_ACCOUNT_INFO, "private_key": None},
        temp_path=tmp_path / "service-account.json",
    )

    try:
        resolver.resolve_path()
    except StorageConfigurationError as exc:
        assert "private_key" in str(exc)
    else:
        raise AssertionError("Expected service account validation to fail when a field is missing")


def test_gcs_forecast_export_uploader_uses_prefix_and_suffix_for_existing_object(tmp_path: Path) -> None:
    credentials_path = tmp_path / "service-account.json"
    credentials_path.write_text("{}", encoding="utf-8")
    bucket = FakeBucket(existing_names={"weather/exports/weather-export-20260424T130000Z.json"})
    client = FakeStorageClient(bucket)
    uploader = GcsForecastExportUploader(
        bucket_name="ct-ai-dataset",
        object_prefix="weather/exports",
        credentials_path=credentials_path,
        client_factory=lambda _: client,
    )

    result = uploader.upload_json(
        base_file_name="weather-export-20260424T130000Z.json",
        payload='{"ok": true}\n',
    )

    assert client.bucket_name == "ct-ai-dataset"
    assert result.file_name == "weather-export-20260424T130000Z-2.json"
    assert result.gcs_uri == "gs://ct-ai-dataset/weather/exports/weather-export-20260424T130000Z-2.json"
    assert bucket.uploads["weather/exports/weather-export-20260424T130000Z-2.json"]["content_type"] == (
        "application/json; charset=utf-8"
    )
