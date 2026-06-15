from __future__ import annotations

import io
import json
from datetime import datetime
from typing import Any

from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS
from pypdf import PdfReader
from pypdf.errors import PdfReadError

try:
    import exifread
except ImportError:
    exifread = None  # type: ignore


class MetadataExtractionError(Exception):
    pass


def _serialize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8", errors="replace")
        except Exception:
            return value.hex()
    if isinstance(value, (list, tuple)):
        return [_serialize_value(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _serialize_value(v) for k, v in value.items()}
    return str(value)


def _parse_pdf_date(value: str | None) -> str | None:
    if not value:
        return None
    raw = str(value)
    if raw.startswith("D:"):
        raw = raw[2:]
    for fmt in ("%Y%m%d%H%M%S", "%Y%m%d%H%M%SZ", "%Y%m%d"):
        try:
            return datetime.strptime(raw[: len(fmt.replace("%", "")) + 4], fmt).isoformat()
        except ValueError:
            continue
    return raw


def extract_pdf_metadata(content: bytes, file_name: str) -> dict[str, Any]:
    try:
        reader = PdfReader(io.BytesIO(content))
    except PdfReadError as exc:
        if "encrypted" in str(exc).lower():
            raise MetadataExtractionError(
                "This PDF is encrypted. Metadata cannot be extracted."
            ) from exc
        raise MetadataExtractionError(f"Corrupted or unreadable PDF: {exc}") from exc
    except Exception as exc:
        raise MetadataExtractionError(f"Failed to read PDF: {exc}") from exc

    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception:
            raise MetadataExtractionError(
                "This PDF is password-protected. Metadata cannot be extracted."
            )

    meta = reader.metadata or {}
    info: dict[str, Any] = {
        "author": _serialize_value(getattr(meta, "author", None)),
        "creator": _serialize_value(getattr(meta, "creator", None)),
        "producer": _serialize_value(getattr(meta, "producer", None)),
        "subject": _serialize_value(getattr(meta, "subject", None)),
        "title": _serialize_value(getattr(meta, "title", None)),
        "creation_date": _parse_pdf_date(getattr(meta, "creation_date", None)),
        "modification_date": _parse_pdf_date(getattr(meta, "modification_date", None)),
        "page_count": len(reader.pages),
        "pdf_version": getattr(reader, "pdf_header", None) or "unknown",
    }

    raw_meta = {}
    if hasattr(meta, "get_object"):
        try:
            obj = meta.get_object()
            if hasattr(obj, "items"):
                raw_meta = {str(k): _serialize_value(v) for k, v in obj.items()}
        except Exception:
            pass

    return {
        "type": "pdf",
        "file_name": file_name,
        "fields": info,
        "raw": raw_meta,
    }


def _get_exif_with_pillow(image: Image.Image) -> dict[str, Any]:
    exif_data = image.getexif()
    if not exif_data:
        return {}

    result: dict[str, Any] = {}
    for tag_id, value in exif_data.items():
        tag = TAGS.get(tag_id, str(tag_id))
        result[tag] = _serialize_value(value)

        if tag == "GPSInfo" and isinstance(value, dict):
            gps: dict[str, Any] = {}
            for gps_tag_id, gps_value in value.items():
                gps_tag = GPSTAGS.get(gps_tag_id, str(gps_tag_id))
                gps[gps_tag] = _serialize_value(gps_value)
            result["GPS"] = gps

    return result


def _get_exif_with_exifread(content: bytes) -> dict[str, Any]:
    if exifread is None:
        return {}

    try:
        tags = exifread.process_file(io.BytesIO(content), details=False)
    except Exception:
        return {}

    result: dict[str, Any] = {}
    for tag, value in tags.items():
        if tag in ("JPEGThumbnail", "TIFFThumbnail", "Filename", "EXIF MakerNote"):
            continue
        result[tag] = str(value)

    return result


def extract_image_metadata(content: bytes, file_name: str) -> dict[str, Any]:
    try:
        image = Image.open(io.BytesIO(content))
        image.load()
    except Exception as exc:
        raise MetadataExtractionError(f"Corrupted or unreadable image: {exc}") from exc

    width, height = image.size
    pillow_exif = _get_exif_with_pillow(image)
    exifread_data = _get_exif_with_exifread(content)

    fields: dict[str, Any] = {
        "format": image.format,
        "mode": image.mode,
        "width": width,
        "height": height,
        "resolution": f"{width} x {height}",
        "date_taken": (
            pillow_exif.get("DateTimeOriginal")
            or pillow_exif.get("DateTime")
            or exifread_data.get("EXIF DateTimeOriginal")
            or exifread_data.get("Image DateTime")
        ),
        "camera_make": pillow_exif.get("Make") or exifread_data.get("Image Make"),
        "camera_model": pillow_exif.get("Model") or exifread_data.get("Image Model"),
        "software": pillow_exif.get("Software") or exifread_data.get("Image Software"),
        "gps": pillow_exif.get("GPS") or _extract_gps_from_exifread(exifread_data),
    }

    return {
        "type": "image",
        "file_name": file_name,
        "fields": fields,
        "exif_pillow": pillow_exif,
        "exif_exifread": exifread_data,
    }


def _extract_gps_from_exifread(data: dict[str, Any]) -> dict[str, Any] | None:
    gps_keys = [k for k in data if k.startswith("GPS ")]
    if not gps_keys:
        return None
    return {k.replace("GPS ", ""): data[k] for k in gps_keys}


def extract_metadata_from_bytes(
    content: bytes,
    file_type: str,
    file_name: str,
    file_size: int,
) -> tuple[str, dict[str, Any]]:
    normalized_type = (file_type or "").lower()
    normalized_name = file_name.lower()

    general = {
        "file_type": file_type,
        "file_name": file_name,
        "file_size_bytes": file_size,
        "file_size_human": _human_size(file_size),
    }

    if "pdf" in normalized_type or normalized_name.endswith(".pdf"):
        metadata = extract_pdf_metadata(content, file_name)
        general["created_date"] = metadata["fields"].get("creation_date")
        general["modified_date"] = metadata["fields"].get("modification_date")
        return "pdf", {"general": general, **metadata}

    if normalized_type.startswith("image/") or normalized_name.endswith(
        (".png", ".jpg", ".jpeg", ".webp")
    ):
        metadata = extract_image_metadata(content, file_name)
        general["created_date"] = metadata["fields"].get("date_taken")
        general["modified_date"] = None
        return "image", {"general": general, **metadata}

    raise MetadataExtractionError(
        f"Unsupported file type for metadata extraction: {file_type or file_name}"
    )


def _human_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


def metadata_to_json_safe(data: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(data, default=str))
