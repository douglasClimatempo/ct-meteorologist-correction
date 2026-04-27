import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

import httpx
from google.cloud import storage

from app.adapters.gcs_export import GcsCredentialResolver
from app.core.settings import Settings
from app.services.forecast_export import EXPORT_PRESETS


SMOKE_TEST_SNAPSHOT: dict[str, Any] = {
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
            ],
        }
    ],
}


class ForecastExportSmokeError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ForecastExportSmokeResult:
    file_name: str
    gcs_uri: str
    saved_at: datetime
    cities_count: int
    export_document: dict[str, Any]


def run_forecast_export_smoke_test(
    *,
    base_url: str,
    settings: Settings,
    timeout_seconds: float = 30.0,
    snapshot: Mapping[str, Any] | None = None,
    http_post: Callable[[str, Mapping[str, Any], float], Any] | None = None,
    storage_client_factory: Callable[[str], Any] | None = None,
) -> ForecastExportSmokeResult:
    snapshot_payload = json.loads(json.dumps(snapshot or SMOKE_TEST_SNAPSHOT))
    endpoint = _build_export_endpoint_url(base_url, settings.api_prefix)
    post = http_post or _default_http_post

    try:
        response = post(endpoint, snapshot_payload, timeout_seconds)
    except Exception as exc:
        raise ForecastExportSmokeError(f"Unable to call weather export endpoint at '{endpoint}'") from exc

    status_code = getattr(response, "status_code", None)
    if status_code != 200:
        response_text = getattr(response, "text", "")
        raise ForecastExportSmokeError(
            f"Weather export endpoint returned HTTP {status_code}: {response_text.strip() or '<empty body>'}"
        )

    try:
        body = response.json()
    except Exception as exc:
        raise ForecastExportSmokeError("Weather export endpoint did not return valid JSON") from exc

    file_name, gcs_uri, saved_at, cities_count = _validate_export_response_body(
        body,
        settings=settings,
        expected_capitals_count=len(snapshot_payload["capitals"]),
    )
    export_document = download_export_document(
        settings=settings,
        gcs_uri=gcs_uri,
        storage_client_factory=storage_client_factory,
    )
    differences = collect_json_differences(
        build_expected_export_document(snapshot_payload, saved_at=saved_at),
        export_document,
    )
    if differences:
        raise ForecastExportSmokeError(
            "Exported GCS document does not match expected content:\n- " + "\n- ".join(differences[:20])
        )

    return ForecastExportSmokeResult(
        file_name=file_name,
        gcs_uri=gcs_uri,
        saved_at=saved_at,
        cities_count=cities_count,
        export_document=export_document,
    )


