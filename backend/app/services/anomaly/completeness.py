from __future__ import annotations

from typing import Any

from app.services.anomaly.types import AnomalyFinding, CategoryResult


PDF_REQUIRED_FIELDS = ["author", "creator", "producer", "title"]
IMAGE_EXIF_FIELDS = ["camera_make", "camera_model", "date_taken", "software", "resolution"]


def analyze_completeness(metadata_json: dict[str, Any], metadata_type: str) -> CategoryResult:
    findings: list[AnomalyFinding] = []
    fields = metadata_json.get("fields", {})

    if metadata_type == "pdf":
        missing = [f for f in PDF_REQUIRED_FIELDS if not fields.get(f)]
        total = len(PDF_REQUIRED_FIELDS)
        present = total - len(missing)
        completeness_score = present / total if total else 1.0

        for field_name in missing:
            severity = "medium" if field_name in ("author", "creator") else "low"
            findings.append(
                AnomalyFinding(
                    anomaly_type="missing_metadata",
                    severity=severity,
                    explanation=f"PDF metadata field '{field_name}' is missing.",
                    details={"field": field_name},
                )
            )
    else:
        missing = [f for f in IMAGE_EXIF_FIELDS if not fields.get(f)]
        total = len(IMAGE_EXIF_FIELDS)
        present = total - len(missing)
        completeness_score = present / total if total else 1.0

        for field_name in missing:
            severity = "medium" if field_name == "date_taken" else "low"
            findings.append(
                AnomalyFinding(
                    anomaly_type="missing_exif",
                    severity=severity,
                    explanation=f"Image EXIF field '{field_name}' is missing.",
                    details={"field": field_name},
                )
            )

    anomaly_score = 1.0 - completeness_score

    return CategoryResult(
        category="metadata_completeness",
        score=anomaly_score,
        findings=findings,
        metrics={
            "completeness_score": round(completeness_score, 6),
            "missing_fields": missing,
            "fields_present": present,
            "fields_expected": total,
        },
    )
