"""
analysis_pipeline.py
────────────────────
Master orchestrator for the end-to-end document verification workflow.
Runs OCR → Metadata → Forensics → Anomaly → Authenticity → Report in sequence.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Callable

from fastapi import HTTPException, status

from app.database.supabase_client import supabase
from app.schemas.analysis_api import (
    AnalysisStatusResponse,
    AnomalyEvidenceSummary,
    ForensicEvidenceSummary,
    MetadataEvidenceSummary,
    OcrEvidenceSummary,
    ReportSummary,
    StartAnalysisResponse,
    VerificationResultResponse,
)
from app.services.anomaly_job_service import create_anomaly_job, run_anomaly_job
from app.services.authenticity_job_service import (
    create_authenticity_job,
    run_authenticity_job,
)
from app.services.download_service import get_document_record
from app.services.forensic_job_service import create_forensic_job, run_forensic_job
from app.services.metadata_job_service import (
    create_metadata_job,
    run_metadata_extraction,
)
from app.services.ocr_job_service import create_ocr_job, run_ocr_job
from app.services.report_job_service import create_report_job, run_report_job

logger = logging.getLogger(__name__)

STAGE_LABELS: dict[str, str] = {
    "ocr": "Analyzing OCR...",
    "metadata": "Analyzing Metadata...",
    "forensics": "Running Forensics...",
    "anomaly": "Checking Anomalies...",
    "authenticity": "Calculating Authenticity...",
    "report": "Generating Report...",
}

STAGE_PROGRESS: list[tuple[str, int, int]] = [
    ("ocr", 0, 20),
    ("metadata", 20, 35),
    ("forensics", 35, 60),
    ("anomaly", 60, 75),
    ("authenticity", 75, 90),
    ("report", 90, 100),
]


class PipelineStageError(Exception):
    def __init__(self, stage: str, message: str) -> None:
        self.stage = stage
        self.message = message
        super().__init__(message)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_document(document_id: str, user_id: str) -> dict:
    return get_document_record(document_id, user_id)


def _get_latest_analysis_job(document_id: str) -> dict | None:
    result = (
        supabase.table("analysis_jobs")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _update_job(job_id: str, **fields: object) -> None:
    supabase.table("analysis_jobs").update(fields).eq("id", job_id).execute()


def _latest_ocr_job(document_id: str) -> dict | None:
    result = (
        supabase.table("ocr_jobs")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _is_ocr_complete(document_id: str, user_id: str) -> bool:
    doc = _get_owned_document(document_id, user_id)
    if doc["status"] != "completed":
        return False
    job = _latest_ocr_job(document_id)
    return job is not None and job.get("status") == "completed"


def _is_metadata_complete(document_id: str) -> bool:
    result = (
        supabase.table("document_metadata")
        .select("metadata_status")
        .eq("document_id", document_id)
        .maybe_single()
        .execute()
    )
    row = result.data if result else None
    return row is not None and row.get("metadata_status") == "completed"


def _latest_stage_job(table: str, document_id: str) -> dict | None:
    result = (
        supabase.table(table)
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _is_forensics_complete(document_id: str) -> bool:
    job = _latest_stage_job("forensic_jobs", document_id)
    return job is not None and job.get("status") == "completed"


def _is_anomaly_complete(document_id: str) -> bool:
    job = _latest_stage_job("anomaly_jobs", document_id)
    return job is not None and job.get("status") == "completed"


def _is_authenticity_complete(document_id: str) -> bool:
    job = _latest_stage_job("authenticity_jobs", document_id)
    return job is not None and job.get("status") == "completed"


def _is_report_complete(document_id: str) -> bool:
    job = _latest_stage_job("verification_reports", document_id)
    return job is not None and job.get("status") == "completed"


def _prepare_ocr_rerun(document_id: str, user_id: str) -> None:
    supabase.table("documents").update({"status": "failed"}).eq(
        "id", document_id
    ).eq("user_id", user_id).execute()


def _assert_ocr_success(document_id: str, user_id: str) -> None:
    if _is_ocr_complete(document_id, user_id):
        return
    job = _latest_ocr_job(document_id)
    message = (job or {}).get("error_message") or "OCR extraction failed."
    raise PipelineStageError("ocr", message)


def _assert_metadata_success(document_id: str) -> None:
    result = (
        supabase.table("document_metadata")
        .select("metadata_status, error_message")
        .eq("document_id", document_id)
        .maybe_single()
        .execute()
    )
    row = result.data if result else None
    if row and row.get("metadata_status") == "completed":
        return
    message = (row or {}).get("error_message") or "Metadata extraction failed."
    raise PipelineStageError("metadata", message)


def _assert_stage_job_success(stage: str, table: str, document_id: str) -> None:
    job = _latest_stage_job(table, document_id)
    if job and job.get("status") == "completed":
        return
    message = (job or {}).get("error_message") or f"{stage} stage failed."
    raise PipelineStageError(stage, message)


def _run_stage(
    job_id: str,
    stage: str,
    start_progress: int,
    mid_progress: int,
    end_progress: int,
    *,
    force: bool,
    is_complete: bool,
    run_fn: Callable[[], None],
) -> None:
    _update_job(
        job_id,
        current_stage=stage,
        progress_percentage=mid_progress,
    )
    if force or not is_complete:
        run_fn()
    _update_job(job_id, progress_percentage=end_progress)


def create_analysis_job(
    document_id: str, user_id: str, *, force_reanalysis: bool = False
) -> StartAnalysisResponse:
    _get_owned_document(document_id, user_id)

    latest = _get_latest_analysis_job(document_id)
    if latest and latest.get("status") in ("pending", "processing"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Analysis is already in progress for this document.",
        )

    if (
        not force_reanalysis
        and latest
        and latest.get("status") == "completed"
        and _is_report_complete(document_id)
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Analysis has already been completed. Use force_reanalysis=true to rerun.",
        )

    result = supabase.table("analysis_jobs").insert(
        {
            "document_id": document_id,
            "user_id": user_id,
            "status": "pending",
            "current_stage": "ocr",
            "progress_percentage": 0,
            "force_reanalysis": force_reanalysis,
        }
    ).execute()

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create analysis job.",
        )

    row = result.data[0]
    return StartAnalysisResponse(job_id=row["id"], status="pending")


def run_analysis_pipeline(
    analysis_job_id: str,
    document_id: str,
    user_id: str,
    *,
    force_reanalysis: bool = False,
) -> None:
    try:
        _update_job(
            analysis_job_id,
            status="processing",
            started_at=_now_iso(),
            current_stage="ocr",
            progress_percentage=0,
        )

        force = force_reanalysis

        # ── Step 1: OCR ───────────────────────────────────────────────────
        if force and _is_ocr_complete(document_id, user_id):
            _prepare_ocr_rerun(document_id, user_id)

        def run_ocr() -> None:
            job = create_ocr_job(document_id, user_id)
            run_ocr_job(job.job_id, document_id, user_id, chain_downstream=False)
            _assert_ocr_success(document_id, user_id)

        _run_stage(
            analysis_job_id,
            "ocr",
            0,
            10,
            20,
            force=force,
            is_complete=_is_ocr_complete(document_id, user_id),
            run_fn=run_ocr,
        )

        # ── Step 2: Metadata ──────────────────────────────────────────────
        def run_metadata() -> None:
            create_metadata_job(document_id, user_id)
            run_metadata_extraction(document_id, user_id)
            _assert_metadata_success(document_id)

        _run_stage(
            analysis_job_id,
            "metadata",
            20,
            28,
            35,
            force=force,
            is_complete=_is_metadata_complete(document_id),
            run_fn=run_metadata,
        )

        # ── Step 3: Forensics ─────────────────────────────────────────────
        def run_forensics() -> None:
            job = create_forensic_job(document_id, user_id)
            run_forensic_job(
                job.job_id, document_id, user_id, chain_downstream=False
            )
            _assert_stage_job_success("forensics", "forensic_jobs", document_id)

        _run_stage(
            analysis_job_id,
            "forensics",
            35,
            48,
            60,
            force=force,
            is_complete=_is_forensics_complete(document_id),
            run_fn=run_forensics,
        )

        # ── Step 4: Anomaly ───────────────────────────────────────────────
        def run_anomaly() -> None:
            job = create_anomaly_job(document_id, user_id)
            run_anomaly_job(
                job.job_id, document_id, user_id, chain_downstream=False
            )
            _assert_stage_job_success("anomaly", "anomaly_jobs", document_id)

        _run_stage(
            analysis_job_id,
            "anomaly",
            60,
            68,
            75,
            force=force,
            is_complete=_is_anomaly_complete(document_id),
            run_fn=run_anomaly,
        )

        # ── Step 5: Authenticity ──────────────────────────────────────────
        def run_authenticity() -> None:
            job = create_authenticity_job(document_id, user_id)
            run_authenticity_job(job.job_id, document_id, user_id)
            _assert_stage_job_success(
                "authenticity", "authenticity_jobs", document_id
            )

        _run_stage(
            analysis_job_id,
            "authenticity",
            75,
            83,
            90,
            force=force,
            is_complete=_is_authenticity_complete(document_id),
            run_fn=run_authenticity,
        )

        # ── Step 6: Report ────────────────────────────────────────────────
        _update_job(
            analysis_job_id,
            current_stage="report",
            progress_percentage=92,
        )

        if force or not _is_report_complete(document_id):
            report = create_report_job(document_id, user_id)
            run_report_job(report.job_id, document_id, user_id)
            _assert_stage_job_success("report", "verification_reports", document_id)

        _update_job(
            analysis_job_id,
            status="completed",
            current_stage="report",
            progress_percentage=100,
            completed_at=_now_iso(),
            error_message=None,
        )
        logger.info(
            "Analysis pipeline completed for document %s (job %s)",
            document_id,
            analysis_job_id,
        )

    except PipelineStageError as exc:
        logger.error(
            "Analysis pipeline failed at stage %s for document %s: %s",
            exc.stage,
            document_id,
            exc.message,
        )
        _update_job(
            analysis_job_id,
            status="failed",
            current_stage=exc.stage,
            error_message=exc.message[:1000],
            completed_at=_now_iso(),
        )
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
        stage = _get_latest_analysis_job(document_id)
        current = (stage or {}).get("current_stage") or "ocr"
        _update_job(
            analysis_job_id,
            status="failed",
            current_stage=current,
            error_message=detail[:1000],
            completed_at=_now_iso(),
        )
    except Exception as exc:
        logger.exception(
            "Analysis pipeline failed for document %s", document_id
        )
        job = _get_latest_analysis_job(document_id)
        current = (job or {}).get("current_stage") or "ocr"
        _update_job(
            analysis_job_id,
            status="failed",
            current_stage=current,
            error_message=str(exc)[:1000],
            completed_at=_now_iso(),
        )


def _estimate_remaining_seconds(progress: int) -> int | None:
    if progress <= 0:
        return 180
    if progress >= 100:
        return 0
    remaining_fraction = (100 - progress) / 100
    return max(10, int(180 * remaining_fraction))


def get_analysis_status(document_id: str, user_id: str) -> AnalysisStatusResponse:
    _get_owned_document(document_id, user_id)
    job = _get_latest_analysis_job(document_id)

    if not job:
        return AnalysisStatusResponse(status="not_started")

    stage = job.get("current_stage")
    progress = job.get("progress_percentage") or 0
    job_status = job.get("status", "pending")

    status_map = {
        "pending": "pending",
        "processing": "processing",
        "completed": "completed",
        "failed": "failed",
    }

    mapped = status_map.get(job_status, "not_started")
    stage_label = STAGE_LABELS.get(stage) if stage else None

    return AnalysisStatusResponse(
        job_id=job["id"],
        status=mapped,
        current_stage=stage,
        current_stage_label=stage_label,
        progress_percentage=progress,
        estimated_completion_seconds=_estimate_remaining_seconds(progress)
        if mapped == "processing"
        else None,
        error_message=job.get("error_message"),
        started_at=job.get("started_at"),
        completed_at=job.get("completed_at"),
    )


def get_verification_result(
    document_id: str, user_id: str
) -> VerificationResultResponse:
    _get_owned_document(document_id, user_id)
    analysis = _get_latest_analysis_job(document_id)

    if not analysis or analysis.get("status") != "completed":
        if not (
            _is_ocr_complete(document_id, user_id)
            and _is_metadata_complete(document_id)
            and _is_forensics_complete(document_id)
            and _is_anomaly_complete(document_id)
            and _is_authenticity_complete(document_id)
            and _is_report_complete(document_id)
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Verification is not complete yet. Check analysis status.",
            )

    from app.services.ocr_job_service import get_ocr_results
    from app.services.metadata_job_service import get_metadata
    from app.services.forensic_job_service import get_forensics_results
    from app.services.anomaly_job_service import get_anomaly_results
    from app.services.authenticity_job_service import get_authenticity_results
    from app.services.report_job_service import get_report

    ocr_summary = OcrEvidenceSummary()
    try:
        ocr = get_ocr_results(document_id, user_id)
        ocr_summary = OcrEvidenceSummary(
            confidence=ocr.confidence_score,
            pages_analyzed=ocr.page_count,
            word_count=ocr.word_count,
        )
    except HTTPException:
        pass

    metadata_summary = MetadataEvidenceSummary()
    try:
        meta = get_metadata(document_id, user_id)
        general = meta.metadata_json.get("general", {})
        fields = meta.metadata_json.get("fields", {})
        findings: list[str] = []
        if general.get("title"):
            findings.append(f"Title: {general['title']}")
        if general.get("author"):
            findings.append(f"Author: {general['author']}")
        if general.get("creation_date"):
            findings.append(f"Created: {general['creation_date']}")
        suspicious = any(
            fields.get(k) for k in ("encrypted", "modified_after_creation")
        )
        metadata_summary = MetadataEvidenceSummary(
            metadata_type=meta.metadata_type,
            key_findings=findings[:5],
            has_suspicious_fields=bool(suspicious),
        )
    except HTTPException:
        pass

    forensic_summary = ForensicEvidenceSummary()
    try:
        forensics = get_forensics_results(document_id, user_id)
        forensic_summary = ForensicEvidenceSummary(
            ela_score=forensics.ela_score,
            suspicious_region_count=forensics.suspicious_region_count,
            overall_risk=(forensics.forensic_json or {}).get("overall_risk"),
        )
    except HTTPException:
        pass

    anomaly_summary = AnomalyEvidenceSummary()
    auth_score: float | None = None
    risk_level: str | None = None
    verdict: str | None = None
    try:
        anomalies = get_anomaly_results(document_id, user_id)
        top = [f.anomaly_type for f in (anomalies.findings or [])[:3]]
        anomaly_summary = AnomalyEvidenceSummary(
            anomaly_count=anomalies.anomaly_count,
            severity_level=anomalies.severity_level,
            top_findings=top,
        )
    except HTTPException:
        pass

    try:
        auth = get_authenticity_results(document_id, user_id)
        auth_score = auth.final_score
        risk_level = auth.risk_level
        verdict = auth.verdict
    except HTTPException:
        pass

    report_summary = ReportSummary()
    report_json: dict | None = None
    try:
        report = get_report(document_id, user_id)
        report_summary = ReportSummary(
            report_id=report.report_id,
            generated_at=report.completed_at,
            pdf_url=report.pdf_url,
            status=report.status,
        )
        report_json = report.report_json
    except HTTPException:
        pass

    completed_at = analysis.get("completed_at") if analysis else None

    return VerificationResultResponse(
        authenticity_score=auth_score,
        risk_level=risk_level,
        verdict=verdict,
        ocr=ocr_summary,
        metadata=metadata_summary,
        forensics=forensic_summary,
        anomalies=anomaly_summary,
        report=report_summary,
        analysis_completed_at=completed_at,
        report_json=report_json,
    )


def get_analysis_summary_for_documents(
    document_ids: list[str],
) -> dict[str, dict]:
    if not document_ids:
        return {}

    result = (
        supabase.table("analysis_jobs")
        .select(
            "document_id, status, current_stage, progress_percentage, created_at"
        )
        .in_("document_id", document_ids)
        .order("created_at", desc=True)
        .execute()
    )

    summaries: dict[str, dict] = {}
    for row in result.data or []:
        doc_id = row["document_id"]
        if doc_id in summaries:
            continue
        stage = row.get("current_stage")
        summaries[doc_id] = {
            "analysis_status": row.get("status", "not_started"),
            "analysis_progress": row.get("progress_percentage") or 0,
            "analysis_stage": stage,
            "analysis_stage_label": STAGE_LABELS.get(stage) if stage else None,
        }

    return summaries
