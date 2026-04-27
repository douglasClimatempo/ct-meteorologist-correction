from copy import deepcopy
from datetime import datetime
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.adapters.capitals import CapitalsRepository
from app.adapters.climatempo import ClimatempoPeriodClient
from app.core.errors import CapitalNotFoundError
from app.core.settings import get_settings
from app.main import create_app
from app.services.weather import WeatherService


SAMPLE_PROVIDER_PAYLOAD = {
    "precipitation": {
        "data": [
            {"date": "2026-03-24", "daily": {"value": 0}, "dawn": {"value": 0}, "morning": {"value": 0}},
            {"date": "2026-03-25", "daily": {"value": 8.015625}, "dawn": {"value": 0}, "morning": {"value": 1.5}},
            {"date": "2026-03-26", "daily": {"value": 14.8125}, "dawn": {"value": 0}, "morning": {"value": 2.5}},
            {"date": "2026-03-27", "daily": {"value": 99}, "dawn": {"value": 0}, "morning": {"value": 3.5}},
        ]
    },
    "temperature": {
        "data": [
            {
                "date": "2026-03-24",
                "daily": {"value": 28.5},
                "max": {"value": 28.5},
                "average": {"value": 24.0},
                "range": {"value": 9.5},
                "dawn": {"value": 20.0, "average": {"value": 19.5}, "range": {"value": 1.0}},
                "morning": {"value": 24.0, "average": {"value": 23.0}, "range": {"value": 2.0}},
                "afternoon": {"value": 28.5, "average": {"value": 27.0}, "range": {"value": 3.0}},
                "night": {"value": 22.0, "average": {"value": 21.0}, "range": {"value": 1.5}},
            },
            {
                "date": "2026-03-25",
                "daily": {"value": 29.0},
                "max": {"value": 29.0},
                "average": {"value": 24.5},
                "range": {"value": 8.0},
                "dawn": {"value": 20.5, "average": {"value": 20.0}, "range": {"value": 1.1}},
                "morning": {"value": 24.5, "average": {"value": 23.5}, "range": {"value": 2.1}},
                "afternoon": {"value": 29.0, "average": {"value": 27.5}, "range": {"value": 3.1}},
                "night": {"value": 22.5, "average": {"value": 21.5}, "range": {"value": 1.6}},
            },
            {
                "date": "2026-03-26",
                "daily": {"value": 30.0},
                "max": {"value": 30.0},
                "average": {"value": 25.0},
                "range": {"value": 7.0},
                "dawn": {"value": 21.0, "average": {"value": 20.5}, "range": {"value": 1.2}},
                "morning": {"value": 25.0, "average": {"value": 24.0}, "range": {"value": 2.2}},
                "afternoon": {"value": 30.0, "average": {"value": 28.0}, "range": {"value": 3.2}},
                "night": {"value": 23.0, "average": {"value": 22.0}, "range": {"value": 1.7}},
            },
            {
                "date": "2026-03-27",
                "daily": {"value": 31.0},
                "max": {"value": 31.0},
                "average": {"value": 26.0},
                "range": {"value": 6.0},
                "dawn": {"value": 21.5, "average": {"value": 21.0}, "range": {"value": 1.3}},
                "morning": {"value": 25.5, "average": {"value": 24.5}, "range": {"value": 2.3}},
                "afternoon": {"value": 31.0, "average": {"value": 28.5}, "range": {"value": 3.3}},
                "night": {"value": 23.5, "average": {"value": 22.5}, "range": {"value": 1.8}},
            },
        ]
    },
    "icon": {
        "data": [
            {
                "date": "2026-03-24",
                "daily": {"resource": "1"},
                "icon": {"id": 1, "resource": "1"},
                "dawn": {
                    "id": 1,
                    "resource": "1",
                    "shortPhraseEs": "Despejado",
                    "descriptionPt": "Ceu limpo",
                    "descriptionEn": "Clear sky",
                    "descriptionEs": "Cielo despejado",
                },
                "morning": {
                    "id": 2,
                    "resource": "2",
                    "shortPhraseEs": "Soleado",
                    "descriptionPt": "Ensolarado",
                    "descriptionEn": "Sunny",
                    "descriptionEs": "Soleado",
                },
                "afternoon": {
                    "id": 7,
                    "resource": "7",
                    "shortPhraseEs": "Nublado",
                    "descriptionPt": "Nublado",
                    "descriptionEn": "Cloudy",
                    "descriptionEs": "Nublado",
                },
                "night": {
                    "id": 4,
                    "resource": "4n",
                    "shortPhraseEs": "Noche clara",
                    "descriptionPt": "Noite limpa",
                    "descriptionEn": "Clear night",
                    "descriptionEs": "Noche despejada",
                },
            },
            {
                "date": "2026-03-25",
                "daily": {"resource": "4t"},
                "icon": {"id": 12, "resource": "4t"},
                "dawn": {
                    "id": 12,
                    "resource": "4t",
                    "shortPhraseEs": "Tormenta",
                    "descriptionPt": "Tempestade",
                    "descriptionEn": "Storm",
                    "descriptionEs": "Tormenta",
                },
                "morning": {
                    "id": 12,
                    "resource": "4t",
                    "shortPhraseEs": "Tormenta",
                    "descriptionPt": "Tempestade",
                    "descriptionEn": "Storm",
                    "descriptionEs": "Tormenta",
                },
                "afternoon": {
                    "id": 12,
                    "resource": "4t",
                    "shortPhraseEs": "Lluvia",
                    "descriptionPt": "Chuva",
                    "descriptionEn": "Rain",
                    "descriptionEs": "Lluvia",
                },
                "night": {
                    "id": 4,
                    "resource": "4n",
                    "shortPhraseEs": "Nublado",
                    "descriptionPt": "Nublado",
                    "descriptionEn": "Cloudy",
                    "descriptionEs": "Nublado",
                },
            },
            {
                "date": "2026-03-26",
                "daily": {"resource": "4t"},
                "icon": {"id": 12, "resource": "4t"},
                "dawn": {
                    "id": 3,
                    "resource": "3",
                    "shortPhraseEs": "Lluvia",
                    "descriptionPt": "Chuva",
                    "descriptionEn": "Rain",
                    "descriptionEs": "Lluvia",
                },
                "morning": {
                    "id": 12,
                    "resource": "4t",
                    "shortPhraseEs": "Lluvia",
                    "descriptionPt": "Chuva",
                    "descriptionEn": "Rain",
                    "descriptionEs": "Lluvia",
                },
                "afternoon": {
                    "id": 12,
                    "resource": "4t",
                    "shortPhraseEs": "Tormenta",
                    "descriptionPt": "Tempestade",
                    "descriptionEn": "Storm",
                    "descriptionEs": "Tormenta",
                },
                "night": {
                    "id": 4,
                    "resource": "4n",
                    "shortPhraseEs": "Lluvia nocturna",
                    "descriptionPt": "Chuva noturna",
                    "descriptionEn": "Night rain",
                    "descriptionEs": "Lluvia nocturna",
                },
            },
            {
                "date": "2026-03-27",
                "daily": {"resource": "6"},
                "icon": {"id": 6, "resource": "6"},
                "dawn": {
                    "id": 6,
                    "resource": "6",
                    "shortPhraseEs": "Ventoso",
                    "descriptionPt": "Ventando",
                    "descriptionEn": "Windy",
                    "descriptionEs": "Ventoso",
                },
                "morning": {
                    "id": 6,
                    "resource": "6",
                    "shortPhraseEs": "Ventoso",
                    "descriptionPt": "Ventando",
                    "descriptionEn": "Windy",
                    "descriptionEs": "Ventoso",
                },
                "afternoon": {
                    "id": 7,
                    "resource": "7",
                    "shortPhraseEs": "Nublado",
                    "descriptionPt": "Nublado",
                    "descriptionEn": "Cloudy",
                    "descriptionEs": "Nublado",
                },
                "night": {
                    "id": 4,
                    "resource": "4n",
                    "shortPhraseEs": "Noche clara",
                    "descriptionPt": "Noite limpa",
                    "descriptionEn": "Clear night",
                    "descriptionEs": "Noche despejada",
                },
            },
        ]
    },
}

