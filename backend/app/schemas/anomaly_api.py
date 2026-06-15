from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

AnomalyStatus = Literal["not_run", "processing", "completed", "failed"]
SeverityLevel = Literal["low", "medium", "high", "critical"]


class RunAnomalyAnalysisResponse(BaseModel):
    job_id: str
    status: AnomalyStatus


class AnomalyStatusResponse(BaseModel):
    status: AnomalyStatus
    job_id: str | None = None
    progress: int = 0
    error_message: str | None = None


class AnomalyFindingResponse(BaseModel):
    anomaly_type: str
    severity: SeverityLevel
    explanation: str
    details: dict[str, Any] = {}


class AnomalyResultResponse(BaseModel):
    result_id: str
    job_id: str
    document_id: str
    anomaly_score: float
    severity_level: SeverityLevel
    anomaly_count: int
    findings: list[AnomalyFindingResponse]
    anomalies_json: dict[str, Any]
    completed_at: datetime | None = None
