from fastapi import APIRouter, Request

from app.api.schemas import EXAMPLE_REQUEST, EXAMPLE_RESPONSE, IngestRequest, IngestResponse, SchemaResponse
from app.services.ingestion import IngestionService

router = APIRouter()


@router.get("/schema", response_model=SchemaResponse)
def get_schema() -> SchemaResponse:
    return SchemaResponse(
        request_schema=IngestRequest.model_json_schema(),
        example_request=EXAMPLE_REQUEST,
        example_response=EXAMPLE_RESPONSE,
    )


@router.post("/ingest", response_model=IngestResponse)
def ingest_payload(payload: IngestRequest, request: Request) -> IngestResponse:
    service: IngestionService = request.app.state.ingestion_service
    result = service.process(
        source=payload.source,
        timestamp=payload.timestamp,
        data=payload.data,
        request_id=payload.request_id,
    )
    return IngestResponse(
        status=result.status,
        request_id=result.request_id,
        received_at=result.received_at,
        normalized_data=result.normalized_data,
        messages=result.messages,
    )

