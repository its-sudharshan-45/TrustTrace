"""
test_pdf_generation.py
──────────────────────
Generates a mock forensic PDF report locally for design and functionality verification.
"""
from __future__ import annotations

import os
import sys

# Add backend directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.report_pdf_generator import generate_pdf

mock_report = {
    "report_id": "TT-20260615-XYZ98765",
    "generated_at": "2026-06-15T12:00:00.000Z",
    "document": {
        "file_name": "forged_invoice.pdf",
        "file_type": "PDF Document",
        "file_size_bytes": 1048576,
        "file_size_human": "1.0 MB",
        "upload_date": "2026-06-15T11:45:00.000Z",
        "status": "completed"
    },
    "executive_summary": {
        "authenticity_score": 42.5,
        "risk_level": "High Risk",
        "verdict": "Likely Tampered",
        "risk_color": "red"
    },
    "ocr_analysis": {
        "status": "completed",
        "confidence_score": 0.885,
        "page_count": 2,
        "word_count": 320,
        "character_count": 1850,
        "text_snippet": "INVOICE #INV-2026-004\nDate: 2026-05-10\nAmount Due: $24,500.00\nBank details altered. Pay to account: US99 1234 5678 9012\nThank you for your business.",
        "completed_at": "2026-06-15T11:46:12.000Z"
    },
    "metadata_analysis": {
        "status": "completed",
        "metadata_type": "pdf",
        "creation_date": "2026-05-10T10:00:00Z",
        "modification_date": "2026-06-15T11:42:00Z",
        "producer": "Adobe Acrobat Pro 2024 (Windows)",
        "author": "John Doe",
        "camera_make": None,
        "camera_model": None,
        "suspicious_fields": [
            "Document was modified after initial creation",
            "Producer indicates professional editing software"
        ],
        "missing_fields": [
            "title",
            "subject"
        ],
        "extracted_at": "2026-06-15T11:46:30.000Z"
    },
    "visual_forensics": {
        "status": "completed",
        "ela_score": 0.35,
        "noise_score": 0.18,
        "compression_score": 0.92,
        "quality_score": 0.85,
        "suspicious_region_count": 2,
        "ela_image_url": None,  # keep None to avoid network fetch in mock test
        "suspicious_regions": [
            {
                "x": 120,
                "y": 450,
                "width": 180,
                "height": 50,
                "detection_reason": "Significant JPEG compression level difference"
            },
            {
                "x": 600,
                "y": 800,
                "width": 120,
                "height": 40,
                "detection_reason": "High density high-frequency noise variance detected"
            }
        ],
        "completed_at": "2026-06-15T11:48:05.000Z"
    },
    "anomaly_analysis": {
        "status": "completed",
        "total_anomalies": 3,
        "anomaly_score": 68.0,
        "severity_level": "high",
        "severity_distribution": {
            "critical": 0,
            "high": 2,
            "medium": 1,
            "low": 0
        },
        "findings": [
            {
                "type": "Metadata Temporal Mismatch",
                "severity": "high",
                "explanation": "The file modification date is years after the creation date, matching the date of upload."
            },
            {
                "type": "OCR Spacing Irregularity",
                "severity": "high",
                "explanation": "Altered font spacings and character alignment variances detected in the bank account details."
            },
            {
                "type": "Software Footprint",
                "severity": "medium",
                "explanation": "Producer software metadata indicates Adobe Acrobat modification instead of standard scanner output."
            }
        ],
        "completed_at": "2026-06-15T11:49:10.000Z"
    },
    "authenticity_assessment": {
        "status": "completed",
        "final_score": 42.5,
        "risk_level": "High Risk",
        "verdict": "Likely Tampered",
        "ocr_contribution": 85.0,
        "metadata_contribution": 45.0,
        "forensic_contribution": 35.0,
        "anomaly_contribution": 20.0,
        "deductions": [
            {
                "evidence_source": "Anomaly Detection",
                "severity": "high",
                "reason": "Tampered bank account font spacing / alignment",
                "impact_on_score": 25.0
            },
            {
                "evidence_source": "Metadata Analysis",
                "severity": "medium",
                "reason": "Creation vs modification date mismatch",
                "impact_on_score": 15.0
            },
            {
                "evidence_source": "Forensics Analysis",
                "severity": "medium",
                "reason": "ELA compression discrepancy in payment details",
                "impact_on_score": 17.5
            }
        ],
        "key_findings": [
            "Inconsistent compression signatures found around invoice total and bank details.",
            "Document modified by Adobe Acrobat years after initial scanner creation date.",
            "Abnormal font alignment deviations within payment instructions field."
        ],
        "completed_at": "2026-06-15T11:50:00.000Z"
    },
    "conclusion": {
        "risk_level": "High Risk",
        "final_score": 42.5,
        "text": "The forensic analysis has detected multiple significant indicators of potential document tampering or manipulation. This document should be treated with extreme caution. Immediate manual review by a forensic specialist is strongly advised before any reliance on its contents.",
        "risk_color": "red"
    },
    "timeline": [
        {"event": "Document Uploaded", "timestamp": "2026-06-15T11:45:00.000Z"},
        {"event": "OCR Processing Completed", "timestamp": "2026-06-15T11:46:12.000Z"},
        {"event": "Metadata Extraction Completed", "timestamp": "2026-06-15T11:46:30.000Z"},
        {"event": "Visual Forensic Analysis Completed", "timestamp": "2026-06-15T11:48:05.000Z"},
        {"event": "Anomaly Detection Completed", "timestamp": "2026-06-15T11:49:10.000Z"},
        {"event": "Authenticity Scoring Completed", "timestamp": "2026-06-15T11:50:00.000Z"}
    ]
}

if __name__ == "__main__":
    print("Generating test PDF report...")
    try:
        pdf_bytes = generate_pdf(mock_report)
        out_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_report.pdf")
        with open(out_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"Successfully generated PDF: {out_path}")
        print(f"Size: {len(pdf_bytes)} bytes")
    except Exception as e:
        print(f"Failed to generate PDF: {e}")
        sys.exit(1)
