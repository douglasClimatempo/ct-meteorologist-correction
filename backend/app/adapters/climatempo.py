from datetime import datetime
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.errors import ProviderConfigurationError, WeatherProviderError


class ClimatempoPeriodClient:
    def __init__(
        self,
        *,
        period_url: str,
        api_key: str | None,
        timeout_seconds: float,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._period_url = period_url
        self._api_key = api_key
        self._client = httpx.Client(timeout=timeout_seconds, transport=transport)

    def fetch_period(
        self,
        *,
        latitude: float,
        longitude: float,
        utc_offset: int,
        start_date: datetime,
        final_date: datetime,
    ) -> dict[str, Any]:
        if not self._api_key:
            raise ProviderConfigurationError("CLIMATEMPO_API_KEY is not configured")

        query = urlencode(
            {
                "latitude": f"{latitude:.4f}",
                "longitude": f"{longitude:.4f}",
                "x-api-key": self._api_key,
                "startDate": start_date.strftime("%Y-%m-%dT%H:%M:%S"),
                "endDate": final_date.strftime("%Y-%m-%dT%H:%M:%S"),
            },
            safe=":-",
        )
        request_url = f"{self._period_url}?{query}&u4&utcOffset={utc_offset}"

        try:
            response = self._client.get(request_url)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise WeatherProviderError(f"Climatempo request failed: {exc}") from exc

        payload = response.json()
        if not isinstance(payload, dict):
            raise WeatherProviderError("Climatempo response is not a JSON object")
        return payload
