"""
report_generator.py
────────────────────
Collects all existing analysis results for a document and builds a structured
report_json dict that drives both the in-app report preview and the PDF export.

No new detection algorithms are run here — all data comes from existing tables.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.database.supabase_client import supabase

logger = logging.getLogger(__name__)


# ─────────────────────────── helpers ────────────────────────────────────────

def _safe_float(val: object) -> float | None:
    try:
        return float(val) if val is not None else None
    except (TypeError, ValueError):
        return None


def _fmt_bytes(size: int | None) -> str:
    if size is None:
        return "Unknown"
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024  # type: ignore[assignment]
    return f"{size:.1f} TB"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─────────────────────────── data loaders ───────────────────────────────────

def _load_document(document_id: str) -> dict:
    result = (
        supabase.table("documents")
        .select("*")
        .eq("id", document_id)
        .single()
        .execute()
    )
    return result.data or {}


def _load_ocr(document_id: str) -> dict | None:
    job_res = (
        supabase.table("ocr_jobs")
        .select("id, status, completed_at")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    job = job_res.data[0] if job_res.data else None
    if not job or job["status"] != "completed":
        return None

    pages_res = (
        supabase.table("ocr_pages")
        .select("extracted_text, confidence_score, word_count")
        .eq("job_id", job["id"])
        .order("page_number")
        .execute()
    )
    pages = pages_res.data or []
    if not pages:
        return None

    extracted_text = "\n\n".join(
        p["extracted_text"] for p in pages if p.get("extracted_text")
    )
    confidences = [
        float(p["confidence_score"])
        for p in pages
        if p.get("confidence_score") is not None
    ]
    word_count = sum(p.get("word_count", 0) for p in pages)
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

    return {
        "extracted_text": extracted_text,
        "confidence_score": avg_confidence,
        "page_count": len(pages),
        "character_count": len(extracted_text),
        "word_count": word_count,
        "completed_at": job.get("completed_at"),
    }


def _load_metadata(document_id: str) -> dict | None:
    result_res = (
        supabase.table("document_metadata")
        .select("*")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    rows = result_res.data or []
    if not rows:
        return None
    row = rows[0]
    if row.get("metadata_status") != "completed":
        return None
    return row


def _load_forensics(document_id: str) -> dict | None:
    job_res = (
        supabase.table("forensic_jobs")
        .select("id, status, completed_at")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    job = job_res.data[0] if job_res.data else None
    if not job or job["status"] != "completed":
        return None

    result_res = (
        supabase.table("forensic_results")
        .select("*")
        .eq("job_id", job["id"])
        .maybe_single()
        .execute()
    )
    return result_res.data if result_res else None


def _load_anomaly(document_id: str) -> dict | None:
    job_res = (
        supabase.table("anomaly_jobs")
        .select("id, status, completed_at")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    job = job_res.data[0] if job_res.data else None
    if not job or job["status"] != "completed":
        return None

    result_res = (
        supabase.table("anomaly_results")
        .select("*")
        .eq("job_id", job["id"])
        .maybe_single()
        .execute()
    )
    return result_res.data if result_res else None


def _load_authenticity(document_id: str) -> dict | None:
    job_res = (
        supabase.table("authenticity_jobs")
        .select("id, status, completed_at")
        .eq("document_id", document_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    job = job_res.data[0] if job_res.data else None
    if not job or job["status"] != "completed":
        return None

    result_res = (
        supabase.table("authenticity_results")
        .select("*")
        .eq("job_id", job["id"])
        .maybe_single()
        .execute()
    )
    return result_res.data if result_res else None


# ─────────────────────────── section builders ───────────────────────────────

def _build_document_section(doc: dict) -> dict:
    return {
        "file_name": doc.get("file_name", "Unknown"),
        "file_type": doc.get("file_type", "Unknown"),
        "file_size_bytes": doc.get("file_size"),
        "file_size_human": _fmt_bytes(doc.get("file_size")),
        "upload_date": str(doc.get("upload_date", "")),
        "status": doc.get("status", "unknown"),
    }


def _build_ocr_section(ocr: dict | None) -> dict:
    if not ocr:
        return {
            "status": "not_completed",
            "confidence_score": None,
            "page_count": None,
            "character_count": None,
            "word_count": None,
            "text_snippet": None,
        }
    text = ocr.get("extracted_text") or ""
    snippet = text[:500].strip() if text else ""
    return {
        "status": "completed",
        "confidence_score": _safe_float(ocr.get("confidence_score")),
        "page_count": ocr.get("page_count"),
        "character_count": ocr.get("character_count"),
        "word_count": ocr.get("word_count"),
        "text_snippet": snippet,
        "completed_at": str(ocr.get("completed_at", "")),
    }


def _build_metadata_section(meta: dict | None) -> dict:
    if not meta:
        return {"status": "not_extracted", "fields": {}, "suspicious_fields": [], "missing_fields": []}

    general = meta.get("general") or {}
    fields_raw = (meta.get("metadata_json") or {}).get("fields") or {}
    meta_type = meta.get("metadata_type", "unknown")

    # Identify suspicious / missing fields
    suspicious: list[str] = []
    missing: list[str] = []

    if meta_type == "pdf":
        important_keys = ["creation_date", "modification_date", "producer", "author"]
        for key in important_keys:
            val = general.get(key) or fields_raw.get(key)
            if val is None or val == "":
                missing.append(key)
    elif meta_type == "image":
        image_keys = ["make", "model", "datetime_original", "gps_latitude"]
        for key in image_keys:
            val = general.get(key) or fields_raw.get(key)
            if val is None or val == "":
                missing.append(key)

    # Highlight modification after creation
    creation = general.get("creation_date") or fields_raw.get("creation_date")
    modification = general.get("modification_date") or fields_raw.get("modification_date")
    if creation and modification and modification > creation:
        suspicious.append("Document was modified after initial creation")

    return {
        "status": "completed",
        "metadata_type": meta_type,
        "creation_date": general.get("creation_date") or fields_raw.get("creation_date"),
        "modification_date": general.get("modification_date") or fields_raw.get("modification_date"),
        "producer": general.get("producer") or fields_raw.get("producer"),
        "author": general.get("author") or fields_raw.get("author"),
        "camera_make": general.get("make") or fields_raw.get("make"),
        "camera_model": general.get("model") or fields_raw.get("model"),
        "gps_latitude": general.get("gps_latitude") or fields_raw.get("gps_latitude"),
        "gps_longitude": general.get("gps_longitude") or fields_raw.get("gps_longitude"),
        "fields": {**general, **fields_raw},
        "suspicious_fields": suspicious,
        "missing_fields": missing,
        "extracted_at": str(meta.get("extracted_at", "")),
    }


def _build_forensics_section(forensics: dict | None) -> dict:
    if not forensics:
        return {
            "status": "not_run",
            "ela_score": None,
            "noise_score": None,
            "compression_score": None,
            "quality_score": None,
            "suspicious_region_count": None,
            "suspicious_regions": [],
            "ela_image_path": None,
            "ela_image_url": None,
        }
    forensic_json = forensics.get("forensic_json") or {}
    regions = forensic_json.get("suspicious_regions") or []
    ela_image_path = forensic_json.get("ela_image_path")

    ela_image_url = None
    if ela_image_path:
        if not (ela_image_path.startswith("http://") or ela_image_path.startswith("https://")):
            try:
                from app.services.storage_service import create_signed_url
                ela_image_url = create_signed_url(ela_image_path, expires_in=604800)
            except Exception as e:
                logger.error("Failed to generate signed URL for ELA image path %s: %s", ela_image_path, e)
                ela_image_url = None
        else:
            ela_image_url = ela_image_path

    return {
        "status": "completed",
        "ela_score": _safe_float(forensics.get("ela_score")),
        "noise_score": _safe_float(forensics.get("noise_score")),
        "compression_score": _safe_float(forensics.get("compression_score")),
        "quality_score": _safe_float(forensics.get("quality_score")),
        "suspicious_region_count": forensics.get("suspicious_region_count", 0),
        "suspicious_regions": regions[:10],  # cap for report
        "ela_image_path": ela_image_path,
        "ela_image_url": ela_image_url,
        "completed_at": str(forensics.get("completed_at", "")),
    }


def _build_anomaly_section(anomaly: dict | None) -> dict:
    if not anomaly:
        return {
            "status": "not_run",
            "total_anomalies": None,
            "anomaly_score": None,
            "severity_level": None,
            "severity_distribution": {},
            "findings": [],
        }
    anomalies_json = anomaly.get("anomalies_json") or {}
    findings_raw = anomalies_json.get("findings") or []

    # Build severity distribution
    severity_dist: dict[str, int] = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    for f in findings_raw:
        sev = f.get("severity", "low")
        severity_dist[sev] = severity_dist.get(sev, 0) + 1

    findings_out = []
    for f in findings_raw:
        findings_out.append({
            "type": f.get("anomaly_type", "Unknown"),
            "severity": f.get("severity", "low"),
            "explanation": f.get("explanation", ""),
            "details": f.get("details", {}),
        })

    return {
        "status": "completed",
        "total_anomalies": anomaly.get("anomaly_count", 0),
        "anomaly_score": _safe_float(anomaly.get("anomaly_score")),
        "severity_level": anomaly.get("severity_level"),
        "severity_distribution": severity_dist,
        "findings": findings_out,
        "completed_at": str(anomaly.get("completed_at", "")),
    }


def _build_authenticity_section(auth: dict | None) -> dict:
    if not auth:
        return {
            "status": "not_calculated",
            "final_score": None,
            "risk_level": None,
            "verdict": None,
            "ocr_contribution": None,
            "metadata_contribution": None,
            "forensic_contribution": None,
            "anomaly_contribution": None,
            "deductions": [],
            "key_findings": [],
        }
    findings_json = auth.get("findings_json") or {}
    deductions = findings_json.get("deductions") or []
    key_findings = findings_json.get("summary", {}).get("key_findings") or []
    return {
        "status": "completed",
        "final_score": _safe_float(auth.get("final_score")),
        "risk_level": auth.get("risk_level"),
        "verdict": auth.get("verdict"),
        "ocr_contribution": _safe_float(auth.get("ocr_score")),
        "metadata_contribution": _safe_float(auth.get("metadata_score")),
        "forensic_contribution": _safe_float(auth.get("forensic_score")),
        "anomaly_contribution": _safe_float(auth.get("anomaly_score")),
        "deductions": deductions,
        "key_findings": key_findings,
        "completed_at": str(auth.get("completed_at", "")),
    }


def _build_conclusion(auth_section: dict) -> dict:
    risk = auth_section.get("risk_level") or "Medium Risk"
    score = auth_section.get("final_score")

    if risk in ("Very Low Risk", "Low Risk"):
        text = (
            "Based on comprehensive forensic analysis, this document appears authentic. "
            "No significant evidence of manipulation or tampering was detected across "
            "OCR, metadata, visual forensics, and anomaly detection analyses."
        )
        color = "green"
    elif risk == "Medium Risk":
        text = (
            "The document contains some irregularities that warrant closer inspection. "
            "While not conclusively fraudulent, the identified anomalies suggest that "
            "manual verification by a qualified expert is recommended before relying "
            "on this document for critical decisions."
        )
        color = "amber"
    else:
        text = (
            "The forensic analysis has detected multiple significant indicators of "
            "potential document tampering or manipulation. This document should be "
            "treated with extreme caution. Immediate manual review by a forensic "
            "specialist is strongly advised before any reliance on its contents."
        )
        color = "red"

    return {
        "risk_level": risk,
        "final_score": score,
        "text": text,
        "risk_color": color,
    }


def _build_timeline(
    doc: dict,
    ocr: dict | None,
    meta: dict | None,
    forensics: dict | None,
    anomaly: dict | None,
    auth: dict | None,
) -> list[dict]:
    events: list[dict] = []

    if doc.get("upload_date"):
        events.append({"event": "Document Uploaded", "timestamp": str(doc["upload_date"])})

    if ocr and ocr.get("completed_at"):
        events.append({"event": "OCR Processing Completed", "timestamp": str(ocr["completed_at"])})

    if meta and meta.get("extracted_at"):
        events.append({"event": "Metadata Extraction Completed", "timestamp": str(meta["extracted_at"])})

    if forensics and forensics.get("completed_at"):
        events.append({"event": "Visual Forensic Analysis Completed", "timestamp": str(forensics["completed_at"])})

    if anomaly and anomaly.get("completed_at"):
        events.append({"event": "Anomaly Detection Completed", "timestamp": str(anomaly["completed_at"])})

    if auth and auth.get("completed_at"):
        events.append({"event": "Authenticity Scoring Completed", "timestamp": str(auth["completed_at"])})

    # Sort chronologically
    events.sort(key=lambda e: e["timestamp"])
    return events


# ─────────────────────────── main entry ─────────────────────────────────────

def build_report_json(document_id: str, report_id: str) -> dict:
    """
    Collect all existing evidence for a document and produce the structured
    report_json that will be stored in verification_reports.
    Raises RuntimeError on any unrecoverable data access failure.
    """
    logger.info("Building report for document %s (report_id=%s)", document_id, report_id)

    doc = _load_document(document_id)
    if not doc:
        raise RuntimeError(f"Document {document_id} not found.")

    ocr_raw = _load_ocr(document_id)
    meta_raw = _load_metadata(document_id)
    forensics_raw = _load_forensics(document_id)
    anomaly_raw = _load_anomaly(document_id)
    auth_raw = _load_authenticity(document_id)

    doc_section = _build_document_section(doc)
    ocr_section = _build_ocr_section(ocr_raw)
    meta_section = _build_metadata_section(meta_raw)
    forensics_section = _build_forensics_section(forensics_raw)
    anomaly_section = _build_anomaly_section(anomaly_raw)
    auth_section = _build_authenticity_section(auth_raw)
    conclusion = _build_conclusion(auth_section)
    timeline = _build_timeline(
        doc,
        ocr_raw,
        meta_raw,
        forensics_raw,
        anomaly_raw,
        auth_raw,
    )

    report_json = {
        "report_id": report_id,
        "generated_at": _now_iso(),
        "document": doc_section,
        "executive_summary": {
            "authenticity_score": auth_section.get("final_score"),
            "risk_level": auth_section.get("risk_level"),
            "verdict": auth_section.get("verdict"),
            "risk_color": conclusion["risk_color"],
        },
        "ocr_analysis": ocr_section,
        "metadata_analysis": meta_section,
        "visual_forensics": forensics_section,
        "anomaly_analysis": anomaly_section,
        "authenticity_assessment": auth_section,
        "conclusion": conclusion,
        "timeline": timeline,
    }

    logger.info("Report JSON built successfully for document %s", document_id)
    return report_json
