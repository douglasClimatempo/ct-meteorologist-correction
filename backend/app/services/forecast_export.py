import json
import math
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from app.adapters.gcs_export import GcsForecastExportUploader
from app.core.errors import StorageConfigurationError


EXPORT_PRESETS: dict[str, Any] = {
    "precipitation": {
        "modes": ["FORECAST", "NOWCASTING", "OBSERVED", "CLIMATOLOGY"],
        "layers": ["DAILY", "HOURLY", "PERIOD", "MONTHLY"],
        "defaults": {"layer": "HOURLY"},
    },
    "probability": {
        "modes": ["FORECAST"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "HOURLY", "variable": "PROBABILITY"},
    },
    "maskedProbability": {
        "modes": ["FORECAST"],
        "layers": ["DAILY", "HOURLY", "PERIOD", "MONTHLY"],
        "defaults": {"layer": "HOURLY", "variable": "MASKED_PROBABILITY"},
    },
    "temperature": {
        "modes": ["FORECAST", "NOWCASTING", "OBSERVED", "CLIMATOLOGY"],
        "layers": ["DAILY", "HOURLY", "PERIOD", "MONTHLY"],
        "defaults": {"layer": "HOURLY"},
    },
    "thermalSensation": {
        "modes": ["FORECAST", "NOWCASTING", "OBSERVED"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "HOURLY"},
    },
    "wind": {
        "modes": ["FORECAST", "NOWCASTING", "OBSERVED", "CLIMATOLOGY"],
        "layers": ["DAILY", "HOURLY", "PERIOD", "MONTHLY"],
        "defaults": {"layer": "HOURLY", "unit": "KMh"},
    },
    "gust": {
        "modes": ["FORECAST", "NOWCASTING", "OBSERVED"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "HOURLY", "type": "GUST", "unit": "KMh", "variable": "m10"},
    },
    "icon": {
        "modes": ["FORECAST", "NOWCASTING"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "HOURLY"},
    },
    "humidity": {
        "modes": ["FORECAST", "NOWCASTING", "OBSERVED", "CLIMATOLOGY"],
        "layers": ["DAILY", "HOURLY", "PERIOD", "MONTHLY"],
        "defaults": {"layer": "HOURLY"},
    },
    "pressure": {
        "modes": ["FORECAST", "NOWCASTING", "OBSERVED", "CLIMATOLOGY"],
        "layers": ["DAILY", "HOURLY", "PERIOD", "MONTHLY"],
        "defaults": {"layer": "HOURLY"},
    },
    "uv": {
        "modes": ["FORECAST"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "HOURLY", "type": "UV_INDEX"},
    },
    "visibility": {
        "modes": ["FORECAST"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "HOURLY"},
    },
    "health": {
        "modes": ["FORECAST"],
        "layers": ["DAILY"],
        "defaults": {"layer": "DAILY"},
    },
    "sun": {
        "modes": ["FORECAST"],
        "layers": ["DAILY"],
        "defaults": {"layer": "DAILY", "model": "NONE"},
    },
    "rainbow": {
        "modes": ["FORECAST"],
        "layers": ["DAILY"],
        "defaults": {"layer": "DAILY"},
    },
    "wave": {
        "modes": ["FORECAST"],
        "layers": ["DAILY"],
        "defaults": {"layer": "DAILY", "unit": "m"},
    },
    "moonPhases": {
        "modes": ["FORECAST"],
        "layers": ["DAILY"],
        "defaults": {"layer": "DAILY", "model": "NONE"},
    },
    "soilMoisture": {
        "modes": ["FORECAST"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "DAILY", "model": "NONE"},
    },
    "lightningProbability": {
        "modes": ["FORECAST"],
        "layers": ["DAILY", "HOURLY", "PERIOD"],
        "defaults": {"layer": "HOURLY"},
    },
}


@dataclass(slots=True)
class SavedForecastExport:
    status: str
    file_name: str
    file_path: str
    gcs_uri: str
    saved_at: datetime
    cities_count: int


