from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

AnalysisJobStatus = Literal["not_started", "pending", "processing", "completed", "failed"]
AnalysisStage = Literal[
    "ocr",
    "metadata",
    "forensics",
    "anomaly",
    "authenticity",
    "report",
]


class StartAnalysisResponse(BaseModel):
    job_id: str
    status: AnalysisJobStatus
    message: str = "Analysis pipeline started."


class AnalysisStatusResponse(BaseModel):
    job_id: str | None = None
    status: AnalysisJobStatus = "not_started"
    current_stage: AnalysisStage | None = None
    current_stage_label: str | None = None
    progress_percentage: int = 0
    estimated_completion_seconds: int | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class OcrEvidenceSummary(BaseModel):
    confidence: float | None = None
    pages_analyzed: int = 0
    word_count: int = 0


class MetadataEvidenceSummary(BaseModel):
    metadata_type: str | None = None
    key_findings: list[str] = Field(default_factory=list)
    has_suspicious_fields: bool = False


class ForensicEvidenceSummary(BaseModel):
    ela_score: float | None = None
    suspicious_region_count: int = 0
    overall_risk: str | None = None


class AnomalyEvidenceSummary(BaseModel):
    anomaly_count: int = 0
    severity_level: str | None = None
    top_findings: list[str] = Field(default_factory=list)


class ReportSummary(BaseModel):
    report_id: str | None = None
    generated_at: datetime | None = None
    pdf_url: str | None = None
    status: str = "not_generated"


class VerificationResultResponse(BaseModel):
    authenticity_score: float | None = None
    risk_level: str | None = None
    verdict: str | None = None
    ocr: OcrEvidenceSummary
    metadata: MetadataEvidenceSummary
    forensics: ForensicEvidenceSummary
    anomalies: AnomalyEvidenceSummary
    report: ReportSummary
    analysis_completed_at: datetime | None = None
    report_json: dict[str, Any] | None = None
