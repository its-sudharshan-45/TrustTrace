from __future__ import annotations

import cv2
import numpy as np

from app.services.forensics.types import SuspiciousRegion

GRID_ROWS = 8
GRID_COLS = 8
NOISE_OUTLIER_FACTOR = 2.0


def _local_noise_variance(gray: np.ndarray, x: int, y: int, w: int, h: int) -> float:
    roi = gray[y : y + h, x : x + w]
    if roi.size == 0:
        return 0.0
    laplacian = cv2.Laplacian(roi, cv2.CV_64F)
    return float(laplacian.var())


def analyze_noise(image_rgb: np.ndarray, page_number: int = 1) -> tuple[float, list[SuspiciousRegion], dict]:
    """Detect regions with abnormal local noise variance."""
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    height, width = gray.shape
    cell_h = max(1, height // GRID_ROWS)
    cell_w = max(1, width // GRID_COLS)

    variances: list[float] = []
    cells: list[tuple[int, int, int, int]] = []

    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            x = col * cell_w
            y = row * cell_h
            w = cell_w if col < GRID_COLS - 1 else width - x
            h = cell_h if row < GRID_ROWS - 1 else height - y
            variances.append(_local_noise_variance(gray, x, y, w, h))
            cells.append((x, y, w, h))

    if not variances:
        return 0.0, [], {"grid_rows": GRID_ROWS, "grid_cols": GRID_COLS}

    median = float(np.median(variances))
    mad = float(np.median(np.abs(np.array(variances) - median))) or 1e-6
    threshold = median + NOISE_OUTLIER_FACTOR * mad * 1.4826

    regions: list[SuspiciousRegion] = []
    for variance, (x, y, w, h) in zip(variances, cells):
        if variance > threshold:
            regions.append(
                SuspiciousRegion(
                    x=x,
                    y=y,
                    width=w,
                    height=h,
                    detection_reason="Noise anomaly",
                    page_number=page_number,
                )
            )

    if variances:
        normalized = max(0.0, (max(variances) - median) / (median + 1e-6))
        score = min(1.0, normalized / 5.0)
    else:
        score = 0.0

    details = {
        "median_variance": round(median, 4),
        "threshold": round(threshold, 4),
        "max_variance": round(max(variances), 4) if variances else 0,
        "anomalous_cells": len(regions),
    }

    return score, regions, details