SAMPLE_PROVIDER_PAYLOAD_WITH_EMPTY_DAWN = deepcopy(SAMPLE_PROVIDER_PAYLOAD)
for item in SAMPLE_PROVIDER_PAYLOAD_WITH_EMPTY_DAWN["icon"]["data"]:
    item["dawn"] = {}


def write_capitals_file(tmp_path: Path) -> Path:
    capitals_path = tmp_path / "capitals.json"
    capitals_path.write_text(
        """
        {
          "Sao Paulo - Sao Paulo": {"latitude": -23.548, "longitude": -46.636, "utc": -3},
          "Manaus - Amazonas": {"latitude": -3.102, "longitude": -60.025, "utc": -4}
        }
        """,
        encoding="utf-8",
    )
    return capitals_path


def build_weather_service(tmp_path: Path, transport: httpx.BaseTransport) -> WeatherService:
    capitals_path = write_capitals_file(tmp_path)
    repository = CapitalsRepository(capitals_path)
    client = ClimatempoPeriodClient(
        period_url="https://aggregator.climatempo.io/weather/forecast/period",
        api_key="test-key",
        timeout_seconds=5,
        transport=transport,
    )
    return WeatherService(
        capitals_repository=repository,
        weather_client=client,
        now_provider=lambda: datetime(2026, 3, 24, 10, 0, 0).astimezone(),
    )


