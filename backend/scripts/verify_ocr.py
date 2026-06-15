"""Verify OCR extraction on local sample image and PDF files."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from scripts.generate_samples import SAMPLE_PDF, SAMPLE_TEXT, ensure_samples  # noqa: E402
from app.services.ocr.pipeline import OcrPipelineError, extract_from_bytes  # noqa: E402


def _print_result(label: str, result) -> bool:
    print(f"\n{'=' * 60}")
    print(label)
    print(f"{'=' * 60}")
    print(f"Engine:             {result.engine}")
    print(f"Pages:              {result.total_pages}")
    print(f"Average confidence: {result.average_confidence:.2%}")
    print(f"Extracted text:\n{result.full_text[:500]}")

    normalized = result.full_text.replace("\n", " ").strip().lower()
    expected = SAMPLE_TEXT.lower()
    matched = expected in normalized or any(
        token in normalized for token in expected.split() if len(token) > 3
    )

    if matched:
        print("Verification:       PASS")
    else:
        print("Verification:       WARN (expected text not fully matched)")
        print(f"Expected snippet:   {SAMPLE_TEXT}")

    return matched


def main() -> int:
    print("TrustTrace OCR Verification")
    print("-" * 60)

    image_path, pdf_path = ensure_samples()
    print(f"Sample image: {image_path}")
    print(f"Sample PDF:   {pdf_path}")

    results: list[bool] = []

    try:
        image_bytes = image_path.read_bytes()
        image_result = extract_from_bytes(
            content=image_bytes,
            file_type="image/png",
            file_name=image_path.name,
            engine="easyocr",
        )
        results.append(_print_result("EasyOCR — Sample PNG", image_result))
    except Exception as exc:
        print(f"\nEasyOCR image test FAILED: {exc}")
        results.append(False)

    try:
        pdf_bytes = pdf_path.read_bytes()
        pdf_result = extract_from_bytes(
            content=pdf_bytes,
            file_type="application/pdf",
            file_name=pdf_path.name,
            engine="easyocr",
        )
        results.append(_print_result("EasyOCR — Sample PDF", pdf_result))
    except OcrPipelineError as exc:
        print(f"\nEasyOCR PDF test FAILED: {exc}")
        print("Hint: Install Poppler and set POPPLER_PATH in backend/.env")
        results.append(False)
    except Exception as exc:
        print(f"\nEasyOCR PDF test FAILED: {exc}")
        results.append(False)

    try:
        image_bytes = image_path.read_bytes()
        tess_result = extract_from_bytes(
            content=image_bytes,
            file_type="image/png",
            file_name=image_path.name,
            engine="tesseract",
        )
        results.append(_print_result("Tesseract — Sample PNG", tess_result))
    except Exception as exc:
        print(f"\nTesseract image test FAILED: {exc}")
        print("Hint: Install Tesseract and set TESSERACT_CMD in backend/.env")
        results.append(False)

    passed = sum(results)
    total = len(results)
    print(f"\n{'=' * 60}")
    print(f"Summary: {passed}/{total} checks passed")

    return 0 if passed >= 2 else 1


if __name__ == "__main__":
    raise SystemExit(main())
