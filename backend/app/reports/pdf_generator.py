from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.config import REPORTS_DIR


def _render_route_chart(project: Dict[str, Any], analysis: Dict[str, Any]) -> io.BytesIO:
    coords = project.get("route_coordinates", [])
    fig, ax = plt.subplots(figsize=(6.2, 2.8), dpi=150)
    if len(coords) >= 2:
        lngs = [c[1] for c in coords]
        lats = [c[0] for c in coords]
        ax.plot(lngs, lats, color="#15803d", linewidth=3.0, marker="o", label="Proposed Route")
        ax.scatter(lngs[0], lats[0], color="#166534", s=60, zorder=5, label="Start")
        ax.scatter(lngs[-1], lats[-1], color="#dc2626", s=60, zorder=5, label="End")
    ax.set_title(f"Project Route Geometry: {project['name']}", fontsize=10, fontweight="bold", color="#14532d")
    ax.set_xlabel("Longitude", fontsize=8)
    ax.set_ylabel("Latitude", fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(fontsize=7, loc="best")
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="PNG")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_risk_and_shap_chart(risk_prediction: Dict[str, Any]) -> io.BytesIO:
    cats = risk_prediction.get("categories", [])
    shap_items = risk_prediction.get("global_shap_importance", [])[:6]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.9), dpi=150)

    # Risk scores bar chart
    names = [c["category"].replace(" Risk", "") for c in cats]
    scores = [c["score"] for c in cats]
    bar_colors = ["#dc2626" if c["level"] == "High" else ("#eab308" if c["level"] == "Medium" else "#16a34a") for c in cats]
    ax1.barh(names[::-1], scores[::-1], color=bar_colors[::-1])
    ax1.set_xlim(0, 100)
    ax1.set_title("Multi-Hazard Risk Scores", fontsize=9, fontweight="bold", color="#14532d")
    ax1.tick_params(axis="both", labelsize=7)

    # SHAP importance chart
    s_names = [s["label"][:22] for s in shap_items]
    s_vals = [s["mean_abs_shap"] for s in shap_items]
    ax2.barh(s_names[::-1], s_vals[::-1], color="#15803d")
    ax2.set_title("SHAP Feature Impact (|SHAP|)", fontsize=9, fontweight="bold", color="#14532d")
    ax2.tick_params(axis="both", labelsize=7)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="PNG")
    plt.close(fig)
    buf.seek(0)
    return buf