def test_capitals_repository_resolves_exact_name(tmp_path: Path) -> None:
    repository = CapitalsRepository(write_capitals_file(tmp_path))

    capital = repository.get("Sao Paulo - Sao Paulo")

    assert capital.latitude == -23.548
    assert capital.longitude == -46.636
    assert capital.utc_offset == -3


def test_capitals_repository_rejects_unknown_name(tmp_path: Path) -> None:
    repository = CapitalsRepository(write_capitals_file(tmp_path))

    try:
        repository.get("Campinas - Sao Paulo")
    except CapitalNotFoundError as exc:
        assert "Campinas - Sao Paulo" in str(exc)
    else:
        raise AssertionError("Expected CapitalNotFoundError")


def test_capitals_repository_lists_all_entries(tmp_path: Path) -> None:
    repository = CapitalsRepository(write_capitals_file(tmp_path))

    capitals = repository.list_all()

    assert [capital.capital for capital in capitals] == [
        "Sao Paulo - Sao Paulo",
        "Manaus - Amazonas",
    ]


def test_climatempo_client_builds_expected_query() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD)

    client = ClimatempoPeriodClient(
        period_url="https://aggregator.climatempo.io/weather/forecast/period",
        api_key="test-key",
        timeout_seconds=5,
        transport=httpx.MockTransport(handler),
    )

    payload = client.fetch_period(
        latitude=-23.548,
        longitude=-46.636,
        utc_offset=-3,
        start_date=datetime(2026, 3, 24, 0, 0, 0),
        final_date=datetime(2026, 3, 26, 23, 59, 59),
    )

    assert payload["precipitation"]["data"][0]["date"] == "2026-03-24"
    assert "latitude=-23.5480" in captured["url"]
    assert "longitude=-46.6360" in captured["url"]
    assert "x-api-key=test-key" in captured["url"]
    assert "startDate=2026-03-24T00:00:00" in captured["url"]
    assert "endDate=2026-03-26T23:59:59" in captured["url"]
    assert captured["url"].endswith("&u4&utcOffset=-3")


