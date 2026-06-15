from datetime import datetime
from typing import Literal

from pydantic import BaseModel

OcrJobStatus = Literal["pending", "processing", "completed", "failed"]
DocumentOcrStatus = Literal["uploaded", "processing", "completed", "failed"]


class ProcessOcrResponse(BaseModel):
    job_id: str
    status: OcrJobStatus


class OcrStatusResponse(BaseModel):
    status: DocumentOcrStatus
    job_id: str | None = None
    progress_percentage: int = 0
    error_message: str | None = None


class OcrResultResponse(BaseModel):
    extracted_text: str
    page_count: int
    confidence_score: float
    word_count: int
    character_count: int
    job_id: str | None = None
    completed_at: datetime | None = None
