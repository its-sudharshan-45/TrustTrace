from __future__ import annotations

from typing import Any

from app.services.anomaly.types import AnomalyFinding, CategoryResult


def analyze_consistency(
    metadata_json: dict[str, Any],
    metadata_type: str,
    ocr_page_count: int,
    document_file_type: str,
    document_file_name: str,
) -> CategoryResult:
    findings: list[AnomalyFinding] = []
    fields = metadata_json.get("fields", {})
    general = metadata_json.get("general", {})

    issues = 0
    checks = 0

    metadata_page_count = fields.get("page_count")
    if metadata_type == "pdf" and metadata_page_count is not None:
        checks += 1
        meta_pages = int(metadata_page_count)
        if ocr_page_count > 0 and meta_pages != ocr_page_count:
            issues += 1
            findings.append(
                AnomalyFinding(
                    anomaly_type="page_count_mismatch",
                    severity="high",
                    explanation=(
                        f"OCR detected {ocr_page_count} page(s) but PDF metadata "
                        f"reports {meta_pages} page(s)."
                    ),
                    details={
                        "ocr_page_count": ocr_page_count,
                        "metadata_page_count": meta_pages,
                    },
                )
            )

    meta_file_type = general.get("file_type") or ""
    checks += 1
    if meta_file_type and document_file_type:
        meta_norm = meta_file_type.lower()
        doc_norm = document_file_type.lower()
        if meta_norm.split("/")[0] != doc_norm.split("/")[0] and meta_norm not in doc_norm:
            issues += 1
            findings.append(
                AnomalyFinding(
                    anomaly_type="file_type_inconsistency",
                    severity="medium",
                    explanation="Stored file type does not match metadata file type.",
                    details={
                        "document_file_type": document_file_type,
                        "metadata_file_type": meta_file_type,
                    },
                )
            )

    resolution = fields.get("resolution")
    width = fields.get("width")
    height = fields.get("height")
    if metadata_type == "image" and resolution and width and height:
        checks += 1
        expected = f"{width} x {height}"
        if str(resolution).replace("×", "x").strip() != expected.replace("×", "x").strip():
            issues += 1
            findings.append(
                AnomalyFinding(
                    anomaly_type="resolution_inconsistency",
                    severity="medium",
                    explanation="Image resolution metadata does not match width/height fields.",
                    details={
                        "resolution": resolution,
                        "width": width,
                        "height": height,
                    },
                )
            )

    ext = document_file_name.rsplit(".", 1)[-1].lower() if "." in document_file_name else ""
    if metadata_type == "pdf" and ext in ("png", "jpg", "jpeg"):
        issues += 1
        findings.append(
            AnomalyFinding(
                anomaly_type="file_type_inconsistency",
                severity="critical",
                explanation="File extension suggests image but metadata type is PDF.",
                details={"extension": ext, "metadata_type": metadata_type},
            )
        )

    consistency_score = 1.0 - (issues / checks) if checks else 1.0
    anomaly_score = 1.0 - consistency_score

    return CategoryResult(
        category="ocr_metadata_consistency",
        score=anomaly_score,
        findings=findings,
        metrics={
            "consistency_score": round(consistency_score, 6),
            "ocr_page_count": ocr_page_count,
            "metadata_page_count": metadata_page_count,
        },
    )
