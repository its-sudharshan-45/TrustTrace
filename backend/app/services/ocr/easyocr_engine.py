from __future__ import annotations

from functools import lru_cache

import easyocr
import numpy as np

from app.config import settings
from app.schemas.ocr import OcrPageResult, OcrTextBlock
from app.services.ocr.preprocessor import empty_page_result


class EasyOcrEngineError(Exception):
    pass


@lru_cache(maxsize=1)
def _get_reader() -> easyocr.Reader:
    try:
        return easyocr.Reader(
            settings.easyocr_language_list,
            gpu=settings.ocr_gpu,
            verbose=False,
        )
    except Exception as exc:
        raise EasyOcrEngineError(f"Failed to initialize EasyOCR: {exc}") from exc


def extract_page_with_easyocr(image: np.ndarray, page_number: int) -> OcrPageResult:
    reader = _get_reader()

    try:
        detections = reader.readtext(image)
    except Exception as exc:
        raise EasyOcrEngineError(f"EasyOCR extraction failed: {exc}") from exc

    blocks: list[OcrTextBlock] = []
    confidences: list[float] = []

    for index, (bbox, text, confidence) in enumerate(detections):
        cleaned = str(text).strip()
        if not cleaned:
            continue

        score = float(confidence)
        confidences.append(score)
        blocks.append(
            OcrTextBlock(
                block_index=index,
                text=cleaned,
                confidence=round(score, 4),
                bbox={"points": [[float(x), float(y)] for x, y in bbox]},
            )
        )

    extracted_text = "\n".join(block.text for block in blocks)
    average_confidence = sum(confidences) / len(confidences) if confidences else 0.0

    return OcrPageResult(
        page_number=page_number,
        extracted_text=extracted_text,
        confidence_score=round(average_confidence, 4),
        word_count=len(extracted_text.split()),
        engine="easyocr",
        blocks=blocks,
        metadata={"detection_count": len(blocks)},
    )


def extract_with_easyocr(images: list[np.ndarray]) -> list[OcrPageResult]:
    if not images:
        return [empty_page_result(1, "easyocr")]

    return [
        extract_page_with_easyocr(image, page_number=index + 1)
        for index, image in enumerate(images)
    ]
