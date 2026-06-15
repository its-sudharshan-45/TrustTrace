from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.database.supabase_client import supabase
from app.schemas.metadata_api import (
    ExtractMetadataResponse,
    MetadataResponse,
    MetadataStatusResponse,
)
from app.services.download_service import DocumentDownloadError, download_document, get_document_record
from app.services.metadata.extractor import (
    MetadataExtractionError,
    extract_metadata_from_bytes,
    metadata_to_json_safe,
)

logger = logging.getLogger(__name__)

USER_FRIENDLY_METADATA_ERRORS = {
    "encrypted": "This PDF is encrypted. Metadata cannot be extracted.",
    "password": "This PDF is password-protected. Metadata cannot be extracted.",
    "corrupt": "The file appears to be corrupted or unreadable.",
    "exif": "No EXIF metadata found in this image.",
    "unsupported": "Metadata extraction is not supported for this file type.",
}


def _friendly_metadata_error(message: str) -> str:
    lower = message.lower()
    for key, friendly in USER_FRIENDLY_METADATA_ERRORS.items():
        if key in lower:
            return friendly
    if len(message) > 200:
        return "Metadata extraction failed. Please try again."
    return message


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_document(document_id: str, user_id: str) -> dict:
    return get_document_record(document_id, user_id)


def _get_metadata_record(document_id: str) -> dict | None:
    result = (
        supabase.table("document_metadata")
        .select("*")
        .eq("document_id", document_id)
        .maybe_single()
        .execute()
    )
    if result is None:
        return None
    return result.data


def create_metadata_job(document_id: str, user_id: str) -> ExtractMetadataResponse:
    _get_owned_document(document_id, user_id)

    existing = _get_metadata_record(document_id)
    if existing and existing.get("metadata_status") == "processing":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Metadata extraction is already in progress.",
        )

    row = {
        "document_id": document_id,
        "metadata_json": {},
        "metadata_type": "pdf",
        "metadata_status": "processing",
        "error_message": None,
        "extracted_at": None,
    }

    if existing:
        result = (
            supabase.table("document_metadata")
            .update(row)
            .eq("document_id", document_id)
            .execute()
        )
    else:
        result = supabase.table("document_metadata").insert(row).execute()

    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create metadata extraction job.",
        )

    record = result.data[0] if isinstance(result.data, list) else result.data
    return ExtractMetadataResponse(
        metadata_id=record["id"],
        status="processing",
    )


def run_metadata_extraction(document_id: str, user_id: str) -> None:
    existing = _get_metadata_record(document_id)
    if not existing:
        create_metadata_job(document_id, user_id)
        existing = _get_metadata_record(document_id)

    try:
        downloaded = download_document(document_id, user_id)

        metadata_type, metadata_json = extract_metadata_from_bytes(
            content=downloaded.content,
            file_type=downloaded.file_type,
            file_name=downloaded.file_name,
            file_size=downloaded.file_size,
        )

        safe_json = metadata_to_json_safe(metadata_json)

        supabase.table("document_metadata").update(
            {
                "metadata_json": safe_json,
                "metadata_type": metadata_type,
                "metadata_status": "completed",
                "error_message": None,
                "extracted_at": _now_iso(),
            }
        ).eq("document_id", document_id).execute()

    except DocumentDownloadError as exc:
        _fail_metadata(document_id, _friendly_metadata_error(str(exc)))
    except MetadataExtractionError as exc:
        _fail_metadata(document_id, _friendly_metadata_error(str(exc)))
    except Exception as exc:
        logger.exception("Metadata extraction failed for document %s", document_id)
        _fail_metadata(document_id, _friendly_metadata_error(str(exc)))


def _fail_metadata(document_id: str, message: str) -> None:
    existing = _get_metadata_record(document_id)
    if not existing:
        supabase.table("document_metadata").insert(
            {
                "document_id": document_id,
                "metadata_json": {},
                "metadata_type": "pdf",
                "metadata_status": "failed",
                "error_message": message,
            }
        ).execute()
    else:
        supabase.table("document_metadata").update(
            {
                "metadata_status": "failed",
                "error_message": message,
            }
        ).eq("document_id", document_id).execute()


def get_metadata_status(document_id: str, user_id: str) -> MetadataStatusResponse:
    _get_owned_document(document_id, user_id)
    record = _get_metadata_record(document_id)

    if not record:
        return MetadataStatusResponse(status="not_extracted")

    status_map = {
        "processing": "processing",
        "completed": "completed",
        "failed": "failed",
    }

    return MetadataStatusResponse(
        status=status_map.get(record["metadata_status"], "not_extracted"),
        metadata_id=record["id"],
        metadata_type=record.get("metadata_type"),
        error_message=record.get("error_message"),
    )


def get_metadata(document_id: str, user_id: str) -> MetadataResponse:
    _get_owned_document(document_id, user_id)
    record = _get_metadata_record(document_id)

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Metadata has not been extracted for this document.",
        )

    if record["metadata_status"] == "processing":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Metadata extraction is still in progress.",
        )

    if record["metadata_status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=record.get("error_message") or "Metadata extraction failed.",
        )

    metadata_json = record.get("metadata_json") or {}
    general = metadata_json.get("general", {})

    return MetadataResponse(
        metadata_id=record["id"],
        document_id=document_id,
        metadata_type=record["metadata_type"],
        metadata_status="completed",
        metadata_json=metadata_json,
        general=general,
        extracted_at=record.get("extracted_at"),
        error_message=record.get("error_message"),
    )


def get_metadata_summary_for_documents(document_ids: list[str]) -> dict[str, str]:
    if not document_ids:
        return {}

    result = (
        supabase.table("document_metadata")
        .select("document_id, metadata_status")
        .in_("document_id", document_ids)
        .execute()
    )

    summaries: dict[str, str] = {}
    for row in result.data or []:
        status_val = row.get("metadata_status", "not_extracted")
        if status_val == "processing":
            summaries[row["document_id"]] = "processing"
        elif status_val == "completed":
            summaries[row["document_id"]] = "completed"
        elif status_val == "failed":
            summaries[row["document_id"]] = "failed"

    return summaries
