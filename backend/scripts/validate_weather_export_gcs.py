#!/usr/bin/env python3

import argparse
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from app.core.settings import get_settings
from app.services.forecast_export_smoke import ForecastExportSmokeError, run_forecast_export_smoke_test


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a real smoke test for POST /api/v1/weather/export and validate the uploaded GCS object."
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000",
        help="Backend base URL. Default: http://localhost:8000",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=30.0,
        help="HTTP timeout in seconds. Default: 30",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    settings = get_settings()

    try:
        result = run_forecast_export_smoke_test(
            base_url=args.base_url,
            settings=settings,
            timeout_seconds=args.timeout_seconds,
        )
    except ForecastExportSmokeError as exc:
        print("Smoke test failed.", file=sys.stderr)
        print(str(exc), file=sys.stderr)
        return 1

    print("Smoke test passed.")
    print(f"gcs_uri={result.gcs_uri}")
    print(f"file_name={result.file_name}")
    print(f"saved_at={result.saved_at.isoformat()}")
    print(f"cities_count={result.cities_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
