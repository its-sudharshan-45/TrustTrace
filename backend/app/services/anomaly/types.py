from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Severity = Literal["low", "medium", "high", "critical"]

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SEVERITY_WEIGHT = {"low": 0.25, "medium": 0.5, "high": 0.75, "critical": 1.0}


@dataclass
class AnomalyFinding:
    anomaly_type: str
    severity: Severity
    explanation: str
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "anomaly_type": self.anomaly_type,
            "severity": self.severity,
            "explanation": self.explanation,
            "details": self.details,
        }


@dataclass
class CategoryResult:
    category: str
    score: float
    findings: list[AnomalyFinding] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "score": round(self.score, 6),
            "findings": [f.to_dict() for f in self.findings],
            "metrics": self.metrics,
        }


@dataclass
class AnomalyAnalysisResult:
    anomaly_score: float
    severity_level: Severity
    anomaly_count: int
    findings: list[AnomalyFinding]
    categories: list[CategoryResult]
    anomalies_json: dict[str, Any]
