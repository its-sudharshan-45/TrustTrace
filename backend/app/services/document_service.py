import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, UploadFile, status

from app.config import settings
from app.database.models import ALLOWED_EXTENSIONS, ALLOWED_MIME_TYPES
from app.database.supabase_client import supabase
from app.schemas.document import DocumentListResponse, DocumentResponse, DocumentStats
from app.services.analysis_pipeline import get_analysis_summary_for_documents
from app.services.authenticity_job_service import get_authenticity_summary_for_documents
from app.services.anomaly_job_service import get_anomaly_summary_for_documents
from app.services.forensic_job_service import get_forensics_summary_for_documents
from app.services.metadata_job_service import get_metadata_summary_for_documents
from app.services.ocr_job_service import get_ocr_summary_for_documents
from app.services.report_job_service import get_report_summary_for_documents
from app.services.storage_service import (
    build_storage_path,
    create_signed_url,
    delete_file,
    upload_file,
)


def _row_to_document(
    row: dict,
    signed_url: str | None = None,
    ocr_summary: dict | None = None,
    metadata_status: str = "not_extracted",
    forensics_status: str = "not_run",
    suspicious_region_count: int | None = None,
    anomaly_status: str = "not_run",
    anomaly_count: int | None = None,
    severity_level: str | None = None,
    authenticity_status: str = "not_calculated",
    final_score: float | None = None,
    risk_level: str | None = None,
    verdict: str | None = None,
    report_status: str = "not_generated",
    report_id: str | None = None,
    pdf_url: str | None = None,
    analysis_status: str = "not_started",
    analysis_progress: int | None = None,
    analysis_stage_label: str | None = None,
) -> DocumentResponse:
    return DocumentResponse(
        id=row["id"],
        user_id=row["user_id"],
        file_name=row["file_name"],
        file_type=row["file_type"],
        file_size=row["file_size"],
        storage_url=signed_url or row.get("storage_url", ""),
        upload_date=row["upload_date"],
        status=row["status"],
        ocr_page_count=ocr_summary.get("ocr_page_count") if ocr_summary else None,
        ocr_confidence=ocr_summary.get("ocr_confidence") if ocr_summary else None,
        ocr_progress=ocr_summary.get("progress_percentage") if ocr_summary else None,
        metadata_status=metadata_status,
        forensics_status=forensics_status,
        suspicious_region_count=suspicious_region_count,
        anomaly_status=anomaly_status,
        anomaly_count=anomaly_count,
        severity_level=severity_level,
        authenticity_status=authenticity_status,
        final_score=final_score,
        risk_level=risk_level,
        verdict=verdict,
        report_status=report_status,
        report_id=report_id,
        pdf_url=pdf_url,
        analysis_status=analysis_status,
        analysis_progress=analysis_progress,
        analysis_stage_label=analysis_stage_label,
    )


def _validate_file(file: UploadFile, content: bytes) -> None:
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Filename is required",
        )

    ext = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file format. Allowed: PDF, PNG, JPG, JPEG",
        )

    content_type = file.content_type or ""
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file type: {content_type}. Allowed: PDF, PNG, JPG, JPEG",
        )

    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.max_upload_size_mb} MB",
        )

    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="File is empty",
        )


def _compute_stats(documents: list[dict]) -> DocumentStats:
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    uploaded_today = 0
    processing_count = 0
    completed_count = 0

    for doc in documents:
        upload_date = doc["upload_date"]
        if isinstance(upload_date, str):
            upload_date = datetime.fromisoformat(upload_date.replace("Z", "+00:00"))

        if upload_date >= today_start:
            uploaded_today += 1
        if doc["status"] == "processing":
            processing_count += 1
        if doc["status"] == "completed":
            completed_count += 1

    return DocumentStats(
        total_documents=len(documents),
        uploaded_today=uploaded_today,
        processing_count=processing_count,
        completed_count=completed_count,
    )


async def upload_document(user_id: str, file: UploadFile) -> DocumentResponse:
    content = await file.read()
    _validate_file(file, content)

    document_id = str(uuid.uuid4())
    storage_path = build_storage_path(user_id, document_id, file.filename or "document")

    row = {
        "id": document_id,
        "user_id": user_id,
        "file_name": file.filename,
        "file_type": file.content_type,
        "file_size": len(content),
        "storage_url": "",
        "storage_path": storage_path,
        "status": "uploaded",
    }

    try:
        result = supabase.table("documents").insert(row).execute()
        if not result.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create document record",
            )

        upload_file(storage_path, content, file.content_type or "application/octet-stream")
        signed_url = create_signed_url(storage_path)

        supabase.table("documents").update(
            {"storage_url": signed_url}
        ).eq("id", document_id).execute()

        inserted = result.data[0]
        inserted["storage_url"] = signed_url
        return _row_to_document(inserted, signed_url)

    except HTTPException:
        raise
    except Exception as exc:
        supabase.table("documents").delete().eq("id", document_id).execute()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(exc)}",
        ) from exc


