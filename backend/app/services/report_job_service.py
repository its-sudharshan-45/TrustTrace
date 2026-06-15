"""
report_job_service.py
──────────────────────
Orchestrates report creation, PDF generation, Supabase Storage upload,
and status retrieval. Follows the same pattern as authenticity_job_service.py.
"""
from __future__ import annotations

import json
import logging
import random
import string
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.database.supabase_client import supabase
from app.schemas.report_api import (
    GenerateReportResponse,
    ReportResponse,
    ReportStatusResponse,
)
from app.services.download_service import get_document_record
from app.services.report_generator import build_report_json
from app.services.report_pdf_generator import generate_pdf
from app.services.storage_service import create_signed_url, upload_file

logger = logging.getLogger(__name__)

_REPORT_BUCKET = "uploads"  # same private bucket as documents


# ─────────────────────────── helpers ────────────────────────────────────────

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _make_report_id() -> str:
    """Generate a human-readable report ID: TT-YYYYMMDD-XXXXXXXX"""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    rand_part  = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    return f"TT-{date_part}-{rand_part}"


def _build_pdf_storage_path(user_id: str, document_id: str, report_id: str) -> str:
    return f"reports/{user_id}/{document_id}/{report_id}.pdf"


def _get_owned_document(document_id: str, user_id: str) -> dict:
    return get_document_record(document_id, user_id)


def _get_latest_report_row(document_id: str) -> dict | None:
    result = (
        supabase.table("verification_reports")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _get_report_row_by_id(report_db_id: str) -> dict | None:
    result = (
        supabase.table("verification_reports")
        .select("*")
        .eq("id", report_db_id)
        .maybe_single()
        .execute()
    )
    return result.data if result else None


def _fail_report(report_db_id: str, message: str) -> None:
    supabase.table("verification_reports").update(
        {
            "status": "failed",
            "error_message": message[:1000],
            "completed_at": _now_iso(),
        }
    ).eq("id", report_db_id).execute()


def _row_to_response(row: dict) -> ReportResponse:
    return ReportResponse(
        id=row["id"],
        report_id=row["report_id"],
        document_id=row["document_id"],
        status=row["status"],
        report_json=row.get("report_json") or {},
        pdf_url=row.get("pdf_url"),
        created_at=str(row["created_at"]),
        completed_at=str(row["completed_at"]) if row.get("completed_at") else None,
        error_message=row.get("error_message"),
    )


# ─────────────────────────── public API ──────────────────────────────────────

def create_report_job(document_id: str, user_id: str) -> GenerateReportResponse:
    """Validate ownership and insert a pending report row."""
    _get_owned_document(document_id, user_id)

    # Allow re-generation — if the latest is pending/generating, reject
    latest = _get_latest_report_row(document_id)
    if latest and latest.get("status") in ("pending", "generating"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report generation is already in progress for this document.",
        )

    report_id = _make_report_id()

    result = supabase.table("verification_reports").insert(
        {
            "document_id": document_id,
            "user_id": user_id,
            "report_id": report_id,
            "status": "pending",
            "report_json": {},
        }
    ).execute()

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create report job.",
        )

    row = result.data[0]
    return GenerateReportResponse(
        job_id=row["id"],
        report_id=report_id,
        status="pending",
    )


