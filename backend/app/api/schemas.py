from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


EXAMPLE_REQUEST = {
    "source": "weather-station-sp",
    "timestamp": "2026-03-24T12:00:00Z",
    "data": {
        "temperature_c": 28.5,
        "humidity_pct": 71,
        "station_name": "  Estacao Central  ",
    },
}

EXAMPLE_RESPONSE = {
    "status": "accepted",
    "request_id": "92d50491-b8a0-4cc7-a0ce-6a77302f6b89",
    "received_at": "2026-03-24T12:00:00Z",
    "normalized_data": {
        "source": "weather-station-sp",
        "timestamp": "2026-03-24T12:00:00+00:00",
        "data": {
            "temperature_c": 28.5,
            "humidity_pct": 71,
            "station_name": "Estacao Central",
        },
    },
    "messages": [
        "Payload validated successfully.",
        "Audit log entry stored.",
    ],
}


class IngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": EXAMPLE_REQUEST})

    source: str = Field(..., min_length=1, max_length=120)
    timestamp: datetime
    data: dict[str, Any]
    request_id: str | None = Field(default=None, max_length=120)

    @field_validator("source")
    @classmethod
    def validate_source(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("source must not be blank")
        return cleaned


class IngestResponse(BaseModel):
    status: Literal["accepted", "rejected"]
    request_id: str
    received_at: datetime
    normalized_data: dict[str, Any]
    messages: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    environment: str
    audit_log_enabled: bool
    weather_provider_configured: bool
    version: str


class SchemaResponse(BaseModel):
    request_schema: dict[str, Any]
    example_request: dict[str, Any]
    example_response: dict[str, Any]


WEATHER_RESPONSE_EXAMPLE = {
    "capital": "Sao Paulo - Sao Paulo",
    "utcOffset": -3,
    "coordinates": {"latitude": -23.548, "longitude": -46.636},
    "period": {
        "start_date": "2026-03-24T00:00:00",
        "final_date": "2026-03-26T23:59:59",
    },
    "precipitation": {
        "data": [
            {
                "date": "2026-03-24",
                "dawn": {"value": 0},
                "morning": {"value": 0},
            }
        ]
    },
    "temperature": {
        "data": [
            {
                "date": "2026-03-24",
                "max": {"value": 28.5},
                "min": {"value": 19.0},
            }
        ]
    },
    "icon": {
        "data": [
            {
                "date": "2026-03-24",
                "dawn": {},
                "morning": {"id": 12, "resource": "4t"},
                "afternoon": {"id": 12, "resource": "4t"},
                "night": {"id": 4, "resource": "4n"},
            }
        ]
    },
}

WEATHER_CAPITALS_RESPONSE_EXAMPLE = {
    "period": {
        "start_date": "2026-03-24T00:00:00",
        "final_date": "2026-03-26T23:59:59",
    },
    "capitals": [
        {
            "capital": "Sao Paulo - Sao Paulo",
            "utcOffset": -3,
            "coordinates": {"latitude": -23.548, "longitude": -46.636},
            "precipitation": {
                "data": [
                    {"date": "2026-03-24", "dawn": {"value": 0}, "morning": {"value": 0}},
                    {"date": "2026-03-25", "dawn": {"value": 0}, "morning": {"value": 1.5}},
                    {"date": "2026-03-26", "dawn": {"value": 0}, "morning": {"value": 2.5}},
                ]
            },
            "temperature": {
                "data": [
                    {"date": "2026-03-24", "max": {"value": 28.5}},
                    {"date": "2026-03-25", "max": {"value": 29.0}},
                    {"date": "2026-03-26", "max": {"value": 30.0}},
                ]
            },
            "icon": {
                "data": [
                    {
                        "date": "2026-03-24",
                        "dawn": {},
                        "morning": {"id": 12, "resource": "4t"},
                        "afternoon": {"id": 12, "resource": "4t"},
                        "night": {"id": 4, "resource": "4n"},
                    },
                    {
                        "date": "2026-03-25",
                        "dawn": {"id": 1, "resource": "1"},
                        "morning": {"id": 12, "resource": "4t"},
                        "afternoon": {"id": 12, "resource": "4t"},
                        "night": {"id": 4, "resource": "4n"},
                    },
                    {
                        "date": "2026-03-26",
                        "dawn": {"id": 1, "resource": "1"},
                        "morning": {"id": 12, "resource": "4t"},
                        "afternoon": {"id": 12, "resource": "4t"},
                        "night": {"id": 4, "resource": "4n"},
                    },
                ]
            },
        }
    ],
    "errors": [
        {
            "capital": "Natal - Rio Grande do Norte",
            "message": "Climatempo request failed: Server error '500 Internal Server Error'",
        }
    ],
}

WEATHER_EXPORT_REQUEST_EXAMPLE = {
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
                    "rain": "3",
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
                    "rain": "5",
                    "dawn": "4t",
                    "morning": "4t",
                    "afternoon": "4",
                    "night": "4n",
                    "minima_invertida": "Noite",
                },
            ],
        }
    ],
}

WEATHER_EXPORT_RESPONSE_EXAMPLE = {
    "status": "saved",
    "file_name": "weather-export-20260416T142233Z.json",
    "file_path": "gs://ct-ai-dataset/weather/exports/weather-export-20260416T142233Z.json",
    "gcs_uri": "gs://ct-ai-dataset/weather/exports/weather-export-20260416T142233Z.json",
    "saved_at": "2026-04-16T14:22:33+00:00",
    "cities_count": 1,
}


class WeatherCoordinates(BaseModel):
    latitude: float
    longitude: float


class WeatherPeriod(BaseModel):
    start_date: str
    final_date: str


class WeatherDataset(BaseModel):
    data: list[dict[str, Any]]


class WeatherCapitalResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": WEATHER_RESPONSE_EXAMPLE})

    capital: str
    utcOffset: int
    coordinates: WeatherCoordinates
    period: WeatherPeriod
    precipitation: WeatherDataset
    temperature: WeatherDataset
    icon: WeatherDataset


class WeatherCapitalItem(BaseModel):
    capital: str
    utcOffset: int
    coordinates: WeatherCoordinates
    precipitation: WeatherDataset
    temperature: WeatherDataset
    icon: WeatherDataset


class WeatherCapitalError(BaseModel):
    capital: str
    message: str


class WeatherCapitalsResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": WEATHER_CAPITALS_RESPONSE_EXAMPLE})

    period: WeatherPeriod
    capitals: list[WeatherCapitalItem]
    errors: list[WeatherCapitalError]


class WeatherExportRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: str = Field(..., min_length=1)
    tmin: str
    tmax: str
    rain: str
    dawn: str
    morning: str
    afternoon: str
    night: str
    minima_invertida: str


class WeatherExportCapitalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capital: str = Field(..., min_length=1)
    utcOffset: int
    coordinates: WeatherCoordinates
    rows: list[WeatherExportRow] = Field(..., min_length=1)


class WeatherExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": WEATHER_EXPORT_REQUEST_EXAMPLE})

    period: WeatherPeriod
    capitals: list[WeatherExportCapitalRequest] = Field(..., min_length=1)


class WeatherExportResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": WEATHER_EXPORT_RESPONSE_EXAMPLE})

    status: Literal["saved"]
    file_name: str
    file_path: str
    gcs_uri: str
    saved_at: datetime
    cities_count: int
