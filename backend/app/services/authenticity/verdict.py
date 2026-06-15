from __future__ import annotations

from typing import Any

from app.services.authenticity.config_loader import get_verdict_config
from app.services.authenticity.types import RiskLevel


def determine_verdict(
    final_score: float,
    risk_level: RiskLevel,
    anomalies: dict[str, Any],
    anomalies_json: dict[str, Any],
) -> str:
    config = get_verdict_config()
    score = max(0.0, min(100.0, final_score))

    findings = anomalies_json.get("findings", [])
    has_critical = any(f.get("severity") == "critical" for f in findings)
    anomaly_count = int(anomalies.get("anomaly_count") or 0)

    for override in config.overrides:
        condition = override.get("condition")
        if condition == "has_critical_anomaly" and has_critical:
            return override.get("verdict", "Highly Suspicious")
        if condition == "has_high_anomaly_count":
            threshold = override.get("threshold", 10)
            if anomaly_count >= threshold:
                return override.get("verdict", "Suspicious")

    for rule in config.verdict_rules:
        if rule["min_score"] <= score <= rule["max_score"]:
            if rule.get("requires_no_critical_anomalies") and has_critical:
                continue
            return rule["verdict"]

    if score >= 90:
        return "Very Likely Authentic"
    if score >= 80:
        return "Likely Authentic"
    if score >= 60:
        return "Requires Manual Review"
    if score >= 40:
        return "Suspicious"
    return "Highly Suspicious"
