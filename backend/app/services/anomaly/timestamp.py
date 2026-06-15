from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.services.anomaly.types import AnomalyFinding, CategoryResult, Severity


def _parse_date(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    raw = str(value).strip()
    if not raw:
        return None
    for fmt in (
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%Y%m%d%H%M%S",
    ):
        try:
            parsed = datetime.strptime(raw.replace("Z", "+0000"), fmt)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def analyze_timestamps(
    metadata_json: dict[str, Any],
    metadata_type: str,
    document_upload_date: str | None = None,
) -> CategoryResult:
    findings: list[AnomalyFinding] = []
    now = datetime.now(timezone.utc)

    general = metadata_json.get("general", {})
    fields = metadata_json.get("fields", {})

    creation_raw = (
        fields.get("creation_date")
        or fields.get("date_taken")
        or general.get("created_date")
    )
    modified_raw = fields.get("modification_date") or general.get("modified_date")

    creation = _parse_date(creation_raw)
    modified = _parse_date(modified_raw)

    if metadata_type == "pdf":
        if not creation_raw:
            findings.append(
                AnomalyFinding(
                    anomaly_type="missing_timestamp",
                    severity="medium",
                    explanation="PDF is missing creation date metadata.",
                    details={"field": "creation_date"},
                )
            )
        if not modified_raw:
            findings.append(
                AnomalyFinding(
                    anomaly_type="missing_timestamp",
                    severity="low",
                    explanation="PDF is missing modification date metadata.",
                    details={"field": "modification_date"},
                )
            )
    elif metadata_type == "image":
        if not creation_raw:
            findings.append(
                AnomalyFinding(
                    anomaly_type="missing_timestamp",
                    severity="medium",
                    explanation="Image is missing EXIF date taken metadata.",
                    details={"field": "date_taken"},
                )
            )

    if creation and modified and modified < creation:
        findings.append(
            AnomalyFinding(
                anomaly_type="impossible_date_sequence",
                severity="high",
                explanation="Modification date is earlier than creation date.",
                details={
                    "creation_date": str(creation_raw),
                    "modification_date": str(modified_raw),
                },
            )
        )

    if creation and creation > now:
        findings.append(
            AnomalyFinding(
                anomaly_type="future_timestamp",
                severity="critical",
                explanation="Creation date is in the future.",
                details={"creation_date": str(creation_raw)},
            )
        )

    if modified and modified > now:
        findings.append(
            AnomalyFinding(
                anomaly_type="future_timestamp",
                severity="high",
                explanation="Modification date is in the future.",
                details={"modification_date": str(modified_raw)},
            )
        )

    if document_upload_date and creation:
        upload = _parse_date(document_upload_date)
        if upload and creation > upload:
            findings.append(
                AnomalyFinding(
                    anomaly_type="impossible_date_sequence",
                    severity="medium",
                    explanation="Document creation date is after upload date.",
                    details={
                        "creation_date": str(creation_raw),
                        "upload_date": document_upload_date,
                    },
                )
            )

    score = min(1.0, len(findings) * 0.2 + sum(
        {"low": 0.1, "medium": 0.2, "high": 0.35, "critical": 0.5}.get(f.severity, 0.1)
        for f in findings
    ))

    return CategoryResult(
        category="timestamp_anomalies",
        score=score,
        findings=findings,
        metrics={
            "creation_date": str(creation_raw) if creation_raw else None,
            "modification_date": str(modified_raw) if modified_raw else None,
        },
    )
