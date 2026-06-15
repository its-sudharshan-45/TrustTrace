from __future__ import annotations

from typing import Any

from app.database.supabase_client import supabase


class AnomalyDataError(Exception):
    pass


def _get_latest_ocr_job(document_id: str) -> dict | None:
    result = (
        supabase.table("ocr_jobs")
        .select("*")
        .eq("document_id", document_id)
        .eq("status", "completed")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _get_metadata(document_id: str) -> dict | None:
    result = (
        supabase.table("document_metadata")
        .select("*")
        .eq("document_id", document_id)
        .eq("metadata_status", "completed")
        .maybe_single()
        .execute()
    )
    if result is None:
        return None
    return result.data


def _get_forensics(document_id: str) -> dict | None:
    job_result = (
        supabase.table("forensic_jobs")
        .select("id")
        .eq("document_id", document_id)
        .eq("status", "completed")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if not job_result.data:
        return None

    result = (
        supabase.table("forensic_results")
        .select("*")
        .eq("job_id", job_result.data[0]["id"])
        .maybe_single()
        .execute()
    )
    if result is None:
        return None
    return result.data


def load_analysis_context(document_id: str, document: dict) -> dict[str, Any]:
    ocr_job = _get_latest_ocr_job(document_id)
    if not ocr_job:
        raise AnomalyDataError(
            "OCR must be completed before anomaly analysis. Process OCR first."
        )

    metadata = _get_metadata(document_id)
    if not metadata:
        raise AnomalyDataError(
            "Metadata must be extracted before anomaly analysis."
        )

    forensics = _get_forensics(document_id)
    if not forensics:
        raise AnomalyDataError(
            "Forensic analysis must be completed before anomaly detection."
        )

    pages_result = (
        supabase.table("ocr_pages")
        .select("id, page_number, extracted_text, confidence_score, word_count")
        .eq("job_id", ocr_job["id"])
        .order("page_number")
        .execute()
    )
    pages = pages_result.data or []
    page_ids = [p["id"] for p in pages]

    text_blocks: list[dict] = []
    if page_ids:
        blocks_result = (
            supabase.table("ocr_text_blocks")
            .select("page_id, block_index, text, confidence, bbox")
            .in_("page_id", page_ids)
            .order("block_index")
            .execute()
        )
        text_blocks = blocks_result.data or []

    return {
        "document": document,
        "ocr_job": ocr_job,
        "ocr_pages": pages,
        "ocr_text_blocks": text_blocks,
        "metadata": metadata,
        "metadata_json": metadata.get("metadata_json") or {},
        "metadata_type": metadata.get("metadata_type", "pdf"),
        "forensics": forensics,
        "forensic_json": forensics.get("forensic_json") or {},
    }