def test_weather_service_filters_today_plus_two_days(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD)

    service = build_weather_service(tmp_path, httpx.MockTransport(handler))

    result = service.fetch_by_capital(
        capital="Sao Paulo - Sao Paulo",
        now=datetime(2026, 3, 24, 10, 0, 0),
    )

    assert result["capital"] == "Sao Paulo - Sao Paulo"
    assert result["utcOffset"] == -3
    assert result["period"]["start_date"] == "2026-03-24T00:00:00"
    assert result["period"]["final_date"] == "2026-03-26T23:59:59"
    assert [item["date"] for item in result["precipitation"]["data"]] == [
        "2026-03-24",
        "2026-03-25",
        "2026-03-26",
    ]
    assert all("daily" not in item for item in result["precipitation"]["data"])
    assert [item["date"] for item in result["temperature"]["data"]] == [
        "2026-03-24",
        "2026-03-25",
        "2026-03-26",
    ]
    assert all("daily" not in item for item in result["temperature"]["data"])
    assert all("average" in item for item in result["temperature"]["data"])
    assert all("range" in item for item in result["temperature"]["data"])
    assert all("average" not in item["dawn"] for item in result["temperature"]["data"])
    assert all("range" not in item["dawn"] for item in result["temperature"]["data"])
    assert all("average" not in item["morning"] for item in result["temperature"]["data"])
    assert all("range" not in item["morning"] for item in result["temperature"]["data"])
    assert all("average" not in item["afternoon"] for item in result["temperature"]["data"])
    assert all("range" not in item["afternoon"] for item in result["temperature"]["data"])
    assert all("average" not in item["night"] for item in result["temperature"]["data"])
    assert all("range" not in item["night"] for item in result["temperature"]["data"])
    assert [item["date"] for item in result["icon"]["data"]] == [
        "2026-03-24",
        "2026-03-25",
        "2026-03-26",
    ]
    assert all("daily" not in item for item in result["icon"]["data"])
    assert [item["morning"]["resource"] for item in result["icon"]["data"]] == ["2", "4t", "4t"]
    assert [item["night"]["resource"] for item in result["icon"]["data"]] == ["4n", "4n", "4n"]
    assert all("shortPhraseEs" not in item["dawn"] for item in result["icon"]["data"])
    assert all("descriptionPt" not in item["dawn"] for item in result["icon"]["data"])
    assert all("descriptionEn" not in item["dawn"] for item in result["icon"]["data"])
    assert all("descriptionEs" not in item["dawn"] for item in result["icon"]["data"])
    assert all("shortPhraseEs" not in item["morning"] for item in result["icon"]["data"])
    assert all("descriptionPt" not in item["morning"] for item in result["icon"]["data"])
    assert all("descriptionEn" not in item["morning"] for item in result["icon"]["data"])
    assert all("descriptionEs" not in item["morning"] for item in result["icon"]["data"])
    assert all("shortPhraseEs" not in item["afternoon"] for item in result["icon"]["data"])
    assert all("descriptionPt" not in item["afternoon"] for item in result["icon"]["data"])
    assert all("descriptionEn" not in item["afternoon"] for item in result["icon"]["data"])
    assert all("descriptionEs" not in item["afternoon"] for item in result["icon"]["data"])
    assert all("shortPhraseEs" not in item["night"] for item in result["icon"]["data"])
    assert all("descriptionPt" not in item["night"] for item in result["icon"]["data"])
    assert all("descriptionEn" not in item["night"] for item in result["icon"]["data"])
    assert all("descriptionEs" not in item["night"] for item in result["icon"]["data"])


def test_weather_service_preserves_empty_dawn_icon_payload(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD_WITH_EMPTY_DAWN)

    service = build_weather_service(tmp_path, httpx.MockTransport(handler))

    result = service.fetch_by_capital(
        capital="Sao Paulo - Sao Paulo",
        now=datetime(2026, 3, 24, 10, 0, 0),
    )

    assert result["utcOffset"] == -3
    assert [item["date"] for item in result["icon"]["data"]] == [
        "2026-03-24",
        "2026-03-25",
        "2026-03-26",
    ]
    assert [item["dawn"] for item in result["icon"]["data"]] == [{}, {}, {}]
    assert [item["morning"]["resource"] for item in result["icon"]["data"]] == ["2", "4t", "4t"]


