"""
report_pdf_generator.py
────────────────────────
Generates a professional forensic PDF report using ReportLab.

Design:
  - Cover page with TrustTrace branding and verdict badge
  - Executive summary with large score gauge
  - 7 analysis sections (Document Info, OCR, Metadata, Forensics,
    Anomalies, Authenticity, Conclusion)
  - Timeline section
  - Header/footer with page numbers on every page after cover

Only built-in ReportLab fonts (Helvetica family) are used — no external
font files required.
"""
from __future__ import annotations

import io
import logging
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# ─── colour palette ──────────────────────────────────────────────────────────
NAVY         = (0.059, 0.090, 0.161)   # #0F172A
SLATE        = (0.180, 0.204, 0.251)   # #2E3440
BLUE_ACCENT  = (0.231, 0.510, 0.965)   # #3B82F6
GREEN        = (0.133, 0.773, 0.369)   # #22C55E
AMBER        = (0.961, 0.620, 0.043)   # #F59E0B
RED          = (0.937, 0.267, 0.267)   # #EF4444
WHITE        = (1.0, 1.0, 1.0)
LIGHT_GRAY   = (0.941, 0.949, 0.961)   # #F0F2F5
MED_GRAY     = (0.686, 0.706, 0.745)   # #AEB3BE
DARK_GRAY    = (0.357, 0.384, 0.431)   # #5B626E
ROW_ALT      = (0.973, 0.980, 0.992)   # alternating table rows


def _risk_color(risk: str | None) -> tuple:
    if not risk:
        return AMBER
    r = risk.lower()
    if "very low" in r or "low" in r:
        return GREEN
    if "medium" in r:
        return AMBER
    return RED


def _score_color(score: float | None) -> tuple:
    if score is None:
        return MED_GRAY
    if score >= 80:
        return GREEN
    if score >= 50:
        return AMBER
    return RED


