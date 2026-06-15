from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Severity = Literal["low", "medium", "high", "critical"]
RiskLevel = Literal[
    "Very Low Risk",
    "Low Risk",
    "Medium Risk",
    "High Risk",
    "Critical Risk",
]


@dataclass
class ScoreDeduction:
    reason: str
    evidence_source: str
    severity: Severity
    impact_on_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "reason": self.reason,
            "evidence_source": self.evidence_source,
            "severity": self.severity,
            "impact_on_score": round(self.impact_on_score, 2),
        }


@dataclass
class EvidenceScore:
    category: str
    score: float
    deductions: list[ScoreDeduction] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "score": round(self.score, 2),
            "deductions": [d.to_dict() for d in self.deductions],
            "metrics": self.metrics,
        }


@dataclass
class AuthenticityAssessment:
    final_score: float
    risk_level: RiskLevel
    verdict: str
    ocr_score: float
    metadata_score: float
    forensic_score: float
    anomaly_score: float
    key_findings: list[str]
    evidence_breakdown: list[EvidenceScore]
    deductions: list[ScoreDeduction]
    findings_json: dict[str, Any]
