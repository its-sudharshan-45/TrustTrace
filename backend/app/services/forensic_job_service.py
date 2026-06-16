from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.database.supabase_client import supabase
from app.schemas.forensic_api import (
    ForensicsResultResponse,
    ForensicsStatusResponse,
    RunForensicsResponse,
    SuspiciousRegion as SuspiciousRegionSchema,
)
from app.services.download_service import DocumentDownloadError, download_document, get_document_record
from app.services.forensics.pipeline import (
    ForensicPipelineError,
    ela_image_to_png_bytes,
    run_forensic_analysis,
)
from app.services.storage_service import build_forensic_storage_path, create_signed_url, upload_file

logger = logging.getLogger(__name__)

USER_FRIENDLY_FORENSIC_ERRORS = {
    "timeout": "Forensic analysis timed out. Please try with a smaller document.",
    "corrupt": "The document appears to be corrupted or unreadable.",
    "unsupported": "Forensic analysis is not supported for this file type.",
    "poppler": "PDF processing failed. Poppler may not be configured.",
    "download": "Could not retrieve the document file from storage.",
}


def _friendly_forensic_error(message: str) -> str:
    lower = message.lower()
    for key, friendly in USER_FRIENDLY_FORENSIC_ERRORS.items():
        if key in lower:
            return friendly
    if len(message) > 200:
        return "Forensic analysis failed. Please try again."
    return message


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_document(document_id: str, user_id: str) -> dict:
    return get_document_record(document_id, user_id)


def _get_latest_job(document_id: str) -> dict | None:
    result = (
        supabase.table("forensic_jobs")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _get_result_for_job(job_id: str) -> dict | None:
    result = (
        supabase.table("forensic_results")
        .select("*")
        .eq("job_id", job_id)
        .maybe_single()
        .execute()
    )
    if result is None:
        return None
    return result.data


def _update_job_progress(job_id: str, progress: int) -> None:
    supabase.table("forensic_jobs").update({"progress": progress}).eq("id", job_id).execute()


def _fail_job(job_id: str, document_id: str, message: str) -> None:
    supabase.table("forensic_jobs").update(
        {
            "status": "failed",
            "error_message": message,
            "completed_at": _now_iso(),
            "progress": 0,
        }
    ).eq("id", job_id).execute()


def create_forensic_job(document_id: str, user_id: str) -> RunForensicsResponse:
    _get_owned_document(document_id, user_id)

    latest = _get_latest_job(document_id)
    if latest and latest.get("status") == "processing":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Forensic analysis is already in progress for this document.",
        )

    job_row = {
        "document_id": document_id,
        "user_id": user_id,
        "status": "pending",
        "progress": 0,
    }

    result = supabase.table("forensic_jobs").insert(job_row).execute()
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create forensic analysis job.",
        )

    job = result.data[0]
    return RunForensicsResponse(job_id=job["id"], status="processing")


def run_forensic_job(
    job_id: str,
    document_id: str,
    user_id: str,
    *,
    chain_downstream: bool = True,
) -> None:
    try:
        supabase.table("forensic_jobs").update(
            {"status": "processing", "started_at": _now_iso(), "progress": 5}
        ).eq("id", job_id).execute()

        downloaded = download_document(document_id, user_id)

        def on_progress(progress: int) -> None:
            _update_job_progress(job_id, progress)

        analysis = run_forensic_analysis(
            content=downloaded.content,
            file_type=downloaded.file_type,
            file_name=downloaded.file_name,
            on_progress=on_progress,
        )

        preview_page = next(
            (p for p in analysis.page_results if p.page_number == analysis.ela_preview_page),
            analysis.page_results[0],
        )

        ela_storage_path = None
        ela_image_url = None

        if preview_page.ela_image is not None:
            ela_filename = f"ela_page_{preview_page.page_number}.png"
            ela_storage_path = build_forensic_storage_path(
                user_id, document_id, job_id, ela_filename
            )
            ela_bytes = ela_image_to_png_bytes(preview_page.ela_image)
            upload_file(ela_storage_path, ela_bytes, "image/png", upsert=True)
            ela_image_url = create_signed_url(ela_storage_path)
            analysis.ela_image_path = ela_storage_path

        forensic_json = analysis.forensic_json
        forensic_json["ela_image_path"] = ela_storage_path
        forensic_json["ela_preview_page"] = analysis.ela_preview_page

        supabase.table("forensic_results").insert(
            {
                "document_id": document_id,
                "job_id": job_id,
                "ela_score": round(analysis.ela_score, 6),
                "noise_score": round(analysis.noise_score, 6),
                "compression_score": round(analysis.compression_score, 6),
                "quality_score": round(analysis.quality_score, 6),
                "suspicious_region_count": analysis.suspicious_region_count,
                "forensic_json": json.loads(json.dumps(forensic_json, default=str)),
            }
        ).execute()

        supabase.table("forensic_jobs").update(
            {
                "status": "completed",
                "progress": 100,
                "completed_at": _now_iso(),
                "error_message": None,
            }
        ).eq("id", job_id).execute()

        if chain_downstream:
            try:
                from app.services.anomaly_job_service import trigger_anomaly_analysis

                trigger_anomaly_analysis(document_id, user_id)
            except Exception:
                logger.exception(
                    "Anomaly analysis after forensics failed for document %s",
                    document_id,
                )

    except DocumentDownloadError as exc:
        _fail_job(job_id, document_id, _friendly_forensic_error(str(exc)))
    except ForensicPipelineError as exc:
        _fail_job(job_id, document_id, _friendly_forensic_error(str(exc)))
    except Exception as exc:
        logger.exception("Forensic analysis failed for document %s", document_id)
        _fail_job(job_id, document_id, _friendly_forensic_error(str(exc)))


