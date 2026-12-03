from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

FEATURE_NAMES = [
    "floodplain_overlap_pct",
    "mean_elevation_m",
    "annual_rainfall_mm",
    "forest_overlap_pct",
    "mean_ndvi",
    "water_overlap_pct",
    "min_dist_water_m",
    "slope_deg",
    "biodiversity_overlap_pct",
    "settlement_overlap_pct",
]

FEATURE_LABELS = {
    "floodplain_overlap_pct": "Floodplain Overlap (%)",
    "mean_elevation_m": "Mean Elevation (m)",
    "annual_rainfall_mm": "Annual Rainfall (mm)",
    "forest_overlap_pct": "Forest Corridor Overlap (%)",
    "mean_ndvi": "Mean Vegetation Index (NDVI)",
    "water_overlap_pct": "Water-Body Corridor Overlap (%)",
    "min_dist_water_m": "Min Distance to Water Body (m)",
    "slope_deg": "Terrain Slope (deg)",
    "biodiversity_overlap_pct": "Protected/Habitat Overlap (%)",
    "settlement_overlap_pct": "Settlement Buffer Overlap (%)",
}


def _generate_training_data(n: int = 400) -> Tuple[pd.DataFrame, Dict[str, np.ndarray]]:
    rng = np.random.default_rng(101)
    df = pd.DataFrame({
        "floodplain_overlap_pct": rng.uniform(0, 60, n),
        "mean_elevation_m": rng.uniform(35, 420, n),
        "annual_rainfall_mm": rng.uniform(650, 2900, n),
        "forest_overlap_pct": rng.uniform(0, 65, n),
        "mean_ndvi": rng.uniform(0.12, 0.72, n),
        "water_overlap_pct": rng.uniform(0, 40, n),
        "min_dist_water_m": rng.uniform(10, 1200, n),
        "slope_deg": rng.uniform(1.0, 28.0, n),
        "biodiversity_overlap_pct": rng.uniform(0, 50, n),
        "settlement_overlap_pct": rng.uniform(0, 45, n),
    })

    noise = lambda scale: rng.normal(0, scale, n)
    targets = {
        "flood_risk": np.clip(
            18.0
            + 0.85 * df["floodplain_overlap_pct"]
            + 0.015 * (df["annual_rainfall_mm"] - 700)
            - 0.06 * df["mean_elevation_m"]
            + 0.35 * df["water_overlap_pct"]
            + noise(3.0),
            5, 97,
        ),
        "vegetation_loss_risk": np.clip(
            12.0
            + 0.95 * df["forest_overlap_pct"]
            + 38.0 * df["mean_ndvi"]
            + 0.25 * df["biodiversity_overlap_pct"]
            + noise(2.8),
            5, 97,
        ),
        "water_body_impact_risk": np.clip(
            15.0
            + 1.35 * df["water_overlap_pct"]
            + 38.0 * np.exp(-df["min_dist_water_m"] / 220.0)
            + 0.22 * df["floodplain_overlap_pct"]
            + noise(2.5),
            5, 97,
        ),
        "soil_erosion_risk": np.clip(
            10.0
            + 1.9 * df["slope_deg"]
            + 0.012 * (df["annual_rainfall_mm"] - 650)
            - 14.0 * df["mean_ndvi"]
            + 0.22 * df["forest_overlap_pct"]
            + noise(2.8),
            5, 97,
        ),
        "habitat_disturbance_risk": np.clip(
            14.0
            + 1.25 * df["biodiversity_overlap_pct"]
            + 0.45 * df["forest_overlap_pct"]
            + 0.25 * df["water_overlap_pct"]
            + noise(2.6),
            5, 97,
        ),
        "settlement_exposure_risk": np.clip(
            12.0
            + 1.45 * df["settlement_overlap_pct"]
            + 0.20 * df["floodplain_overlap_pct"]
            + noise(2.5),
            5, 97,
        ),
    }
    return df, targets


