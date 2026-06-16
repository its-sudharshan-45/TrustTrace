from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.database.supabase_client import supabase
from app.schemas.ocr_api import OcrResultResponse, OcrStatusResponse, ProcessOcrResponse
from app.services.download_service import DocumentDownloadError, get_document_record
from app.services.ocr.pipeline import OcrPipelineError, extract_from_document

logger = logging.getLogger(__name__)

USER_FRIENDLY_ERRORS = {
    "poppler": "PDF processing failed. The document may be corrupted or Poppler is not configured.",
    "tesseract": "Text extraction failed. OCR engine configuration error.",
    "download": "Could not retrieve the document file from storage.",
    "empty": "The document file is empty or unreadable.",
    "timeout": "OCR processing timed out. Please try again with a smaller document.",
    "corrupt": "The document appears to be corrupted or in an unsupported format.",
}


def _friendly_error(message: str) -> str:
    lower = message.lower()
    for key, friendly in USER_FRIENDLY_ERRORS.items():
        if key in lower:
            return friendly
    if len(message) > 200:
        return "OCR processing failed. Please try again or upload a different file."
    return message


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_document(document_id: str, user_id: str) -> dict:
    return get_document_record(document_id, user_id)


def _get_latest_job(document_id: str) -> dict | None:
    result = (
        supabase.table("ocr_jobs")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def _compute_progress(job: dict | None) -> int:
    if not job:
        return 0
    job_status = job.get("status", "")
    if job_status == "completed":
        return 100
    if job_status == "failed":
        return 0
    total = job.get("total_pages") or 1
    processed = job.get("processed_pages") or 0
    if job_status == "processing" and total > 0:
        return min(99, int((processed / total) * 100))
    if job_status == "pending":
        return 0
    return 0


def create_ocr_job(document_id: str, user_id: str) -> ProcessOcrResponse:
    doc = _get_owned_document(document_id, user_id)

    if doc["status"] == "processing":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="OCR is already in progress for this document.",
        )

    if doc["status"] == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="OCR has already been completed for this document.",
        )

    if doc["status"] not in ("uploaded", "failed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot process document with status '{doc['status']}'.",
        )

    job_row = {
        "document_id": document_id,
        "user_id": user_id,
        "status": "pending",
        "engine": "easyocr",
        "total_pages": 1,
        "processed_pages": 0,
    }

    result = supabase.table("ocr_jobs").insert(job_row).execute()
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create OCR job.",
        )

    job = result.data[0]

    supabase.table("documents").update({"status": "processing"}).eq(
        "id", document_id
    ).eq("user_id", user_id).execute()

    return ProcessOcrResponse(job_id=job["id"], status=job["status"])


def run_ocr_job(
    job_id: str,
    document_id: str,
    user_id: str,
    *,
    chain_downstream: bool = True,
) -> None:
    try:
        supabase.table("ocr_jobs").update(
            {"status": "processing", "started_at": _now_iso()}
        ).eq("id", job_id).execute()

        result = extract_from_document(document_id, user_id, engine="easyocr")

        supabase.table("ocr_jobs").update(
            {"total_pages": result.total_pages}
        ).eq("id", job_id).execute()

        for page in result.pages:
            page_row = {
                "job_id": job_id,
                "document_id": document_id,
                "page_number": page.page_number,
                "extracted_text": page.extracted_text,
                "confidence_score": page.confidence_score,
                "word_count": page.word_count,
                "engine": page.engine,
                "metadata": page.metadata,
            }
            inserted = supabase.table("ocr_pages").insert(page_row).execute()
            if not inserted.data:
                continue

            page_id = inserted.data[0]["id"]
            blocks = [
                {
                    "page_id": page_id,
                    "block_index": block.block_index,
                    "text": block.text,
                    "confidence": block.confidence,
                    "bbox": block.bbox,
                }
                for block in page.blocks
            ]
            if blocks:
                supabase.table("ocr_text_blocks").insert(blocks).execute()

            supabase.table("ocr_jobs").update(
                {"processed_pages": page.page_number}
            ).eq("id", job_id).execute()

        supabase.table("ocr_jobs").update(
            {
                "status": "completed",
                "processed_pages": result.total_pages,
                "completed_at": _now_iso(),
                "error_message": None,
            }
        ).eq("id", job_id).execute()

        supabase.table("documents").update({"status": "completed"}).eq(
            "id", document_id
        ).eq("user_id", user_id).execute()

        if chain_downstream:
            try:
                from app.services.metadata_job_service import run_metadata_extraction

                run_metadata_extraction(document_id, user_id)
            except Exception:
                logger.exception(
                    "Metadata extraction after OCR failed for document %s",
                    document_id,
                )

    except DocumentDownloadError as exc:
        _fail_job(job_id, document_id, user_id, _friendly_error(str(exc)))
    except OcrPipelineError as exc:
        _fail_job(job_id, document_id, user_id, _friendly_error(str(exc)))
    except Exception as exc:
        logger.exception("OCR job %s failed", job_id)
        _fail_job(job_id, document_id, user_id, _friendly_error(str(exc)))


