from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from app.ai_ml.harmonizer import build_harmonized_evidence
from app.geospatial.gis_engine import compute_alignment_spatial_metrics

CLIMATE_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "normal": {
        "id": "normal",
        "label": "Normal Rainfall Scenario (Baseline Monsoon)",
        "rainfall_multiplier": 1.0,
        "temp_offset_c": 0.0,
        "recharge_factor": 1.0,
        "description": "Historical seasonal rainfall baseline (~1,250 mm/yr).",
    },
    "heavy": {
        "id": "heavy",
        "label": "Heavy Rainfall Scenario (+40% Storm Intensity)",
        "rainfall_multiplier": 1.4,
        "temp_offset_c": 0.25,
        "recharge_factor": 1.06,
        "description": "Intensified monsoon storms increasing peak surface runoff and drainage stress.",
    },
    "extreme": {
        "id": "extreme",
        "label": "Extreme Rainfall Scenario (+85% Cloudburst Event)",
        "rainfall_multiplier": 1.85,
        "temp_offset_c": 0.55,
        "recharge_factor": 0.92,  # flash runoff reduces effective infiltration
        "description": "Severe extreme precipitation causing flash-flooding, soil saturation, and low infiltration capture.",
    },
}

MITIGATION_SPECS = {
    "permeable_shoulders": {
        "label": "Permeable Shoulders & Recharge Wells",
        "cost_musd": 5.5,
        "linked_risk": "Groundwater Recharge & Flash Runoff",
        "detail": "Porous asphalt shoulders + roadside recharge shafts spaced every 250 m along aquifer zones.",
    },
    "drainage_viaducts": {
        "label": "Elevated Drainage Viaducts & Wildlife Culverts",
        "cost_musd": 11.0,
        "linked_risk": "Flooding/Drainage & Habitat Fragmentation",
        "detail": "Pier-supported viaduct spans over primary drainage channels + 4m vegetated fauna underpasses.",
    },
    "green_buffers": {
        "label": "Multi-Tier Native Green Buffers",
        "cost_musd": 4.2,
        "linked_risk": "Urban Heat & Vegetation/Land-Use Loss",
        "detail": "30 m native tree-shrub shelterbelts + 2.5:1 compensatory plantation reducing radiant road heat.",
    },
}


