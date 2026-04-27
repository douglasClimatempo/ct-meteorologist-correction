import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from google.cloud import storage

from app.core.errors import StorageConfigurationError, StorageUploadError
from app.core.settings import GCS_SERVICE_ACCOUNT_ENV_KEYS


SERVICE_ACCOUNT_TEMP_PATH = Path("/tmp/gcp-export-service-account.json")


@dataclass(frozen=True, slots=True)
class UploadedForecastExport:
    file_name: str
    gcs_uri: str


class GcsCredentialResolver:
    def __init__(
        self,
        *,
        google_application_credentials: str | None,
        service_account_info: Mapping[str, str | None] | None,
        temp_path: Path = SERVICE_ACCOUNT_TEMP_PATH,
    ) -> None:
        self._google_application_credentials = google_application_credentials
        self._service_account_info = service_account_info
        self._temp_path = temp_path

    def resolve_path(self) -> Path:
        if self._google_application_credentials:
            credential_path = Path(self._google_application_credentials)
            if not credential_path.exists():
                raise StorageConfigurationError("GOOGLE_APPLICATION_CREDENTIALS does not point to an existing file")
            return credential_path

        if self._service_account_info is None:
            raise StorageConfigurationError("Google Cloud Storage credentials are not configured")

        missing_keys = [key for key in GCS_SERVICE_ACCOUNT_ENV_KEYS if not self._service_account_info.get(key)]
        if missing_keys:
            raise StorageConfigurationError(
                f"Google Cloud service account is missing required fields: {', '.join(missing_keys)}"
            )

        normalized_info = {
            key: self._service_account_info[key]
            for key in GCS_SERVICE_ACCOUNT_ENV_KEYS
        }
        normalized_info["private_key"] = normalized_info["private_key"].replace("\\n", "\n")

        try:
            self._temp_path.parent.mkdir(parents=True, exist_ok=True)
            self._temp_path.write_text(
                json.dumps(normalized_info, ensure_ascii=True, indent=2) + "\n",
                encoding="utf-8",
            )
            self._temp_path.chmod(0o600)
        except OSError as exc:
            raise StorageConfigurationError("Unable to prepare Google Cloud service account credentials") from exc

        return self._temp_path


class GcsForecastExportUploader:
    def __init__(
        self,
        *,
        bucket_name: str,
        object_prefix: str,
        credentials_path: Path,
        client_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._bucket_name = bucket_name.strip()
        self._object_prefix = object_prefix.strip("/")
        self._credentials_path = credentials_path
        self._client_factory = client_factory or storage.Client.from_service_account_json

    def upload_json(self, *, base_file_name: str, payload: str) -> UploadedForecastExport:
        if not self._bucket_name:
            raise StorageConfigurationError("GCS export bucket is not configured")

        try:
            client = self._client_factory(str(self._credentials_path))
            bucket = client.bucket(self._bucket_name)
        except Exception as exc:
            raise StorageConfigurationError("Unable to initialize Google Cloud Storage client") from exc

        file_name = base_file_name
        object_name = self._build_object_name(file_name)
        suffix = 2

        while self._blob_exists(bucket=bucket, client=client, object_name=object_name):
            stem, extension = base_file_name.rsplit(".", 1)
            file_name = f"{stem}-{suffix}.{extension}"
            object_name = self._build_object_name(file_name)
            suffix += 1

        try:
            bucket.blob(object_name).upload_from_string(
                payload,
                content_type="application/json; charset=utf-8",
            )
        except Exception as exc:
            raise StorageUploadError(f"Failed to upload weather export to gs://{self._bucket_name}/{object_name}") from exc

        return UploadedForecastExport(
            file_name=file_name,
            gcs_uri=f"gs://{self._bucket_name}/{object_name}",
        )

    def _build_object_name(self, file_name: str) -> str:
        if not self._object_prefix:
            return file_name
        return f"{self._object_prefix}/{file_name}"

    @staticmethod
    def _blob_exists(*, bucket: Any, client: Any, object_name: str) -> bool:
        try:
            return bucket.blob(object_name).exists(client)
        except Exception as exc:
            raise StorageUploadError(f"Failed to inspect GCS object availability for '{object_name}'") from exc
