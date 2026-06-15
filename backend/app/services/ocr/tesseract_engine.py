import io
from pathlib import Path

import numpy as np
import pytesseract
from PIL import Image

from app.config import settings
from app.schemas.ocr import OcrPageResult, OcrTextBlock
from app.services.ocr.preprocessor import empty_page_result


class TesseractEngineError(Exception):
    pass


def _configure_tesseract() -> None:
    import os

    if settings.tesseract_path:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_path

    if settings.tessdata_prefix:
        os.environ["TESSDATA_PREFIX"] = settings.tessdata_prefix
    elif settings.tesseract_path:
        tessdata_dir = Path(settings.tesseract_path).parent / "tessdata"
        if tessdata_dir.exists():
            os.environ["TESSDATA_PREFIX"] = str(tessdata_dir) + os.sep


def _verify_tesseract() -> None:
    _configure_tesseract()
    try:
        pytesseract.get_tesseract_version()
    except pytesseract.TesseractNotFoundError as exc:
        raise TesseractEngineError(
            "Tesseract is not installed or not on PATH. Set TESSERACT_CMD in .env."
        ) from exc
    except Exception as exc:
        raise TesseractEngineError(f"Tesseract configuration error: {exc}") from exc


def extract_page_with_tesseract(image: np.ndarray, page_number: int) -> OcrPageResult:
    _verify_tesseract()

    pil_image = Image.fromarray(image)
    lang = "eng" if "en" in settings.easyocr_language_list else "+".join(
        settings.easyocr_language_list
    )

    try:
        extracted_text = pytesseract.image_to_string(pil_image, lang=lang).strip()
        data = pytesseract.image_to_data(
            pil_image,
            lang=lang,
            output_type=pytesseract.Output.DICT,
        )
    except Exception as exc:
        raise TesseractEngineError(f"Tesseract extraction failed: {exc}") from exc

    blocks: list[OcrTextBlock] = []
    confidences: list[float] = []

    for index in range(len(data["text"])):
        text = str(data["text"][index]).strip()
        if not text:
            continue

        try:
            conf = float(data["conf"][index])
        except (TypeError, ValueError):
            conf = -1.0

        if conf < 0:
            continue

        normalized_conf = conf / 100.0
        confidences.append(normalized_conf)
        blocks.append(
            OcrTextBlock(
                block_index=len(blocks),
                text=text,
                confidence=round(normalized_conf, 4),
                bbox={
                    "x": int(data["left"][index]),
                    "y": int(data["top"][index]),
                    "width": int(data["width"][index]),
                    "height": int(data["height"][index]),
                },
            )
        )

    average_confidence = sum(confidences) / len(confidences) if confidences else 0.0

    return OcrPageResult(
        page_number=page_number,
        extracted_text=extracted_text,
        confidence_score=round(average_confidence, 4),
        word_count=len(extracted_text.split()) if extracted_text else 0,
        engine="tesseract",
        blocks=blocks,
        metadata={"block_count": len(blocks)},
    )


def extract_with_tesseract(images: list[np.ndarray]) -> list[OcrPageResult]:
    if not images:
        return [empty_page_result(1, "tesseract")]

    return [
        extract_page_with_tesseract(image, page_number=index + 1)
        for index, image in enumerate(images)
    ]
