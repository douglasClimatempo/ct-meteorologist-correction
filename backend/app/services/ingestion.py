import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.adapters.audit import AuditSink
from app.domain.models import IngestionRecord
from app.domain.normalization import normalize_source, normalize_timestamp, normalize_value

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ProcessedIngestion:
    status: str
    request_id: str
    received_at: datetime
    normalized_data: dict[str, Any]
    messages: list[str]


class IngestionService:
    def __init__(self, audit_sink: AuditSink) -> None:
        self._audit_sink = audit_sink

    def process(
        self,
        *,
        source: str,
        timestamp: datetime,
        data: dict[str, Any],
        request_id: str | None,
    ) -> ProcessedIngestion:
        record = IngestionRecord(
            source=source,
            timestamp=timestamp,
            data=data,
            request_id=request_id or str(uuid4()),
            received_at=datetime.now(timezone.utc),
        )
        normalized_data = {
            "source": normalize_source(record.source),
            "timestamp": normalize_timestamp(record.timestamp),
            "data": normalize_value(record.data),
        }
        messages = ["Payload validated successfully."]
        audit_entry = {
            "request_id": record.request_id,
            "received_at": record.received_at.isoformat(),
            "normalized_data": normalized_data,
        }
        if self._audit_sink.record(audit_entry):
            messages.append("Audit log entry stored.")
        else:
            messages.append("Audit log skipped.")

        logger.info("Processed ingestion request_id=%s source=%s", record.request_id, normalized_data["source"])
        return ProcessedIngestion(
            status="accepted",
            request_id=record.request_id,
            received_at=record.received_at,
            normalized_data=normalized_data,
            messages=messages,
        )

