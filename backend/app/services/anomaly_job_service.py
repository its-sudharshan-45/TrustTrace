from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.database.supabase_client import supabase
from app.schemas.anomaly_api import (
    AnomalyFindingResponse,
    AnomalyResultResponse,
    AnomalyStatusResponse,
    RunAnomalyAnalysisResponse,
)
from app.services.anomaly.data_loader import AnomalyDataError, load_analysis_context
from app.services.anomaly.pipeline import run_anomaly_analysis
from app.services.download_service import get_document_record

logger = logging.getLogger(__name__)

USER_FRIENDLY_ANOMALY_ERRORS = {
    "ocr": "OCR must be completed before anomaly analysis.",
    "metadata": "Metadata must be extracted before anomaly analysis.",
    "forensic": "Forensic analysis must be completed before anomaly detection.",
    "timeout": "Anomaly analysis timed out. Please try again.",
}


def _friendly_anomaly_error(message: str) -> str:
    lower = message.lower()
    for key, friendly in USER_FRIENDLY_ANOMALY_ERRORS.items():
        if key in lower:
            return friendly
    if len(message) > 200:
        return "Anomaly analysis failed. Please try again."
    return message


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_document(document_id: str, user_id: str) -> dict:
    return get_document_record(document_id, user_id)


def _get_latest_job(document_id: str) -> dict | None:
    result = (
        supabase.table("anomaly_jobs")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _get_result_for_job(job_id: str) -> dict | None:
    result = (
        supabase.table("anomaly_results")
        .select("*")
        .eq("job_id", job_id)
        .maybe_single()
        .execute()
    )
    if result is None:
        return None
    return result.data


def _update_job_progress(job_id: str, progress: int) -> None:
    supabase.table("anomaly_jobs").update({"progress": progress}).eq("id", job_id).execute()


def _fail_job(job_id: str, message: str) -> None:
    supabase.table("anomaly_jobs").update(
        {
            "status": "failed",
            "error_message": message,
            "completed_at": _now_iso(),
            "progress": 0,
        }
    ).eq("id", job_id).execute()


def create_anomaly_job(
    document_id: str, user_id: str, *, skip_prerequisite_check: bool = False
) -> RunAnomalyAnalysisResponse:
    document = _get_owned_document(document_id, user_id)

    if not skip_prerequisite_check:
        try:
            load_analysis_context(document_id, document)
        except AnomalyDataError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    latest = _get_latest_job(document_id)
    if latest and latest.get("status") in ("pending", "processing"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Anomaly analysis is already in progress for this document.",
        )

    job_row = {
        "document_id": document_id,
        "user_id": user_id,
        "status": "pending",
        "progress": 0,
    }

    result = supabase.table("anomaly_jobs").insert(job_row).execute()
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create anomaly analysis job.",
        )

    job = result.data[0]
    return RunAnomalyAnalysisResponse(job_id=job["id"], status="processing")


def run_anomaly_job(
    job_id: str,
    document_id: str,
    user_id: str,
    *,
    chain_downstream: bool = True,
) -> None:
    try:
        document = _get_owned_document(document_id, user_id)

        supabase.table("anomaly_jobs").update(
            {"status": "processing", "started_at": _now_iso(), "progress": 5}
        ).eq("id", job_id).execute()

        context = load_analysis_context(document_id, document)

        def on_progress(progress: int) -> None:
            _update_job_progress(job_id, progress)

        analysis = run_anomaly_analysis(context, on_progress=on_progress)

        supabase.table("anomaly_results").insert(
            {
                "document_id": document_id,
                "job_id": job_id,
                "anomaly_score": analysis.anomaly_score,
                "severity_level": analysis.severity_level,
                "anomaly_count": analysis.anomaly_count,
                "anomalies_json": json.loads(
                    json.dumps(analysis.anomalies_json, default=str)
                ),
            }
        ).execute()

        supabase.table("anomaly_jobs").update(
            {
                "status": "completed",
                "progress": 100,
                "completed_at": _now_iso(),
                "error_message": None,
            }
        ).eq("id", job_id).execute()

        if chain_downstream:
            try:
                from app.services.authenticity_job_service import (
                    trigger_authenticity_calculation,
                )

                trigger_authenticity_calculation(document_id, user_id)
            except Exception:
                logger.exception(
                    "Authenticity calculation after anomaly failed for document %s",
                    document_id,
                )

    except AnomalyDataError as exc:
        _fail_job(job_id, _friendly_anomaly_error(str(exc)))
    except HTTPException as exc:
        _fail_job(job_id, exc.detail if isinstance(exc.detail, str) else str(exc.detail))
    except Exception as exc:
        logger.exception("Anomaly analysis failed for document %s", document_id)
        _fail_job(job_id, _friendly_anomaly_error(str(exc)))


