"""
ChurnIQ — Reports
=================
CSV and PDF report generators for the Reports page.

PDF uses ReportLab (already widely available) and produces a clean
business-style summary with KPIs, top drivers, and high-risk customer list.
"""

from __future__ import annotations

import io
from datetime import datetime

import pandas as pd

from config import APP_NAME, APP_TAGLINE


# ────────────────────────────────────────────────────────────────────────────
# CSV
# ────────────────────────────────────────────────────────────────────────────
def predictions_to_csv(df: pd.DataFrame) -> bytes:
    """Serialize a predictions dataframe to CSV bytes."""
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


# ────────────────────────────────────────────────────────────────────────────
# PDF
# ────────────────────────────────────────────────────────────────────────────
def build_pdf_report(
    kpis: dict,
    risk_counts: dict[str, int],
    top_drivers: pd.DataFrame | None,
    high_risk_sample: pd.DataFrame | None,
    model_name: str,
) -> bytes:
    """Build a clean PDF business report and return as bytes.

    We import reportlab lazily so the rest of the app still runs in
    environments where it's not yet installed.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,
                                        Table, TableStyle)
    except ImportError as exc:
        raise RuntimeError(
            "PDF export needs the 'reportlab' package. "
            "Add `reportlab` to requirements.txt."
        ) from exc

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title=f"{APP_NAME} — Report",
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"],
                        fontSize=22, textColor=colors.HexColor("#4F46E5"),
                        spaceAfter=4)
    sub = ParagraphStyle("Sub", parent=styles["Normal"],
                         fontSize=10, textColor=colors.HexColor("#6B7280"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"],
                        fontSize=14, textColor=colors.HexColor("#111827"),
                        spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("Body", parent=styles["Normal"],
                          fontSize=10, leading=14)

    story: list = []

    # Header
    story.append(Paragraph(f"{APP_NAME}", h1))
    story.append(Paragraph(f"{APP_TAGLINE}", sub))
    story.append(Paragraph(
        f"Report generated {datetime.now().strftime('%B %d, %Y at %H:%M')}", sub
    ))
    story.append(Spacer(1, 10))

    # Executive summary
    story.append(Paragraph("Executive Summary", h2))
    story.append(Paragraph(
        f"This report summarizes churn predictions for your customer "
        f"base using the <b>{model_name}</b> model. The model identified "
        f"<b>{risk_counts.get('High Risk', 0):,}</b> customers at high "
        f"risk of leaving and "
        f"<b>{risk_counts.get('Medium Risk', 0):,}</b> at medium risk.",
        body,
    ))
    story.append(Spacer(1, 6))

    # KPIs table
    kpi_rows = [["Metric", "Value"]]
    for k, v in kpis.items():
        kpi_rows.append([k, str(v)])
    t = Table(kpi_rows, colWidths=[80 * mm, 80 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F3F8")),
        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.HexColor("#111827")),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#FAFAFA")]),
        ("BOX",   (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
        ("GRID",  (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)

    # Risk breakdown
    story.append(Paragraph("Customer Risk Breakdown", h2))
    risk_rows = [["Risk Band", "Customers"]]
    for band in ("High Risk", "Medium Risk", "Low Risk"):
        risk_rows.append([band, f"{risk_counts.get(band, 0):,}"])
    t = Table(risk_rows, colWidths=[80 * mm, 80 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F3F8")),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 10),
        ("BOX",   (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
        ("GRID",  (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("TEXTCOLOR", (0, 1), (0, 1), colors.HexColor("#EF4444")),
        ("TEXTCOLOR", (0, 2), (0, 2), colors.HexColor("#F59E0B")),
        ("TEXTCOLOR", (0, 3), (0, 3), colors.HexColor("#10B981")),
    ]))
    story.append(t)

    # Top drivers
    if top_drivers is not None and len(top_drivers) > 0:
        story.append(Paragraph("Top Factors Driving Churn", h2))
        story.append(Paragraph(
            "These are the customer attributes that most strongly "
            "influenced churn predictions across your base:",
            body,
        ))
        drv_rows = [["Factor", "Average Impact"]]
        for _, r in top_drivers.head(8).iterrows():
            drv_rows.append([str(r["feature"]), f"{r['importance']:.3f}"])
        t = Table(drv_rows, colWidths=[110 * mm, 50 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F3F8")),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, -1), 9),
            ("BOX",   (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
            ("GRID",  (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(t)

    # High-risk sample
    if high_risk_sample is not None and len(high_risk_sample) > 0:
        story.append(Paragraph(
            f"Top {min(10, len(high_risk_sample))} High-Risk Customers", h2
        ))
        cols = [c for c in high_risk_sample.columns][:5]
        rows = [cols] + [[str(v)[:30] for v in row]
                         for row in high_risk_sample[cols].head(10).values.tolist()]
        t = Table(rows, colWidths=[35 * mm] * len(cols))
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F3F8")),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, -1), 8),
            ("BOX",   (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
            ("GRID",  (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t)

    # Footer
    story.append(Spacer(1, 16))
    story.append(Paragraph(
        f"<i>Generated by {APP_NAME} — {APP_TAGLINE}</i>", sub
    ))

    doc.build(story)
    return buf.getvalue()


# ────────────────────────────────────────────────────────────────────────────
# PER-CUSTOMER ONE-PAGE PDF
# ────────────────────────────────────────────────────────────────────────────
def build_customer_pdf(
    customer_id: str,
    churn_probability: float,
    risk_band: str,
    confidence_score: float,
    expected_lifetime: str,
    top_drivers: pd.DataFrame,
    recommendations: list[dict],
    model_name: str,
) -> bytes:
    """One-page PDF for a single customer — designed to be forwarded to an
    account manager. Contains: risk score, confidence, top reasons,
    recommended next actions.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,
                                        Table, TableStyle)
    except ImportError as exc:
        raise RuntimeError(
            "PDF export needs the 'reportlab' package. "
            "Add `reportlab` to requirements.txt."
        ) from exc

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=14 * mm, bottomMargin=14 * mm,
        title=f"{APP_NAME} — Customer {customer_id}",
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"],
                        fontSize=20, textColor=colors.HexColor("#4F46E5"),
                        spaceAfter=2)
    sub = ParagraphStyle("Sub", parent=styles["Normal"],
                         fontSize=9, textColor=colors.HexColor("#6B7280"),
                         spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"],
                        fontSize=12, textColor=colors.HexColor("#111827"),
                        spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("Body", parent=styles["Normal"],
                          fontSize=10, leading=13)
    bullet = ParagraphStyle("Bullet", parent=body,
                             leftIndent=14, bulletIndent=4,
                             spaceAfter=4)

    band_color = {
        "High Risk":   colors.HexColor("#EF4444"),
        "Medium Risk": colors.HexColor("#F59E0B"),
        "Low Risk":    colors.HexColor("#10B981"),
    }.get(risk_band, colors.HexColor("#6B7280"))

    story: list = []

    # Header
    story.append(Paragraph(f"Customer Risk Brief — {customer_id}", h1))
    story.append(Paragraph(
        f"Generated by {APP_NAME} on "
        f"{datetime.now().strftime('%B %d, %Y at %H:%M')} "
        f"using the {model_name} model.", sub,
    ))

    # Headline card with the three KPIs
    kpi = [
        ["Churn probability", f"{churn_probability*100:.1f}%"],
        ["Risk classification", risk_band],
        ["Prediction confidence", f"{confidence_score:.0f}/100"],
        ["Expected lifetime", expected_lifetime],
    ]
    t = Table(kpi, colWidths=[60 * mm, 100 * mm])
    t.setStyle(TableStyle([
        ("FONTSIZE",  (0, 0), (-1, -1), 11),
        ("FONTNAME",  (0, 0), (0, -1), "Helvetica-Bold"),
        ("TEXTCOLOR", (1, 1), (1, 1), band_color),
        ("FONTNAME",  (1, 1), (1, 1), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1),
         [colors.HexColor("#FAFAFA"), colors.white]),
        ("BOX",   (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
        ("GRID",  (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)

    # Why this customer is at risk
    story.append(Paragraph("Top factors influencing this prediction", h2))
    if top_drivers is None or len(top_drivers) == 0:
        story.append(Paragraph(
            "Explanations are not yet available for this customer.", body
        ))
    else:
        drv_rows = [["Factor", "Direction", "Impact"]]
        for _, r in top_drivers.head(6).iterrows():
            direction = "Increases risk" if r["impact"] > 0 \
                        else "Supports retention"
            drv_rows.append([
                str(r["feature"]),
                direction,
                f"{r['impact']:+.3f}",
            ])
        t = Table(drv_rows, colWidths=[80 * mm, 50 * mm, 30 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F3F8")),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, -1), 9),
            ("BOX",   (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
            ("GRID",  (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(t)

    # Recommended actions
    story.append(Paragraph("Recommended retention actions", h2))
    if not recommendations:
        story.append(Paragraph("No specific recommendations.", body))
    else:
        for r in recommendations[:5]:
            story.append(Paragraph(
                f"<b>{r['title']}</b> — {r['body']}",
                bullet, bulletText="•",
            ))

    # Footer
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        f"<i>This brief is generated automatically by {APP_NAME}. "
        f"For internal use by retention teams.</i>", sub
    ))

    doc.build(story)
    return buf.getvalue()
