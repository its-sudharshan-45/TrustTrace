from __future__ import annotations

import cv2
import numpy as np

from app.services.forensics.types import SuspiciousRegion

BLOCK_SIZE = 8
ARTIFACT_THRESHOLD_FACTOR = 2.0


def _block_high_frequency_energy(gray: np.ndarray, x: int, y: int) -> float:
    block = gray[y : y + BLOCK_SIZE, x : x + BLOCK_SIZE]
    if block.shape[0] < BLOCK_SIZE or block.shape[1] < BLOCK_SIZE:
        return 0.0
    dft = cv2.dft(np.float32(block), flags=cv2.DFT_COMPLEX_OUTPUT)
    magnitude = cv2.magnitude(dft[:, :, 0], dft[:, :, 1])
    h, w = magnitude.shape
    high_freq = magnitude[h // 4 :, w // 4 :]
    return float(high_freq.mean())


def analyze_compression(
    image_rgb: np.ndarray, page_number: int = 1
) -> tuple[float, list[SuspiciousRegion], dict]:
    """Identify regions with inconsistent compression signatures."""
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    height, width = gray.shape
    aligned_h = height - (height % BLOCK_SIZE)
    aligned_w = width - (width % BLOCK_SIZE)
    gray = gray[:aligned_h, :aligned_w]

    energies: list[float] = []
    blocks: list[tuple[int, int]] = []

    for y in range(0, aligned_h, BLOCK_SIZE):
        for x in range(0, aligned_w, BLOCK_SIZE):
            energies.append(_block_high_frequency_energy(gray, x, y))
            blocks.append((x, y))

    if not energies:
        return 0.0, [], {"block_size": BLOCK_SIZE}

    median = float(np.median(energies))
    mad = float(np.median(np.abs(np.array(energies) - median))) or 1e-6
    threshold = median + ARTIFACT_THRESHOLD_FACTOR * mad * 1.4826

    artifact_regions: list[SuspiciousRegion] = []
    for energy, (x, y) in zip(energies, blocks):
        if energy > threshold or energy < median - ARTIFACT_THRESHOLD_FACTOR * mad * 1.4826:
            artifact_regions.append(
                SuspiciousRegion(
                    x=x,
                    y=y,
                    width=BLOCK_SIZE,
                    height=BLOCK_SIZE,
                    detection_reason="Compression mismatch",
                    page_number=page_number,
                )
            )

    deviation = float(np.std(energies) / (median + 1e-6))
    score = min(1.0, deviation / 2.0)

    details = {
        "block_size": BLOCK_SIZE,
        "median_energy": round(median, 4),
        "energy_std": round(float(np.std(energies)), 4),
        "artifact_blocks": len(artifact_regions),
    }

    return score, artifact_regions, details
