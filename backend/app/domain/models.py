from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class IngestionRecord:
    source: str
    timestamp: datetime
    data: dict[str, Any]
    request_id: str
    received_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True, slots=True)
class CapitalCoordinates:
    capital: str
    latitude: float
    longitude: float
    utc_offset: int
