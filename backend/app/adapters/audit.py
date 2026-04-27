import json
import logging
from pathlib import Path
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class AuditSink(Protocol):
    def record(self, entry: dict[str, Any]) -> bool:
        ...


class NullAuditSink:
    def record(self, entry: dict[str, Any]) -> bool:
        return False


class JsonLineAuditSink:
    def __init__(self, output_path: Path) -> None:
        self._output_path = output_path

    def record(self, entry: dict[str, Any]) -> bool:
        self._output_path.parent.mkdir(parents=True, exist_ok=True)
        with self._output_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry, ensure_ascii=True) + "\n")
        logger.info("Stored audit entry at %s", self._output_path)
        return True


def build_audit_sink(*, enabled: bool, output_path: Path) -> AuditSink:
    if not enabled:
        return NullAuditSink()
    return JsonLineAuditSink(output_path)

