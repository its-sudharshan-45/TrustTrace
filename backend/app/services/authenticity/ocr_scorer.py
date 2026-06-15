from __future__ import annotations

from typing import Any

from app.services.authenticity.config_loader import get_scoring_config
from app.services.authenticity.types import EvidenceScore, ScoreDeduction


def score_ocr_evidence(ocr_pages: list[dict[str, Any]]) -> EvidenceScore:
    config = get_scoring_config().ocr
    deductions: list[ScoreDeduction] = []

    if not ocr_pages:
        return EvidenceScore(
            category="ocr",
            score=0.0,
            deductions=[
                ScoreDeduction(
                    reason="No OCR pages extracted",
                    evidence_source="ocr",
                    severity="critical",
                    impact_on_score=100.0,
                )
            ],
            metrics={"page_count": 0},
        )

    confidences = [
        float(p["confidence_score"])
        for p in ocr_pages
        if p.get("confidence_score") is not None
    ]
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    confidence_score = avg_confidence * 100

    min_threshold = float(config.get("min_confidence_threshold", 0.5))
    if avg_confidence < min_threshold:
        impact = (min_threshold - avg_confidence) * 100
        deductions.append(
            ScoreDeduction(
                reason=f"OCR confidence below threshold ({avg_confidence:.1%})",
                evidence_source="ocr",
                severity="high" if avg_confidence < 0.3 else "medium",
                impact_on_score=impact,
            )
        )

    total_words = sum(p.get("word_count", 0) for p in ocr_pages)
    pages_with_text = sum(1 for p in ocr_pages if p.get("extracted_text", "").strip())
    completeness_ratio = pages_with_text / len(ocr_pages)
    completeness_score = completeness_ratio * 100

    if completeness_ratio < 1.0:
        impact = (1.0 - completeness_ratio) * 30
        deductions.append(
            ScoreDeduction(
                reason=f"{len(ocr_pages) - pages_with_text} page(s) have no extracted text",
                evidence_source="ocr",
                severity="medium",
                impact_on_score=impact,
            )
        )

    consistency_score = 100.0
    if len(confidences) >= 2:
        mean = avg_confidence
        variance = sum((c - mean) ** 2 for c in confidences) / len(confidences)
        std = variance ** 0.5
        if std > 0.15:
            consistency_score = max(0, 100 - std * 200)
            deductions.append(
                ScoreDeduction(
                    reason="OCR confidence varies significantly across pages",
                    evidence_source="ocr",
                    severity="low",
                    impact_on_score=100 - consistency_score,
                )
            )

    cw = float(config.get("confidence_weight", 0.6))
    compw = float(config.get("completeness_weight", 0.25))
    consw = float(config.get("consistency_weight", 0.15))

    final = confidence_score * cw + completeness_score * compw + consistency_score * consw
    final = max(0.0, min(100.0, final))

    return EvidenceScore(
        category="ocr",
        score=final,
        deductions=deductions,
        metrics={
            "avg_confidence": round(avg_confidence, 4),
            "page_count": len(ocr_pages),
            "word_count": total_words,
            "pages_with_text": pages_with_text,
            "confidence_score": round(confidence_score, 2),
            "completeness_score": round(completeness_score, 2),
            "consistency_score": round(consistency_score, 2),
        },
    )