def run_coupled_projection(
    alignment_id: str,
    climate_scenario: str,
    mitigations: Dict[str, bool],
    n_sim: int = 400,
    seed_offset: int = 0,
) -> Dict[str, Any]:
    """
    Runs a 10-year coupled environmental impact simulation with 90% Monte Carlo
    uncertainty bands ([p05, p95]) for all 5 required metrics, dynamically coupled
    to Shapely spatial overlaps, mitigation toggles, climate scenario, and data
    freshness uncertainty multiplier.
    """
    spatial = compute_alignment_spatial_metrics(alignment_id)
    clim = CLIMATE_SCENARIOS.get(climate_scenario, CLIMATE_SCENARIOS["normal"])
    harmonized = build_harmonized_evidence()
    unc_mult = harmonized["overall_uncertainty_multiplier"]

    perm = bool(mitigations.get("permeable_shoulders", False))
    viad = bool(mitigations.get("drainage_viaducts", False))
    green = bool(mitigations.get("green_buffers", False))

    gw_ov = spatial["groundwater_overlap_pct"] / 100.0
    dr_ov = spatial["drainage_overlap_pct"] / 100.0
    vg_ov = spatial["vegetation_overlap_pct"] / 100.0
    st_ov = spatial["settlement_overlap_pct"] / 100.0
    ag_ov = spatial["agriculture_overlap_pct"] / 100.0

    # Seed deterministically by alignment + scenario + mitigations for reproducible UI
    seed = abs(hash((alignment_id, climate_scenario, perm, viad, green, seed_offset))) % (2**31)
    rng = np.random.default_rng(seed)

    years = np.arange(1, 11)
    # Parameter uncertainty draws (400 Monte Carlo runs)
    k_gw = rng.normal(1.0, 0.11 * unc_mult, n_sim)[:, None]
    k_temp = rng.normal(1.0, 0.13 * unc_mult, n_sim)[:, None]
    k_flood = rng.normal(1.0, 0.12 * unc_mult, n_sim)[:, None]
    k_bio = rng.normal(1.0, 0.10 * unc_mult, n_sim)[:, None]
    k_veg = rng.normal(1.0, 0.09 * unc_mult, n_sim)[:, None]

    # Coupled temporal ramps over 10 years (construction years 1-3, secondary urbanization years 4-10)
    ramp = np.minimum(1.0, years / 3.0) * 0.72 + (years / 10.0) * 0.28
    ramp_2d = ramp[None, :]

    # 1. Groundwater Recharge (mm/yr; regional baseline ~310 mm/yr, drops with impervious aquifer overlap)
    gw_loss_base = (82.0 * gw_ov + 28.0 * vg_ov) * (0.48 if perm else 1.0)
    gw_series = (
        310.0 * clim["recharge_factor"]
        - k_gw * gw_loss_base * ramp_2d
        + (18.0 * ramp_2d if perm else 0.0)
        + rng.normal(0, 6.5 * unc_mult, (n_sim, 10))
    )
    gw_series = np.clip(gw_series, 95.0, 390.0)

    # 2. Urban Temperature / Heat Island Delta (deg C; coupled to vegetation loss & settlement exposure)
    veg_loss_ha_base = (14.0 + 95.0 * vg_ov + 42.0 * ag_ov) * (0.58 if green else 1.0)
    veg_series = np.clip(
        k_veg * veg_loss_ha_base * (0.85 + 0.15 * (years[None, :] / 10.0))
        + rng.normal(0, 2.8 * unc_mult, (n_sim, 10)),
        4.0,
        140.0,
    )

    temp_base = (0.45 + 1.45 * st_ov + 0.011 * veg_loss_ha_base + clim["temp_offset_c"]) * (0.62 if green else 1.0)
    temp_series = np.clip(
        k_temp * temp_base * ramp_2d + rng.normal(0, 0.14 * unc_mult, (n_sim, 10)),
        0.1,
        4.2,
    )

    # 3. Flooding / Drainage Risk (0-100 index; coupled to drainage overlap, gw loss, & rainfall)
    flood_base = (
        (18.0 + 78.0 * dr_ov + 26.0 * gw_ov + 0.12 * gw_loss_base)
        * clim["rainfall_multiplier"]
        * (0.54 if viad else 1.0)
        * (0.86 if perm else 1.0)
    )
    flood_series = np.clip(
        k_flood * flood_base * (0.78 + 0.22 * ramp_2d) + rng.normal(0, 3.8 * unc_mult, (n_sim, 10)),
        6.0,
        98.0,
    )

    # 4. Biodiversity / Habitat Fragmentation (0-100 index; coupled to vegetation & drainage barriers)
    bio_base = (
        (16.0 + 82.0 * vg_ov + 28.0 * dr_ov)
        * (0.66 if green else 1.0)
        * (0.74 if viad else 1.0)
    )
    bio_series = np.clip(
        k_bio * bio_base * (0.80 + 0.20 * ramp_2d) + rng.normal(0, 3.2 * unc_mult, (n_sim, 10)),
        5.0,
        97.0,
    )

    def summarize(arr: np.ndarray, label: str, unit: str, higher_is_worse: bool) -> Dict[str, Any]:
        yearly = []
        for idx, yr in enumerate(years):
            col = arr[:, idx]
            yearly.append({
                "year": f"Y{int(yr)}",
                "year_num": int(yr),
                "mean": round(float(np.mean(col)), 2),
                "p05": round(float(np.percentile(col, 5)), 2),
                "p95": round(float(np.percentile(col, 95)), 2),
            })
        yr10 = yearly[-1]
        return {
            "label": label,
            "unit": unit,
            "higher_is_worse": higher_is_worse,
            "year_10_mean": yr10["mean"],
            "year_10_p05": yr10["p05"],
            "year_10_p95": yr10["p95"],
            "series": yearly,
        }

    metrics = {
        "groundwater_recharge_mm": summarize(gw_series, "Groundwater Recharge", "mm/yr", False),
        "urban_temp_delta_c": summarize(temp_series, "Urban Temperature / Heat", "+°C", True),
        "flood_drainage_risk": summarize(flood_series, "Flooding / Drainage Risk", "0-100", True),
        "biodiversity_fragmentation": summarize(bio_series, "Biodiversity Fragmentation", "0-100", True),
        "vegetation_landuse_loss_ha": summarize(veg_series, "Vegetation / Land-Use Loss", "ha", True),
    }

    # Cost vs Environmental Damage Trade-off ($M over 10-year horizon)
    mitigation_capex = sum(
        spec["cost_musd"]
        for key, spec in MITIGATION_SPECS.items()
        if mitigations.get(key, False)
    )
    gw_deficit_mm = max(0.0, 310.0 - metrics["groundwater_recharge_mm"]["year_10_mean"])
    est_damage_musd = round(
        0.16 * gw_deficit_mm
        + 6.8 * metrics["urban_temp_delta_c"]["year_10_mean"]
        + 0.34 * metrics["flood_drainage_risk"]["year_10_mean"]
        + 0.22 * metrics["biodiversity_fragmentation"]["year_10_mean"]
        + 0.14 * metrics["vegetation_landuse_loss_ha"]["year_10_mean"],
        2,
    )
    upfront_cost = round(spatial["upfront_cost_musd"] + mitigation_capex, 2)
    net_lifecycle_cost = round(upfront_cost + est_damage_musd, 2)

    return {
        "alignment": spatial,
        "climate_scenario": clim,
        "mitigations_active": {
            "permeable_shoulders": perm,
            "drainage_viaducts": viad,
            "green_buffers": green,
        },
        "data_uncertainty_multiplier": unc_mult,
        "metrics": metrics,
        "tradeoff": {
            "base_construction_musd": spatial["upfront_cost_musd"],
            "mitigation_capex_musd": round(mitigation_capex, 2),
            "total_upfront_musd": upfront_cost,
            "projected_10yr_damage_musd": est_damage_musd,
            "net_lifecycle_cost_musd": net_lifecycle_cost,
        },
    }


