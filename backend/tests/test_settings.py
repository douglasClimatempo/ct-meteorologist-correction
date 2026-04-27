import os
from pathlib import Path

from app.core.settings import GCS_SERVICE_ACCOUNT_ENV_KEYS, _candidate_env_paths, _load_env_file, get_settings


def test_load_env_file_sets_missing_values(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        '\n'.join(
            [
                "# comment",
                "CLIMATEMPO_API_KEY=test-key",
                'NEXT_PUBLIC_API_BASE_URL="http://localhost:8000"',
                "export AUDIT_LOG_ENABLED=true",
                "EMPTY_VALUE=",
            ]
        ),
        encoding="utf-8",
    )

    environ: dict[str, str] = {}
    _load_env_file(env_path, environ)

    assert environ == {
        "CLIMATEMPO_API_KEY": "test-key",
        "NEXT_PUBLIC_API_BASE_URL": "http://localhost:8000",
        "AUDIT_LOG_ENABLED": "true",
        "EMPTY_VALUE": "",
    }


def test_load_env_file_does_not_override_existing_values(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text("CLIMATEMPO_API_KEY=from-dotenv\n", encoding="utf-8")

    environ = {"CLIMATEMPO_API_KEY": "from-process"}
    _load_env_file(env_path, environ)

    assert environ["CLIMATEMPO_API_KEY"] == "from-process"


def test_get_settings_reads_root_dotenv(monkeypatch) -> None:
    loaded: list[Path] = []

    def fake_load_env_file(env_path: Path, environ: dict[str, str] | None = None) -> None:
        loaded.append(env_path)
        target = environ if environ is not None else os.environ
        target.setdefault("CLIMATEMPO_API_KEY", "from-dotenv")

    monkeypatch.delenv("CLIMATEMPO_API_KEY", raising=False)
    monkeypatch.setattr("app.core.settings._load_env_file", fake_load_env_file)
    get_settings.cache_clear()

    settings = get_settings()

    assert loaded[0].name == ".env"
    assert settings.climatempo_api_key == "from-dotenv"
    get_settings.cache_clear()


def test_candidate_env_paths_include_project_root_backend_root_and_cwd(tmp_path: Path, monkeypatch) -> None:
    backend_root = tmp_path / "backend"
    backend_root.mkdir()
    project_root = tmp_path
    working_directory = tmp_path / "runtime"
    working_directory.mkdir()
    monkeypatch.chdir(working_directory)

    candidates = _candidate_env_paths(backend_root)

    assert candidates == (
        project_root / ".env",
        backend_root / ".env",
        working_directory / ".env",
    )


def test_get_settings_normalizes_blank_climatempo_api_key(monkeypatch) -> None:
    monkeypatch.setenv("CLIMATEMPO_API_KEY", "   ")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.climatempo_api_key is None
    get_settings.cache_clear()


def test_get_settings_reads_gcs_defaults_and_service_account_fields(monkeypatch) -> None:
    monkeypatch.setattr("app.core.settings._candidate_env_paths", lambda backend_root: ())
    monkeypatch.delenv("GCS_EXPORT_BUCKET", raising=False)
    monkeypatch.delenv("GCS_EXPORT_PREFIX", raising=False)
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    for key in GCS_SERVICE_ACCOUNT_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)

    monkeypatch.setenv("type", "service_account")
    monkeypatch.setenv("project_id", "project-id")
    monkeypatch.setenv("private_key_id", "private-key-id")
    monkeypatch.setenv("private_key", "-----BEGIN PRIVATE KEY-----\\nabc\\n-----END PRIVATE KEY-----\\n")
    monkeypatch.setenv("client_email", "export@example.com")
    monkeypatch.setenv("client_id", "123")
    monkeypatch.setenv("auth_uri", "https://accounts.google.com/o/oauth2/auth")
    monkeypatch.setenv("token_uri", "https://oauth2.googleapis.com/token")
    monkeypatch.setenv("auth_provider_x509_cert_url", "https://www.googleapis.com/oauth2/v1/certs")
    monkeypatch.setenv("client_x509_cert_url", "https://example.com/cert")
    monkeypatch.setenv("universe_domain", "googleapis.com")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.gcs_export_bucket == "ct-ai-dataset"
    assert settings.gcs_export_prefix == "weather/exports"
    assert settings.google_application_credentials is None
    assert settings.gcs_service_account_info is not None
    assert settings.gcs_service_account_info["client_email"] == "export@example.com"
    get_settings.cache_clear()
