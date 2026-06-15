from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SuspiciousRegion:
    x: int
    y: int
    width: int
    height: int
    detection_reason: str
    page_number: int | None = None

    def to_dict(self) -> dict[str, Any]:
        data = {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "detection_reason": self.detection_reason,
        }
        if self.page_number is not None:
            data["page_number"] = self.page_number
        return data


@dataclass
class PageForensicResult:
    page_number: int
    ela_score: float
    noise_score: float
    compression_score: float
    quality_score: float
    ela_image: Any = None
    suspicious_regions: list[SuspiciousRegion] = field(default_factory=list)
    artifact_regions: list[SuspiciousRegion] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class ForensicAnalysisResult:
    ela_score: float
    noise_score: float
    compression_score: float
    quality_score: float
    suspicious_region_count: int
    suspicious_regions: list[SuspiciousRegion]
    ela_image_path: str | None
    ela_preview_page: int
    page_results: list[PageForensicResult]
    forensic_json: dict[str, Any]