def compare_all_alignments_tradeoffs(
    climate_scenario: str,
    mitigations: Dict[str, bool],
) -> List[Dict[str, Any]]:
    rows = []
    for aid in ("A", "B", "C"):
        sim = run_coupled_projection(aid, climate_scenario, mitigations, n_sim=250)
        rows.append({
            "alignment_id": aid,
            "name": sim["alignment"]["name"],
            "length_km": sim["alignment"]["length_km"],
            "total_upfront_musd": sim["tradeoff"]["total_upfront_musd"],
            "projected_10yr_damage_musd": sim["tradeoff"]["projected_10yr_damage_musd"],
            "net_lifecycle_cost_musd": sim["tradeoff"]["net_lifecycle_cost_musd"],
            "flood_risk_y10": sim["metrics"]["flood_drainage_risk"]["year_10_mean"],
            "gw_recharge_y10": sim["metrics"]["groundwater_recharge_mm"]["year_10_mean"],
            "temp_delta_y10": sim["metrics"]["urban_temp_delta_c"]["year_10_mean"],
            "bio_frag_y10": sim["metrics"]["biodiversity_fragmentation"]["year_10_mean"],
            "veg_loss_y10": sim["metrics"]["vegetation_landuse_loss_ha"]["year_10_mean"],
        })
    return rows