def run_report_job(report_db_id: str, document_id: str, user_id: str) -> None:
    """Background task: build JSON → generate PDF → upload → mark completed."""
    try:
        _get_owned_document(document_id, user_id)

        # Fetch report_id from DB row
        row = _get_report_row_by_id(report_db_id)
        if not row:
            logger.error("Report row %s not found — aborting job", report_db_id)
            return
        report_id = row["report_id"]

        # Mark as generating
        supabase.table("verification_reports").update(
            {"status": "generating"}
        ).eq("id", report_db_id).execute()

        # ── Step 1: Build report JSON ───────────────────────────────────────
        logger.info("Step 1/3 — Building report JSON for document %s", document_id)
        report_json_data = build_report_json(document_id, report_id)

        # Store JSON immediately (even before PDF)
        supabase.table("verification_reports").update(
            {"report_json": json.loads(json.dumps(report_json_data, default=str))}
        ).eq("id", report_db_id).execute()

        # ── Step 2: Generate PDF ────────────────────────────────────────────
        logger.info("Step 2/3 — Generating PDF for report %s", report_id)
        pdf_bytes = generate_pdf(report_json_data)

        # ── Step 3: Upload PDF to Supabase Storage ──────────────────────────
        logger.info("Step 3/3 — Uploading PDF (%d bytes)", len(pdf_bytes))
        pdf_path = _build_pdf_storage_path(user_id, document_id, report_id)
        upload_file(pdf_path, pdf_bytes, "application/pdf", upsert=True)
        pdf_signed_url = create_signed_url(pdf_path, expires_in=86400)  # 24 hr

        # ── Mark completed ──────────────────────────────────────────────────
        supabase.table("verification_reports").update(
            {
                "status": "completed",
                "pdf_storage_path": pdf_path,
                "pdf_url": pdf_signed_url,
                "completed_at": _now_iso(),
                "error_message": None,
            }
        ).eq("id", report_db_id).execute()

        logger.info("Report %s completed successfully", report_id)

    except Exception as exc:
        logger.exception("Report generation failed for document %s", document_id)
        _fail_report(report_db_id, str(exc))


def get_report_status(document_id: str, user_id: str) -> ReportStatusResponse:
    _get_owned_document(document_id, user_id)
    row = _get_latest_report_row(document_id)

    if not row:
        return ReportStatusResponse(status="not_generated")

    status_map = {
        "pending":    "pending",
        "generating": "generating",
        "completed":  "completed",
        "failed":     "failed",
    }

    return ReportStatusResponse(
        status=status_map.get(row["status"], "not_generated"),
        report_id=row.get("report_id"),
        job_id=row.get("id"),
        error_message=row.get("error_message"),
    )


def get_report(document_id: str, user_id: str) -> ReportResponse:
    _get_owned_document(document_id, user_id)
    row = _get_latest_report_row(document_id)

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No report has been generated for this document.",
        )

    if row["status"] in ("pending", "generating"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report generation is still in progress.",
        )

    if row["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=row.get("error_message") or "Report generation failed.",
        )

    # Refresh the signed URL so it doesn't expire during the session
    pdf_path = row.get("pdf_storage_path")
    if pdf_path:
        try:
            fresh_url = create_signed_url(pdf_path, expires_in=86400)
            supabase.table("verification_reports").update(
                {"pdf_url": fresh_url}
            ).eq("id", row["id"]).execute()
            row["pdf_url"] = fresh_url
        except Exception:
            pass  # Keep stale URL rather than error out

    return _row_to_response(row)


def get_report_summary_for_documents(document_ids: list[str]) -> dict[str, dict]:
    """Return lightweight report status/id/pdf_url for each document_id."""
    if not document_ids:
        return {}

    rows_result = (
        supabase.table("verification_reports")
        .select("id, document_id, report_id, status, pdf_url, pdf_storage_path, created_at")
        .in_("document_id", document_ids)
        .order("created_at", desc=True)
        .execute()
    )

    latest: dict[str, dict] = {}
    for row in rows_result.data or []:
        doc_id = row["document_id"]
        if doc_id not in latest:
            latest[doc_id] = row

    summaries: dict[str, dict] = {}
    for doc_id, row in latest.items():
        db_status = row.get("status", "not_generated")
        mapped = {
            "pending":    "pending",
            "generating": "generating",
            "completed":  "completed",
            "failed":     "failed",
        }.get(db_status, "not_generated")

        summaries[doc_id] = {
            "report_status": mapped,
            "report_id": row.get("report_id"),
            "pdf_url": row.get("pdf_url"),
        }

    return summaries
