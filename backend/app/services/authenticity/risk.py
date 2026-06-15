from __future__ import annotations

from app.services.authenticity.config_loader import get_verdict_config
from app.services.authenticity.types import RiskLevel


def classify_risk(final_score: float) -> RiskLevel:
    config = get_verdict_config()
    score = max(0.0, min(100.0, final_score))

    for rule in config.risk_levels:
        if rule["min_score"] <= score <= rule["max_score"]:
            return rule["risk_level"]

    if score >= 90:
        return "Very Low Risk"
    if score >= 80:
        return "Low Risk"
    if score >= 60:
        return "Medium Risk"
    if score >= 40:
        return "High Risk"
    return "Critical Risk"