def list_documents(user_id: str) -> DocumentListResponse:
    result = (
        supabase.table("documents")
        .select("*")
        .eq("user_id", user_id)
        .order("upload_date", desc=True)
        .execute()
    )
    rows = result.data or []
    stats = _compute_stats(rows)

    doc_ids = [row["id"] for row in rows]
    ocr_summaries = get_ocr_summary_for_documents(doc_ids)
    metadata_summaries = get_metadata_summary_for_documents(doc_ids)
    forensics_summaries = get_forensics_summary_for_documents(doc_ids)
    anomaly_summaries = get_anomaly_summary_for_documents(doc_ids)
    authenticity_summaries = get_authenticity_summary_for_documents(doc_ids)
    report_summaries = get_report_summary_for_documents(doc_ids)
    analysis_summaries = get_analysis_summary_for_documents(doc_ids)

    documents = []
    for row in rows:
        signed_url = row.get("storage_url", "")
        storage_path = row.get("storage_path", "")
        if storage_path:
            try:
                signed_url = create_signed_url(storage_path)
            except Exception:
                pass
        rpt = report_summaries.get(row["id"], {})
        analysis = analysis_summaries.get(row["id"], {})
        documents.append(
            _row_to_document(
                row,
                signed_url,
                ocr_summaries.get(row["id"]),
                metadata_summaries.get(row["id"], "not_extracted"),
                forensics_summaries.get(row["id"], {}).get(
                    "forensics_status", "not_run"
                ),
                forensics_summaries.get(row["id"], {}).get(
                    "suspicious_region_count"
                ),
                anomaly_summaries.get(row["id"], {}).get(
                    "anomaly_status", "not_run"
                ),
                anomaly_summaries.get(row["id"], {}).get("anomaly_count"),
                anomaly_summaries.get(row["id"], {}).get("severity_level"),
                authenticity_summaries.get(row["id"], {}).get(
                    "authenticity_status", "not_calculated"
                ),
                authenticity_summaries.get(row["id"], {}).get("final_score"),
                authenticity_summaries.get(row["id"], {}).get("risk_level"),
                authenticity_summaries.get(row["id"], {}).get("verdict"),
                rpt.get("report_status", "not_generated"),
                rpt.get("report_id"),
                rpt.get("pdf_url"),
                analysis.get("analysis_status", "not_started"),
                analysis.get("analysis_progress"),
                analysis.get("analysis_stage_label"),
            )
        )

    return DocumentListResponse(documents=documents, stats=stats)


def get_document(user_id: str, document_id: str) -> DocumentResponse:
    result = (
        supabase.table("documents")
        .select("*")
        .eq("id", document_id)
        .eq("user_id", user_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    row = result.data[0]
    storage_path = row.get("storage_path", "")
    signed_url = row.get("storage_url", "")
    if storage_path:
        try:
            signed_url = create_signed_url(storage_path)
        except Exception:
            pass

    metadata_summaries = get_metadata_summary_for_documents([document_id])
    forensics_summaries = get_forensics_summary_for_documents([document_id])
    forensics = forensics_summaries.get(document_id, {})
    anomaly_summaries = get_anomaly_summary_for_documents([document_id])
    anomaly = anomaly_summaries.get(document_id, {})
    authenticity_summaries = get_authenticity_summary_for_documents([document_id])
    auth = authenticity_summaries.get(document_id, {})
    report_summaries = get_report_summary_for_documents([document_id])
    rpt = report_summaries.get(document_id, {})
    analysis_summaries = get_analysis_summary_for_documents([document_id])
    analysis = analysis_summaries.get(document_id, {})
    return _row_to_document(
        row,
        signed_url,
        metadata_status=metadata_summaries.get(document_id, "not_extracted"),
        forensics_status=forensics.get("forensics_status", "not_run"),
        suspicious_region_count=forensics.get("suspicious_region_count"),
        anomaly_status=anomaly.get("anomaly_status", "not_run"),
        anomaly_count=anomaly.get("anomaly_count"),
        severity_level=anomaly.get("severity_level"),
        authenticity_status=auth.get("authenticity_status", "not_calculated"),
        final_score=auth.get("final_score"),
        risk_level=auth.get("risk_level"),
        verdict=auth.get("verdict"),
        report_status=rpt.get("report_status", "not_generated"),
        report_id=rpt.get("report_id"),
        pdf_url=rpt.get("pdf_url"),
        analysis_status=analysis.get("analysis_status", "not_started"),
        analysis_progress=analysis.get("analysis_progress"),
        analysis_stage_label=analysis.get("analysis_stage_label"),
    )


def delete_document(user_id: str, document_id: str) -> None:
    result = (
        supabase.table("documents")
        .select("storage_path")
        .eq("id", document_id)
        .eq("user_id", user_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    storage_path = result.data[0].get("storage_path", "")
    if storage_path:
        try:
            delete_file(storage_path)
        except Exception:
            pass

    supabase.table("documents").delete().eq("id", document_id).eq(
        "user_id", user_id
    ).execute()
