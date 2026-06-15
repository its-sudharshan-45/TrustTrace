from __future__ import annotations

from typing import Any

from app.services.authenticity.config_loader import get_scoring_config
from app.services.authenticity.types import EvidenceScore, ScoreDeduction


def score_metadata_evidence(
    metadata_json: dict[str, Any],
    anomalies_json: dict[str, Any],
) -> EvidenceScore:
    config = get_scoring_config().metadata
    deductions: list[ScoreDeduction] = []
    scores_data = anomalies_json.get("scores", {})

    completeness = float(scores_data.get("completeness_score", 1.0))
    completeness_score = completeness * 100

    missing_fields = (
        anomalies_json.get("categories", [])
    )
    for cat in missing_fields:
        if cat.get("category") == "metadata_completeness":
            for finding in cat.get("findings", []):
                deductions.append(
                    ScoreDeduction(
                        reason=finding.get("explanation", "Missing metadata field"),
                        evidence_source="metadata",
                        severity=finding.get("severity", "low"),
                        impact_on_score=5.0,
                    )
                )

    timestamp_findings = []
    for cat in anomalies_json.get("categories", []):
        if cat.get("category") == "timestamp_anomalies":
            timestamp_findings = cat.get("findings", [])

    timestamp_penalty = 0.0
    for finding in timestamp_findings:
        sev = finding.get("severity", "low")
        penalty = {"low": 5, "medium": 10, "high": 20, "critical": 30}.get(sev, 5)
        timestamp_penalty += penalty
        deductions.append(
            ScoreDeduction(
                reason=finding.get("explanation", "Timestamp anomaly"),
                evidence_source="metadata",
                severity=sev,
                impact_on_score=float(penalty),
            )
        )
    timestamp_score = max(0.0, 100.0 - timestamp_penalty)

    producer_risk = float(scores_data.get("producer_risk_score", 0))
    producer_score = max(0.0, (1.0 - producer_risk) * 100)
    if producer_risk > 0.5:
        deductions.append(
            ScoreDeduction(
                reason=scores_data.get("producer_reason", "Suspicious PDF producer detected"),
                evidence_source="metadata",
                severity="high" if producer_risk > 0.7 else "medium",
                impact_on_score=producer_risk * 40,
            )
        )

    cw = float(config.get("completeness_weight", 0.4))
    tw = float(config.get("timestamp_weight", 0.35))
    pw = float(config.get("producer_weight", 0.25))

    final = completeness_score * cw + timestamp_score * tw + producer_score * pw
    final = max(0.0, min(100.0, final))

    return EvidenceScore(
        category="metadata",
        score=final,
        deductions=deductions,
        metrics={
            "completeness_score": round(completeness_score, 2),
            "timestamp_score": round(timestamp_score, 2),
            "producer_score": round(producer_score, 2),
            "producer_risk_score": round(producer_risk, 4),
        },
    )
