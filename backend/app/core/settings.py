import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, MutableMapping


def _parse_bool(value: str | None, *, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _normalize_optional_str(value: str | None) -> str | None:
    if value is None:
        return None

    normalized = value.strip()
    return normalized or None


def _load_env_file(env_path: Path, environ: MutableMapping[str, str] | None = None) -> None:
    if not env_path.exists():
        return

    target = environ if environ is not None else os.environ
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        normalized_key = key.strip()
        if not normalized_key or normalized_key in target:
            continue

        normalized_value = value.strip()
        if len(normalized_value) >= 2 and normalized_value[0] == normalized_value[-1] and normalized_value[0] in {'"', "'"}:
            normalized_value = normalized_value[1:-1]
        target[normalized_key] = normalized_value


def _candidate_env_paths(backend_root: Path) -> tuple[Path, ...]:
    candidates = (
        backend_root.parent / ".env",
        backend_root / ".env",
        Path.cwd() / ".env",
    )
    unique_candidates: list[Path] = []
    seen: set[Path] = set()

    for candidate in candidates:
        resolved_candidate = candidate.resolve()
        if resolved_candidate in seen:
            continue
        seen.add(resolved_candidate)
        unique_candidates.append(candidate)

    return tuple(unique_candidates)


def _load_env_candidates(paths: Iterable[Path], environ: MutableMapping[str, str] | None = None) -> None:
    for env_path in paths:
        _load_env_file(env_path, environ)


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str
    app_env: str
    api_prefix: str
    cors_origins: tuple[str, ...]
    audit_log_enabled: bool
    audit_log_path: Path
    forecast_export_dir: Path
    gcs_export_bucket: str
    gcs_export_prefix: str
    google_application_credentials: str | None
    gcs_service_account_info: dict[str, str | None] | None
    capitals_path: Path
    climatempo_api_key: str | None
    climatempo_period_url: str
    climatempo_timeout_seconds: float


GCS_SERVICE_ACCOUNT_ENV_KEYS = (
    "type",
    "project_id",
    "private_key_id",
    "private_key",
    "client_email",
    "client_id",
    "auth_uri",
    "token_uri",
    "auth_provider_x509_cert_url",
    "client_x509_cert_url",
    "universe_domain",
)


@lru_cache
def get_settings() -> Settings:
    backend_root = Path(__file__).resolve().parents[2]
    _load_env_candidates(_candidate_env_paths(backend_root))
    default_log_path = backend_root / "data" / "audit-log.jsonl"
    default_export_dir = backend_root / "data" / "exports"
    raw_capitals_path = os.getenv("CAPITALS_PATH")
    capitals_candidates = (
        Path(raw_capitals_path) if raw_capitals_path else None,
        backend_root / "capitals.json",
        backend_root.parent / "capitals.json",
    )
    capitals_path = next((candidate for candidate in capitals_candidates if candidate and candidate.exists()), capitals_candidates[1])
    cors_origins = tuple(
        item.strip()
        for item in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
        if item.strip()
    )
    raw_audit_log_path = os.getenv("AUDIT_LOG_PATH")
    audit_log_path = Path(raw_audit_log_path) if raw_audit_log_path else default_log_path
    raw_forecast_export_dir = os.getenv("FORECAST_EXPORT_DIR")
    forecast_export_dir = Path(raw_forecast_export_dir) if raw_forecast_export_dir else default_export_dir
    raw_service_account_info = {
        key: _normalize_optional_str(os.getenv(key))
        for key in GCS_SERVICE_ACCOUNT_ENV_KEYS
    }
    has_service_account_info = any(value is not None for value in raw_service_account_info.values())

    return Settings(
        app_name="Modular Ingest API",
        app_env=os.getenv("APP_ENV", "development"),
        api_prefix="/api/v1",
        cors_origins=cors_origins,
        audit_log_enabled=_parse_bool(os.getenv("AUDIT_LOG_ENABLED"), default=True),
        audit_log_path=audit_log_path,
        forecast_export_dir=forecast_export_dir,
        gcs_export_bucket=os.getenv("GCS_EXPORT_BUCKET", "ct-ai-dataset"),
        gcs_export_prefix=os.getenv("GCS_EXPORT_PREFIX", "weather/exports").strip("/"),
        google_application_credentials=_normalize_optional_str(os.getenv("GOOGLE_APPLICATION_CREDENTIALS")),
        gcs_service_account_info=raw_service_account_info if has_service_account_info else None,
        capitals_path=capitals_path,
        climatempo_api_key=_normalize_optional_str(os.getenv("CLIMATEMPO_API_KEY")),
        climatempo_period_url=os.getenv(
            "CLIMATEMPO_PERIOD_URL",
            "https://aggregator.climatempo.io/weather/forecast/period",
        ),
        climatempo_timeout_seconds=float(os.getenv("CLIMATEMPO_TIMEOUT_SECONDS", "15")),
    )
