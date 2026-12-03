from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.config import REPORTS_DIR


def generate_mvp_pdf(
    sim_data: Dict[str, Any],
    did_data: Dict[str, Any],
    harmonized_data: Dict[str, Any],
    mitigation_list: list,
) -> Path:
    """
    Page 4: Generates a clean, lean ReportLab PDF report containing explicit
    assumptions, 10-year Monte Carlo 90% uncertainty bands, DiD causal summary,
    climate scenario stress results, mitigations, and data limitations.
    """
    aln = sim_data["alignment"]
    clim = sim_data["climate_scenario"]
    trade = sim_data["tradeoff"]
    metrics = sim_data["metrics"]

    out_path = REPORTS_DIR / f"ecoguard_ai07_alignment_{aln['alignment_id']}_{clim['id']}.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=1.6 * cm,
        leftMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=colors.HexColor("#14532d"), fontSize=15, spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=colors.HexColor("#166534"), fontSize=11, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.0, leading=13, spaceAfter=4)
    warn = ParagraphStyle("Warn", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#92400e"), leading=12)

    story = []
    story.append(Paragraph("EcoGuard AI (AI 07) – Infrastructure Environmental Impact Report", h1))
    story.append(Paragraph(
        "<b>MANDATORY NOTICE — Synthetic / Illustrative Demonstration Data:</b> This report uses synthetic spatial layers, "
        "calibrated Monte Carlo projections, and illustrative consultant datasets. Outputs are <b>preliminary decision support</b> "
        "and do <b>not</b> constitute legal Environmental Impact Assessment (EIA) approvals.",
        warn,
    ))
    story.append(Spacer(1, 8))

    # 1. Alignment & Scenario Summary
    story.append(Paragraph("1. Corridor Alignment & Simulation Assumptions", h2))
    summary_rows = [
        ["Selected Alignment", aln["name"], "Corridor Length", f"{aln['length_km']} km"],
        ["Climate Scenario", f"{clim['label']} (Simulation Only)", "Uncertainty Multiplier", f"{sim_data['data_uncertainty_multiplier']}x (Data Freshness)"],
        ["Upfront + Mitigation Cost", f"${trade['total_upfront_musd']}M", "Projected 10-Yr Damage", f"${trade['projected_10yr_damage_musd']}M"],
        ["Net Lifecycle Cost", f"${trade['net_lifecycle_cost_musd']}M", "Affected Settlements", f"~{aln['affected_population']} residents"],
    ]
    t1 = Table(summary_rows, colWidths=[3.8 * cm, 5.4 * cm, 3.8 * cm, 4.4 * cm])
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#dcfce7")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#dcfce7")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
    ]))
    story.append(t1)

    # 2. 10-Year Coupled Projections & 90% Monte Carlo Intervals
    story.append(Paragraph("2. 10-Year Coupled Projections (90% Monte Carlo Confidence Bands)", h2))
    m_rows = [["Metric", "Unit", "Year-10 Mean", "90% CI Lower (p05)", "90% CI Upper (p95)"]]
    for _, m in metrics.items():
        m_rows.append([
            m["label"],
            m["unit"],
            str(m["year_10_mean"]),
            str(m["year_10_p05"]),
            str(m["year_10_p95"]),
        ])
    t2 = Table(m_rows, colWidths=[5.4 * cm, 2.2 * cm, 3.0 * cm, 3.4 * cm, 3.4 * cm])
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14532d")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
    ]))
    story.append(t2)

    # 3. Causal Impact vs. Association (DiD)
    story.append(Paragraph("3. Causal Impact vs. Association (Difference-in-Differences)", h2))
    gw_did = did_data["groundwater_did"]
    fl_did = did_data["flood_did"]
    story.append(Paragraph(
        f"• <b>Methodology:</b> {did_data['methodology']}<br/>"
        f"• <b>Groundwater Causal Effect (ATT):</b> {gw_did['causal_did_att_mm']} mm/yr (95% CI: {gw_did['ci95_low']} to {gw_did['ci95_high']} mm/yr) "
        f"vs. Naive Before/After: {gw_did['naive_before_after_mm']} mm/yr (Regional Drought Trend: {gw_did['regional_drought_trend_mm']} mm/yr).<br/>"
        f"• <b>Flood Risk Causal Effect (ATT):</b> +{fl_did['causal_did_att_pts']} pts (95% CI: {fl_did['ci95_low']} to {fl_did['ci95_high']} pts).",
        body,
    ))

    # 4. Rule-Linked Mitigations
    story.append(Paragraph("4. Mitigation Measures & Active Toggles", h2))
    for mit in mitigation_list:
        status = "ENABLED" if mit["enabled"] else "OFF (Recommended Option)"
        story.append(Paragraph(
            f"• <b>{mit['title']}</b> [{status} | CapEx: ${mit['cost_musd']}M] — Linked Risk: {mit['linked_risk']}. {mit['action']}",
            body,
        ))

    # 5. Data Freshness, Uncertainty & Limitations
    story.append(Paragraph("5. Explicit Assumptions, Data Freshness & Limitations", h2))
    story.append(Paragraph(
        f"• <b>Data Harmonizer Findings:</b> {harmonized_data['explanation']}<br/>"
        "• <b>Coupled Modeling Assumptions:</b> 400-run Monte Carlo trajectories assume linear-to-logistic 10-year construction & peri-urbanization ramps.<br/>"
        "• <b>Limitations:</b> Scenario simulations (Normal/Heavy/Extreme) represent hydrological stress tests, not deterministic weather forecasts. "
        "Subsurface hydrology, statutory biodiversity surveys, and field geotechnical checks are required before permitting.",
        body,
    ))

    doc.build(story)
    return out_path
