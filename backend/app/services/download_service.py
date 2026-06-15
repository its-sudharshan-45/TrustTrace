from fastapi import HTTPException, status

from app.config import settings
from app.database.supabase_client import supabase
from app.schemas.ocr import DownloadedDocument


class DocumentDownloadError(Exception):
    pass


def download_file(storage_path: str) -> bytes:
    if not storage_path:
        raise DocumentDownloadError("Storage path is empty")

    try:
        return supabase.storage.from_(settings.storage_bucket).download(storage_path)
    except Exception as exc:
        raise DocumentDownloadError(f"Failed to download file: {exc}") from exc


def get_document_record(document_id: str, user_id: str | None = None) -> dict:
    query = supabase.table("documents").select("*").eq("id", document_id)
    if user_id:
        query = query.eq("user_id", user_id)

    result = query.execute()
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return result.data[0]


def download_document(
    document_id: str,
    user_id: str | None = None,
) -> DownloadedDocument:
    row = get_document_record(document_id, user_id)
    storage_path = row.get("storage_path", "")

    try:
        content = download_file(storage_path)
    except DocumentDownloadError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return DownloadedDocument(
        document_id=row["id"],
        user_id=row["user_id"],
        file_name=row["file_name"],
        file_type=row["file_type"],
        file_size=row["file_size"],
        storage_path=storage_path,
        content=content,
    )


def download_document_by_storage_path(
    storage_path: str,
    file_name: str = "document",
    file_type: str = "application/octet-stream",
) -> bytes:
    return download_file(storage_path)
