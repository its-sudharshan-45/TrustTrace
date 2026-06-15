from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_DIR = Path(__file__).resolve().parent.parent.parent.parent / "config"
SCORING_RULES_FILE = CONFIG_DIR / "scoring_rules.json"
VERDICT_RULES_FILE = CONFIG_DIR / "verdict_rules.json"


class ScoringConfig:
    def __init__(self, data: dict[str, Any]) -> None:
        self.ocr_weight = float(data.get("ocr_weight", 20))
        self.metadata_weight = float(data.get("metadata_weight", 25))
        self.forensic_weight = float(data.get("forensic_weight", 35))
        self.anomaly_weight = float(data.get("anomaly_weight", 20))
        self.ocr = data.get("ocr", {})
        self.metadata = data.get("metadata", {})
        self.forensic = data.get("forensic", {})
        self.anomaly = data.get("anomaly", {})

    @property
    def total_weight(self) -> float:
        return self.ocr_weight + self.metadata_weight + self.forensic_weight + self.anomaly_weight


class VerdictConfig:
    def __init__(self, data: dict[str, Any]) -> None:
        self.risk_levels = data.get("risk_levels", [])
        self.verdict_rules = data.get("verdict_rules", [])
        self.overrides = data.get("overrides", [])


_scoring_config: ScoringConfig | None = None
_verdict_config: VerdictConfig | None = None


def get_scoring_config(reload: bool = False) -> ScoringConfig:
    global _scoring_config
    if _scoring_config is None or reload:
        with open(SCORING_RULES_FILE, encoding="utf-8") as f:
            _scoring_config = ScoringConfig(json.load(f))
    return _scoring_config


def get_verdict_config(reload: bool = False) -> VerdictConfig:
    global _verdict_config
    if _verdict_config is None or reload:
        with open(VERDICT_RULES_FILE, encoding="utf-8") as f:
            _verdict_config = VerdictConfig(json.load(f))
    return _verdict_config
