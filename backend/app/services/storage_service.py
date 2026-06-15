import re
import uuid
from pathlib import Path

from app.config import settings
from app.database.supabase_client import supabase


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name
    name = re.sub(r"[^\w.\-]", "_", name)
    return name or "document"


def build_storage_path(user_id: str, document_id: str, filename: str) -> str:
    safe_name = sanitize_filename(filename)
    return f"{user_id}/{document_id}/{safe_name}"


def upload_file(
    storage_path: str,
    file_content: bytes,
    content_type: str,
    *,
    upsert: bool = False,
) -> None:
    supabase.storage.from_(settings.storage_bucket).upload(
        path=storage_path,
        file=file_content,
        file_options={"content-type": content_type, "upsert": str(upsert).lower()},
    )


def build_forensic_storage_path(
    user_id: str, document_id: str, job_id: str, filename: str
) -> str:
    safe_name = sanitize_filename(filename)
    return f"{user_id}/{document_id}/forensics/{job_id}/{safe_name}"


def delete_file(storage_path: str) -> None:
    supabase.storage.from_(settings.storage_bucket).remove([storage_path])


def create_signed_url(storage_path: str, expires_in: int = 3600) -> str:
    result = supabase.storage.from_(settings.storage_bucket).create_signed_url(
        storage_path, expires_in
    )
    return result["signedURL"]