def _fail_job(job_id: str, document_id: str, user_id: str, message: str) -> None:
    supabase.table("ocr_jobs").update(
        {
            "status": "failed",
            "error_message": message,
            "completed_at": _now_iso(),
        }
    ).eq("id", job_id).execute()

    supabase.table("documents").update({"status": "failed"}).eq(
        "id", document_id
    ).eq("user_id", user_id).execute()


def get_ocr_status(document_id: str, user_id: str) -> OcrStatusResponse:
    doc = _get_owned_document(document_id, user_id)
    job = _get_latest_job(document_id)

    return OcrStatusResponse(
        status=doc["status"],
        job_id=job["id"] if job else None,
        progress_percentage=_compute_progress(job),
        error_message=job.get("error_message") if job else None,
    )


def get_ocr_results(document_id: str, user_id: str) -> OcrResultResponse:
    doc = _get_owned_document(document_id, user_id)

    if doc["status"] != "completed":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="OCR results are not available. Process the document first.",
        )

    job = _get_latest_job(document_id)
    if not job or job["status"] != "completed":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No completed OCR job found for this document.",
        )

    pages_result = (
        supabase.table("ocr_pages")
        .select("extracted_text, confidence_score, word_count")
        .eq("job_id", job["id"])
        .order("page_number")
        .execute()
    )
    pages = pages_result.data or []

    extracted_text = "\n\n".join(
        p["extracted_text"] for p in pages if p.get("extracted_text")
    )
    confidences = [
        float(p["confidence_score"])
        for p in pages
        if p.get("confidence_score") is not None
    ]
    word_count = sum(p.get("word_count", 0) for p in pages)
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

    return OcrResultResponse(
        extracted_text=extracted_text,
        page_count=len(pages),
        confidence_score=round(avg_confidence, 4),
        word_count=word_count,
        character_count=len(extracted_text),
        job_id=job["id"],
        completed_at=job.get("completed_at"),
    )


def get_ocr_summary_for_documents(document_ids: list[str]) -> dict[str, dict]:
    if not document_ids:
        return {}

    jobs_result = (
        supabase.table("ocr_jobs")
        .select("document_id, status, total_pages, processed_pages, id, created_at")
        .in_("document_id", document_ids)
        .order("created_at", desc=True)
        .execute()
    )

    summaries: dict[str, dict] = {}
    for job in jobs_result.data or []:
        doc_id = job["document_id"]
        if doc_id in summaries:
            continue
        summaries[doc_id] = {
            "job_id": job["id"],
            "job_status": job["status"],
            "total_pages": job.get("total_pages", 0),
            "progress_percentage": _compute_progress(job),
        }

    completed_job_ids = [
        s["job_id"] for s in summaries.values() if s.get("job_status") == "completed"
    ]

    if completed_job_ids:
        pages_result = (
            supabase.table("ocr_pages")
            .select("job_id, confidence_score")
            .in_("job_id", completed_job_ids)
            .execute()
        )
        conf_by_job: dict[str, list[float]] = {}
        page_count_by_job: dict[str, int] = {}
        for page in pages_result.data or []:
            jid = page["job_id"]
            page_count_by_job[jid] = page_count_by_job.get(jid, 0) + 1
            if page.get("confidence_score") is not None:
                conf_by_job.setdefault(jid, []).append(float(page["confidence_score"]))

        for doc_id, summary in summaries.items():
            jid = summary["job_id"]
            if jid in conf_by_job and conf_by_job[jid]:
                summary["ocr_confidence"] = round(
                    sum(conf_by_job[jid]) / len(conf_by_job[jid]), 4
                )
            if jid in page_count_by_job:
                summary["ocr_page_count"] = page_count_by_job[jid]

    return summaries