def generate_assessment_pdf(
    project: Dict[str, Any],
    analysis: Dict[str, Any],
    route_comparison: Optional[Dict[str, Any]] = None,
) -> Path:
    """
    Module 10: Generates a 15-section Explainable AI Environmental Assessment PDF report.
    """
    out_path = REPORTS_DIR / f"{project['id']}_environmental_assessment.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=1.6 * cm,
        leftMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("EcoH1", parent=styles["Heading1"], textColor=colors.HexColor("#14532d"), fontSize=16, spaceAfter=6)
    h2 = ParagraphStyle("EcoH2", parent=styles["Heading2"], textColor=colors.HexColor("#166534"), fontSize=11.5, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("EcoBody", parent=styles["Normal"], fontSize=9.2, leading=13, spaceAfter=4)
    note_style = ParagraphStyle("EcoNote", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#475569"), leading=11.5)

    story = []
    story.append(Paragraph("EcoGuard AI – Environmental Assessment & Decision-Support Report", h1))
    data_mode_label = (
        "DEMONSTRATION MODE (Sample Satellite & Synthetic Calibration Data)"
        if analysis.get("is_demonstration_data", True)
        else "LIVE SATELLITE METADATA + ML ASSESSMENT"
    )
    story.append(Paragraph(f"<b>Data Provenance Notice:</b> {data_mode_label}. This report supports environmental screening and does not replace legally required Environmental Impact Assessments (EIA) or expert field inspections.", note_style))
    story.append(Spacer(1, 8))

    # 1. Project Details
    story.append(Paragraph("1. Project Details", h2))
    proj_table_data = [
        ["Project Name", project.get("name", ""), "Infrastructure Type", project.get("infrastructure_type", "Highway")],
        ["Location", project.get("location_name", ""), "Route Length", f"{project.get('length_km', 0)} km"],
        ["Start Date", project.get("start_date", ""), "Expected Completion", project.get("expected_completion_date", "")],
        ["Overall Risk Rating", project.get("overall_risk", "Medium"), "Project ID", project.get("id", "")],
    ]
    t = Table(proj_table_data, colWidths=[3.4 * cm, 5.4 * cm, 3.6 * cm, 5.0 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#dcfce7")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#dcfce7")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(t)
    if project.get("description"):
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"<b>Description:</b> {project['description']}", body))

    # 2. Project Location and Route Map
    story.append(Paragraph("2. Project Location and Route Map", h2))
    route_img = _render_route_chart(project, analysis)
    story.append(RLImage(route_img, width=15.8 * cm, height=7.1 * cm))

    # 3. Satellite Imagery Sources and Observation Dates
    story.append(Paragraph("3. Satellite Imagery Sources and Observation Dates", h2))
    sat_sources = analysis.get("satellite_metadata", {}).get("sources", {})
    s2 = sat_sources.get("sentinel_2", {})
    s1 = sat_sources.get("sentinel_1", {})
    ls = sat_sources.get("landsat", {})
    story.append(Paragraph(
        f"• <b>Sentinel-2 MSI:</b> {s2.get('collection', 'COPERNICUS/S2_SR_HARMONIZED')} | Latest: {s2.get('latest_observation_date', 'N/A')} | Historical: {s2.get('historical_observation_date', 'N/A')}<br/>"
        f"• <b>Sentinel-1 SAR:</b> {s1.get('collection', 'COPERNICUS/S1_GRD')} | Latest: {s1.get('latest_observation_date', 'N/A')} (All-weather radar flood detection)<br/>"
        f"• <b>Landsat 8/9:</b> {ls.get('collection', 'LANDSAT/LC09/C02/T1_L2')} | Latest: {ls.get('latest_observation_date', 'N/A')}",
        body,
    ))

    # 4. Environmental Baseline Analysis & 5. Land-Cover Classification
    baseline = analysis.get("baseline", {})
    spec = baseline.get("spectral_indices", {})
    story.append(Paragraph("4. Environmental Baseline Analysis", h2))
    story.append(Paragraph(
        f"Analyzed Area: {baseline.get('total_analyzed_hectares', 0)} ha | Mean NDVI: {spec.get('mean_ndvi', 'N/A')} | "
        f"Mean NDWI: {spec.get('mean_ndwi', 'N/A')} | Elevation Range: {spec.get('min_elevation_m', 'N/A')} m to {spec.get('max_elevation_m', 'N/A')} m.",
        body,
    ))

    story.append(Paragraph("5. Land-Cover Classification (Scikit-learn Random Forest)", h2))
    lc_rows = [["Land-Cover Class", "Coverage (%)", "Estimated Area (ha)"]]
    for c in baseline.get("classes", []):
        lc_rows.append([c["name"], f"{c['percentage']}%", f"{c['area_hectares']} ha"])
    lc_table = Table(lc_rows, colWidths=[8.0 * cm, 4.5 * cm, 4.9 * cm])
    lc_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14532d")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
    ]))
    story.append(lc_table)

    # 6 to 11: Multi-Hazard Risk Categories + Habitat + Settlement
    risk = analysis.get("risk_prediction", {})
    cats = {c["key"]: c for c in risk.get("categories", [])}

    section_map = [
        ("6. Flood-Risk Assessment", "flood_risk"),
        ("7. Vegetation-Loss Assessment", "vegetation_loss_risk"),
        ("8. Water-Body Impact Assessment", "water_body_impact_risk"),
        ("9. Soil Erosion Assessment", "soil_erosion_risk"),
        ("10. Habitat and Biodiversity Assessment", "habitat_disturbance_risk"),
        ("11. Settlement Exposure", "settlement_exposure_risk"),
    ]
    for title, key in section_map:
        story.append(Paragraph(title, h2))
        c = cats.get(key)
        if c:
            reasons_txt = " ".join(c.get("reasons", []))
            story.append(Paragraph(
                f"<b>Risk Level:</b> {c['level']} ({c['score']}/100) | <b>Model:</b> {c['model_used']} ({c['prediction_type']})<br/>"
                f"<b>Assessment Rationale:</b> {reasons_txt}",
                body,
            ))

    bio = analysis.get("biodiversity", {})
    story.append(Paragraph(
        f"<b>Biodiversity Field Verification Notice:</b> {bio.get('expert_verification_notice', '')}",
        note_style,
    ))

    # 12. Alternative Route Comparison
    story.append(Paragraph("12. Alternative Route Comparison", h2))
    if route_comparison and route_comparison.get("routes"):
        rc_rows = [["Route Name", "Length (km)", "Env. Burden Score", "Risk Level"]]
        for r in route_comparison["routes"]:
            rc_rows.append([r["route_name"], f"{r['length_km']}", f"{r['environmental_risk_score']}/100", r["risk_level"]])
        rc_table = Table(rc_rows, colWidths=[6.4 * cm, 3.2 * cm, 4.4 * cm, 3.4 * cm])
        rc_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#166534")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 8.2),
        ]))
        story.append(rc_table)
        story.append(Spacer(1, 4))
        story.append(Paragraph(route_comparison.get("recommendation_explanation", ""), body))
    else:
        story.append(Paragraph("Single primary alignment analyzed; run Route Optimization to compare 2-3 alternatives.", body))

    # 13. Environmental Risk Summary & SHAP Explanation
    story.append(Paragraph("13. Environmental Risk Summary & SHAP Explainability", h2))
    risk_img = _render_risk_and_shap_chart(risk)
    story.append(RLImage(risk_img, width=17.0 * cm, height=7.0 * cm))

    # 14. AI-Generated Mitigation Recommendations
    story.append(Paragraph("14. AI-Generated Mitigation Recommendations", h2))
    for m in analysis.get("mitigations", []):
        story.append(Paragraph(
            f"• <b>[{m['priority']}] {m['title']}</b> (Linked to {m['linked_risk']} – {m['risk_level']}): {m['action']}",
            body,
        ))

    # 15. Data Limitations and Uncertainty
    story.append(Paragraph("15. Data Limitations and Uncertainty", h2))
    story.append(Paragraph(
        "1. Satellite spectral indices and demonstration GeoTIFF rasters reflect coarse corridor screening (10-30 m) and cannot detect sub-canopy species or underground hydrology.<br/>"
        "2. ML predictions (XGBoost, Random Forest) and SHAP attributions reflect calibrated patterns from available indicators and demonstration training data, NOT guaranteed field measurements.<br/>"
        "3. Climate stress simulations and sample IoT telemetry are decision-support aids; statutory EIA, geotechnical drilling, and ecological surveys remain mandatory.",
        body,
    ))

    doc.build(story)
    return out_path
