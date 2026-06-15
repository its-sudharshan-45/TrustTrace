from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.services.anomaly.types import AnomalyFinding, Severity

RULES_DIR = Path(__file__).resolve().parent
PRODUCER_RULES_FILE = RULES_DIR / "producer_rules.json"


@dataclass
class ProducerRule:
    pattern: str
    risk_score: float
    severity: Severity
    reason: str
    compiled: re.Pattern[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ProducerRule:
        pattern = data["pattern"]
        return cls(
            pattern=pattern,
            risk_score=float(data.get("risk_score", 0.5)),
            severity=data.get("severity", "medium"),
            reason=data["reason"],
            compiled=re.compile(re.escape(pattern), re.IGNORECASE),
        )


@dataclass
class UnknownProducerRule:
    risk_score: float
    severity: Severity
    reason: str


class RuleRegistry:
    """Configurable rule engine for anomaly detection."""

    def __init__(self) -> None:
        self.producer_rules: list[ProducerRule] = []
        self.trusted_producers: list[str] = []
        self.unknown_producer_rule: UnknownProducerRule | None = None
        self._custom_rules: list[dict[str, Any]] = []

    def load_producer_rules(self, path: Path | None = None) -> None:
        rules_path = path or PRODUCER_RULES_FILE
        with open(rules_path, encoding="utf-8") as f:
            config = json.load(f)

        self.producer_rules = [
            ProducerRule.from_dict(rule) for rule in config.get("suspicious_producers", [])
        ]
        self.trusted_producers = [
            p.lower() for p in config.get("trusted_producers", [])
        ]
        unknown = config.get("unknown_producer")
        if unknown:
            self.unknown_producer_rule = UnknownProducerRule(
                risk_score=float(unknown.get("risk_score", 0.35)),
                severity=unknown.get("severity", "medium"),
                reason=unknown.get("reason", "Unknown PDF producer"),
            )

    def register_custom_rule(self, rule: dict[str, Any]) -> None:
        """Register additional rules at runtime without modifying core services."""
        self._custom_rules.append(rule)

    def match_producer(self, producer: str | None) -> tuple[float, str, Severity, list[AnomalyFinding]]:
        findings: list[AnomalyFinding] = []
        if not producer or not str(producer).strip():
            return 0.0, "", "low", findings

        normalized = str(producer).lower().strip()

        for trusted in self.trusted_producers:
            if trusted in normalized:
                return 0.1, f"Recognized trusted producer: {producer}", "low", findings

        best_risk = 0.0
        best_reason = ""
        best_severity: Severity = "low"

        for rule in self.producer_rules:
            if rule.compiled.search(normalized):
                findings.append(
                    AnomalyFinding(
                        anomaly_type="suspicious_producer",
                        severity=rule.severity,
                        explanation=rule.reason,
                        details={"producer": producer, "matched_pattern": rule.pattern},
                    )
                )
                if rule.risk_score > best_risk:
                    best_risk = rule.risk_score
                    best_reason = rule.reason
                    best_severity = rule.severity

        if findings:
            return best_risk, best_reason, best_severity, findings

        if self.unknown_producer_rule:
            findings.append(
                AnomalyFinding(
                    anomaly_type="unknown_producer",
                    severity=self.unknown_producer_rule.severity,
                    explanation=self.unknown_producer_rule.reason,
                    details={"producer": producer},
                )
            )
            return (
                self.unknown_producer_rule.risk_score,
                self.unknown_producer_rule.reason,
                self.unknown_producer_rule.severity,
                findings,
            )

        return 0.2, "Producer not in rule database", "low", findings


_registry: RuleRegistry | None = None


def get_rule_registry() -> RuleRegistry:
    global _registry
    if _registry is None:
        _registry = RuleRegistry()
        _registry.load_producer_rules()
    return _registry
