import json
from pathlib import Path

from app.core.errors import CapitalNotFoundError
from app.domain.models import CapitalCoordinates


class CapitalsRepository:
    def __init__(self, capitals_path: Path) -> None:
        self._capitals_path = capitals_path
        self._entries: dict[str, CapitalCoordinates] | None = None

    def get(self, capital: str) -> CapitalCoordinates:
        cleaned = capital.strip()
        entries = self._load_entries()
        if cleaned not in entries:
            raise CapitalNotFoundError(f"Capital '{cleaned}' not found in capitals.json")
        return entries[cleaned]

    def list_all(self) -> list[CapitalCoordinates]:
        return list(self._load_entries().values())

    def _load_entries(self) -> dict[str, CapitalCoordinates]:
        if self._entries is not None:
            return self._entries

        raw_payload = json.loads(self._capitals_path.read_text(encoding="utf-8"))
        self._entries = {
            name: CapitalCoordinates(
                capital=name,
                latitude=float(values["latitude"]),
                longitude=float(values["longitude"]),
                utc_offset=int(values["utc"]),
            )
            for name, values in raw_payload.items()
        }
        return self._entries
