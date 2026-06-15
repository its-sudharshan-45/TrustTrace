from __future__ import annotations

import cv2
import numpy as np

GRID_ROWS = 6
GRID_COLS = 6


def _region_metrics(gray: np.ndarray, x: int, y: int, w: int, h: int) -> dict[str, float]:
    roi = gray[y : y + h, x : x + w]
    if roi.size == 0:
        return {"sharpness": 0.0, "contrast": 0.0, "blur": 1.0}

    laplacian_var = float(cv2.Laplacian(roi, cv2.CV_64F).var())
    contrast = float(roi.std())
    blur = 1.0 / (laplacian_var + 1.0)

    return {
        "sharpness": laplacian_var,
        "contrast": contrast,
        "blur": blur,
    }


def analyze_quality(image_rgb: np.ndarray) -> tuple[float, dict]:
    """Measure sharpness, blur, and contrast consistency across regions."""
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    height, width = gray.shape
    cell_h = max(1, height // GRID_ROWS)
    cell_w = max(1, width // GRID_COLS)

    sharpness_vals: list[float] = []
    contrast_vals: list[float] = []
    blur_vals: list[float] = []

    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            x = col * cell_w
            y = row * cell_h
            w = cell_w if col < GRID_COLS - 1 else width - x
            h = cell_h if row < GRID_ROWS - 1 else height - y
            metrics = _region_metrics(gray, x, y, w, h)
            sharpness_vals.append(metrics["sharpness"])
            contrast_vals.append(metrics["contrast"])
            blur_vals.append(metrics["blur"])

    sharpness_cv = float(np.std(sharpness_vals) / (np.mean(sharpness_vals) + 1e-6))
    contrast_cv = float(np.std(contrast_vals) / (np.mean(contrast_vals) + 1e-6))
    blur_cv = float(np.std(blur_vals) / (np.mean(blur_vals) + 1e-6))

    inconsistency = (sharpness_cv + contrast_cv + blur_cv) / 3.0
    score = min(1.0, inconsistency / 1.5)

    details = {
        "sharpness_mean": round(float(np.mean(sharpness_vals)), 4),
        "sharpness_std": round(float(np.std(sharpness_vals)), 4),
        "contrast_mean": round(float(np.mean(contrast_vals)), 4),
        "contrast_std": round(float(np.std(contrast_vals)), 4),
        "blur_variation": round(blur_cv, 4),
        "inconsistency_index": round(inconsistency, 4),
    }

    return score, details
