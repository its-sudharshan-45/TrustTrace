from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.database.supabase_client import supabase
from app.schemas.authenticity_api import (
    AuthenticityResultResponse,
    AuthenticityStatusResponse,
    CalculateAuthenticityResponse,
    ScoreDeductionResponse,
)
from app.services.authenticity.data_loader import AuthenticityDataError, load_evidence
from app.services.authenticity.pipeline import calculate_authenticity
from app.services.download_service import get_document_record

logger = logging.getLogger(__name__)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_document(document_id: str, user_id: str) -> dict:
    return get_document_record(document_id, user_id)


def _get_latest_job(document_id: str) -> dict | None:
    result = (
        supabase.table("authenticity_jobs")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _get_result_for_job(job_id: str) -> dict | None:
    result = (
        supabase.table("authenticity_results")
        .select("*")
        .eq("job_id", job_id)
        .maybe_single()
        .execute()
    )
    if result is None:
        return None
    return result.data


def create_authenticity_job(document_id: str, user_id: str) -> CalculateAuthenticityResponse:
    _get_owned_document(document_id, user_id)

    try:
        load_evidence(document_id)
    except AuthenticityDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    latest = _get_latest_job(document_id)
    if latest and latest.get("status") in ("pending", "processing"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Authenticity calculation is already in progress.",
        )

    result = supabase.table("authenticity_jobs").insert(
        {
            "document_id": document_id,
            "user_id": user_id,
            "status": "pending",
            "progress": 0,
        }
    ).execute()

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create authenticity calculation job.",
        )

    job = result.data[0]
    return CalculateAuthenticityResponse(job_id=job["id"], status="processing")


def run_authenticity_job(job_id: str, document_id: str, user_id: str) -> None:
    try:
        _get_owned_document(document_id, user_id)

        supabase.table("authenticity_jobs").update(
            {"status": "processing", "started_at": _now_iso(), "progress": 5}
        ).eq("id", job_id).execute()

        evidence = load_evidence(document_id)

        def on_progress(progress: int) -> None:
            supabase.table("authenticity_jobs").update(
                {"progress": progress}
            ).eq("id", job_id).execute()

        assessment = calculate_authenticity(evidence, on_progress=on_progress)

        supabase.table("authenticity_results").insert(
            {
                "document_id": document_id,
                "job_id": job_id,
                "final_score": assessment.final_score,
                "risk_level": assessment.risk_level,
                "verdict": assessment.verdict,
                "ocr_score": assessment.ocr_score,
                "metadata_score": assessment.metadata_score,
                "forensic_score": assessment.forensic_score,
                "anomaly_score": assessment.anomaly_score,
                "findings_json": json.loads(
                    json.dumps(assessment.findings_json, default=str)
                ),
            }
        ).execute()

        supabase.table("authenticity_jobs").update(
            {
                "status": "completed",
                "progress": 100,
                "completed_at": _now_iso(),
                "error_message": None,
            }
        ).eq("id", job_id).execute()

    except AuthenticityDataError as exc:
        _fail_job(job_id, str(exc))
    except Exception as exc:
        logger.exception("Authenticity calculation failed for document %s", document_id)
        _fail_job(job_id, str(exc))


def _fail_job(job_id: str, message: str) -> None:
    supabase.table("authenticity_jobs").update(
        {
            "status": "failed",
            "error_message": message[:500] if len(message) > 500 else message,
            "completed_at": _now_iso(),
            "progress": 0,
        }
    ).eq("id", job_id).execute()


def get_authenticity_status(document_id: str, user_id: str) -> AuthenticityStatusResponse:
    _get_owned_document(document_id, user_id)
    job = _get_latest_job(document_id)

    if not job:
        return AuthenticityStatusResponse(status="not_calculated")

    status_map = {
        "pending": "processing",
        "processing": "processing",
        "completed": "completed",
        "failed": "failed",
    }

    return AuthenticityStatusResponse(
        status=status_map.get(job["status"], "not_calculated"),
        job_id=job["id"],
        progress=job.get("progress") or 0,
        error_message=job.get("error_message"),
    )


def get_authenticity_results(document_id: str, user_id: str) -> AuthenticityResultResponse:
    _get_owned_document(document_id, user_id)
    job = _get_latest_job(document_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Authenticity has not been calculated for this document.",
        )

    if job["status"] in ("pending", "processing"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Authenticity calculation is still in progress.",
        )

    if job["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=job.get("error_message") or "Authenticity calculation failed.",
        )

    result = _get_result_for_job(job["id"])
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Authenticity results not found.",
        )

    findings_json = result.get("findings_json") or {}
    deductions = findings_json.get("deductions", [])
    key_findings = findings_json.get("summary", {}).get("key_findings", [])

    return AuthenticityResultResponse(
        result_id=result["id"],
        job_id=job["id"],
        document_id=document_id,
        final_score=float(result["final_score"]),
        risk_level=result["risk_level"],
        verdict=result["verdict"],
        ocr_score=float(result["ocr_score"]),
        metadata_score=float(result["metadata_score"]),
        forensic_score=float(result["forensic_score"]),
        anomaly_score=float(result["anomaly_score"]),
        key_findings=key_findings,
        deductions=[
            ScoreDeductionResponse(
                reason=d["reason"],
                evidence_source=d["evidence_source"],
                severity=d["severity"],
                impact_on_score=float(d["impact_on_score"]),
            )
            for d in deductions
        ],
        findings_json=findings_json,
        completed_at=job.get("completed_at"),
    )


def get_authenticity_summary_for_documents(document_ids: list[str]) -> dict[str, dict]:
    if not document_ids:
        return {}

    jobs_result = (
        supabase.table("authenticity_jobs")
        .select("id, document_id, status, created_at")
        .in_("document_id", document_ids)
        .order("created_at", desc=True)
        .execute()
    )

    latest_jobs: dict[str, dict] = {}
    for row in jobs_result.data or []:
        doc_id = row["document_id"]
        if doc_id not in latest_jobs:
            latest_jobs[doc_id] = row

    if not latest_jobs:
        return {}

    job_ids = [job["id"] for job in latest_jobs.values()]
    results_result = (
        supabase.table("authenticity_results")
        .select("job_id, final_score, risk_level, verdict")
        .in_("job_id", job_ids)
        .execute()
    )

    result_by_job = {r["job_id"]: r for r in (results_result.data or [])}

    summaries: dict[str, dict] = {}
    for doc_id, job in latest_jobs.items():
        status_val = job.get("status", "not_calculated")
        if status_val in ("pending", "processing"):
            auth_status = "processing"
        elif status_val == "completed":
            auth_status = "completed"
        elif status_val == "failed":
            auth_status = "failed"
        else:
            auth_status = "not_calculated"

        result = result_by_job.get(job["id"])
        summaries[doc_id] = {
            "authenticity_status": auth_status,
            "final_score": float(result["final_score"]) if result else None,
            "risk_level": result.get("risk_level") if result else None,
            "verdict": result.get("verdict") if result else None,
        }

    return summaries


def trigger_authenticity_calculation(document_id: str, user_id: str) -> None:
    try:
        job = create_authenticity_job(document_id, user_id)
        run_authenticity_job(job.job_id, document_id, user_id)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_409_CONFLICT:
            return
        logger.warning(
            "Could not auto-trigger authenticity for %s: %s",
            document_id,
            exc.detail,
        )
    except Exception:
        logger.exception(
            "Auto authenticity calculation failed for document %s", document_id
        )
