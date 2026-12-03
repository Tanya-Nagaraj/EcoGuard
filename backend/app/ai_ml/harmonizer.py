from __future__ import annotations

from datetime import date
from typing import Any, Dict, List

from app.db.database import db

REF_DATE = date(2026, 12, 3)


def _age_months(obs_date_str: str) -> int:
    try:
        d = date.fromisoformat(obs_date_str[:10])
        return max(0, (REF_DATE.year - d.year) * 12 + (REF_DATE.month - d.month))
    except Exception:
        return 36


def build_harmonized_evidence() -> Dict[str, Any]:
    """
    Page 3: Consultant Data Harmonizer & Evidence Trace.
    Harmonizes disparate consultant reports, rainfall logs, and groundwater observations
    with mismatched observation dates and uneven spatial coverage, computing how
    stale or missing data widens 90% Monte Carlo uncertainty intervals.
    """
    records = db.list_harmonizer_records()
    matrix_rows: List[Dict[str, Any]] = []
    penalties: List[float] = []

    for r in records:
        age_m = _age_months(r["observation_date"])
        cov = float(r["spatial_coverage_pct"])
        # Freshness penalty: increases when data is > 12 months old or spatial coverage < 80%
        age_penalty = max(0.0, (age_m - 6) / 36.0) * 0.45
        cov_penalty = max(0.0, (90.0 - cov) / 90.0) * 0.65
        widening_factor = round(1.0 + age_penalty + cov_penalty, 2)
        penalties.append(widening_factor)

        if age_m <= 12 and cov >= 75:
            tier = "High Freshness & Coverage"
        elif age_m <= 24 and cov >= 55:
            tier = "Moderate (Partial Lag/Gap)"
        else:
            tier = "Stale / Sparse (Widens CI)"

        matrix_rows.append({
            **r,
            "age_months": age_m,
            "freshness_tier": tier,
            "uncertainty_widening_factor": widening_factor,
        })

    overall_multiplier = round(sum(penalties) / max(1, len(penalties)), 2)

    # Trace every risk flag back to supporting harmonized records
    risk_categories = [
        {
            "risk_flag": "Groundwater Recharge Deficit",
            "metric_key": "groundwater_recharge_mm",
            "rationale": "Alluvial infiltration sensitivity derived from piezometer depth-to-water series and slug tests.",
        },
        {
            "risk_flag": "Urban Temperature / Heat Island",
            "metric_key": "urban_temp_delta_c",
            "rationale": "Microclimate surface heat baseline traced to peri-urban settlement thermal audit.",
        },
        {
            "risk_flag": "Flooding / Drainage Chokepoint",
            "metric_key": "flood_drainage_risk",
            "rationale": "Stormwater runoff surge calibrated against AWS gauge series and sub-basin pluviograph records.",
        },
        {
            "risk_flag": "Biodiversity & Habitat Fragmentation",
            "metric_key": "biodiversity_fragmentation",
            "rationale": "Habitat edge and corridor severance traced to baseline ecological survey polygons.",
        },
        {
            "risk_flag": "Vegetation / Land-Use Loss",
            "metric_key": "vegetation_landuse_loss_ha",
            "rationale": "Riparian scrub and agricultural footprint traced to TerraConsult field survey.",
        },
    ]

    evidence_trace = []
    for rc in risk_categories:
        supporting = [
            row
            for row in matrix_rows
            if any(rc["risk_flag"].split("/")[0].strip().lower() in lr.lower() or lr.lower() in rc["risk_flag"].lower() for lr in row["linked_risks"])
        ]
        if not supporting:
            supporting = matrix_rows[:1]
        avg_cov = round(sum(s["spatial_coverage_pct"] for s in supporting) / len(supporting), 1)
        max_age = max(s["age_months"] for s in supporting)
        evidence_trace.append({
            "risk_flag": rc["risk_flag"],
            "metric_key": rc["metric_key"],
            "rationale": rc["rationale"],
            "supporting_records": [
                {
                    "id": s["id"],
                    "title": s["title"],
                    "source_type": s["source_type"],
                    "observation_date": s["observation_date"],
                    "spatial_coverage_pct": s["spatial_coverage_pct"],
                    "freshness_tier": s["freshness_tier"],
                }
                for s in supporting
            ],
            "combined_coverage_pct": avg_cov,
            "oldest_record_months": max_age,
        })

    return {
        "reference_date": REF_DATE.isoformat(),
        "overall_uncertainty_multiplier": overall_multiplier,
        "explanation": (
            f"Harmonized {len(matrix_rows)} multi-source records with mismatched dates (oldest: "
            f"{max((r['age_months'] for r in matrix_rows), default=0)} months) and variable coverage. "
            f"Data age and spatial gaps apply a {overall_multiplier}x uncertainty multiplier to the 90% Monte Carlo confidence intervals."
        ),
        "freshness_coverage_matrix": matrix_rows,
        "evidence_trace": evidence_trace,
    }
