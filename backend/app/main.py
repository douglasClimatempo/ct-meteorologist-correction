from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.capitals import CapitalsRepository
from app.adapters.climatempo import ClimatempoPeriodClient
from app.adapters.gcs_export import GcsCredentialResolver, GcsForecastExportUploader
from app.adapters.audit import build_audit_sink
from app.api.router import api_router
from app.core.logging import configure_logging
from app.core.settings import Settings, get_settings
from app.services.forecast_export import ForecastExportService
from app.services.ingestion import IngestionService
from app.services.weather import WeatherService


def create_app() -> FastAPI:
    configure_logging()
    settings: Settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Minimal modular API for JSON ingestion and operational documentation.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.settings = settings
    app.state.ingestion_service = IngestionService(
        build_audit_sink(
            enabled=settings.audit_log_enabled,
            output_path=settings.audit_log_path,
        )
    )
    credential_resolver = GcsCredentialResolver(
        google_application_credentials=settings.google_application_credentials,
        service_account_info=settings.gcs_service_account_info,
    )
    app.state.forecast_export_service = ForecastExportService(
        output_dir=settings.forecast_export_dir,
        gcs_export_uploader_factory=lambda: GcsForecastExportUploader(
            bucket_name=settings.gcs_export_bucket,
            object_prefix=settings.gcs_export_prefix,
            credentials_path=credential_resolver.resolve_path(),
        ),
    )
    app.state.weather_service = WeatherService(
        capitals_repository=CapitalsRepository(settings.capitals_path),
        weather_client=ClimatempoPeriodClient(
            period_url=settings.climatempo_period_url,
            api_key=settings.climatempo_api_key,
            timeout_seconds=settings.climatempo_timeout_seconds,
        ),
    )

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "docs": "/docs",
            "api_prefix": settings.api_prefix,
        }

    app.include_router(api_router, prefix=settings.api_prefix)
    return app


app = create_app()
