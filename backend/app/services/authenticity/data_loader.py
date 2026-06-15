from __future__ import annotations

from typing import Any

from app.database.supabase_client import supabase


class AuthenticityDataError(Exception):
    pass


def _get_completed_ocr(document_id: str) -> dict:
    job = (
        supabase.table("ocr_jobs")
        .select("*")
        .eq("document_id", document_id)
        .eq("status", "completed")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if not job.data:
        raise AuthenticityDataError("OCR must be completed before authenticity calculation.")
    return job.data[0]


def _get_metadata(document_id: str) -> dict:
    result = (
        supabase.table("document_metadata")
        .select("*")
        .eq("document_id", document_id)
        .eq("metadata_status", "completed")
        .maybe_single()
        .execute()
    )
    if result is None or not result.data:
        raise AuthenticityDataError("Metadata must be extracted before authenticity calculation.")
    return result.data


def _get_forensics(document_id: str) -> dict:
    job = (
        supabase.table("forensic_jobs")
        .select("id")
        .eq("document_id", document_id)
        .eq("status", "completed")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if not job.data:
        raise AuthenticityDataError("Forensic analysis must be completed before authenticity calculation.")

    result = (
        supabase.table("forensic_results")
        .select("*")
        .eq("job_id", job.data[0]["id"])
        .maybe_single()
        .execute()
    )
    if result is None or not result.data:
        raise AuthenticityDataError("Forensic results not found.")
    return result.data


def _get_anomalies(document_id: str) -> dict:
    job = (
        supabase.table("anomaly_jobs")
        .select("id")
        .eq("document_id", document_id)
        .eq("status", "completed")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if not job.data:
        raise AuthenticityDataError("Anomaly analysis must be completed before authenticity calculation.")

    result = (
        supabase.table("anomaly_results")
        .select("*")
        .eq("job_id", job.data[0]["id"])
        .maybe_single()
        .execute()
    )
    if result is None or not result.data:
        raise AuthenticityDataError("Anomaly results not found.")
    return result.data


def load_evidence(document_id: str) -> dict[str, Any]:
    ocr_job = _get_completed_ocr(document_id)

    pages = (
        supabase.table("ocr_pages")
        .select("page_number, extracted_text, confidence_score, word_count")
        .eq("job_id", ocr_job["id"])
        .order("page_number")
        .execute()
    ).data or []

    metadata = _get_metadata(document_id)
    forensics = _get_forensics(document_id)
    anomalies = _get_anomalies(document_id)

    return {
        "ocr_job": ocr_job,
        "ocr_pages": pages,
        "metadata": metadata,
        "metadata_json": metadata.get("metadata_json") or {},
        "forensics": forensics,
        "forensic_json": forensics.get("forensic_json") or {},
        "anomalies": anomalies,
        "anomalies_json": anomalies.get("anomalies_json") or {},
    }
