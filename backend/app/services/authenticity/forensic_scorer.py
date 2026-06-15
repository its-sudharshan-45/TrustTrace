from __future__ import annotations

from typing import Any

from app.services.authenticity.config_loader import get_scoring_config
from app.services.authenticity.types import EvidenceScore, ScoreDeduction


def _risk_to_authenticity(risk: float) -> float:
    return max(0.0, min(100.0, (1.0 - risk) * 100))


def score_forensic_evidence(forensics: dict[str, Any]) -> EvidenceScore:
    config = get_scoring_config().forensic
    deductions: list[ScoreDeduction] = []

    ela = float(forensics.get("ela_score") or 0)
    noise = float(forensics.get("noise_score") or 0)
    compression = float(forensics.get("compression_score") or 0)
    quality = float(forensics.get("quality_score") or 0)

    ela_auth = _risk_to_authenticity(ela)
    noise_auth = _risk_to_authenticity(noise)
    compression_auth = _risk_to_authenticity(compression)
    quality_auth = _risk_to_authenticity(quality)

    for label, risk, auth in [
        ("ELA", ela, ela_auth),
        ("Noise", noise, noise_auth),
        ("Compression", compression, compression_auth),
        ("Quality", quality, quality_auth),
    ]:
        if risk > 0.4:
            deductions.append(
                ScoreDeduction(
                    reason=f"Elevated {label.lower()} forensic indicators detected",
                    evidence_source="forensics",
                    severity="high" if risk > 0.6 else "medium",
                    impact_on_score=(1.0 - risk) * 25,
                )
            )

    region_count = forensics.get("suspicious_region_count", 0)
    if region_count > 0:
        impact = min(20.0, region_count * 2)
        deductions.append(
            ScoreDeduction(
                reason=f"{region_count} suspicious region(s) detected in visual forensics",
                evidence_source="forensics",
                severity="medium" if region_count < 10 else "high",
                impact_on_score=impact,
            )
        )

    ew = float(config.get("ela_weight", 0.3))
    nw = float(config.get("noise_weight", 0.25))
    cw = float(config.get("compression_weight", 0.25))
    qw = float(config.get("quality_weight", 0.2))

    final = ela_auth * ew + noise_auth * nw + compression_auth * cw + quality_auth * qw
    if region_count > 0:
        final = max(0.0, final - min(15.0, region_count * 1.5))
    final = max(0.0, min(100.0, final))

    return EvidenceScore(
        category="forensics",
        score=final,
        deductions=deductions,
        metrics={
            "ela_score": round(ela_auth, 2),
            "noise_score": round(noise_auth, 2),
            "compression_score": round(compression_auth, 2),
            "quality_score": round(quality_auth, 2),
            "suspicious_region_count": region_count,
        },
    )