def get_forensics_status(document_id: str, user_id: str) -> ForensicsStatusResponse:
    _get_owned_document(document_id, user_id)
    job = _get_latest_job(document_id)

    if not job:
        return ForensicsStatusResponse(status="not_run")

    status_map = {
        "pending": "processing",
        "processing": "processing",
        "completed": "completed",
        "failed": "failed",
    }

    return ForensicsStatusResponse(
        status=status_map.get(job["status"], "not_run"),
        job_id=job["id"],
        progress=job.get("progress") or 0,
        error_message=job.get("error_message"),
    )


def get_forensics_results(document_id: str, user_id: str) -> ForensicsResultResponse:
    _get_owned_document(document_id, user_id)
    job = _get_latest_job(document_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Forensic analysis has not been run for this document.",
        )

    if job["status"] == "processing" or job["status"] == "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Forensic analysis is still in progress.",
        )

    if job["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=job.get("error_message") or "Forensic analysis failed.",
        )

    result = _get_result_for_job(job["id"])
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Forensic results not found.",
        )

    forensic_json = result.get("forensic_json") or {}
    ela_storage_path = forensic_json.get("ela_image_path")
    ela_image_url = None
    if ela_storage_path:
        try:
            ela_image_url = create_signed_url(ela_storage_path)
        except Exception:
            pass

    regions_data = forensic_json.get("suspicious_regions", [])
    suspicious_regions = [
        SuspiciousRegionSchema(
            x=r["x"],
            y=r["y"],
            width=r["width"],
            height=r["height"],
            detection_reason=r["detection_reason"],
            page_number=r.get("page_number"),
        )
        for r in regions_data
    ]

    return ForensicsResultResponse(
        result_id=result["id"],
        job_id=job["id"],
        document_id=document_id,
        ela_score=float(result["ela_score"] or 0),
        noise_score=float(result["noise_score"] or 0),
        compression_score=float(result["compression_score"] or 0),
        quality_score=float(result["quality_score"] or 0),
        suspicious_region_count=result.get("suspicious_region_count") or 0,
        suspicious_regions=suspicious_regions,
        ela_image_url=ela_image_url,
        ela_image_path=ela_storage_path,
        forensic_json=forensic_json,
        completed_at=job.get("completed_at"),
    )


def get_forensics_summary_for_documents(document_ids: list[str]) -> dict[str, dict]:
    if not document_ids:
        return {}

    jobs_result = (
        supabase.table("forensic_jobs")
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
        supabase.table("forensic_results")
        .select("job_id, suspicious_region_count")
        .in_("job_id", job_ids)
        .execute()
    )

    region_counts = {
        row["job_id"]: row.get("suspicious_region_count", 0)
        for row in (results_result.data or [])
    }

    summaries: dict[str, dict] = {}
    for doc_id, job in latest_jobs.items():
        status_val = job.get("status", "not_run")
        if status_val in ("pending", "processing"):
            forensics_status = "processing"
        elif status_val == "completed":
            forensics_status = "completed"
        elif status_val == "failed":
            forensics_status = "failed"
        else:
            forensics_status = "not_run"

        summaries[doc_id] = {
            "forensics_status": forensics_status,
            "suspicious_region_count": region_counts.get(job["id"])
            if forensics_status == "completed"
            else None,
        }

    return summaries
