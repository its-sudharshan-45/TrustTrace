from __future__ import annotations

import re
from collections import Counter
from typing import Any

from app.services.anomaly.types import AnomalyFinding, CategoryResult


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def analyze_content_patterns(
    pages: list[dict[str, Any]],
    text_blocks: list[dict[str, Any]],
) -> CategoryResult:
    findings: list[AnomalyFinding] = []
    score_factors: list[float] = []

    confidences = [
        float(b["confidence"])
        for b in text_blocks
        if b.get("confidence") is not None
    ]

    if len(confidences) >= 10:
        buckets: dict[str, list[float]] = {"low": [], "mid": [], "high": []}
        for c in confidences:
            if c < 0.5:
                buckets["low"].append(c)
            elif c < 0.85:
                buckets["mid"].append(c)
            else:
                buckets["high"].append(c)

        active_buckets = sum(1 for v in buckets.values() if len(v) >= 3)
        if active_buckets >= 2:
            std = (
                sum((c - sum(confidences) / len(confidences)) ** 2 for c in confidences)
                / len(confidences)
            ) ** 0.5
            if std > 0.15:
                score_factors.append(0.4)
                findings.append(
                    AnomalyFinding(
                        anomaly_type="confidence_distribution",
                        severity="medium",
                        explanation=(
                            "OCR confidence varies significantly across text blocks, "
                            "which may indicate multiple fonts or editing layers."
                        ),
                        details={
                            "confidence_std": round(std, 4),
                            "block_count": len(confidences),
                        },
                    )
                )

    all_text = "\n".join(p.get("extracted_text", "") for p in pages)
    if all_text:
        double_spaces = len(re.findall(r"  +", all_text))
        if double_spaces > 5:
            score_factors.append(0.3)
            findings.append(
                AnomalyFinding(
                    anomaly_type="suspicious_spacing",
                    severity="low",
                    explanation=f"Detected {double_spaces} instances of irregular spacing in OCR text.",
                    details={"double_space_count": double_spaces},
                )
            )

        lines = [ln.strip() for ln in all_text.splitlines() if ln.strip()]
        if len(lines) >= 5:
            indent_pattern = Counter()
            for line in lines:
                leading = len(line) - len(line.lstrip())
                indent_pattern[leading] += 1
            if len(indent_pattern) > len(lines) * 0.6:
                score_factors.append(0.25)
                findings.append(
                    AnomalyFinding(
                        anomaly_type="alignment_inconsistency",
                        severity="low",
                        explanation="Unusual variation in text alignment detected across lines.",
                        details={"unique_indents": len(indent_pattern)},
                    )
                )

    block_texts = [_normalize_text(b.get("text", "")) for b in text_blocks if b.get("text")]
    block_texts = [t for t in block_texts if len(t) >= 20]
    text_counts = Counter(block_texts)
    repeated_blocks = [(t, c) for t, c in text_counts.items() if c >= 2]
    if repeated_blocks:
        score_factors.append(min(0.5, 0.2 * len(repeated_blocks)))
        findings.append(
            AnomalyFinding(
                anomaly_type="repeated_text_block",
                severity="medium",
                explanation=(
                    f"Found {len(repeated_blocks)} repeated text block(s) that may "
                    "indicate copy-paste editing."
                ),
                details={
                    "repeated_count": len(repeated_blocks),
                    "samples": [t[:80] for t, _ in repeated_blocks[:3]],
                },
            )
        )

    paragraphs = [_normalize_text(p) for p in re.split(r"\n\s*\n", all_text) if len(p.strip()) >= 40]
    para_counts = Counter(paragraphs)
    dup_paragraphs = [p for p, c in para_counts.items() if c >= 2]
    if dup_paragraphs:
        score_factors.append(0.35)
        findings.append(
            AnomalyFinding(
                anomaly_type="copy_paste_region",
                severity="high",
                explanation=(
                    f"Detected {len(dup_paragraphs)} duplicated paragraph(s) in document content."
                ),
                details={"duplicate_paragraph_count": len(dup_paragraphs)},
            )
        )

    content_anomaly_score = min(1.0, sum(score_factors))

    return CategoryResult(
        category="content_patterns",
        score=content_anomaly_score,
        findings=findings,
        metrics={"content_anomaly_score": round(content_anomaly_score, 6)},
    )
