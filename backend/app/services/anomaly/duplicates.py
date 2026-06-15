from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

from app.services.anomaly.types import AnomalyFinding, CategoryResult


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _paragraphs(text: str) -> list[str]:
    parts = re.split(r"\n\s*\n", text)
    return [_normalize(p) for p in parts if len(p.strip()) >= 30]


def analyze_duplicates(pages: list[dict[str, Any]]) -> CategoryResult:
    findings: list[AnomalyFinding] = []
    score_factors: list[float] = []

    page_texts = [
        (p.get("page_number", i + 1), p.get("extracted_text", ""))
        for i, p in enumerate(pages)
    ]

    all_paragraphs: list[tuple[int, str]] = []
    for page_num, text in page_texts:
        for para in _paragraphs(text):
            all_paragraphs.append((page_num, para))

    seen: dict[str, list[int]] = {}
    for page_num, para in all_paragraphs:
        seen.setdefault(para, []).append(page_num)

    cross_page_dupes = [
        (para, pages_list)
        for para, pages_list in seen.items()
        if len(set(pages_list)) > 1
    ]
    if cross_page_dupes:
        score_factors.append(min(0.6, 0.2 * len(cross_page_dupes)))
        findings.append(
            AnomalyFinding(
                anomaly_type="repeated_paragraph",
                severity="medium",
                explanation=(
                    f"Found {len(cross_page_dupes)} paragraph(s) repeated across multiple pages."
                ),
                details={
                    "count": len(cross_page_dupes),
                    "pages_involved": list({p for _, ps in cross_page_dupes for p in ps}),
                },
            )
        )

    if len(page_texts) >= 2:
        for i in range(len(page_texts)):
            for j in range(i + 1, len(page_texts)):
                page_a_num, text_a = page_texts[i]
                page_b_num, text_b = page_texts[j]
                norm_a = _normalize(text_a)
                norm_b = _normalize(text_b)
                if len(norm_a) < 50 or len(norm_b) < 50:
                    continue
                ratio = SequenceMatcher(None, norm_a, norm_b).ratio()
                if ratio >= 0.85:
                    score_factors.append(0.5)
                    findings.append(
                        AnomalyFinding(
                            anomaly_type="duplicated_section",
                            severity="high",
                            explanation=(
                                f"Pages {page_a_num} and {page_b_num} have "
                                f"{ratio * 100:.0f}% similar content."
                            ),
                            details={
                                "page_a": page_a_num,
                                "page_b": page_b_num,
                                "similarity_ratio": round(ratio, 4),
                            },
                        )
                    )

    short_blocks: dict[str, list[int]] = {}
    for page_num, text in page_texts:
        for line in text.splitlines():
            line_norm = _normalize(line)
            if 10 <= len(line_norm) <= 60:
                short_blocks.setdefault(line_norm, []).append(page_num)

    signature_dupes = [
        (line, pages_list)
        for line, pages_list in short_blocks.items()
        if len(set(pages_list)) >= 2 and len(pages_list) >= 2
    ]
    if signature_dupes:
        score_factors.append(0.3)
        findings.append(
            AnomalyFinding(
                anomaly_type="duplicated_signature",
                severity="medium",
                explanation=(
                    f"Detected {len(signature_dupes)} short repeated line(s) that may "
                    "be duplicated signatures or labels."
                ),
                details={"count": len(signature_dupes)},
            )
        )

    duplicate_content_score = min(1.0, sum(score_factors))

    return CategoryResult(
        category="duplicate_content",
        score=duplicate_content_score,
        findings=findings,
        metrics={"duplicate_content_score": round(duplicate_content_score, 6)},
    )
