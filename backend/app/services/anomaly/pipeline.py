from __future__ import annotations

from typing import Any, Callable

from app.services.anomaly.completeness import analyze_completeness
from app.services.anomaly.consistency import analyze_consistency
from app.services.anomaly.content_patterns import analyze_content_patterns
from app.services.anomaly.duplicates import analyze_duplicates
from app.services.anomaly.producer import analyze_producer
from app.services.anomaly.timestamp import analyze_timestamps
from app.services.anomaly.types import (
    SEVERITY_RANK,
    SEVERITY_WEIGHT,
    AnomalyAnalysisResult,
    AnomalyFinding,
    CategoryResult,
    Severity,
)


def _max_severity(findings: list[AnomalyFinding]) -> Severity:
    if not findings:
        return "low"
    return max(findings, key=lambda f: SEVERITY_RANK[f.severity]).severity


def _compute_anomaly_score(categories: list[CategoryResult], findings: list[AnomalyFinding]) -> float:
    category_scores = [c.score for c in categories]
    category_avg = sum(category_scores) / len(category_scores) if category_scores else 0.0

    severity_sum = sum(SEVERITY_WEIGHT.get(f.severity, 0.25) for f in findings)
    severity_component = min(1.0, severity_sum / max(len(findings), 1))

    return round(min(1.0, category_avg * 0.6 + severity_component * 0.4), 6)


def run_anomaly_analysis(
    context: dict[str, Any],
    on_progress: Callable[[int], None] | None = None,
) -> AnomalyAnalysisResult:
    document = context["document"]
    metadata_json = context["metadata_json"]
    metadata_type = context["metadata_type"]
    pages = context["ocr_pages"]
    text_blocks = context["ocr_text_blocks"]
    forensics = context["forensics"]
    forensic_json = context["forensic_json"]

    if on_progress:
        on_progress(10)

    timestamp_result = analyze_timestamps(
        metadata_json,
        metadata_type,
        document.get("upload_date"),
    )
    if on_progress:
        on_progress(25)

    producer_result = analyze_producer(metadata_json, metadata_type)
    if on_progress:
        on_progress(40)

    completeness_result = analyze_completeness(metadata_json, metadata_type)
    if on_progress:
        on_progress(55)

    consistency_result = analyze_consistency(
        metadata_json,
        metadata_type,
        ocr_page_count=len(pages),
        document_file_type=document.get("file_type", ""),
        document_file_name=document.get("file_name", ""),
    )
    if on_progress:
        on_progress(70)

    content_result = analyze_content_patterns(pages, text_blocks)
    if on_progress:
        on_progress(85)

    duplicate_result = analyze_duplicates(pages)

    categories = [
        timestamp_result,
        producer_result,
        completeness_result,
        consistency_result,
        content_result,
        duplicate_result,
    ]

    all_findings: list[AnomalyFinding] = []
    for cat in categories:
        all_findings.extend(cat.findings)

    # Forensic indicators as supplementary context (evidence only, not authenticity scoring)
    forensic_findings: list[AnomalyFinding] = []
    if forensics.get("suspicious_region_count", 0) > 0:
        forensic_findings.append(
            AnomalyFinding(
                anomaly_type="forensic_suspicious_regions",
                severity="medium" if forensics["suspicious_region_count"] < 10 else "high",
                explanation=(
                    f"Visual forensics detected {forensics['suspicious_region_count']} "
                    "suspicious region(s) in the document."
                ),
                details={
                    "suspicious_region_count": forensics["suspicious_region_count"],
                    "ela_score": float(forensics.get("ela_score") or 0),
                    "noise_score": float(forensics.get("noise_score") or 0),
                },
            )
        )
    all_findings.extend(forensic_findings)

    severity_level = _max_severity(all_findings)
    anomaly_score = _compute_anomaly_score(categories, all_findings)

    anomalies_json = {
        "summary": {
            "anomaly_score": anomaly_score,
            "severity_level": severity_level,
            "anomaly_count": len(all_findings),
        },
        "categories": [c.to_dict() for c in categories],
        "findings": [f.to_dict() for f in all_findings],
        "forensic_context": {
            "ela_score": float(forensics.get("ela_score") or 0),
            "noise_score": float(forensics.get("noise_score") or 0),
            "compression_score": float(forensics.get("compression_score") or 0),
            "quality_score": float(forensics.get("quality_score") or 0),
            "suspicious_region_count": forensics.get("suspicious_region_count", 0),
        },
        "scores": {
            "producer_risk_score": producer_result.metrics.get("producer_risk_score", 0),
            "producer_reason": producer_result.metrics.get("producer_reason", ""),
            "completeness_score": completeness_result.metrics.get("completeness_score", 1),
            "consistency_score": consistency_result.metrics.get("consistency_score", 1),
            "content_anomaly_score": content_result.metrics.get("content_anomaly_score", 0),
            "duplicate_content_score": duplicate_result.metrics.get("duplicate_content_score", 0),
        },
        "forensic_json_summary": {
            "page_count": forensic_json.get("page_count"),
            "aggregated": forensic_json.get("aggregated"),
        },
    }

    if on_progress:
        on_progress(95)

    return AnomalyAnalysisResult(
        anomaly_score=anomaly_score,
        severity_level=severity_level,
        anomaly_count=len(all_findings),
        findings=all_findings,
        categories=categories,
        anomalies_json=anomalies_json,
    )
