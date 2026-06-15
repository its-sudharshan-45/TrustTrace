from __future__ import annotations

from app.services.ocr.preprocessor import (
    OcrPreprocessError,
    load_image_from_bytes,
    pdf_bytes_to_images,
)

FORENSIC_DPI = 150  # Lower than OCR DPI — sufficient for image manipulation detection


class ForensicPreprocessError(Exception):
    pass


def file_bytes_to_forensic_images(
    content: bytes, file_type: str, file_name: str
) -> list:
    """Load raw RGB page images for forensic analysis (no OCR thresholding)."""
    normalized_type = (file_type or "").lower()
    normalized_name = file_name.lower()

    try:
        if "pdf" in normalized_type or normalized_name.endswith(".pdf"):
            return pdf_bytes_to_images(content, dpi=FORENSIC_DPI)

        if normalized_type.startswith("image/") or normalized_name.endswith(
            (".png", ".jpg", ".jpeg", ".webp")
        ):
            return [load_image_from_bytes(content)]
    except OcrPreprocessError as exc:
        raise ForensicPreprocessError(str(exc)) from exc
    except Exception as exc:
        raise ForensicPreprocessError(
            f"Failed to load document for forensic analysis: {exc}"
        ) from exc

    raise ForensicPreprocessError(
        f"Unsupported file type for forensic analysis: {file_type or file_name}"
    )