class MultiHazardRiskEngine:
    """
    Trains separate XGBoost & Random Forest risk models for the 6 EcoGuard AI
    hazard categories and explains every prediction via SHAP TreeExplainer.
    """

    def __init__(self) -> None:
        X, targets = _generate_training_data()
        self.models: Dict[str, Any] = {
            "flood_risk": XGBRegressor(n_estimators=90, max_depth=4, learning_rate=0.08, random_state=42),
            "vegetation_loss_risk": RandomForestRegressor(n_estimators=90, max_depth=7, random_state=42),
            "water_body_impact_risk": XGBRegressor(n_estimators=90, max_depth=4, learning_rate=0.08, random_state=42),
            "soil_erosion_risk": RandomForestRegressor(n_estimators=90, max_depth=7, random_state=42),
            "habitat_disturbance_risk": XGBRegressor(n_estimators=90, max_depth=4, learning_rate=0.08, random_state=42),
            "settlement_exposure_risk": RandomForestRegressor(n_estimators=90, max_depth=7, random_state=42),
        }
        self.explainers: Dict[str, shap.TreeExplainer] = {}
        for key, model in self.models.items():
            model.fit(X, targets[key])
            self.explainers[key] = shap.TreeExplainer(model)

    @staticmethod
    def _level(score: float) -> str:
        if score >= 62.0:
            return "High"
        if score >= 36.0:
            return "Medium"
        return "Low"

    def predict(
        self,
        geo_metrics: Dict[str, Any],
        baseline: Dict[str, Any],
        rainfall_mm: float = 1480.0,
        slope_deg: float = 9.4,
    ) -> Dict[str, Any]:
        spectral = baseline.get("spectral_indices", {})
        row = pd.DataFrame([{
            "floodplain_overlap_pct": float(geo_metrics.get("flood_overlap_pct", 0.0)),
            "mean_elevation_m": float(spectral.get("mean_elevation_m", 110.0)),
            "annual_rainfall_mm": float(rainfall_mm),
            "forest_overlap_pct": float(geo_metrics.get("forest_overlap_pct", 0.0)),
            "mean_ndvi": float(spectral.get("mean_ndvi", 0.35)),
            "water_overlap_pct": float(geo_metrics.get("water_overlap_pct", 0.0)),
            "min_dist_water_m": float(geo_metrics.get("min_distance_to_water_m", 300.0)),
            "slope_deg": float(slope_deg),
            "biodiversity_overlap_pct": float(geo_metrics.get("biodiversity_overlap_pct", 0.0)),
            "settlement_overlap_pct": float(geo_metrics.get("settlement_overlap_pct", 0.0)),
        }])

        meta_specs = [
            ("flood_risk", "Flood Risk", "XGBoost Regressor"),
            ("vegetation_loss_risk", "Vegetation Loss Risk", "Random Forest Regressor"),
            ("water_body_impact_risk", "Water-Body Impact Risk", "XGBoost Regressor"),
            ("soil_erosion_risk", "Soil Erosion Risk", "Random Forest Regressor"),
            ("habitat_disturbance_risk", "Habitat Disturbance Risk", "XGBoost Regressor"),
            ("settlement_exposure_risk", "Settlement Exposure Risk", "Random Forest Regressor"),
        ]

        categories: List[Dict[str, Any]] = []
        global_shap: Dict[str, float] = {f: 0.0 for f in FEATURE_NAMES}

        for key, label, model_name in meta_specs:
            model = self.models[key]
            score = float(np.clip(model.predict(row)[0], 5.0, 96.0))
            level = self._level(score)

            shap_vals = self.explainers[key].shap_values(row)
            sv = np.array(shap_vals).reshape(-1)

            contrib_list = []
            for idx, fname in enumerate(FEATURE_NAMES):
                val = float(row.iloc[0][fname])
                s_val = float(sv[idx])
                global_shap[fname] += abs(s_val)
                contrib_list.append({
                    "feature": fname,
                    "label": FEATURE_LABELS[fname],
                    "feature_value": round(val, 2),
                    "shap_value": round(s_val, 2),
                    "direction": "increases_risk" if s_val >= 0 else "reduces_risk",
                })
            contrib_list.sort(key=lambda c: abs(c["shap_value"]), reverse=True)

            reasons = self._build_reasons(key, level, row.iloc[0], geo_metrics, contrib_list[:3])

            categories.append({
                "key": key,
                "category": label,
                "level": level,
                "score": round(score, 1),
                "model_used": model_name,
                "prediction_type": (
                    "ML Model Prediction (Calibrated Demonstration Model)"
                    if baseline.get("is_demonstration_data", True)
                    else "ML Model Prediction"
                ),
                "reasons": reasons,
                "key_indicators": {
                    c["label"]: c["feature_value"] for c in contrib_list[:4]
                },
                "shap_contributions": contrib_list[:5],
            })

        avg_score = round(float(np.mean([c["score"] for c in categories])), 1)
        high_count = sum(1 for c in categories if c["level"] == "High")
        overall_level = "High" if (high_count >= 2 or avg_score >= 60) else ("Medium" if avg_score >= 36 else "Low")

        shap_summary = [
            {
                "feature": fname,
                "label": FEATURE_LABELS[fname],
                "mean_abs_shap": round(global_shap[fname] / len(meta_specs), 2),
                "observed_value": round(float(row.iloc[0][fname]), 2),
            }
            for fname in FEATURE_NAMES
        ]
        shap_summary.sort(key=lambda x: x["mean_abs_shap"], reverse=True)

        return {
            "overall_risk_level": overall_level,
            "overall_risk_score": avg_score,
            "high_risk_categories": high_count,
            "data_distinction_notice": (
                "Outputs separate ML model predictions (XGBoost/Random Forest) from GeoPandas/Rasterio "
                "data-derived spatial indicators. Calibrated on demonstration training data."
            ),
            "categories": categories,
            "global_shap_importance": shap_summary,
        }

    @staticmethod
    def _build_reasons(
        key: str,
        level: str,
        feat: pd.Series,
        geo: Dict[str, Any],
        top_shap: List[Dict[str, Any]],
    ) -> List[str]:
        reasons: List[str] = []
        if key == "flood_risk":
            reasons.append(
                f"Corridor overlaps {feat['floodplain_overlap_pct']:.1f}% of mapped floodplain zones "
                f"at mean elevation {feat['mean_elevation_m']:.1f} m."
            )
            reasons.append(f"Seasonal rainfall baseline ({feat['annual_rainfall_mm']:.0f} mm/yr) drives runoff accumulation.")
        elif key == "vegetation_loss_risk":
            reasons.append(
                f"Proposed alignment intersects {feat['forest_overlap_pct']:.1f}% of mapped forest cover "
                f"(mean NDVI {feat['mean_ndvi']:.2f})."
            )
            reasons.append("Clearing for roadbed & staging zones may fragment adjacent tree canopy.")
        elif key == "water_body_impact_risk":
            names = ", ".join(geo.get("intersecting_water_bodies", [])) or "mapped basin drainage"
            reasons.append(
                f"Minimum distance to water bodies is {feat['min_dist_water_m']:.1f} m "
                f"({feat['water_overlap_pct']:.1f}% corridor overlap; nearby: {names})."
            )
            reasons.append("Earthworks increase sediment runoff and turbidity risk without riparian buffers.")
        elif key == "soil_erosion_risk":
            reasons.append(
                f"Average corridor terrain slope of {feat['slope_deg']:.1f} deg combined with "
                f"{feat['annual_rainfall_mm']:.0f} mm annual rainfall elevates cut-and-fill erosion."
            )
        elif key == "habitat_disturbance_risk":
            zones = ", ".join(geo.get("intersecting_biodiversity_zones", [])) or "adjacent woodland corridors"
            reasons.append(
                f"Protected/wildlife corridor overlap is {feat['biodiversity_overlap_pct']:.1f}% "
                f"(affected zones: {zones})."
            )
        elif key == "settlement_exposure_risk":
            pop = geo.get("affected_population_estimate", 0)
            reasons.append(
                f"Settlement buffer overlap is {feat['settlement_overlap_pct']:.1f}% "
                f"(estimated {pop} residents within corridor buffer)."
            )

        top = top_shap[0]
        sign = "+" if top["shap_value"] >= 0 else ""
        reasons.append(
            f"SHAP primary driver: {top['label']} = {top['feature_value']} ({sign}{top['shap_value']} risk pts)."
        )
        return reasons


risk_engine = MultiHazardRiskEngine()
