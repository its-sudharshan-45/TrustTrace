from __future__ import annotations

from typing import Any

from app.services.anomaly.rules.registry import get_rule_registry
from app.services.anomaly.types import AnomalyFinding, CategoryResult


def analyze_producer(metadata_json: dict[str, Any], metadata_type: str) -> CategoryResult:
    findings: list[AnomalyFinding] = []

    if metadata_type != "pdf":
        return CategoryResult(
            category="producer_analysis",
            score=0.0,
            findings=[],
            metrics={"producer_risk_score": 0.0, "producer_reason": "N/A for images"},
        )

    fields = metadata_json.get("fields", {})
    producer = fields.get("producer") or fields.get("creator")
    creator = fields.get("creator")

    registry = get_rule_registry()
    risk_score, reason, _severity, producer_findings = registry.match_producer(
        str(producer) if producer else None
    )
    findings.extend(producer_findings)

    if creator and producer and str(creator).lower() != str(producer).lower():
        creator_risk, creator_reason, _, creator_findings = registry.match_producer(
            str(creator)
        )
        if creator_findings:
            findings.extend(creator_findings)
            risk_score = max(risk_score, creator_risk)
            reason = reason or creator_reason

    return CategoryResult(
        category="producer_analysis",
        score=risk_score,
        findings=findings,
        metrics={
            "producer_risk_score": round(risk_score, 6),
            "producer_reason": reason or "No suspicious producer detected",
            "producer": producer,
            "creator": creator,
        },
    )
