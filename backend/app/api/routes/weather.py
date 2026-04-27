from fastapi import APIRouter, HTTPException, Query, Request

from app.api.schemas import WeatherCapitalResponse, WeatherCapitalsResponse, WeatherExportRequest, WeatherExportResponse
from app.core.errors import (
    CapitalNotFoundError,
    ProviderConfigurationError,
    StorageConfigurationError,
    StorageUploadError,
    WeatherProviderError,
)
from app.services.forecast_export import ForecastExportService
from app.services.weather import WeatherService

router = APIRouter()


@router.get("/weather/capital", response_model=WeatherCapitalResponse)
def get_weather_by_capital(
    request: Request,
    capital: str = Query(..., min_length=1, description="Exact capital name from capitals.json"),
) -> WeatherCapitalResponse:
    service: WeatherService = request.app.state.weather_service
    try:
        payload = service.fetch_by_capital(capital=capital)
    except CapitalNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except WeatherProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return WeatherCapitalResponse.model_validate(payload)


@router.get("/weather/capitals", response_model=WeatherCapitalsResponse)
def get_weather_for_all_capitals(request: Request) -> WeatherCapitalsResponse:
    service: WeatherService = request.app.state.weather_service
    try:
        payload = service.fetch_all_capitals()
    except ProviderConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return WeatherCapitalsResponse.model_validate(payload)


@router.post("/weather/export", response_model=WeatherExportResponse)
def export_weather_snapshot(payload: WeatherExportRequest, request: Request) -> WeatherExportResponse:
    service: ForecastExportService = request.app.state.forecast_export_service
    try:
        result = service.export_snapshot(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except StorageConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except StorageUploadError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return WeatherExportResponse(
        status=result.status,
        file_name=result.file_name,
        file_path=result.file_path,
        gcs_uri=result.gcs_uri,
        saved_at=result.saved_at,
        cities_count=result.cities_count,
    )