def _train_attribution_model():
    rng = np.random.default_rng(77)
    n = 350
    X = pd.DataFrame({
        "groundwater_overlap_pct": rng.uniform(5, 85, n),
        "drainage_overlap_pct": rng.uniform(5, 80, n),
        "vegetation_overlap_pct": rng.uniform(5, 85, n),
        "settlement_overlap_pct": rng.uniform(2, 60, n),
        "rainfall_multiplier": rng.uniform(0.9, 1.9, n),
        "mitigation_score": rng.uniform(0, 3, n),
    })
    y = (
        18.0
        + 0.34 * X["groundwater_overlap_pct"]
        + 0.38 * X["drainage_overlap_pct"]
        + 0.28 * X["vegetation_overlap_pct"]
        + 0.22 * X["settlement_overlap_pct"]
        + 14.5 * (X["rainfall_multiplier"] - 1.0)
        - 8.2 * X["mitigation_score"]
        + rng.normal(0, 2.2, n)
    )
    rf = RandomForestRegressor(n_estimators=70, max_depth=6, random_state=42)
    rf.fit(X, y)
    return rf, X.mean()


_ATTR_MODEL, _ATTR_BASELINE = _train_attribution_model()

ATTR_LABELS = {
    "groundwater_overlap_pct": "Aquifer Recharge Overlap (%)",
    "drainage_overlap_pct": "Drainage Channel Overlap (%)",
    "vegetation_overlap_pct": "Riparian/Forest Overlap (%)",
    "settlement_overlap_pct": "Settlement Proximity (%)",
    "rainfall_multiplier": "Climate Storm Multiplier",
    "mitigation_score": "Active Mitigation Interventions",
}


