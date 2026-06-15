from __future__ import annotations

import io
import time
from typing import Callable

import numpy as np
from PIL import Image

from app.services.forensics.compression import analyze_compression
from app.services.forensics.ela import analyze_ela
from app.services.forensics.noise import analyze_noise
from app.services.forensics.preprocessor import (
    ForensicPreprocessError,
    file_bytes_to_forensic_images,
)
from app.services.forensics.quality import analyze_quality
from app.services.forensics.types import ForensicAnalysisResult, PageForensicResult, SuspiciousRegion

FORENSIC_TIMEOUT_SECONDS = 300
MAX_FORENSIC_PAGES = 5


class ForensicPipelineError(Exception):
    pass


def _aggregate_scores(page_results: list[PageForensicResult]) -> tuple[float, float, float, float]:
    if not page_results:
        return 0.0, 0.0, 0.0, 0.0

    return (
        max(p.ela_score for p in page_results),
        max(p.noise_score for p in page_results),
        max(p.compression_score for p in page_results),
        max(p.quality_score for p in page_results),
    )


def _merge_regions(page_results: list[PageForensicResult]) -> list[SuspiciousRegion]:
    regions: list[SuspiciousRegion] = []
    for page in page_results:
        regions.extend(page.suspicious_regions)
        regions.extend(page.artifact_regions)
    return regions


def analyze_page(image_rgb: np.ndarray, page_number: int) -> PageForensicResult:
    ela_score, ela_image, ela_regions, ela_details = analyze_ela(image_rgb, page_number)
    noise_score, noise_regions, noise_details = analyze_noise(image_rgb, page_number)
    compression_score, artifact_regions, compression_details = analyze_compression(
        image_rgb, page_number
    )
    quality_score, quality_details = analyze_quality(image_rgb)

    suspicious_regions = ela_regions + noise_regions

    return PageForensicResult(
        page_number=page_number,
        ela_score=ela_score,
        noise_score=noise_score,
        compression_score=compression_score,
        quality_score=quality_score,
        ela_image=ela_image,
        suspicious_regions=suspicious_regions,
        artifact_regions=artifact_regions,
        details={
            "ela": ela_details,
            "noise": noise_details,
            "compression": compression_details,
            "quality": quality_details,
        },
    )


def ela_image_to_png_bytes(ela_image: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    Image.fromarray(ela_image).save(buffer, format="PNG")
    return buffer.getvalue()


def run_forensic_analysis(
    content: bytes,
    file_type: str,
    file_name: str,
    on_progress: Callable[[int], None] | None = None,
) -> ForensicAnalysisResult:
    started = time.monotonic()

    def check_timeout() -> None:
        if time.monotonic() - started > FORENSIC_TIMEOUT_SECONDS:
            raise ForensicPipelineError(
                "Forensic analysis timed out. Please try with a smaller document."
            )

    try:
        pages = file_bytes_to_forensic_images(content, file_type, file_name)
    except ForensicPreprocessError as exc:
        raise ForensicPipelineError(str(exc)) from exc

    if not pages:
        raise ForensicPipelineError("No pages found for forensic analysis.")

    if len(pages) > MAX_FORENSIC_PAGES:
        pages = pages[:MAX_FORENSIC_PAGES]

    if on_progress:
        on_progress(10)

    page_results: list[PageForensicResult] = []
    total_pages = len(pages)

    for index, page_image in enumerate(pages, start=1):
        check_timeout()
        page_results.append(analyze_page(page_image, index))
        if on_progress:
            progress = 10 + int((index / total_pages) * 80)
            on_progress(min(progress, 90))

    ela_score, noise_score, compression_score, quality_score = _aggregate_scores(page_results)
    all_regions = _merge_regions(page_results)

    preview_page = max(page_results, key=lambda p: p.ela_score)
    forensic_json = {
        "page_count": total_pages,
        "pages": [
            {
                "page_number": p.page_number,
                "ela_score": round(p.ela_score, 6),
                "noise_score": round(p.noise_score, 6),
                "compression_score": round(p.compression_score, 6),
                "quality_score": round(p.quality_score, 6),
                "suspicious_regions": [r.to_dict() for r in p.suspicious_regions],
                "artifact_regions": [r.to_dict() for r in p.artifact_regions],
                "details": p.details,
            }
            for p in page_results
        ],
        "aggregated": {
            "ela_score": round(ela_score, 6),
            "noise_score": round(noise_score, 6),
            "compression_score": round(compression_score, 6),
            "quality_score": round(quality_score, 6),
        },
        "suspicious_regions": [r.to_dict() for r in all_regions],
    }

    if on_progress:
        on_progress(95)

    return ForensicAnalysisResult(
        ela_score=ela_score,
        noise_score=noise_score,
        compression_score=compression_score,
        quality_score=quality_score,
        suspicious_region_count=len(all_regions),
        suspicious_regions=all_regions,
        ela_image_path=None,
        ela_preview_page=preview_page.page_number,
        page_results=page_results,
        forensic_json=forensic_json,
    )
