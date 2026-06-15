from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

AuthenticityStatus = Literal["not_calculated", "processing", "completed", "failed"]
RiskLevel = Literal[
    "Very Low Risk",
    "Low Risk",
    "Medium Risk",
    "High Risk",
    "Critical Risk",
]


class CalculateAuthenticityResponse(BaseModel):
    job_id: str
    status: AuthenticityStatus


class AuthenticityStatusResponse(BaseModel):
    status: AuthenticityStatus
    job_id: str | None = None
    progress: int = 0
    error_message: str | None = None


class ScoreDeductionResponse(BaseModel):
    reason: str
    evidence_source: str
    severity: str
    impact_on_score: float


class AuthenticityResultResponse(BaseModel):
    result_id: str
    job_id: str
    document_id: str
    final_score: float
    risk_level: RiskLevel
    verdict: str
    ocr_score: float
    metadata_score: float
    forensic_score: float
    anomaly_score: float
    key_findings: list[str]
    deductions: list[ScoreDeductionResponse]
    findings_json: dict[str, Any]
    completed_at: datetime | None = None
