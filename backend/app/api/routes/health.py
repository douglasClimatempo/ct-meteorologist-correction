from fastapi import APIRouter, Request

from app.api.schemas import HealthResponse
from app.core.settings import Settings

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def get_health(request: Request) -> HealthResponse:
    settings: Settings = request.app.state.settings
    return HealthResponse(
        status="ok",
        environment=settings.app_env,
        audit_log_enabled=settings.audit_log_enabled,
        weather_provider_configured=bool(settings.climatempo_api_key),
        version="1.0.0",
    )