def get_anomaly_status(document_id: str, user_id: str) -> AnomalyStatusResponse:
    _get_owned_document(document_id, user_id)
    job = _get_latest_job(document_id)

    if not job:
        return AnomalyStatusResponse(status="not_run")

    status_map = {
        "pending": "processing",
        "processing": "processing",
        "completed": "completed",
        "failed": "failed",
    }

    return AnomalyStatusResponse(
        status=status_map.get(job["status"], "not_run"),
        job_id=job["id"],
        progress=job.get("progress") or 0,
        error_message=job.get("error_message"),
    )


def get_anomaly_results(document_id: str, user_id: str) -> AnomalyResultResponse:
    _get_owned_document(document_id, user_id)
    job = _get_latest_job(document_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Anomaly analysis has not been run for this document.",
        )

    if job["status"] in ("pending", "processing"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Anomaly analysis is still in progress.",
        )

    if job["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=job.get("error_message") or "Anomaly analysis failed.",
        )

    result = _get_result_for_job(job["id"])
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Anomaly results not found.",
        )

    anomalies_json = result.get("anomalies_json") or {}
    findings_data = anomalies_json.get("findings", [])

    return AnomalyResultResponse(
        result_id=result["id"],
        job_id=job["id"],
        document_id=document_id,
        anomaly_score=float(result["anomaly_score"] or 0),
        severity_level=result["severity_level"],
        anomaly_count=result.get("anomaly_count") or 0,
        findings=[
            AnomalyFindingResponse(
                anomaly_type=f["anomaly_type"],
                severity=f["severity"],
                explanation=f["explanation"],
                details=f.get("details", {}),
            )
            for f in findings_data
        ],
        anomalies_json=anomalies_json,
        completed_at=job.get("completed_at"),
    )


def get_anomaly_summary_for_documents(document_ids: list[str]) -> dict[str, dict]:
    if not document_ids:
        return {}

    jobs_result = (
        supabase.table("anomaly_jobs")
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
        supabase.table("anomaly_results")
        .select("job_id, anomaly_count, severity_level")
        .in_("job_id", job_ids)
        .execute()
    )

    result_by_job = {r["job_id"]: r for r in (results_result.data or [])}

    summaries: dict[str, dict] = {}
    for doc_id, job in latest_jobs.items():
        status_val = job.get("status", "not_run")
        if status_val in ("pending", "processing"):
            anomaly_status = "processing"
        elif status_val == "completed":
            anomaly_status = "completed"
        elif status_val == "failed":
            anomaly_status = "failed"
        else:
            anomaly_status = "not_run"

        result = result_by_job.get(job["id"])
        summaries[doc_id] = {
            "anomaly_status": anomaly_status,
            "anomaly_count": result.get("anomaly_count") if result else None,
            "severity_level": result.get("severity_level") if result else None,
        }

    return summaries


def trigger_anomaly_analysis(document_id: str, user_id: str) -> None:
    """Create and run anomaly job (used after forensics completion)."""
    try:
        job = create_anomaly_job(
            document_id, user_id, skip_prerequisite_check=False
        )
        run_anomaly_job(job.job_id, document_id, user_id)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_409_CONFLICT:
            return
        logger.warning(
            "Could not auto-trigger anomaly analysis for %s: %s",
            document_id,
            exc.detail,
        )
    except Exception:
        logger.exception(
            "Auto anomaly analysis failed for document %s", document_id
        )