class ForecastExportService:
    def __init__(
        self,
        *,
        output_dir: Path,
        now_provider: Callable[[], datetime] | None = None,
        gcs_export_uploader_factory: Callable[[], GcsForecastExportUploader] | None = None,
    ) -> None:
        self._output_dir = output_dir
        self._now_provider = now_provider or (lambda: datetime.now(timezone.utc))
        self._gcs_export_uploader_factory = gcs_export_uploader_factory

    def export_snapshot(self, snapshot: dict[str, Any]) -> SavedForecastExport:
        period = snapshot.get("period")
        capitals = snapshot.get("capitals")
        if not isinstance(period, dict):
            raise ValueError("Export snapshot must include period")
        if not isinstance(capitals, list) or not capitals:
            raise ValueError("Export snapshot must include at least one capital")

        if self._gcs_export_uploader_factory is None:
            raise StorageConfigurationError("Google Cloud Storage export is not configured")

        saved_at = self._normalize_timestamp(self._now_provider())
        export_payload = self._build_export_payload(period=period, capitals=capitals, saved_at=saved_at)
        export_json = json.dumps(export_payload, ensure_ascii=True, indent=2) + "\n"
        upload_result = self._gcs_export_uploader_factory().upload_json(
            base_file_name=self._build_file_name(saved_at),
            payload=export_json,
        )

        return SavedForecastExport(
            status="saved",
            file_name=upload_result.file_name,
            file_path=upload_result.gcs_uri,
            gcs_uri=upload_result.gcs_uri,
            saved_at=saved_at,
            cities_count=len(capitals),
        )

    @staticmethod
    def _build_file_name(saved_at: datetime) -> str:
        return f"weather-export-{saved_at.strftime('%Y%m%dT%H%M%SZ')}.json"

    def _build_export_payload(
        self,
        *,
        period: dict[str, Any],
        capitals: list[Any],
        saved_at: datetime,
    ) -> dict[str, Any]:
        export_locations: dict[str, Any] = {}

        for capital in capitals:
            capital_name = str(capital["capital"])
            if capital_name in export_locations:
                raise ValueError(f"Duplicate capital '{capital_name}' in export snapshot")

            export_locations[capital_name] = {
                "utcOffset": capital["utcOffset"],
                "coordinates": {
                    "latitude": capital["coordinates"]["latitude"],
                    "longitude": capital["coordinates"]["longitude"],
                },
                "data": self._build_capital_data(capital["rows"], capital_name),
            }

        return {
            "metadata": {
                "datetime": self._format_timestamp(saved_at),
                "presets": deepcopy(EXPORT_PRESETS),
            },
            "period": {
                "start_date": period["start_date"],
                "final_date": period["final_date"],
            },
            "locations": export_locations,
        }

    def _build_capital_data(self, rows: list[Any], capital_name: str) -> list[dict[str, Any]]:
        capital_rows_by_date: dict[str, dict[str, Any]] = {}

        for row in rows:
            row_date = str(row["date"])
            if row_date in capital_rows_by_date:
                raise ValueError(f"Duplicate date '{row_date}' for capital '{capital_name}' in export snapshot")

            capital_rows_by_date[row_date] = {
                "date": row_date,
                "tmin": self._parse_temperature(row["tmin"], "tmin"),
                "tmax": self._parse_temperature(row["tmax"], "tmax"),
                "rain": self._parse_rain(row["rain"]),
                "dawn": row["dawn"],
                "morning": row["morning"],
                "afternoon": row["afternoon"],
                "night": row["night"],
                "minima_invertida": row["minima_invertida"],
            }

        return [
            capital_rows_by_date[row_date]
            for row_date in sorted(capital_rows_by_date)
        ]

    @staticmethod
    def _normalize_timestamp(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @staticmethod
    def _format_timestamp(value: datetime) -> str:
        return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")

    @staticmethod
    def _parse_temperature(value: Any, field_name: str) -> int | float:
        return ForecastExportService._parse_numeric_field(value, field_name=field_name)

    @staticmethod
    def _parse_rain(value: Any) -> int | float:
        return ForecastExportService._parse_numeric_field(value, field_name="rain", blank_value=0)

    @staticmethod
    def _parse_numeric_field(value: Any, *, field_name: str, blank_value: int | float | None = None) -> int | float:
        cleaned = str(value).strip()
        if not cleaned:
            if blank_value is not None:
                return blank_value
            raise ValueError(f"{field_name} must be numeric when exporting weather data")

        try:
            parsed = float(cleaned)
        except ValueError as exc:
            raise ValueError(f"{field_name} must be numeric when exporting weather data") from exc

        if not math.isfinite(parsed):
            raise ValueError(f"{field_name} must be numeric when exporting weather data")
        return int(parsed) if parsed.is_integer() else parsed