def test_weather_route_returns_grouped_response(monkeypatch, tmp_path: Path) -> None:
    capitals_path = write_capitals_file(tmp_path)
    monkeypatch.setenv("CAPITALS_PATH", str(capitals_path))
    monkeypatch.setenv("CLIMATEMPO_API_KEY", "test-key")
    get_settings.cache_clear()

    app = create_app()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD)

    app.state.weather_service = WeatherService(
        capitals_repository=CapitalsRepository(capitals_path),
        weather_client=ClimatempoPeriodClient(
            period_url="https://aggregator.climatempo.io/weather/forecast/period",
            api_key="test-key",
            timeout_seconds=5,
            transport=httpx.MockTransport(handler),
        ),
        now_provider=lambda: datetime(2026, 3, 24, 10, 0, 0).astimezone(),
    )
    client = TestClient(app)

    response = client.get("/api/v1/weather/capital", params={"capital": "Sao Paulo - Sao Paulo"})

    assert response.status_code == 200
    body = response.json()
    assert body["capital"] == "Sao Paulo - Sao Paulo"
    assert body["utcOffset"] == -3
    assert body["coordinates"]["latitude"] == -23.548
    assert len(body["precipitation"]["data"]) == 3
    assert all("daily" not in item for item in body["precipitation"]["data"])
    assert all("daily" not in item for item in body["temperature"]["data"])
    assert all("average" in item for item in body["temperature"]["data"])
    assert all("range" in item for item in body["temperature"]["data"])
    assert all("average" not in item["dawn"] for item in body["temperature"]["data"])
    assert all("range" not in item["dawn"] for item in body["temperature"]["data"])
    assert all("average" not in item["morning"] for item in body["temperature"]["data"])
    assert all("range" not in item["morning"] for item in body["temperature"]["data"])
    assert all("average" not in item["afternoon"] for item in body["temperature"]["data"])
    assert all("range" not in item["afternoon"] for item in body["temperature"]["data"])
    assert all("average" not in item["night"] for item in body["temperature"]["data"])
    assert all("range" not in item["night"] for item in body["temperature"]["data"])
    assert all("daily" not in item for item in body["icon"]["data"])
    assert [item["morning"]["resource"] for item in body["icon"]["data"]] == ["2", "4t", "4t"]
    assert [item["night"]["resource"] for item in body["icon"]["data"]] == ["4n", "4n", "4n"]
    assert all("shortPhraseEs" not in item["dawn"] for item in body["icon"]["data"])
    assert all("descriptionPt" not in item["dawn"] for item in body["icon"]["data"])
    assert all("descriptionEn" not in item["dawn"] for item in body["icon"]["data"])
    assert all("descriptionEs" not in item["dawn"] for item in body["icon"]["data"])
    assert all("shortPhraseEs" not in item["morning"] for item in body["icon"]["data"])
    assert all("descriptionPt" not in item["morning"] for item in body["icon"]["data"])
    assert all("descriptionEn" not in item["morning"] for item in body["icon"]["data"])
    assert all("descriptionEs" not in item["morning"] for item in body["icon"]["data"])
    assert all("shortPhraseEs" not in item["afternoon"] for item in body["icon"]["data"])
    assert all("descriptionPt" not in item["afternoon"] for item in body["icon"]["data"])
    assert all("descriptionEn" not in item["afternoon"] for item in body["icon"]["data"])
    assert all("descriptionEs" not in item["afternoon"] for item in body["icon"]["data"])
    assert all("shortPhraseEs" not in item["night"] for item in body["icon"]["data"])
    assert all("descriptionPt" not in item["night"] for item in body["icon"]["data"])
    assert all("descriptionEn" not in item["night"] for item in body["icon"]["data"])
    assert all("descriptionEs" not in item["night"] for item in body["icon"]["data"])


def test_weather_service_returns_all_capitals(tmp_path: Path) -> None:
    requested_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_urls.append(str(request.url))
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD)

    service = build_weather_service(tmp_path, httpx.MockTransport(handler))

    result = service.fetch_all_capitals(now=datetime(2026, 3, 24, 10, 0, 0))

    assert result["period"]["start_date"] == "2026-03-24T00:00:00"
    assert result["period"]["final_date"] == "2026-03-26T23:59:59"
    assert [item["capital"] for item in result["capitals"]] == [
        "Sao Paulo - Sao Paulo",
        "Manaus - Amazonas",
    ]
    assert [item["utcOffset"] for item in result["capitals"]] == [-3, -4]
    assert result["errors"] == []
    assert len(requested_urls) == 2
    assert any(url.endswith("&u4&utcOffset=-3") for url in requested_urls)
    assert any(url.endswith("&u4&utcOffset=-4") for url in requested_urls)


def test_weather_service_collects_partial_errors(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "latitude=-3.1020" in str(request.url):
            return httpx.Response(500, json={"error": "upstream failure"})
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD)

    service = build_weather_service(tmp_path, httpx.MockTransport(handler))

    result = service.fetch_all_capitals(now=datetime(2026, 3, 24, 10, 0, 0))

    assert [item["capital"] for item in result["capitals"]] == ["Sao Paulo - Sao Paulo"]
    assert len(result["errors"]) == 1
    assert result["errors"][0]["capital"] == "Manaus - Amazonas"
    assert "500 Internal Server Error" in result["errors"][0]["message"]


