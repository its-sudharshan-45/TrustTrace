from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
# pyrefly: ignore [missing-import]
from pdf2image import convert_from_bytes
# pyrefly: ignore [missing-import]
from pdf2image.exceptions import PDFInfoNotInstalledError, PDFPageCountError, PDFSyntaxError
from PIL import Image

from app.config import settings
from app.schemas.ocr import OcrPageResult


class OcrPreprocessError(Exception):
    pass


def _pdf2image_kwargs() -> dict:
    kwargs: dict = {"dpi": settings.ocr_dpi, "fmt": "png"}
    if settings.poppler_bin_path:
        kwargs["poppler_path"] = settings.poppler_bin_path
    return kwargs


def load_image_from_bytes(content: bytes) -> np.ndarray:
    try:
        image = Image.open(io.BytesIO(content))
        if image.mode != "RGB":
            image = image.convert("RGB")
        return np.array(image)
    except Exception as exc:
        raise OcrPreprocessError(f"Unable to decode image: {exc}") from exc


def pdf_bytes_to_images(content: bytes, dpi: int | None = None) -> list[np.ndarray]:
    try:
        kwargs = _pdf2image_kwargs()
        if dpi is not None:
            kwargs["dpi"] = dpi
        pages = convert_from_bytes(content, **kwargs)
    except PDFInfoNotInstalledError as exc:
        raise OcrPreprocessError(
            "Poppler is not installed. Set POPPLER_PATH in .env (required for PDF OCR)."
        ) from exc
    except (PDFPageCountError, PDFSyntaxError) as exc:
        raise OcrPreprocessError(f"Invalid or corrupted PDF: {exc}") from exc
    except Exception as exc:
        raise OcrPreprocessError(f"PDF to image conversion failed: {exc}") from exc

    if not pages:
        raise OcrPreprocessError("PDF contains no pages")

    return [np.array(page.convert("RGB")) for page in pages]


def preprocess_for_ocr(image: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    _, threshold = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.cvtColor(threshold, cv2.COLOR_GRAY2RGB)


def file_bytes_to_page_images(content: bytes, file_type: str, file_name: str) -> list[np.ndarray]:
    normalized_type = (file_type or "").lower()
    normalized_name = file_name.lower()

    if "pdf" in normalized_type or normalized_name.endswith(".pdf"):
        return pdf_bytes_to_images(content)

    if normalized_type.startswith("image/") or normalized_name.endswith(
        (".png", ".jpg", ".jpeg", ".webp")
    ):
        return [preprocess_for_ocr(load_image_from_bytes(content))]

    raise OcrPreprocessError(f"Unsupported file type for OCR: {file_type or file_name}")


def save_debug_image(image: np.ndarray, filename: str) -> Path:
    output_path = settings.ocr_temp_path / filename
    Image.fromarray(image).save(output_path)
    return output_path


def empty_page_result(page_number: int, engine: str) -> OcrPageResult:
    return OcrPageResult(
        page_number=page_number,
        extracted_text="",
        confidence_score=0.0,
        word_count=0,
        engine=engine,
        blocks=[],
        metadata={},
    )
