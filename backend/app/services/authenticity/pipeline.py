from __future__ import annotations

from typing import Any, Callable

from app.services.authenticity.anomaly_scorer import score_anomaly_evidence
from app.services.authenticity.config_loader import get_scoring_config
from app.services.authenticity.forensic_scorer import score_forensic_evidence
from app.services.authenticity.metadata_scorer import score_metadata_evidence
from app.services.authenticity.ocr_scorer import score_ocr_evidence
from app.services.authenticity.risk import classify_risk
from app.services.authenticity.types import AuthenticityAssessment, ScoreDeduction
from app.services.authenticity.verdict import determine_verdict


def _build_key_findings(
    ocr: Any,
    metadata: Any,
    forensic: Any,
    anomaly: Any,
    verdict: str,
) -> list[str]:
    findings: list[str] = []

    if ocr.score >= 80:
        findings.append("OCR extraction successful with good confidence")
    elif ocr.score >= 60:
        findings.append("OCR extraction completed with moderate confidence")
    else:
        findings.append("OCR extraction quality is low")

    if metadata.score >= 80:
        findings.append("Metadata mostly consistent")
    elif metadata.score >= 60:
        findings.append("Metadata partially complete with minor issues")
    else:
        findings.append("Metadata inconsistencies detected")

    if forensic.score >= 80:
        findings.append("Visual forensics show minimal manipulation indicators")
    elif forensic.score >= 60:
        findings.append("Minor ELA or forensic anomalies detected")
    else:
        findings.append("Significant visual forensic indicators detected")

    timestamp_issues = [
        d for d in metadata.deductions if "timestamp" in d.reason.lower() or "date" in d.reason.lower()
    ]
    if not timestamp_issues:
        findings.append("No timestamp anomalies")
    else:
        findings.append(f"{len(timestamp_issues)} timestamp anomaly(ies) detected")

    if anomaly.score >= 80:
        findings.append("Few or no content/metadata anomalies")
    elif anomaly.metrics.get("anomaly_count", 0) == 0:
        findings.append("No anomalies detected")
    else:
        count = anomaly.metrics.get("anomaly_count", 0)
        findings.append(f"{count} anomaly(ies) identified across evidence layers")

    return findings[:8]


def calculate_authenticity(
    evidence: dict[str, Any],
    on_progress: Callable[[int], None] | None = None,
) -> AuthenticityAssessment:
    if on_progress:
        on_progress(10)

    ocr_evidence = score_ocr_evidence(evidence["ocr_pages"])
    if on_progress:
        on_progress(30)

    metadata_evidence = score_metadata_evidence(
        evidence["metadata_json"],
        evidence["anomalies_json"],
    )
    if on_progress:
        on_progress(50)

    forensic_evidence = score_forensic_evidence(evidence["forensics"])
    if on_progress:
        on_progress(70)

    anomaly_evidence = score_anomaly_evidence(
        evidence["anomalies"],
        evidence["anomalies_json"],
    )
    if on_progress:
        on_progress(85)

    config = get_scoring_config()
    total_weight = config.total_weight

    final_score = (
        ocr_evidence.score * config.ocr_weight
        + metadata_evidence.score * config.metadata_weight
        + forensic_evidence.score * config.forensic_weight
        + anomaly_evidence.score * config.anomaly_weight
    ) / total_weight
    final_score = round(max(0.0, min(100.0, final_score)), 2)

    risk_level = classify_risk(final_score)
    verdict = determine_verdict(
        final_score,
        risk_level,
        evidence["anomalies"],
        evidence["anomalies_json"],
    )

    all_deductions: list[ScoreDeduction] = []
    for ev in [ocr_evidence, metadata_evidence, forensic_evidence, anomaly_evidence]:
        all_deductions.extend(ev.deductions)

    key_findings = _build_key_findings(
        ocr_evidence, metadata_evidence, forensic_evidence, anomaly_evidence, verdict
    )

    findings_json = {
        "summary": {
            "final_score": final_score,
            "risk_level": risk_level,
            "verdict": verdict,
            "key_findings": key_findings,
        },
        "weights": {
            "ocr_weight": config.ocr_weight,
            "metadata_weight": config.metadata_weight,
            "forensic_weight": config.forensic_weight,
            "anomaly_weight": config.anomaly_weight,
        },
        "evidence_breakdown": [
            ocr_evidence.to_dict(),
            metadata_evidence.to_dict(),
            forensic_evidence.to_dict(),
            anomaly_evidence.to_dict(),
        ],
        "deductions": [d.to_dict() for d in all_deductions],
        "component_scores": {
            "ocr_score": round(ocr_evidence.score, 2),
            "metadata_score": round(metadata_evidence.score, 2),
            "forensic_score": round(forensic_evidence.score, 2),
            "anomaly_score": round(anomaly_evidence.score, 2),
        },
    }

    if on_progress:
        on_progress(100)

    return AuthenticityAssessment(
        final_score=final_score,
        risk_level=risk_level,
        verdict=verdict,
        ocr_score=round(ocr_evidence.score, 2),
        metadata_score=round(metadata_evidence.score, 2),
        forensic_score=round(forensic_evidence.score, 2),
        anomaly_score=round(anomaly_evidence.score, 2),
        key_findings=key_findings,
        evidence_breakdown=[ocr_evidence, metadata_evidence, forensic_evidence, anomaly_evidence],
        deductions=all_deductions,
        findings_json=findings_json,
    )
