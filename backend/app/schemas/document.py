from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


DocumentStatus = Literal["uploaded", "processing", "completed", "failed"]
MetadataStatus = Literal["not_extracted", "processing", "completed", "failed"]
ForensicsStatus = Literal["not_run", "processing", "completed", "failed"]
AnomalyStatus = Literal["not_run", "processing", "completed", "failed"]
AuthenticityStatus = Literal["not_calculated", "processing", "completed", "failed"]
ReportStatus = Literal["not_generated", "pending", "generating", "completed", "failed"]
AnalysisJobStatus = Literal["not_started", "pending", "processing", "completed", "failed"]
SeverityLevel = Literal["low", "medium", "high", "critical"]
RiskLevel = Literal[
    "Very Low Risk",
    "Low Risk",
    "Medium Risk",
    "High Risk",
    "Critical Risk",
]


class DocumentResponse(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_type: str
    file_size: int
    storage_url: str
    upload_date: datetime
    status: DocumentStatus
    ocr_page_count: int | None = None
    ocr_confidence: float | None = None
    ocr_progress: int | None = None
    metadata_status: MetadataStatus | None = "not_extracted"
    forensics_status: ForensicsStatus | None = "not_run"
    suspicious_region_count: int | None = None
    anomaly_status: AnomalyStatus | None = "not_run"
    anomaly_count: int | None = None
    severity_level: SeverityLevel | None = None
    authenticity_status: AuthenticityStatus | None = "not_calculated"
    final_score: float | None = None
    risk_level: RiskLevel | None = None
    verdict: str | None = None
    report_status: ReportStatus | None = "not_generated"
    report_id: str | None = None
    pdf_url: str | None = None
    analysis_status: AnalysisJobStatus | None = "not_started"
    analysis_progress: int | None = None
    analysis_stage_label: str | None = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    stats: "DocumentStats"


class DocumentStats(BaseModel):
    total_documents: int = 0
    uploaded_today: int = 0
    processing_count: int = 0
    completed_count: int = 0


class ErrorResponse(BaseModel):
    detail: str
