from __future__ import annotations

from typing import Any

from app.services.authenticity.config_loader import get_scoring_config
from app.services.authenticity.types import EvidenceScore, ScoreDeduction


def score_anomaly_evidence(anomalies: dict[str, Any], anomalies_json: dict[str, Any]) -> EvidenceScore:
    config = get_scoring_config().anomaly
    deductions: list[ScoreDeduction] = []

    raw_risk = float(anomalies.get("anomaly_score") or 0)
    base_score = max(0.0, (1.0 - raw_risk) * 100)

    findings = anomalies_json.get("findings", [])
    anomaly_count = int(anomalies.get("anomaly_count") or len(findings))
    severity_level = anomalies.get("severity_level", "low")

    count_penalty = anomaly_count * float(config.get("count_penalty_per_anomaly", 2))
    severity_penalties = config.get("severity_penalties", {})

    severity_penalty = 0.0
    for finding in findings:
        sev = finding.get("severity", "low")
        penalty = float(severity_penalties.get(sev, 1))
        severity_penalty += penalty
        deductions.append(
            ScoreDeduction(
                reason=finding.get("explanation", finding.get("anomaly_type", "Anomaly detected")),
                evidence_source="anomalies",
                severity=sev,
                impact_on_score=penalty,
            )
        )

    final = base_score * float(config.get("base_weight", 0.5)) + max(
        0.0, 100 - count_penalty - severity_penalty
    ) * (1 - float(config.get("base_weight", 0.5)))
    final = max(0.0, min(100.0, final))

    if severity_level == "critical":
        deductions.append(
            ScoreDeduction(
                reason="Critical severity anomalies detected",
                evidence_source="anomalies",
                severity="critical",
                impact_on_score=20.0,
            )
        )
        final = min(final, 50.0)

    return EvidenceScore(
        category="anomalies",
        score=final,
        deductions=deductions,
        metrics={
            "raw_anomaly_risk": round(raw_risk, 4),
            "anomaly_count": anomaly_count,
            "severity_level": severity_level,
            "base_score": round(base_score, 2),
        },
    )
