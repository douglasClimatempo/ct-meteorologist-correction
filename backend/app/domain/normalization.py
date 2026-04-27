import re
from datetime import datetime, timezone
from typing import Any


def normalize_source(source: str) -> str:
    compact = re.sub(r"\s+", "-", source.strip().lower())
    return re.sub(r"[^a-z0-9_-]+", "", compact)


def normalize_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def normalize_key(key: str) -> str:
    collapsed = re.sub(r"[^0-9a-zA-Z]+", "_", key.strip())
    collapsed = re.sub(r"_+", "_", collapsed)
    return collapsed.strip("_").lower()


def normalize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            normalize_key(str(item_key)): normalize_value(item_value)
            for item_key, item_value in value.items()
        }
    if isinstance(value, list):
        return [normalize_value(item) for item in value]
    if isinstance(value, str):
        return " ".join(value.split())
    return value