def compute_causal_did_and_attributions(
    alignment_id: str,
    climate_scenario: str,
    mitigations: Dict[str, bool],
) -> Dict[str, Any]:
    """
    Page 2: Causal Impact vs. Association (Difference-in-Differences).
    Compares historical corridor buffers (0-2 km) against matched control zones
    (5-10 km away with matched baseline rainfall & soil permeability) across
    Pre-construction (2017-2020) and Post-construction (2021-2025) periods.
    """
    spatial = compute_alignment_spatial_metrics(alignment_id)
    clim = CLIMATE_SCENARIOS.get(climate_scenario, CLIMATE_SCENARIOS["normal"])

    # Historical synthetic panel (2017-2025): regional drought hit BOTH corridor & control in 2022-2024
    rng = np.random.default_rng(2026 + ord(alignment_id))
    years = [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]

    # True causal highway impact scales with alignment ecological exposure & mitigations
    mit_factor = 1.0 - (
        (0.22 if mitigations.get("permeable_shoulders") else 0.0)
        + (0.20 if mitigations.get("drainage_viaducts") else 0.0)
        + (0.16 if mitigations.get("green_buffers") else 0.0)
    )
    true_gw_effect = -(
        (16.0 + 0.42 * spatial["groundwater_overlap_pct"] + 0.18 * spatial["vegetation_overlap_pct"])
        * mit_factor
    )
    true_flood_effect = +(
        (9.0 + 0.38 * spatial["drainage_overlap_pct"] + 0.15 * spatial["groundwater_overlap_pct"])
        * mit_factor
    )

    # Regional drought trend affects BOTH treated (0-2 km) and matched control (5-10 km) equally!
    drought_shock = {2017: 0, 2018: -4, 2019: -6, 2020: -10, 2021: -14, 2022: -28, 2023: -34, 2024: -26, 2025: -22}
    flood_macro = {2017: 0, 2018: 2, 2019: 3, 2020: 4, 2021: 6, 2022: 11, 2023: 14, 2024: 12, 2025: 10}

    panel_series = []
    treat_pre_gw, treat_post_gw = [], []
    ctrl_pre_gw, ctrl_post_gw = [], []
    treat_pre_fl, treat_post_fl = [], []
    ctrl_pre_fl, ctrl_post_fl = [], []

    for yr in years:
        is_post = yr >= 2021
        ramp = min(1.0, (yr - 2020) / 2.5) if is_post else 0.0

        ctrl_gw = 315.0 + drought_shock[yr] + float(rng.normal(0, 2.2))
        treat_gw = 313.0 + drought_shock[yr] + ramp * true_gw_effect + float(rng.normal(0, 2.4))

        ctrl_fl = 24.0 + flood_macro[yr] + float(rng.normal(0, 1.5))
        treat_fl = 25.0 + flood_macro[yr] + ramp * true_flood_effect + float(rng.normal(0, 1.6))

        panel_series.append({
            "year": str(yr),
            "period": "Post-Construction" if is_post else "Pre-Construction",
            "corridor_gw_mm": round(treat_gw, 1),
            "control_gw_mm": round(ctrl_gw, 1),
            "corridor_flood_idx": round(treat_fl, 1),
            "control_flood_idx": round(ctrl_fl, 1),
        })

        if is_post:
            treat_post_gw.append(treat_gw)
            ctrl_post_gw.append(ctrl_gw)
            treat_post_fl.append(treat_fl)
            ctrl_post_fl.append(ctrl_fl)
        else:
            treat_pre_gw.append(treat_gw)
            ctrl_pre_gw.append(ctrl_gw)
            treat_pre_fl.append(treat_fl)
            ctrl_pre_fl.append(ctrl_fl)

    naive_gw_diff = float(np.mean(treat_post_gw) - np.mean(treat_pre_gw))
    macro_gw_trend = float(np.mean(ctrl_post_gw) - np.mean(ctrl_pre_gw))
    did_gw_att = naive_gw_diff - macro_gw_trend
    se_gw = float(np.sqrt(np.var(treat_post_gw) / len(treat_post_gw) + np.var(ctrl_post_gw) / len(ctrl_post_gw) + 2.5))

    naive_fl_diff = float(np.mean(treat_post_fl) - np.mean(treat_pre_fl))
    macro_fl_trend = float(np.mean(ctrl_post_fl) - np.mean(ctrl_pre_fl))
    did_fl_att = naive_fl_diff - macro_fl_trend
    se_fl = float(np.sqrt(np.var(treat_post_fl) / len(treat_post_fl) + np.var(ctrl_post_fl) / len(ctrl_post_fl) + 1.4))

    # Scikit-learn directional feature attributions (marginal perturbation vs baseline mean)
    mit_count = float(sum(1 for k in ("permeable_shoulders", "drainage_viaducts", "green_buffers") if mitigations.get(k)))
    row = pd.DataFrame([{
        "groundwater_overlap_pct": spatial["groundwater_overlap_pct"],
        "drainage_overlap_pct": spatial["drainage_overlap_pct"],
        "vegetation_overlap_pct": spatial["vegetation_overlap_pct"],
        "settlement_overlap_pct": spatial["settlement_overlap_pct"],
        "rainfall_multiplier": clim["rainfall_multiplier"],
        "mitigation_score": mit_count,
    }])

    base_row = pd.DataFrame([_ATTR_BASELINE.to_dict()])
    base_pred = float(_ATTR_MODEL.predict(base_row)[0])
    full_pred = float(_ATTR_MODEL.predict(row)[0])

    attributions = []
    raw_contribs = []
    for col in row.columns:
        perturbed = base_row.copy()
        perturbed[col] = row[col].values[0]
        delta = float(_ATTR_MODEL.predict(perturbed)[0]) - base_pred
        raw_contribs.append((col, delta))

    # Normalize deltas cleanly so they sum to (full_pred - base_pred)
    sum_raw = sum(d for _, d in raw_contribs)
    target_diff = full_pred - base_pred
    scale = (target_diff / sum_raw) if abs(sum_raw) > 1e-6 else 1.0

    for col, delta in raw_contribs:
        adj_delta = round(delta * scale, 2)
        attributions.append({
            "feature": col,
            "label": ATTR_LABELS[col],
            "value": round(float(row[col].values[0]), 2),
            "attribution": adj_delta,
            "direction": "increases_impact" if adj_delta >= 0 else "mitigates_impact",
        })
    attributions.sort(key=lambda x: abs(x["attribution"]), reverse=True)

    return {
        "alignment_id": alignment_id,
        "alignment_name": spatial["name"],
        "methodology": "Difference-in-Differences (0-2 km Corridor Buffer vs. Matched 5-10 km Control Zones)",
        "panel_series": panel_series,
        "groundwater_did": {
            "naive_before_after_mm": round(naive_gw_diff, 1),
            "regional_drought_trend_mm": round(macro_gw_trend, 1),
            "causal_did_att_mm": round(did_gw_att, 1),
            "ci95_low": round(did_gw_att - 1.96 * se_gw, 1),
            "ci95_high": round(did_gw_att + 1.96 * se_gw, 1),
            "conjecture_avoided": (
                f"Naive before/after shows {round(naive_gw_diff, 1)} mm/yr drop, conflating road paving with a "
                f"{round(macro_gw_trend, 1)} mm/yr regional drought trend. DiD isolates the true road-caused recharge "
                f"reduction at {round(did_gw_att, 1)} mm/yr."
            ),
        },
        "flood_did": {
            "naive_before_after_pts": round(naive_fl_diff, 1),
            "regional_climate_trend_pts": round(macro_fl_trend, 1),
            "causal_did_att_pts": round(did_fl_att, 1),
            "ci95_low": round(did_fl_att - 1.96 * se_fl, 1),
            "ci95_high": round(did_fl_att + 1.96 * se_fl, 1),
        },
        "feature_attributions": {
            "baseline_score": round(base_pred, 1),
            "predicted_score": round(full_pred, 1),
            "items": attributions,
        },
    }


