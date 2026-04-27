from datetime import datetime, time, timedelta
from typing import Any, Callable

from app.adapters.capitals import CapitalsRepository
from app.adapters.climatempo import ClimatempoPeriodClient
from app.core.errors import WeatherProviderError
from app.domain.models import CapitalCoordinates


class WeatherService:
    def __init__(
        self,
        *,
        capitals_repository: CapitalsRepository,
        weather_client: ClimatempoPeriodClient,
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self._capitals_repository = capitals_repository
        self._weather_client = weather_client
        self._now_provider = now_provider or (lambda: datetime.now().astimezone())

    def fetch_by_capital(self, *, capital: str, now: datetime | None = None) -> dict[str, Any]:
        capital_entry = self._capitals_repository.get(capital)
        start_date, final_date = self._build_period(now=now or self._now_provider())
        provider_payload = self._weather_client.fetch_period(
            latitude=capital_entry.latitude,
            longitude=capital_entry.longitude,
            utc_offset=capital_entry.utc_offset,
            start_date=start_date,
            final_date=final_date,
        )

        capital_payload = self._build_capital_payload(
            capital_entry=capital_entry,
            provider_payload=provider_payload,
            start_date=start_date,
            final_date=final_date,
        )
        return {
            "period": {
                "start_date": start_date.strftime("%Y-%m-%dT%H:%M:%S"),
                "final_date": final_date.strftime("%Y-%m-%dT%H:%M:%S"),
            },
            **capital_payload,
        }

    def fetch_all_capitals(self, *, now: datetime | None = None) -> dict[str, Any]:
        start_date, final_date = self._build_period(now=now or self._now_provider())
        capitals: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []

        for capital_entry in self._capitals_repository.list_all():
            try:
                provider_payload = self._weather_client.fetch_period(
                    latitude=capital_entry.latitude,
                    longitude=capital_entry.longitude,
                    utc_offset=capital_entry.utc_offset,
                    start_date=start_date,
                    final_date=final_date,
                )
                capitals.append(
                    self._build_capital_payload(
                        capital_entry=capital_entry,
                        provider_payload=provider_payload,
                        start_date=start_date,
                        final_date=final_date,
                    )
                )
            except WeatherProviderError as exc:
                errors.append({"capital": capital_entry.capital, "message": str(exc)})

        return {
            "period": {
                "start_date": start_date.strftime("%Y-%m-%dT%H:%M:%S"),
                "final_date": final_date.strftime("%Y-%m-%dT%H:%M:%S"),
            },
            "capitals": capitals,
            "errors": errors,
        }

    @staticmethod
    def _build_period(now: datetime | None = None) -> tuple[datetime, datetime]:
        reference = now.astimezone() if now else datetime.now().astimezone()
        current_day = reference.date()
        start_date = datetime.combine(current_day, time(0, 0, 0), tzinfo=reference.tzinfo).replace(tzinfo=None)
        final_day = current_day + timedelta(days=2)
        final_date = datetime.combine(final_day, time(23, 59, 59), tzinfo=reference.tzinfo).replace(tzinfo=None)
        return start_date, final_date

    @staticmethod
    def _extract_period_data(
        provider_payload: dict[str, Any],
        section_name: str,
        start_date: datetime,
        final_date: datetime,
    ) -> list[dict[str, Any]]:
        section = provider_payload.get(section_name)
        if not isinstance(section, dict):
            raise WeatherProviderError(f"Climatempo payload missing '{section_name}' section")

        data = section.get("data")
        if not isinstance(data, list):
            raise WeatherProviderError(f"Climatempo payload missing '{section_name}.data'")

        allowed_dates = {
            (start_date.date() + timedelta(days=offset)).isoformat()
            for offset in range((final_date.date() - start_date.date()).days + 1)
        }
        return [
            item
            for item in data
            if isinstance(item, dict) and item.get("date") in allowed_dates
        ]

    def _build_capital_payload(
        self,
        *,
        capital_entry: CapitalCoordinates,
        provider_payload: dict[str, Any],
        start_date: datetime,
        final_date: datetime,
    ) -> dict[str, Any]:
        return {
            "capital": capital_entry.capital,
            "utcOffset": capital_entry.utc_offset,
            "coordinates": {
                "latitude": capital_entry.latitude,
                "longitude": capital_entry.longitude,
            },
            "precipitation": {
                "data": self._normalize_precipitation_data(
                    self._extract_period_data(provider_payload, "precipitation", start_date, final_date)
                ),
            },
            "temperature": {
                "data": self._normalize_temperature_data(
                    self._extract_period_data(provider_payload, "temperature", start_date, final_date)
                ),
            },
            "icon": {
                "data": self._normalize_icon_data(
                    self._extract_period_data(provider_payload, "icon", start_date, final_date)
                ),
            },
        }

    @staticmethod
    def _normalize_temperature_data(data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        normalized_items: list[dict[str, Any]] = []

        for item in data:
            normalized_item = {
                key: value
                for key, value in item.items()
                if key != "daily"
            }
            for period_key in ("dawn", "morning", "afternoon", "night"):
                period_payload = normalized_item.get(period_key)
                if isinstance(period_payload, dict):
                    normalized_item[period_key] = {
                        key: value
                        for key, value in period_payload.items()
                        if key not in {"average", "range"}
                    }
            normalized_items.append(normalized_item)

        return normalized_items

    @staticmethod
    def _normalize_precipitation_data(data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                key: value
                for key, value in item.items()
                if key != "daily"
            }
            for item in data
        ]

    @staticmethod
    def _normalize_icon_data(data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        normalized_items: list[dict[str, Any]] = []

        for item in data:
            normalized_item = {
                key: value
                for key, value in item.items()
                if key != "daily"
            }
            for period_key in ("dawn", "morning", "afternoon", "night"):
                period_payload = normalized_item.get(period_key)
                if isinstance(period_payload, dict):
                    normalized_item[period_key] = {
                        key: value
                        for key, value in period_payload.items()
                        if key not in {"shortPhraseEs", "descriptionPt", "descriptionEn", "descriptionEs"}
                    }
            normalized_items.append(normalized_item)

        return normalized_items
