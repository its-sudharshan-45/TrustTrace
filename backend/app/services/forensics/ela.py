from __future__ import annotations

import io

import cv2
import numpy as np
from PIL import Image

from app.services.forensics.types import SuspiciousRegion

ELA_QUALITY = 90
ELA_SCALE = 15
REGION_THRESHOLD_PERCENTILE = 92
MIN_REGION_AREA = 400


def _find_high_ela_regions(
    ela_gray: np.ndarray, page_number: int, threshold: float
) -> list[SuspiciousRegion]:
    mask = (ela_gray.astype(np.float32) >= threshold).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions: list[SuspiciousRegion] = []

    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w * h < MIN_REGION_AREA:
            continue
        regions.append(
            SuspiciousRegion(
                x=int(x),
                y=int(y),
                width=int(w),
                height=int(h),
                detection_reason="High ELA",
                page_number=page_number,
            )
        )

    return regions


def analyze_ela(image_rgb: np.ndarray, page_number: int = 1) -> tuple[float, np.ndarray, list[SuspiciousRegion], dict]:
    """Run Error Level Analysis on an RGB image."""
    pil_original = Image.fromarray(image_rgb)
    buffer = io.BytesIO()
    pil_original.save(buffer, format="JPEG", quality=ELA_QUALITY)
    buffer.seek(0)
    recompressed = np.array(Image.open(buffer).convert("RGB"))

    diff = np.abs(image_rgb.astype(np.float32) - recompressed.astype(np.float32))
    ela_gray = np.clip(diff.mean(axis=2) * ELA_SCALE, 0, 255).astype(np.uint8)

    ela_bgr = cv2.applyColorMap(ela_gray, cv2.COLORMAP_JET)
    ela_rgb = cv2.cvtColor(ela_bgr, cv2.COLOR_BGR2RGB)

    threshold = float(np.percentile(ela_gray, REGION_THRESHOLD_PERCENTILE))
    score = min(1.0, threshold / 255.0)
    regions = _find_high_ela_regions(ela_gray, page_number, threshold)

    details = {
        "ela_threshold": round(threshold, 2),
        "ela_mean": round(float(ela_gray.mean()), 2),
        "ela_max": int(ela_gray.max()),
        "region_count": len(regions),
    }

    return score, ela_rgb, regions, details
