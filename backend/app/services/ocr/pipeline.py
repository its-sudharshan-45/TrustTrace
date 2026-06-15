from __future__ import annotations

from typing import Literal

from app.schemas.ocr import DownloadedDocument, OcrExtractionResult, OcrPageResult
from app.services.download_service import download_document
from app.services.ocr.easyocr_engine import extract_with_easyocr
from app.services.ocr.preprocessor import OcrPreprocessError, file_bytes_to_page_images
from app.services.ocr.tesseract_engine import extract_with_tesseract

OcrEngineChoice = Literal["easyocr", "tesseract", "hybrid"]


class OcrPipelineError(Exception):
    pass


def extract_from_bytes(
    content: bytes,
    file_type: str,
    file_name: str,
    engine: OcrEngineChoice = "easyocr",
) -> OcrExtractionResult:
    try:
        page_images = file_bytes_to_page_images(content, file_type, file_name)
    except OcrPreprocessError as exc:
        raise OcrPipelineError(str(exc)) from exc

    if engine == "easyocr":
        pages = extract_with_easyocr(page_images)
    elif engine == "tesseract":
        pages = extract_with_tesseract(page_images)
    elif engine == "hybrid":
        easyocr_pages = extract_with_easyocr(page_images)
        tesseract_pages = extract_with_tesseract(page_images)
        pages = _merge_hybrid_pages(easyocr_pages, tesseract_pages)
    else:
        raise OcrPipelineError(f"Unsupported OCR engine: {engine}")

    return OcrExtractionResult.from_pages(engine=engine, pages=pages)


def extract_from_document(
    document_id: str,
    user_id: str | None = None,
    engine: OcrEngineChoice = "easyocr",
) -> OcrExtractionResult:
    downloaded = download_document(document_id, user_id)
    return extract_from_bytes(
        content=downloaded.content,
        file_type=downloaded.file_type,
        file_name=downloaded.file_name,
        engine=engine,
    )


def _merge_hybrid_pages(
    easyocr_pages: list[OcrPageResult],
    tesseract_pages: list[OcrPageResult],
) -> list[OcrPageResult]:
    merged: list[OcrPageResult] = []
    total = max(len(easyocr_pages), len(tesseract_pages))

    for index in range(total):
        easy_page = easyocr_pages[index] if index < len(easyocr_pages) else None
        tess_page = tesseract_pages[index] if index < len(tesseract_pages) else None

        primary = easy_page or tess_page
        secondary = tess_page or easy_page
        if not primary:
            continue

        primary_text = primary.extracted_text.strip()
        secondary_text = secondary.extracted_text.strip() if secondary else ""
        chosen_text = primary_text if len(primary_text) >= len(secondary_text) else secondary_text

        merged.append(
            OcrPageResult(
                page_number=primary.page_number,
                extracted_text=chosen_text,
                confidence_score=max(
                    primary.confidence_score,
                    secondary.confidence_score if secondary else 0.0,
                ),
                word_count=len(chosen_text.split()) if chosen_text else 0,
                engine="hybrid",
                blocks=primary.blocks,
                metadata={
                    "easyocr_confidence": primary.confidence_score if easy_page else 0.0,
                    "tesseract_confidence": secondary.confidence_score if tess_page else 0.0,
                },
            )
        )

    return merged