def test_weather_batch_route_returns_readable_list(monkeypatch, tmp_path: Path) -> None:
    capitals_path = write_capitals_file(tmp_path)
    monkeypatch.setenv("CAPITALS_PATH", str(capitals_path))
    monkeypatch.setenv("CLIMATEMPO_API_KEY", "test-key")
    get_settings.cache_clear()

    app = create_app()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD)

    app.state.weather_service = WeatherService(
        capitals_repository=CapitalsRepository(capitals_path),
        weather_client=ClimatempoPeriodClient(
            period_url="https://aggregator.climatempo.io/weather/forecast/period",
            api_key="test-key",
            timeout_seconds=5,
            transport=httpx.MockTransport(handler),
        ),
        now_provider=lambda: datetime(2026, 3, 24, 10, 0, 0).astimezone(),
    )
    client = TestClient(app)

    response = client.get("/api/v1/weather/capitals")

    assert response.status_code == 200
    body = response.json()
    assert body["period"]["start_date"] == "2026-03-24T00:00:00"
    assert len(body["capitals"]) == 2
    assert body["capitals"][0]["capital"] == "Sao Paulo - Sao Paulo"
    assert body["capitals"][0]["utcOffset"] == -3
    assert body["capitals"][1]["utcOffset"] == -4
    assert all("daily" not in item for item in body["capitals"][0]["precipitation"]["data"])
    assert all("daily" not in item for item in body["capitals"][0]["temperature"]["data"])
    assert all("average" in item for item in body["capitals"][0]["temperature"]["data"])
    assert all("range" in item for item in body["capitals"][0]["temperature"]["data"])
    assert all("average" not in item["dawn"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("range" not in item["dawn"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("average" not in item["morning"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("range" not in item["morning"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("average" not in item["afternoon"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("range" not in item["afternoon"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("average" not in item["night"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("range" not in item["night"] for item in body["capitals"][0]["temperature"]["data"])
    assert all("daily" not in item for item in body["capitals"][0]["icon"]["data"])
    assert [item["morning"]["resource"] for item in body["capitals"][0]["icon"]["data"]] == ["2", "4t", "4t"]
    assert [item["night"]["resource"] for item in body["capitals"][0]["icon"]["data"]] == ["4n", "4n", "4n"]
    assert all("shortPhraseEs" not in item["dawn"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionPt" not in item["dawn"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEn" not in item["dawn"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEs" not in item["dawn"] for item in body["capitals"][0]["icon"]["data"])
    assert all("shortPhraseEs" not in item["morning"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionPt" not in item["morning"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEn" not in item["morning"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEs" not in item["morning"] for item in body["capitals"][0]["icon"]["data"])
    assert all("shortPhraseEs" not in item["afternoon"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionPt" not in item["afternoon"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEn" not in item["afternoon"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEs" not in item["afternoon"] for item in body["capitals"][0]["icon"]["data"])
    assert all("shortPhraseEs" not in item["night"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionPt" not in item["night"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEn" not in item["night"] for item in body["capitals"][0]["icon"]["data"])
    assert all("descriptionEs" not in item["night"] for item in body["capitals"][0]["icon"]["data"])
    assert body["errors"] == []


def test_weather_batch_route_preserves_empty_dawn_icon_payload(monkeypatch, tmp_path: Path) -> None:
    capitals_path = write_capitals_file(tmp_path)
    monkeypatch.setenv("CAPITALS_PATH", str(capitals_path))
    monkeypatch.setenv("CLIMATEMPO_API_KEY", "test-key")
    get_settings.cache_clear()

    app = create_app()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=SAMPLE_PROVIDER_PAYLOAD_WITH_EMPTY_DAWN)

    app.state.weather_service = WeatherService(
        capitals_repository=CapitalsRepository(capitals_path),
        weather_client=ClimatempoPeriodClient(
            period_url="https://aggregator.climatempo.io/weather/forecast/period",
            api_key="test-key",
            timeout_seconds=5,
            transport=httpx.MockTransport(handler),
        ),
        now_provider=lambda: datetime(2026, 3, 24, 10, 0, 0).astimezone(),
    )
    client = TestClient(app)

    response = client.get("/api/v1/weather/capitals")

    assert response.status_code == 200
    body = response.json()
    assert body["capitals"][0]["utcOffset"] == -3
    assert [item["dawn"] for item in body["capitals"][0]["icon"]["data"]] == [{}, {}, {}]
    assert [item["morning"]["resource"] for item in body["capitals"][0]["icon"]["data"]] == ["2", "4t", "4t"]
    assert body["errors"] == []


def test_weather_route_rejects_unknown_capital(monkeypatch, tmp_path: Path) -> None:
    capitals_path = write_capitals_file(tmp_path)
    monkeypatch.setenv("CAPITALS_PATH", str(capitals_path))
    monkeypatch.setenv("CLIMATEMPO_API_KEY", "test-key")
    get_settings.cache_clear()

    client = TestClient(create_app())
    response = client.get("/api/v1/weather/capital", params={"capital": "Campinas - Sao Paulo"})

    assert response.status_code == 404
