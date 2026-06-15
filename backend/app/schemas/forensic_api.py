from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

ForensicStatus = Literal["not_run", "processing", "completed", "failed"]


class RunForensicsResponse(BaseModel):
    job_id: str
    status: ForensicStatus


class ForensicsStatusResponse(BaseModel):
    status: ForensicStatus
    job_id: str | None = None
    progress: int = 0
    error_message: str | None = None


class SuspiciousRegion(BaseModel):
    x: int
    y: int
    width: int
    height: int
    detection_reason: str
    page_number: int | None = None


class ForensicsResultResponse(BaseModel):
    result_id: str
    job_id: str
    document_id: str
    ela_score: float
    noise_score: float
    compression_score: float
    quality_score: float
    suspicious_region_count: int
    suspicious_regions: list[SuspiciousRegion]
    ela_image_url: str | None = None
    ela_image_path: str | None = None
    forensic_json: dict[str, Any]
    completed_at: datetime | None = None