def generate_pdf(report_json: dict) -> bytes:
    """
    Build and return the complete PDF as bytes.
    Requires reportlab >= 4.2.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.platypus import (
            BaseDocTemplate,
            Frame,
            HRFlowable,
            PageTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle,
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    except ImportError as exc:
        raise RuntimeError("reportlab is not installed. Run: pip install reportlab>=4.2.0") from exc

    W, H = A4
    margin = 18 * mm

    buf = io.BytesIO()

    # ── styles ──────────────────────────────────────────────────────────────
    styles = getSampleStyleSheet()

    def _sty(name: str, **kwargs: Any) -> ParagraphStyle:
        base = styles["Normal"]
        return ParagraphStyle(name, parent=base, **kwargs)

    heading1 = _sty("H1", fontSize=18, fontName="Helvetica-Bold",
                     textColor=colors.HexColor("#0F172A"), spaceAfter=6, leading=22)
    heading2 = _sty("H2", fontSize=13, fontName="Helvetica-Bold",
                     textColor=colors.HexColor("#1E293B"), spaceAfter=4, leading=16)
    body_sty = _sty("Body", fontSize=9, fontName="Helvetica",
                    textColor=colors.HexColor("#374151"), leading=13)
    label_sty = _sty("Label", fontSize=8, fontName="Helvetica-Bold",
                     textColor=colors.HexColor("#6B7280"))
    mono_sty = _sty("Mono", fontSize=7.5, fontName="Courier",
                    textColor=colors.HexColor("#1F2937"),
                    backColor=colors.HexColor("#F3F4F6"),
                    leading=11, leftIndent=4, rightIndent=4,
                    borderPad=4, borderWidth=0.5,
                    borderColor=colors.HexColor("#D1D5DB"))
    verdict_sty = _sty("Verdict", fontSize=22, fontName="Helvetica-Bold",
                       textColor=colors.white, alignment=TA_CENTER, leading=28)

    # ── header / footer callback ─────────────────────────────────────────────
    report_id  = report_json.get("report_id", "")
    generated  = report_json.get("generated_at", "")[:19].replace("T", " ")
    doc_name   = report_json.get("document", {}).get("file_name", "Document")

    def _on_page(canv: Any, doc: Any) -> None:
        canv.saveState()
        page_num = canv.getPageNumber()

        # Header bar
        canv.setFillColorRGB(*NAVY)
        canv.rect(0, H - 14 * mm, W, 14 * mm, fill=1, stroke=0)
        canv.setFillColorRGB(*WHITE)
        canv.setFont("Helvetica-Bold", 9)
        canv.drawString(margin, H - 9 * mm, "TrustTrace — Forensic Verification Report")
        canv.setFont("Helvetica", 8)
        canv.drawRightString(W - margin, H - 9 * mm, f"Report {report_id}")

        # Footer bar
        canv.setFillColorRGB(*LIGHT_GRAY)
        canv.rect(0, 0, W, 12 * mm, fill=1, stroke=0)
        canv.setFillColorRGB(*DARK_GRAY)
        canv.setFont("Helvetica", 7.5)
        canv.drawString(margin, 4 * mm, f"Generated: {generated}  |  Document: {doc_name}")
        canv.drawRightString(W - margin, 4 * mm, f"Page {page_num}")

        canv.restoreState()

    def _on_cover(canv: Any, doc: Any) -> None:
        # Cover page uses its own full-bleed navy background — no header/footer bar
        pass

    # ── document template ────────────────────────────────────────────────────
    content_frame = Frame(
        margin, 14 * mm,
        W - 2 * margin, H - 14 * mm - 14 * mm,
        id="content", showBoundary=0
    )
    cover_frame = Frame(
        margin, margin,
        W - 2 * margin, H - 2 * margin,
        id="cover", showBoundary=0
    )

    doc = BaseDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    doc.addPageTemplates([
        PageTemplate(id="cover_tpl", frames=[cover_frame], onPage=_on_cover),
        PageTemplate(id="content_tpl", frames=[content_frame], onPage=_on_page),
    ])

    # ── helpers ──────────────────────────────────────────────────────────────
    RL_GREEN  = colors.HexColor("#22C55E")
    RL_AMBER  = colors.HexColor("#F59E0B")
    RL_RED    = colors.HexColor("#EF4444")
    RL_NAVY   = colors.HexColor("#0F172A")
    RL_BLUE   = colors.HexColor("#3B82F6")
    RL_LGRAY  = colors.HexColor("#F0F2F5")
    RL_MGRAY  = colors.HexColor("#AEB3BE")
    RL_DGRAY  = colors.HexColor("#374151")
    RL_WHITE  = colors.white
    RL_ALTROW = colors.HexColor("#F8FAFF")

    def _section_title(text: str) -> list:
        return [
            Paragraph(text, heading2),
            HRFlowable(width="100%", thickness=1, color=RL_BLUE, spaceAfter=6),
        ]

    def _kv_table(rows: list[tuple[str, str]], col_widths: list | None = None) -> Table:
        cw = col_widths or [70 * mm, W - 2 * margin - 70 * mm]
        data = [[Paragraph(k, label_sty), Paragraph(str(v), body_sty)] for k, v in rows]
        t = Table(data, colWidths=cw)
        style = TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), RL_LGRAY),
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [RL_WHITE, RL_ALTROW]),
            ("GRID", (0, 0), (-1, -1), 0.4, RL_MGRAY),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
        t.setStyle(style)
        return t

    def _score_bar(score: float | None, label: str, max_val: float = 100.0) -> Table:
        """A labelled horizontal progress bar rendered as a single-cell table."""
        from reportlab.graphics.shapes import Drawing, Rect, String, Group

        pct = min(max(float(score or 0), 0), max_val) / max_val
        bar_w = (W - 2 * margin) * 0.72
        bar_h = 14

        color = _score_color(score)
        rl_color = colors.Color(*color)

        # build a Drawing
        d_w = bar_w + 80
        d_h = bar_h + 6
        d = Drawing(d_w, d_h)

        # background track
        d.add(Rect(0, 3, bar_w, bar_h, fillColor=RL_LGRAY, strokeColor=None))
        # filled portion
        if pct > 0:
            d.add(Rect(0, 3, bar_w * pct, bar_h, fillColor=rl_color, strokeColor=None))
        # score text
        score_text = f"{score:.1f}" if score is not None else "N/A"
        d.add(String(bar_w + 6, 3 + bar_h * 0.2, score_text,
                     fontName="Helvetica-Bold", fontSize=11,
                     fillColor=rl_color))

        lbl_para = Paragraph(label, label_sty)
        data = [[lbl_para, d]]
        t = Table(data, colWidths=[55 * mm, None])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        return t

    # ── extract data ─────────────────────────────────────────────────────────
    doc_sec   = report_json.get("document", {})
    exec_sum  = report_json.get("executive_summary", {})
    ocr_sec   = report_json.get("ocr_analysis", {})
    meta_sec  = report_json.get("metadata_analysis", {})
    forensic  = report_json.get("visual_forensics", {})
    anomaly   = report_json.get("anomaly_analysis", {})
    auth_sec  = report_json.get("authenticity_assessment", {})
    conclusion= report_json.get("conclusion", {})
    timeline  = report_json.get("timeline", [])

    final_score = exec_sum.get("authenticity_score")
    risk_level  = exec_sum.get("risk_level", "Unknown")
    verdict     = exec_sum.get("verdict", "Undetermined")

    risk_rgb = _risk_color(risk_level)
    rl_risk_color = colors.Color(*risk_rgb)

    # ─────────────────────────────────────────────────────────────────────────
    # STORY
    # ─────────────────────────────────────────────────────────────────────────
    story: list = []

    # ════════════════════════════════════════════════════════════════════════
    # 1. COVER PAGE  (navy background drawn via canvas — we add content here)
    # ════════════════════════════════════════════════════════════════════════
    from reportlab.platypus import NextPageTemplate, PageBreak, KeepTogether

    # We draw the navy cover via an image trick: use a large colored Spacer
    # at the top plus styled Paragraphs.

    cover_title_sty = _sty("CoverTitle", fontSize=36, fontName="Helvetica-Bold",
                            textColor=RL_NAVY, alignment=TA_CENTER, spaceAfter=2)
    cover_sub_sty   = _sty("CoverSub", fontSize=12, fontName="Helvetica",
                            textColor=RL_DGRAY, alignment=TA_CENTER, spaceAfter=8)
    cover_label_sty = _sty("CoverLbl", fontSize=9, fontName="Helvetica-Bold",
                            textColor=colors.HexColor("#6B7280"), alignment=TA_CENTER)
    cover_val_sty   = _sty("CoverVal", fontSize=11, fontName="Helvetica",
                            textColor=RL_NAVY, alignment=TA_CENTER, spaceAfter=4)

    story.append(NextPageTemplate("cover_tpl"))
    story.append(Spacer(1, 40 * mm))

    # Logo text
    story.append(Paragraph("🛡 TrustTrace", cover_title_sty))
    story.append(Paragraph("Professional Document Verification Report", cover_sub_sty))
    story.append(Spacer(1, 10 * mm))
    story.append(HRFlowable(width="70%", thickness=1.5, color=RL_BLUE, spaceAfter=10))

    # Verdict badge row (drawn as a colored table cell)
    score_text = f"{final_score:.1f}/100" if final_score is not None else "N/A"
    verdict_badge_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), rl_risk_color),
        ("TEXTCOLOR", (0, 0), (-1, -1), RL_WHITE),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 16),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("ROUNDEDCORNERS", [6, 6, 6, 6]),
    ])
    badge_data = [[f"  {verdict}  ·  {score_text}  "]]
    badge_table = Table(badge_data, colWidths=[120 * mm])
    badge_table.setStyle(verdict_badge_style)

    wrapper = Table([[badge_table]], colWidths=[W - 2 * margin])
    wrapper.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(wrapper)
    story.append(Spacer(1, 6 * mm))

    # Risk level
    risk_color_hex = {
        "green": "#22C55E",
        "amber": "#F59E0B",
        "red":   "#EF4444",
    }.get(conclusion.get("risk_color", "amber"), "#F59E0B")
    risk_sty = _sty("RiskLbl", fontSize=13, fontName="Helvetica-Bold",
                    textColor=colors.HexColor(risk_color_hex), alignment=TA_CENTER, spaceAfter=8)
    story.append(Paragraph(f"Risk Level: {risk_level}", risk_sty))
    story.append(HRFlowable(width="70%", thickness=0.5, color=RL_MGRAY, spaceAfter=8))

    # Cover metadata table
    cover_meta = [
        ("Report ID",       report_id),
        ("Generated",       generated),
        ("Document",        doc_sec.get("file_name", "—")),
        ("Document Type",   doc_sec.get("file_type", "—")),
        ("File Size",       doc_sec.get("file_size_human", "—")),
        ("Upload Date",     doc_sec.get("upload_date", "—")[:19].replace("T", " ")),
    ]
    cover_meta_rows = []
    for lbl, val in cover_meta:
        cover_meta_rows.append([
            Paragraph(lbl, cover_label_sty),
            Paragraph(str(val), cover_val_sty),
        ])
    cover_tbl = Table(cover_meta_rows, colWidths=[60 * mm, 100 * mm])
    cover_tbl.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [RL_WHITE, RL_ALTROW]),
        ("GRID", (0, 0), (-1, -1), 0.3, RL_MGRAY),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(Spacer(1, 4 * mm))
    story.append(cover_tbl)
    story.append(Spacer(1, 12 * mm))

    conf_sty = _sty("Conf", fontSize=7.5, fontName="Helvetica",
                    textColor=colors.HexColor("#9CA3AF"), alignment=TA_CENTER)
    story.append(Paragraph(
        "CONFIDENTIAL — This report is generated by the TrustTrace automated forensic platform. "
        "Results are indicative and should be reviewed by a qualified professional for critical decisions.",
        conf_sty
    ))

    # ════════════════════════════════════════════════════════════════════════
    # Switch to content template
    # ════════════════════════════════════════════════════════════════════════
    story.append(NextPageTemplate("content_tpl"))
    story.append(PageBreak())

    # ════════════════════════════════════════════════════════════════════════
    # 2. EXECUTIVE SUMMARY
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("Executive Summary")
    story.append(Spacer(1, 3 * mm))

    # Score gauge + key metrics side by side
    score_pct  = min(max(float(final_score or 0), 0), 100)
    gauge_color_hex = risk_color_hex

    score_big_sty = _sty("ScoreBig", fontSize=48, fontName="Helvetica-Bold",
                          textColor=colors.HexColor(gauge_color_hex), alignment=TA_CENTER)
    score_label_sty = _sty("ScoreLabelSm", fontSize=9, fontName="Helvetica",
                             textColor=RL_DGRAY, alignment=TA_CENTER)

    score_cell = [
        Paragraph(f"{final_score:.0f}" if final_score is not None else "N/A", score_big_sty),
        Paragraph("/ 100", score_label_sty),
        Paragraph("Authenticity Score", score_label_sty),
    ]

    exec_rows = [
        ("Risk Level",  risk_level),
        ("Verdict",     verdict),
        ("OCR Score",   f"{auth_sec.get('ocr_contribution', 0) or 0:.1f}"),
        ("Metadata",    f"{auth_sec.get('metadata_contribution', 0) or 0:.1f}"),
        ("Forensics",   f"{auth_sec.get('forensic_contribution', 0) or 0:.1f}"),
        ("Anomaly",     f"{auth_sec.get('anomaly_contribution', 0) or 0:.1f}"),
    ]
    exec_detail = _kv_table(exec_rows, col_widths=[45 * mm, 65 * mm])

    exec_layout = Table(
        [[score_cell, exec_detail]],
        colWidths=[55 * mm, W - 2 * margin - 55 * mm]
    )
    exec_layout.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(exec_layout)
    story.append(Spacer(1, 5 * mm))

    # Key findings
    key_findings = auth_sec.get("key_findings") or []
    if key_findings:
        story.append(Paragraph("Key Findings", heading2))
        for kf in key_findings[:8]:
            story.append(Paragraph(f"• {kf}", body_sty))
        story.append(Spacer(1, 3 * mm))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════════════════════
    # 3. DOCUMENT INFORMATION
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("Document Information")
    doc_rows = [
        ("File Name",    doc_sec.get("file_name", "—")),
        ("File Type",    doc_sec.get("file_type", "—")),
        ("File Size",    doc_sec.get("file_size_human", "—")),
        ("Upload Date",  str(doc_sec.get("upload_date", "—"))[:19].replace("T", " ")),
        ("Status",       doc_sec.get("status", "—").capitalize()),
    ]
    story.append(_kv_table(doc_rows))
    story.append(Spacer(1, 5 * mm))

    # ════════════════════════════════════════════════════════════════════════
    # 4. OCR ANALYSIS
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("OCR Analysis")
    ocr_status_str = ocr_sec.get("status", "not_completed")
    if ocr_status_str == "completed":
        conf = ocr_sec.get("confidence_score")
        ocr_rows = [
            ("Status",          "Completed ✓"),
            ("Confidence Score", f"{conf * 100:.1f}%" if conf is not None else "—"),
            ("Pages Analyzed",   str(ocr_sec.get("page_count") or "—")),
            ("Word Count",       str(ocr_sec.get("word_count") or "—")),
            ("Character Count",  str(ocr_sec.get("character_count") or "—")),
        ]
        story.append(_kv_table(ocr_rows))
        snippet = ocr_sec.get("text_snippet")
        if snippet:
            story.append(Spacer(1, 3 * mm))
            story.append(Paragraph("Extracted Text Preview", heading2))
            story.append(Paragraph(snippet[:400], mono_sty))
    else:
        story.append(Paragraph("OCR analysis was not completed for this document.", body_sty))
    story.append(Spacer(1, 5 * mm))

    # ════════════════════════════════════════════════════════════════════════
    # 5. METADATA ANALYSIS
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("Metadata Analysis")
    if meta_sec.get("status") == "completed":
        meta_rows = [
            ("Metadata Type",      meta_sec.get("metadata_type", "—").upper()),
            ("Creation Date",      str(meta_sec.get("creation_date") or "—")),
            ("Modification Date",  str(meta_sec.get("modification_date") or "—")),
            ("Producer / Software",str(meta_sec.get("producer") or "—")),
            ("Author",             str(meta_sec.get("author") or "—")),
            ("Camera Make",        str(meta_sec.get("camera_make") or "—")),
            ("Camera Model",       str(meta_sec.get("camera_model") or "—")),
        ]
        story.append(_kv_table(meta_rows))
        story.append(Spacer(1, 3 * mm))

        suspicious = meta_sec.get("suspicious_fields") or []
        missing    = meta_sec.get("missing_fields") or []

        if suspicious:
            story.append(Paragraph("⚠ Suspicious Indicators", heading2))
            for s in suspicious:
                story.append(Paragraph(f"• {s}", body_sty))
            story.append(Spacer(1, 2 * mm))
        if missing:
            story.append(Paragraph("Missing Expected Fields", heading2))
            for m in missing:
                story.append(Paragraph(f"• {m.replace('_', ' ').title()}", body_sty))
    else:
        story.append(Paragraph("Metadata extraction was not completed for this document.", body_sty))
    story.append(Spacer(1, 5 * mm))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════════════════════
    # 6. VISUAL FORENSIC ANALYSIS
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("Visual Forensic Analysis")
    if forensic.get("status") == "completed":
        # Score bars
        for label, key in [
            ("ELA Score",         "ela_score"),
            ("Noise Score",       "noise_score"),
            ("Compression Score", "compression_score"),
            ("Quality Score",     "quality_score"),
        ]:
            val = forensic.get(key)
            if val is not None:
                story.append(_score_bar(float(val) * 100 if float(val) <= 1.0 else float(val), label))
                story.append(Spacer(1, 1.5 * mm))

        story.append(Spacer(1, 3 * mm))
        forensic_rows = [
            ("Suspicious Regions Found", str(forensic.get("suspicious_region_count", 0))),
        ]
        story.append(_kv_table(forensic_rows))

        # ELA image embed
        ela_path = forensic.get("ela_image_path")
        ela_url = forensic.get("ela_image_url")

        img_data = None
        if ela_path and not (ela_path.startswith("http://") or ela_path.startswith("https://")):
            try:
                from app.services.download_service import download_file
                img_data = download_file(ela_path)
            except Exception as e:
                logger.warning("Could not download ELA image from storage path %s: %s", ela_path, e)

        if not img_data and (ela_url or ela_path):
            target_url = ela_url or ela_path
            try:
                import urllib.request
                img_data = urllib.request.urlopen(target_url, timeout=8).read()
            except Exception as e:
                logger.warning("Could not download ELA image from URL %s: %s", target_url, e)

        if img_data:
            try:
                img_buf = io.BytesIO(img_data)
                from reportlab.platypus import Image as RLImage
                max_img_w = W - 2 * margin
                img = RLImage(img_buf, width=max_img_w * 0.7, height=max_img_w * 0.4,
                              kind="proportional")
                story.append(Spacer(1, 3 * mm))
                story.append(Paragraph("ELA Heatmap", heading2))
                story.append(img)
                story.append(Paragraph(
                    "Brighter regions in the ELA heatmap indicate areas with higher compression "
                    "inconsistency, which may suggest manipulation.",
                    body_sty
                ))
            except Exception as e:
                logger.warning("Could not embed ELA image: %s", e)
                story.append(Paragraph("(ELA heatmap image unavailable for embedding)", body_sty))
        else:
            story.append(Paragraph("(ELA heatmap image unavailable for embedding)", body_sty))

        # Suspicious regions table
        regions = forensic.get("suspicious_regions") or []
        if regions:
            story.append(Spacer(1, 3 * mm))
            story.append(Paragraph("Suspicious Regions Detail", heading2))
            region_headers = [
                Paragraph("Region", label_sty),
                Paragraph("Position (x, y)", label_sty),
                Paragraph("Size (w × h)", label_sty),
                Paragraph("Reason", label_sty),
            ]
            region_data = [region_headers]
            for i, r in enumerate(regions[:8], 1):
                region_data.append([
                    Paragraph(str(i), body_sty),
                    Paragraph(f"{r.get('x', 0)}, {r.get('y', 0)}", body_sty),
                    Paragraph(f"{r.get('width', 0)} × {r.get('height', 0)}", body_sty),
                    Paragraph(r.get("detection_reason", "—")[:80], body_sty),
                ])
            region_tbl = Table(region_data, colWidths=[18 * mm, 38 * mm, 35 * mm, None])
            region_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), RL_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), RL_WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, RL_MGRAY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [RL_WHITE, RL_ALTROW]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            story.append(region_tbl)
    else:
        story.append(Paragraph("Visual forensic analysis was not completed for this document.", body_sty))
    story.append(Spacer(1, 5 * mm))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════════════════════
    # 7. ANOMALY ANALYSIS
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("Anomaly Analysis")
    if anomaly.get("status") == "completed":
        anom_rows = [
            ("Total Anomalies Detected", str(anomaly.get("total_anomalies", 0))),
            ("Overall Anomaly Score",    f"{anomaly.get('anomaly_score', 0) or 0:.1f}"),
            ("Highest Severity",         str(anomaly.get("severity_level", "—")).capitalize()),
        ]
        story.append(_kv_table(anom_rows))

        # Severity distribution
        dist = anomaly.get("severity_distribution") or {}
        if any(dist.values()):
            story.append(Spacer(1, 3 * mm))
            story.append(Paragraph("Severity Distribution", heading2))
            dist_headers = [Paragraph(k.capitalize(), label_sty) for k in ["critical", "high", "medium", "low"]]
            dist_values  = [Paragraph(str(dist.get(k, 0)), body_sty) for k in ["critical", "high", "medium", "low"]]
            dist_tbl = Table([dist_headers, dist_values],
                             colWidths=[(W - 2 * margin) / 4] * 4)
            dist_tbl.setStyle(TableStyle([
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 0), (-1, 0), RL_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), RL_WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, RL_MGRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [RL_ALTROW]),
            ]))
            story.append(dist_tbl)

        # Individual findings
        findings = anomaly.get("findings") or []
        if findings:
            story.append(Spacer(1, 3 * mm))
            story.append(Paragraph("Individual Findings", heading2))
            find_headers = [
                Paragraph("Type", label_sty),
                Paragraph("Severity", label_sty),
                Paragraph("Explanation", label_sty),
            ]
            find_data = [find_headers]
            sev_colors = {
                "critical": RL_RED, "high": colors.HexColor("#FB923C"),
                "medium": RL_AMBER, "low": RL_GREEN,
            }
            for f in findings:
                sev = f.get("severity", "low")
                find_data.append([
                    Paragraph(f.get("type", "—")[:40], body_sty),
                    Paragraph(sev.capitalize(), _sty(f"sev_{sev}", fontSize=8,
                              fontName="Helvetica-Bold",
                              textColor=sev_colors.get(sev, RL_MGRAY))),
                    Paragraph(f.get("explanation", "—")[:200], body_sty),
                ])
            find_tbl = Table(find_data, colWidths=[48 * mm, 22 * mm, None])
            find_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), RL_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), RL_WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, RL_MGRAY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [RL_WHITE, RL_ALTROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(find_tbl)
    else:
        story.append(Paragraph("Anomaly analysis was not completed for this document.", body_sty))
    story.append(Spacer(1, 5 * mm))

    story.append(PageBreak())

    # ════════════════════════════════════════════════════════════════════════
    # 8. AUTHENTICITY ASSESSMENT
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("Authenticity Assessment")
    if auth_sec.get("status") == "completed":
        story.append(Spacer(1, 2 * mm))
        # Score contributions
        story.append(Paragraph("Evidence Contribution Scores", heading2))
        for label, key in [
            ("OCR Analysis",           "ocr_contribution"),
            ("Metadata Analysis",      "metadata_contribution"),
            ("Visual Forensics",       "forensic_contribution"),
            ("Anomaly Detection",      "anomaly_contribution"),
        ]:
            val = auth_sec.get(key)
            story.append(_score_bar(val, label))
            story.append(Spacer(1, 1.5 * mm))

        # Deductions table
        deductions = auth_sec.get("deductions") or []
        if deductions:
            story.append(Spacer(1, 3 * mm))
            story.append(Paragraph("Score Deductions", heading2))
            ded_headers = [
                Paragraph("Source", label_sty),
                Paragraph("Severity", label_sty),
                Paragraph("Reason", label_sty),
                Paragraph("Impact", label_sty),
            ]
            ded_data = [ded_headers]
            for d in deductions:
                ded_data.append([
                    Paragraph(str(d.get("evidence_source", "—"))[:30], body_sty),
                    Paragraph(str(d.get("severity", "—")).capitalize(), body_sty),
                    Paragraph(str(d.get("reason", "—"))[:120], body_sty),
                    Paragraph(f"-{d.get('impact_on_score', 0):.1f}", body_sty),
                ])
            ded_tbl = Table(ded_data, colWidths=[38 * mm, 22 * mm, None, 18 * mm])
            ded_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), RL_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), RL_WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, RL_MGRAY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [RL_WHITE, RL_ALTROW]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("ALIGN", (-1, 0), (-1, -1), "CENTER"),
            ]))
            story.append(ded_tbl)
    else:
        story.append(Paragraph("Authenticity scoring was not completed for this document.", body_sty))
    story.append(Spacer(1, 5 * mm))

    # ════════════════════════════════════════════════════════════════════════
    # 9. FINAL CONCLUSION
    # ════════════════════════════════════════════════════════════════════════
    story += _section_title("Final Conclusion")
    conc_bg = colors.HexColor({
        "green": "#F0FDF4", "amber": "#FFFBEB", "red": "#FEF2F2",
    }.get(conclusion.get("risk_color", "amber"), "#FFFBEB"))
    conc_border = colors.HexColor(risk_color_hex)

    conc_text_sty = _sty("ConcText", fontSize=10, fontName="Helvetica",
                          textColor=RL_NAVY, leading=15)
    conc_data = [[Paragraph(conclusion.get("text", ""), conc_text_sty)]]
    conc_tbl = Table(conc_data, colWidths=[W - 2 * margin])
    conc_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), conc_bg),
        ("BOX", (0, 0), (-1, -1), 2, conc_border),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(conc_tbl)
    story.append(Spacer(1, 5 * mm))

    # ════════════════════════════════════════════════════════════════════════
    # 10. ANALYSIS TIMELINE
    # ════════════════════════════════════════════════════════════════════════
    if timeline:
        story += _section_title("Analysis Timeline")
        tl_headers = [Paragraph("Event", label_sty), Paragraph("Timestamp (UTC)", label_sty)]
        tl_data = [tl_headers]
        for event in timeline:
            ts = str(event.get("timestamp", ""))[:19].replace("T", " ")
            tl_data.append([
                Paragraph(event.get("event", "—"), body_sty),
                Paragraph(ts, body_sty),
            ])
        tl_tbl = Table(tl_data, colWidths=[None, 55 * mm])
        tl_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), RL_NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), RL_WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, RL_MGRAY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [RL_WHITE, RL_ALTROW]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(tl_tbl)

    # ── build PDF ─────────────────────────────────────────────────────────
    doc.build(story)
    pdf_bytes = buf.getvalue()
    buf.close()
    logger.info("PDF generated: %d bytes", len(pdf_bytes))
    return pdf_bytes
