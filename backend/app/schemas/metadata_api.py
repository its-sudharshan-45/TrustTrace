from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

MetadataType = Literal["pdf", "image"]
MetadataStatus = Literal["not_extracted", "processing", "completed", "failed"]


class ExtractMetadataResponse(BaseModel):
    metadata_id: str
    status: MetadataStatus


class MetadataStatusResponse(BaseModel):
    status: MetadataStatus
    metadata_id: str | None = None
    metadata_type: MetadataType | None = None
    error_message: str | None = None


class MetadataResponse(BaseModel):
    metadata_id: str
    document_id: str
    metadata_type: MetadataType
    metadata_status: MetadataStatus
    metadata_json: dict[str, Any]
    general: dict[str, Any]
    extracted_at: datetime | None = None
    error_message: str | None = None
