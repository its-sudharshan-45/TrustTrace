from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

ReportStatus = Literal["not_generated", "pending", "generating", "completed", "failed"]


class GenerateReportResponse(BaseModel):
    job_id: str
    report_id: str
    status: ReportStatus


class ReportStatusResponse(BaseModel):
    status: ReportStatus
    report_id: str | None = None
    job_id: str | None = None
    error_message: str | None = None


class ReportResponse(BaseModel):
    id: str
    report_id: str
    document_id: str
    status: ReportStatus
    report_json: dict[str, Any]
    pdf_url: str | None = None
    created_at: str
    completed_at: str | None = None
    error_message: str | None = None