def get_rule_linked_mitigations(
    alignment_id: str,
    climate_scenario: str,
    mitigations: Dict[str, bool],
) -> List[Dict[str, Any]]:
    sim = run_coupled_projection(alignment_id, climate_scenario, mitigations, n_sim=150)
    m = sim["metrics"]
    return [
        {
            "key": "permeable_shoulders",
            "title": MITIGATION_SPECS["permeable_shoulders"]["label"],
            "enabled": bool(mitigations.get("permeable_shoulders", False)),
            "cost_musd": MITIGATION_SPECS["permeable_shoulders"]["cost_musd"],
            "linked_risk": "Groundwater Recharge & Flash Runoff",
            "current_metric": f"{m['groundwater_recharge_mm']['year_10_mean']} mm/yr (90% CI: {m['groundwater_recharge_mm']['year_10_p05']}–{m['groundwater_recharge_mm']['year_10_p95']})",
            "action": MITIGATION_SPECS["permeable_shoulders"]["detail"],
        },
        {
            "key": "drainage_viaducts",
            "title": MITIGATION_SPECS["drainage_viaducts"]["label"],
            "enabled": bool(mitigations.get("drainage_viaducts", False)),
            "cost_musd": MITIGATION_SPECS["drainage_viaducts"]["cost_musd"],
            "linked_risk": "Flooding/Drainage & Habitat Fragmentation",
            "current_metric": f"Flood {m['flood_drainage_risk']['year_10_mean']}/100 | Frag {m['biodiversity_fragmentation']['year_10_mean']}/100",
            "action": MITIGATION_SPECS["drainage_viaducts"]["detail"],
        },
        {
            "key": "green_buffers",
            "title": MITIGATION_SPECS["green_buffers"]["label"],
            "enabled": bool(mitigations.get("green_buffers", False)),
            "cost_musd": MITIGATION_SPECS["green_buffers"]["cost_musd"],
            "linked_risk": "Urban Heat & Vegetation/Land-Use Loss",
            "current_metric": f"+{m['urban_temp_delta_c']['year_10_mean']} °C | {m['vegetation_landuse_loss_ha']['year_10_mean']} ha loss",
            "action": MITIGATION_SPECS["green_buffers"]["detail"],
        },
    ]