def download_export_document(
    *,
    settings: Settings,
    gcs_uri: str,
    storage_client_factory: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    bucket_name, object_name = parse_gs_uri(gcs_uri)
    resolver = GcsCredentialResolver(
        google_application_credentials=settings.google_application_credentials,
        service_account_info=settings.gcs_service_account_info,
    )
    credentials_path = resolver.resolve_path()
    client_builder = storage_client_factory or storage.Client.from_service_account_json

    try:
        client = client_builder(str(credentials_path))
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(object_name)
        if not blob.exists(client):
            raise ForecastExportSmokeError(f"Uploaded object was not found in GCS: {gcs_uri}")
        payload = blob.download_as_text()
    except ForecastExportSmokeError:
        raise
    except Exception as exc:
        raise ForecastExportSmokeError(f"Unable to download exported GCS object '{gcs_uri}'") from exc

    try:
        return json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ForecastExportSmokeError(f"Exported GCS object is not valid JSON: {gcs_uri}") from exc


def build_expected_export_document(snapshot: Mapping[str, Any], *, saved_at: datetime) -> dict[str, Any]:
    locations: dict[str, Any] = {}
    for capital in snapshot["capitals"]:
        ordered_rows = sorted(capital["rows"], key=lambda row: str(row["date"]))
        locations[str(capital["capital"])] = {
            "utcOffset": capital["utcOffset"],
            "coordinates": {
                "latitude": capital["coordinates"]["latitude"],
                "longitude": capital["coordinates"]["longitude"],
            },
            "data": [
                {
                    "date": str(row["date"]),
                    "tmin": _normalize_numeric_field(row["tmin"], field_name="tmin"),
                    "tmax": _normalize_numeric_field(row["tmax"], field_name="tmax"),
                    "rain": _normalize_numeric_field(row["rain"], field_name="rain", blank_value=0),
                    "dawn": row["dawn"],
                    "morning": row["morning"],
                    "afternoon": row["afternoon"],
                    "night": row["night"],
                    "minima_invertida": row["minima_invertida"],
                }
                for row in ordered_rows
            ],
        }

    return {
        "metadata": {
            "datetime": _format_metadata_timestamp(saved_at),
            "presets": EXPORT_PRESETS,
        },
        "period": {
            "start_date": snapshot["period"]["start_date"],
            "final_date": snapshot["period"]["final_date"],
        },
        "locations": locations,
    }


def parse_gs_uri(gcs_uri: str) -> tuple[str, str]:
    if not gcs_uri.startswith("gs://"):
        raise ForecastExportSmokeError(f"Expected a gs:// URI, got '{gcs_uri}'")

    remainder = gcs_uri[5:]
    bucket_name, separator, object_name = remainder.partition("/")
    if not bucket_name or not separator or not object_name:
        raise ForecastExportSmokeError(f"Invalid GCS URI '{gcs_uri}'")
    return bucket_name, object_name


def collect_json_differences(expected: Any, actual: Any, path: str = "$") -> list[str]:
    differences: list[str] = []

    if type(expected) is not type(actual):
        return [f"{path}: expected type {type(expected).__name__}, got {type(actual).__name__}"]

    if isinstance(expected, dict):
        expected_keys = set(expected)
        actual_keys = set(actual)
        for missing_key in sorted(expected_keys - actual_keys):
            differences.append(f"{path}.{missing_key}: missing key")
        for unexpected_key in sorted(actual_keys - expected_keys):
            differences.append(f"{path}.{unexpected_key}: unexpected key")
        for shared_key in sorted(expected_keys & actual_keys):
            differences.extend(collect_json_differences(expected[shared_key], actual[shared_key], f"{path}.{shared_key}"))
        return differences

    if isinstance(expected, list):
        if len(expected) != len(actual):
            differences.append(f"{path}: expected {len(expected)} items, got {len(actual)}")
        for index, (expected_item, actual_item) in enumerate(zip(expected, actual)):
            differences.extend(collect_json_differences(expected_item, actual_item, f"{path}[{index}]"))
        return differences

    if expected != actual:
        differences.append(f"{path}: expected {expected!r}, got {actual!r}")
    return differences


def _build_export_endpoint_url(base_url: str, api_prefix: str) -> str:
    normalized_base_url = base_url.rstrip("/")
    normalized_api_prefix = api_prefix.strip("/")
    return f"{normalized_base_url}/{normalized_api_prefix}/weather/export"


def _default_http_post(url: str, payload: Mapping[str, Any], timeout_seconds: float) -> httpx.Response:
    return httpx.post(url, json=payload, timeout=timeout_seconds)


def _validate_export_response_body(
    body: Mapping[str, Any],
    *,
    settings: Settings,
    expected_capitals_count: int,
) -> tuple[str, str, datetime, int]:
    if body.get("status") != "saved":
        raise ForecastExportSmokeError(f"Expected export status 'saved', got {body.get('status')!r}")

    file_name = body.get("file_name")
    file_path = body.get("file_path")
    gcs_uri = body.get("gcs_uri")
    if not isinstance(file_name, str) or not file_name:
        raise ForecastExportSmokeError("Export response is missing a valid 'file_name'")
    if not isinstance(file_path, str) or not file_path:
        raise ForecastExportSmokeError("Export response is missing a valid 'file_path'")
    if not isinstance(gcs_uri, str) or not gcs_uri:
        raise ForecastExportSmokeError("Export response is missing a valid 'gcs_uri'")
    if file_path != gcs_uri:
        raise ForecastExportSmokeError("Export response returned different values for 'file_path' and 'gcs_uri'")

    bucket_name, object_name = parse_gs_uri(gcs_uri)
    if bucket_name != settings.gcs_export_bucket:
        raise ForecastExportSmokeError(
            f"Exported bucket mismatch: expected '{settings.gcs_export_bucket}', got '{bucket_name}'"
        )
    if settings.gcs_export_prefix:
        expected_prefix = f"{settings.gcs_export_prefix}/"
        if not object_name.startswith(expected_prefix):
            raise ForecastExportSmokeError(
                f"Exported object prefix mismatch: expected prefix '{expected_prefix}', got '{object_name}'"
            )
    if object_name.rsplit("/", 1)[-1] != file_name:
        raise ForecastExportSmokeError("Export response 'file_name' does not match the uploaded object name")

    saved_at_raw = body.get("saved_at")
    if not isinstance(saved_at_raw, str) or not saved_at_raw:
        raise ForecastExportSmokeError("Export response is missing a valid 'saved_at'")
    saved_at = _parse_response_timestamp(saved_at_raw)

    cities_count = body.get("cities_count")
    if not isinstance(cities_count, int):
        raise ForecastExportSmokeError("Export response is missing a valid integer 'cities_count'")
    if cities_count != expected_capitals_count:
        raise ForecastExportSmokeError(
            f"Expected 'cities_count'={expected_capitals_count}, got {cities_count}"
        )

    return file_name, gcs_uri, saved_at, cities_count


def _parse_response_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ForecastExportSmokeError(f"Unable to parse export timestamp '{value}'") from exc

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _format_metadata_timestamp(value: datetime) -> str:
    normalized = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
    return normalized.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _normalize_numeric_field(
    value: Any,
    *,
    field_name: str,
    blank_value: int | float | None = None,
) -> int | float:
    cleaned = str(value).strip()
    if not cleaned:
        if blank_value is not None:
            return blank_value
        raise ForecastExportSmokeError(f"{field_name} must be numeric in the smoke-test snapshot")

    try:
        parsed = float(cleaned)
    except ValueError as exc:
        raise ForecastExportSmokeError(f"{field_name} must be numeric in the smoke-test snapshot") from exc

    if not math.isfinite(parsed):
        raise ForecastExportSmokeError(f"{field_name} must be numeric in the smoke-test snapshot")
    return int(parsed) if parsed.is_integer() else parsed
