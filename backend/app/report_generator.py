"""ReportLab PDF generator for WebGuard assessment reports."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.analyzer import build_contextual_recommendations

# Brand palette
NAVY = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
CYAN = colors.HexColor("#0284C7")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
PASS_GREEN = colors.HexColor("#15803D")
PASS_BG = colors.HexColor("#DCFCE7")
MED_AMBER = colors.HexColor("#B45309")
MED_BG = colors.HexColor("#FEF3C7")
LOW_BLUE = colors.HexColor("#1D4ED8")
LOW_BG = colors.HexColor("#DBEAFE")


def _safe(value: Any) -> str:
    if value is None or value == "":
        return "—"
    return escape(str(value))


def _page_chrome(canvas, doc, assessment_id: int, target_url: str) -> None:
    canvas.saveState()
    width, height = A4
    # Subtle header line on pages 2+
    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, height - 16 * mm, width - 18 * mm, height - 16 * mm)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(NAVY)
        canvas.drawString(18 * mm, height - 13 * mm, "WebGuard Security Assessment Report")
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(width - 18 * mm, height - 13 * mm, f"Assessment #{assessment_id} | {target_url}")

    # Footer
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        18 * mm,
        9.5 * mm,
        "WebGuard | Student Local Lab Assessment Report (Observations are review items, not exploit proof)",
    )
    canvas.drawRightString(width - 18 * mm, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_assessment_pdf(assessment_detail: dict[str, Any], output_path: Path) -> Path:
    """Build a polished PDF report for a single WebGuard assessment."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "WGTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=colors.white,
        spaceAfter=3,
    )
    subtitle_style = ParagraphStyle(
        "WGSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=colors.HexColor("#BAE6FD"),
    )
    h2_style = ParagraphStyle(
        "WGH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "WGBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12.5,
        textColor=SLATE,
        spaceAfter=5,
    )
    cell_style = ParagraphStyle(
        "WGCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10.5,
        textColor=SLATE,
    )
    cell_bold = ParagraphStyle(
        "WGCellBold",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=NAVY,
    )
    disclaimer_style = ParagraphStyle(
        "WGDisclaimer",
        parent=body_style,
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#1E3A8A"),
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"WebGuard Report - Assessment #{assessment_detail['id']}",
        author="WebGuard",
    )

    usable_width = A4[0] - 36 * mm
    target = assessment_detail.get("target") or {}
    nmap = assessment_detail.get("nmap_result")
    whatweb = assessment_detail.get("whatweb_result")
    http = assessment_detail.get("http_result")
    wireshark_obs = assessment_detail.get("wireshark_observations") or []
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story: list[Any] = []

    # Header banner
    banner = Table(
        [
            [
                Paragraph("WebGuard", title_style),
                Paragraph(
                    f"<b>Assessment #{assessment_detail['id']}</b><br/>Generated: {generated_at}",
                    ParagraphStyle(
                        "BannerMeta",
                        parent=subtitle_style,
                        alignment=2,
                        textColor=colors.HexColor("#E2E8F0"),
                    ),
                ),
            ],
            [
                Paragraph("Web Security Assessment and Reporting Tool — Local Lab Report", subtitle_style),
                Paragraph(
                    f"Status: {escape(str(assessment_detail.get('status', 'in_progress')).replace('_', ' ').title())}",
                    ParagraphStyle(
                        "BannerStatus",
                        parent=subtitle_style,
                        alignment=2,
                        textColor=colors.HexColor("#7DD3FC"),
                    ),
                ),
            ],
        ],
        colWidths=[usable_width * 0.65, usable_width * 0.35],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
                ("TOPPADDING", (0, 1), (-1, 1), 0),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 11),
                ("LINEBELOW", (0, -1), (-1, -1), 2.5, CYAN),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 10))

    # Metadata summary grid
    score_display = f"{http['score']}/100" if http and http.get("score") is not None else "Pending"
    meta_rows = [
        [Paragraph("<b>Assessment Title</b>", cell_bold), Paragraph(_safe(assessment_detail.get("title")), cell_style),
         Paragraph("<b>Assessor</b>", cell_bold), Paragraph(_safe(assessment_detail.get("assessor_name")), cell_style)],
        [Paragraph("<b>Target Name</b>", cell_bold), Paragraph(_safe(target.get("name")), cell_style),
         Paragraph("<b>Header Hygiene Score</b>", cell_bold), Paragraph(f"<b>{escape(score_display)}</b>", cell_bold)],
        [Paragraph("<b>Local Target URL</b>", cell_bold), Paragraph(_safe(target.get("url")), cell_style),
         Paragraph("<b>Environment</b>", cell_bold), Paragraph(_safe(target.get("environment_note")), cell_style)],
        [Paragraph("<b>Recorded Modules</b>", cell_bold),
         Paragraph(
             f"Nmap: {_safe(assessment_detail.get('nmap_status'))} | "
             f"WhatWeb: {_safe(assessment_detail.get('whatweb_status'))} | "
             f"HTTP: {_safe(assessment_detail.get('http_status'))} | "
             f"Wireshark: {_safe(assessment_detail.get('wireshark_status'))}",
             cell_style,
         ),
         Paragraph("<b>Created At</b>", cell_bold), Paragraph(_safe(assessment_detail.get("created_at")), cell_style)],
    ]
    meta_table = Table(meta_rows, colWidths=[usable_width * 0.18, usable_width * 0.36, usable_width * 0.19, usable_width * 0.27])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # Disclaimer notice (PDF Section 10)
    notice = Table(
        [[
            Paragraph(
                "<b>Scope &amp; Evidence Note:</b> This assessment was conducted strictly against an approved local "
                "lab target (loopback address only). An open port, detected technology clue, or missing HTTP header "
                "is an <b>observation or review item</b>, not automatic proof of an exploitable vulnerability.",
                disclaimer_style,
            )
        ]],
        colWidths=[usable_width],
    )
    notice.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EFF6FF")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#93C5FD")),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(notice)

    if assessment_detail.get("overall_note"):
        story.append(Paragraph("Assessor Notes", h2_style))
        story.append(Paragraph(_safe(assessment_detail["overall_note"]), body_style))

    # Section 1: Nmap Network Analysis
    story.append(Paragraph("1. Network Analysis (Nmap)", h2_style))
    story.append(HRFlowable(width="100%", thickness=0.6, color=CYAN, spaceAfter=5))
    if nmap:
        story.append(Paragraph(f"<b>Source:</b> {_safe(nmap.get('source'))} &nbsp;|&nbsp; <b>Host:</b> {_safe(nmap.get('host_address'))} ({_safe(nmap.get('host_state'))})", body_style))
        story.append(Paragraph(_safe(nmap.get("summary")), body_style))
        ports = nmap.get("ports") or []
        if ports:
            rows = [[
                Paragraph("<b>Port</b>", cell_bold),
                Paragraph("<b>Proto</b>", cell_bold),
                Paragraph("<b>State</b>", cell_bold),
                Paragraph("<b>Service</b>", cell_bold),
                Paragraph("<b>Product / Version</b>", cell_bold),
            ]]
            for p in ports:
                pv = " ".join(x for x in [p.get("product"), p.get("version"), p.get("extrainfo")] if x)
                rows.append([
                    Paragraph(_safe(p.get("port")), cell_style),
                    Paragraph(_safe(p.get("protocol")), cell_style),
                    Paragraph(_safe(p.get("state")), cell_bold),
                    Paragraph(_safe(p.get("service")), cell_style),
                    Paragraph(_safe(pv), cell_style),
                ])
            tbl = Table(rows, colWidths=[usable_width * 0.12, usable_width * 0.11, usable_width * 0.13, usable_width * 0.18, usable_width * 0.46])
            tbl.setStyle(_standard_table_style())
            story.append(tbl)
    else:
        story.append(Paragraph("No Nmap evidence has been recorded for this assessment yet.", body_style))

    # Section 2: WhatWeb Website Analysis
    story.append(Paragraph("2. Website Analysis (WhatWeb)", h2_style))
    story.append(HRFlowable(width="100%", thickness=0.6, color=CYAN, spaceAfter=5))
    if whatweb:
        story.append(Paragraph(f"<b>Source:</b> {_safe(whatweb.get('source'))} &nbsp;|&nbsp; <b>HTTP Status:</b> {_safe(whatweb.get('http_status'))}", body_style))
        story.append(Paragraph(_safe(whatweb.get("summary")), body_style))
        techs = whatweb.get("technologies") or []
        if techs:
            rows = [[
                Paragraph("<b>Technology / Plugin</b>", cell_bold),
                Paragraph("<b>Category</b>", cell_bold),
                Paragraph("<b>Observed Details</b>", cell_bold),
            ]]
            for t in techs:
                rows.append([
                    Paragraph(_safe(t.get("name")), cell_bold),
                    Paragraph(_safe(t.get("category")), cell_style),
                    Paragraph(_safe(t.get("details")), cell_style),
                ])
            tbl = Table(rows, colWidths=[usable_width * 0.28, usable_width * 0.24, usable_width * 0.48])
            tbl.setStyle(_standard_table_style())
            story.append(tbl)
    else:
        story.append(Paragraph("No WhatWeb technology evidence has been recorded for this assessment yet.", body_style))

    # Section 3: Wireshark Traffic Analysis
    story.append(Paragraph("3. Traffic Analysis (Wireshark Observations)", h2_style))
    story.append(HRFlowable(width="100%", thickness=0.6, color=CYAN, spaceAfter=5))
    if wireshark_obs:
        rows = [[
            Paragraph("<b>Frame / Filter</b>", cell_bold),
            Paragraph("<b>Flow</b>", cell_bold),
            Paragraph("<b>Proto</b>", cell_bold),
            Paragraph("<b>Packet Summary &amp; Observation</b>", cell_bold),
        ]]
        for obs in wireshark_obs:
            frame_info = f"#{obs.get('frame_number') or '—'}<br/>{escape(str(obs.get('display_filter') or ''))}"
            src = f"{obs.get('source_ip', '')}:{obs.get('source_port') or ''}".rstrip(":")
            dst = f"{obs.get('destination_ip', '')}:{obs.get('destination_port') or ''}".rstrip(":")
            flow = f"{escape(src)} &rarr; {escape(dst)}"
            note_text = f"<b>{_safe(obs.get('packet_summary'))}</b><br/>{_safe(obs.get('observation'))}"
            if obs.get("wsl_note"):
                note_text += f"<br/><i>Note: {_safe(obs.get('wsl_note'))}</i>"
            rows.append([
                Paragraph(frame_info, cell_style),
                Paragraph(flow, cell_style),
                Paragraph(_safe(obs.get("protocol")), cell_bold),
                Paragraph(note_text, cell_style),
            ])
        tbl = Table(rows, colWidths=[usable_width * 0.16, usable_width * 0.22, usable_width * 0.09, usable_width * 0.53])
        tbl.setStyle(_standard_table_style())
        story.append(tbl)
    else:
        story.append(Paragraph("No Wireshark packet observations have been logged manually for this assessment.", body_style))

    # Section 4: HTTP Security Header Assessment
    story.append(Paragraph("4. HTTP Header Security Assessment", h2_style))
    story.append(HRFlowable(width="100%", thickness=0.6, color=CYAN, spaceAfter=5))
    if http:
        story.append(Paragraph(f"<b>Status Line:</b> {_safe(http.get('status_line'))} &nbsp;|&nbsp; <b>Source:</b> {_safe(http.get('source'))} &nbsp;|&nbsp; <b>Score:</b> {http.get('score', 0)}/100", body_style))
        findings = http.get("findings") or []
        if findings:
            rows = [[
                Paragraph("<b>Header</b>", cell_bold),
                Paragraph("<b>Severity</b>", cell_bold),
                Paragraph("<b>Actual Value</b>", cell_bold),
                Paragraph("<b>Recommendation</b>", cell_bold),
            ]]
            style_cmds = list(_standard_table_style().getCommands())
            for row_idx, f in enumerate(findings, start=1):
                sev = str(f.get("severity", "info")).lower()
                sev_label = "Pass" if sev == "pass" else sev.upper()
                rows.append([
                    Paragraph(_safe(f.get("header")), cell_bold),
                    Paragraph(escape(sev_label), cell_bold),
                    Paragraph(_safe(f.get("actual_value")), cell_style),
                    Paragraph(_safe(f.get("recommendation")), cell_style),
                ])
                if sev == "pass":
                    style_cmds.append(("BACKGROUND", (1, row_idx), (1, row_idx), PASS_BG))
                    style_cmds.append(("TEXTCOLOR", (1, row_idx), (1, row_idx), PASS_GREEN))
                elif sev == "medium":
                    style_cmds.append(("BACKGROUND", (1, row_idx), (1, row_idx), MED_BG))
                    style_cmds.append(("TEXTCOLOR", (1, row_idx), (1, row_idx), MED_AMBER))
                else:
                    style_cmds.append(("BACKGROUND", (1, row_idx), (1, row_idx), LOW_BG))
                    style_cmds.append(("TEXTCOLOR", (1, row_idx), (1, row_idx), LOW_BLUE))
            tbl = Table(rows, colWidths=[usable_width * 0.24, usable_width * 0.11, usable_width * 0.23, usable_width * 0.42])
            tbl.setStyle(TableStyle(style_cmds))
            story.append(tbl)
        raw_headers = http.get("headers") or {}
        if raw_headers:
            story.append(Spacer(1, 6))
            story.append(Paragraph("<b>Observed Raw HTTP Response Headers</b>", body_style))
            raw_rows = [[Paragraph("<b>Header Name</b>", cell_bold), Paragraph("<b>Value</b>", cell_bold)]]
            for k, v in raw_headers.items():
                raw_rows.append([Paragraph(_safe(k), cell_style), Paragraph(_safe(v), cell_style)])
            raw_tbl = Table(raw_rows, colWidths=[usable_width * 0.30, usable_width * 0.70])
            raw_tbl.setStyle(_standard_table_style())
            story.append(raw_tbl)
    else:
        story.append(Paragraph("No HTTP header inspection has been recorded for this assessment yet.", body_style))

    # Section 5: Consolidated Recommendations
    recs = build_contextual_recommendations(nmap, whatweb, http, wireshark_obs)
    story.append(Paragraph("5. Consolidated Recommendations", h2_style))
    story.append(HRFlowable(width="100%", thickness=0.6, color=CYAN, spaceAfter=5))
    if recs:
        rows = [[
            Paragraph("<b>Source</b>", cell_bold),
            Paragraph("<b>Priority</b>", cell_bold),
            Paragraph("<b>Observation</b>", cell_bold),
            Paragraph("<b>Suggested Improvement</b>", cell_bold),
        ]]
        for r in recs:
            rows.append([
                Paragraph(_safe(r["source"]), cell_style),
                Paragraph(_safe(r["priority"]), cell_bold),
                Paragraph(_safe(r["item"]), cell_style),
                Paragraph(_safe(r["recommendation"]), cell_style),
            ])
        tbl = Table(rows, colWidths=[usable_width * 0.13, usable_width * 0.11, usable_width * 0.31, usable_width * 0.45])
        tbl.setStyle(_standard_table_style())
        story.append(tbl)
    else:
        story.append(Paragraph("No improvement items flagged yet. Complete one or more assessment modules to populate recommendations.", body_style))

    doc.build(
        story,
        onFirstPage=lambda c, d: _page_chrome(c, d, assessment_detail["id"], str(target.get("url", ""))),
        onLaterPages=lambda c, d: _page_chrome(c, d, assessment_detail["id"], str(target.get("url", ""))),
    )
    return output_path


def _standard_table_style() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
            ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, BORDER),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
        ]
    )
