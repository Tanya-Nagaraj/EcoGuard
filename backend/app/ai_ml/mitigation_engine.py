from __future__ import annotations

import math
from typing import Any, Dict, List

from shapely.geometry import LineString


def assess_biodiversity(
    geo_metrics: Dict[str, Any],
    biodiversity_geojson: Dict[str, Any],
) -> Dict[str, Any]:
    """Module 8: Biodiversity and Wildlife Impact Assessment."""
    bio_overlap = float(geo_metrics.get("biodiversity_overlap_pct", 0.0))
    forest_overlap = float(geo_metrics.get("forest_overlap_pct", 0.0))
    dist_protected = float(geo_metrics.get("min_distance_to_protected_m", 500.0))
    intersecting = geo_metrics.get("intersecting_biodiversity_zones", [])

    if bio_overlap > 12 or dist_protected < 100:
        fragmentation_risk = "High"
    elif bio_overlap > 3 or forest_overlap > 18 or dist_protected < 400:
        fragmentation_risk = "Medium"
    else:
        fragmentation_risk = "Low"

    sensitive_findings = []
    for feat in biodiversity_geojson.get("features", []):
        props = feat.get("properties", {})
        name = props.get("name", "Sensitive Ecological Zone")
        is_intersected = name in intersecting
        sensitive_findings.append({
            "zone_name": name,
            "designation": props.get("designation", "Ecological Area"),
            "intersects_corridor": is_intersected,
            "ecological_concern": (
                "Direct highway corridor overlap may sever wildlife movement and edge-degrade interior habitat."
                if is_intersected
                else "Proximity to alignment warrants seasonal noise, light, and runoff buffering."
            ),
            "requires_expert_ecological_verification": True,
        })

    return {
        "fragmentation_risk": fragmentation_risk,
        "biodiversity_overlap_pct": bio_overlap,
        "min_distance_to_protected_m": dist_protected,
        "intersecting_zones": intersecting,
        "sensitive_locations": sensitive_findings,
        "expert_verification_notice": (
            "Expert ecological field verification (botanical survey, fauna movement transects, and statutory "
            "wildlife clearance) is mandatory before final right-of-way clearing."
        ),
        "geojson": biodiversity_geojson,
    }


def generate_mitigations(
    risk_prediction: Dict[str, Any],
    geo_metrics: Dict[str, Any],
    biodiversity: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Module 9: Modular Rule-Based Mitigation & Recommendation Engine.
    Every recommendation is directly connected to an identified environmental risk.
    """
    recommendations: List[Dict[str, Any]] = []
    cat_map = {c["key"]: c for c in risk_prediction.get("categories", [])}

    # 1. Vegetation Loss
    veg = cat_map.get("vegetation_loss_risk", {})
    if veg.get("level") in ("High", "Medium"):
        recommendations.append({
            "id": "mit-veg-01",
            "linked_risk": "Vegetation Loss Risk",
            "risk_level": veg.get("level"),
            "priority": "Immediate" if veg.get("level") == "High" else "Standard",
            "title": "Corridor Realignment & Native Compensatory Plantation",
            "action": (
                f"Evaluate northern/southern alignment shift to avoid {geo_metrics.get('forest_overlap_pct', 0)}% "
                "forest canopy overlap; establish 3:1 native-species compensatory afforestation and strip-clearing limits."
            ),
            "inspection_required": veg.get("level") == "High",
        })

    # 2. Water Body Impact
    water = cat_map.get("water_body_impact_risk", {})
    if water.get("level") in ("High", "Medium") or geo_metrics.get("min_distance_to_water_m", 999) < 300:
        recommendations.append({
            "id": "mit-water-02",
            "linked_risk": "Water-Body Impact Risk",
            "risk_level": water.get("level", "Medium"),
            "priority": "Immediate" if water.get("level") == "High" else "Standard",
            "title": "Riparian Buffer Zones & Siltation Traps",
            "action": (
                f"Enforce a minimum 150-250 m no-spoil buffer along {', '.join(geo_metrics.get('intersecting_water_bodies', [])) or 'adjacent rivers/lakes'}; "
                "install geotextile silt fences and oil-water separators at bridge/culvert crossings."
            ),
            "inspection_required": True,
        })

    # 3. Flood Risk
    flood = cat_map.get("flood_risk", {})
    if flood.get("level") in ("High", "Medium"):
        recommendations.append({
            "id": "mit-flood-03",
            "linked_risk": "Flood Risk",
            "risk_level": flood.get("level"),
            "priority": "Immediate" if flood.get("level") == "High" else "Standard",
            "title": "Elevated Viaducts & High-Capacity Cross-Drainage",
            "action": (
                f"Across the {geo_metrics.get('flood_overlap_pct', 0)}% floodplain overlap, replace solid embankments "
                "with box culverts or pier-supported viaducts designed for 100-year peak discharge."
            ),
            "inspection_required": flood.get("level") == "High",
        })

    # 4. Soil Erosion
    erosion = cat_map.get("soil_erosion_risk", {})
    if erosion.get("level") in ("High", "Medium"):
        recommendations.append({
            "id": "mit-erosion-04",
            "linked_risk": "Soil Erosion Risk",
            "risk_level": erosion.get("level"),
            "priority": "Standard",
            "title": "Bio-Engineered Slope Stabilization & Terracing",
            "action": (
                "Apply vetiver/native grass hydro-seeding, retaining gabion walls, and staged monsoon earthwork "
                "halting on cut slopes exceeding 15 degrees."
            ),
            "inspection_required": erosion.get("level") == "High",
        })

    # 5. Habitat Disturbance
    hab = cat_map.get("habitat_disturbance_risk", {})
    if hab.get("level") in ("High", "Medium") or biodiversity.get("fragmentation_risk") != "Low":
        recommendations.append({
            "id": "mit-hab-05",
            "linked_risk": "Habitat Disturbance Risk",
            "risk_level": hab.get("level", biodiversity.get("fragmentation_risk", "Medium")),
            "priority": "Immediate" if hab.get("level") == "High" else "Standard",
            "title": "Dedicated Wildlife Underpasses & Acoustic Shielding",
            "action": (
                "Construct vegetated wildlife underpasses/culverts along mapped migration corridors, restrict "
                "nighttime blasting/lighting, and commission an independent ecological field audit."
            ),
            "inspection_required": True,
        })

    # 6. Settlement Exposure
    settle = cat_map.get("settlement_exposure_risk", {})
    if settle.get("level") in ("High", "Medium") or geo_metrics.get("affected_population_estimate", 0) > 0:
        recommendations.append({
            "id": "mit-settle-06",
            "linked_risk": "Settlement Exposure Risk",
            "risk_level": settle.get("level", "Medium"),
            "priority": "Standard",
            "title": "Dust Suppression, Noise Barriers & Haul-Route Controls",
            "action": (
                f"For ~{geo_metrics.get('affected_population_estimate', 0)} nearby residents, deploy acoustic barriers, "
                "continuous PM10/PM2.5 water misting, and daytime-only heavy haulage schedules."
            ),
            "inspection_required": settle.get("level") == "High",
        })

    return recommendations


def simulate_climate_scenario(
    project: Dict[str, Any],
    analysis: Dict[str, Any],
    scenario: str,
) -> Dict[str, Any]:
    """
    Module 7: Climate and Extreme Weather Scenario Simulator.
    Simulates Normal, Heavy, and Extreme rainfall stress on the proposed project corridor.
    """
    scenario_key = scenario.lower().strip()
    specs = {
        "normal": {
            "label": "Normal Rainfall Scenario (Baseline Monsoon)",
            "rainfall_mm": 1200,
            "runoff_multiplier": 1.0,
            "flood_depth_increase_m": 0.2,
            "description": "Seasonal baseline precipitation (~1,200 mm/yr) within historical drainage capacity.",
        },
        "heavy": {
            "label": "Heavy Rainfall Scenario (+45% Peak Storm Intensity)",
            "rainfall_mm": 1950,
            "runoff_multiplier": 1.45,
            "flood_depth_increase_m": 0.85,
            "description": "Intense multi-day storm surge (~1,950 mm/yr equivalent) stressing floodplain culverts and cut slopes.",
        },
        "extreme": {
            "label": "Extreme Rainfall Scenario (+95% Cloudburst / 100-Yr Return)",
            "rainfall_mm": 2750,
            "runoff_multiplier": 1.95,
            "flood_depth_increase_m": 1.75,
            "description": "Severe extreme precipitation event (~2,750 mm/yr equivalent) causing widespread lowland inundation and slope saturation.",
        },
    }
    cfg = specs.get(scenario_key, specs["heavy"])
    geo = analysis.get("geo_metrics", {})
    baseline = analysis.get("baseline", {})

    from app.ai_ml.risk_predictor import risk_engine

    sim_risk = risk_engine.predict(
        geo_metrics=geo,
        baseline=baseline,
        rainfall_mm=float(cfg["rainfall_mm"]),
        slope_deg=11.5 if scenario_key == "extreme" else 9.4,
    )

    cats = {c["key"]: c for c in sim_risk["categories"]}
    flood_score = cats["flood_risk"]["score"]
    erosion_score = cats["soil_erosion_risk"]["score"]
    water_score = cats["water_body_impact_risk"]["score"]

    total_km = float(project.get("length_km", 10.0) or 10.0)
    coords = project.get("route_coordinates", [])
    vulnerable_sections = []
    if len(coords) >= 2:
        for i in range(len(coords) - 1):
            mid_lat = round((coords[i][0] + coords[i + 1][0]) / 2, 4)
            mid_lng = round((coords[i][1] + coords[i + 1][1]) / 2, 4)
            seg_exposure = round(min(98.0, flood_score * (0.85 + 0.15 * ((i % 2) + 1)) * cfg["runoff_multiplier"] / 1.3), 1)
            vulnerable_sections.append({
                "section": f"Segment {i + 1} (Chainage ~{round(i * total_km / max(1, len(coords) - 1), 1)} km)",
                "midpoint": [mid_lat, mid_lng],
                "flood_exposure_index": seg_exposure,
                "estimated_inundation_depth_m": round(cfg["flood_depth_increase_m"] * (0.9 + 0.2 * (i % 2)), 2),
                "status": "Critical" if seg_exposure >= 65 else ("Watch" if seg_exposure >= 40 else "Manageable"),
            })

    return {
        "scenario": scenario_key if scenario_key in specs else "heavy",
        "label": cfg["label"],
        "description": cfg["description"],
        "is_simulation": True,
        "disclaimer": (
            "Scenario simulation only — represents parameterized hydrological stress testing on available "
            "terrain and rainfall baselines, NOT a guaranteed weather forecast or future climate prediction."
        ),
        "simulated_rainfall_mm": cfg["rainfall_mm"],
        "runoff_multiplier": cfg["runoff_multiplier"],
        "estimated_flood_depth_rise_m": cfg["flood_depth_increase_m"],
        "flood_risk": cats["flood_risk"],
        "soil_erosion_risk": cats["soil_erosion_risk"],
        "water_body_impact_risk": cats["water_body_impact_risk"],
        "vulnerable_sections": vulnerable_sections,
    }


def get_sample_iot_readings(project: Dict[str, Any]) -> Dict[str, Any]:
    """Module 4D: IoT Environmental Monitoring Integration (labelled sample readings)."""
    seed = abs(hash(project["id"])) % 100
    return {
        "is_sample_readings": True,
        "connection_status": "Prototype Simulation (No physical IoT gateway connected)",
        "notice": "All sensor values below are clearly labelled sample prototype readings for UI & threshold demonstration.",
        "stations": [
            {
                "station_id": "IOT-AIR-01",
                "category": "Air Quality",
                "metric": "PM2.5 Concentration",
                "value": round(24.5 + (seed % 18), 1),
                "unit": "ug/m3",
                "threshold": 60.0,
                "status": "Normal",
            },
            {
                "station_id": "IOT-NOISE-02",
                "category": "Noise Levels",
                "metric": "Ambient Leq (Day)",
                "value": round(52.0 + (seed % 16), 1),
                "unit": "dBA",
                "threshold": 65.0,
                "status": "Normal" if (52.0 + (seed % 16)) < 65 else "Advisory",
            },
            {
                "station_id": "IOT-RAIN-03",
                "category": "Rainfall",
                "metric": "24h Accumulated Rainfall",
                "value": round(14.2 + (seed % 28), 1),
                "unit": "mm/24h",
                "threshold": 50.0,
                "status": "Normal",
            },
            {
                "station_id": "IOT-WATER-04",
                "category": "Water Quality",
                "metric": "River Turbidity",
                "value": round(11.4 + (seed % 19), 1),
                "unit": "NTU",
                "threshold": 25.0,
                "status": "Watch" if (11.4 + (seed % 19)) > 22 else "Normal",
            },
        ],
    }


def compute_cumulative_impacts(
    target_project: Dict[str, Any],
    all_projects: List[Dict[str, Any]],
    analyses_by_id: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Module 4E: Cumulative Environmental Impact Analysis across nearby projects."""
    target_coords = target_project.get("route_coordinates", [])
    if len(target_coords) < 2:
        return {"nearby_projects": [], "preliminary_notice": "Insufficient coordinates."}

    target_line = LineString([(pt[1], pt[0]) for pt in target_coords])
    nearby = []
    for p in all_projects:
        if p["id"] == target_project["id"]:
            continue
        p_coords = p.get("route_coordinates", [])
        if len(p_coords) < 2:
            continue
        p_line = LineString([(pt[1], pt[0]) for pt in p_coords])
        dist_km = round(target_line.distance(p_line) * 111.0, 2)
        if dist_km <= 50.0:
            ana = analyses_by_id.get(p["id"], {})
            nearby.append({
                "project_id": p["id"],
                "name": p["name"],
                "infrastructure_type": p.get("infrastructure_type", "Highway"),
                "distance_km": dist_km,
                "overall_risk": p.get("overall_risk", "Medium"),
                "forest_overlap_pct": ana.get("geo_metrics", {}).get("forest_overlap_pct", 0.0),
                "flood_overlap_pct": ana.get("geo_metrics", {}).get("flood_overlap_pct", 0.0),
            })

    target_geo = analyses_by_id.get(target_project["id"], {}).get("geo_metrics", {})
    total_forest_pressure = round(
        float(target_geo.get("forest_overlap_pct", 0.0)) + sum(n["forest_overlap_pct"] for n in nearby), 1
    )
    total_flood_pressure = round(
        float(target_geo.get("flood_overlap_pct", 0.0)) + sum(n["flood_overlap_pct"] for n in nearby), 1
    )

    pressure_areas = [
        {
            "resource": "Forest & Canopy Cover",
            "collective_pressure": "High" if (len(nearby) >= 1 and total_forest_pressure > 25) else "Moderate",
            "detail": f"Combined forest corridor overlap index across {len(nearby) + 1} regional projects: {total_forest_pressure}%.",
        },
        {
            "resource": "Water Resources & Drainage",
            "collective_pressure": "High" if len(nearby) >= 2 else "Moderate",
            "detail": "Multiple crossings within the same watershed can compound sediment loading and peak runoff.",
        },
        {
            "resource": "Wildlife Habitats & Corridors",
            "collective_pressure": "High" if len(nearby) >= 1 else "Moderate",
            "detail": "Parallel or intersecting alignments increase barrier effects and habitat fragmentation.",
        },
        {
            "resource": "Flood-Prone Regions",
            "collective_pressure": "High" if total_flood_pressure > 30 else "Low-Moderate",
            "detail": f"Cumulative floodplain encroachment index: {total_flood_pressure}%.",
        },
        {
            "resource": "Residential Settlements",
            "collective_pressure": "Moderate" if len(nearby) >= 1 else "Low",
            "detail": "Concurrent construction corridors can amplify regional haul-truck dust and noise.",
        },
    ]

    return {
        "is_preliminary": True,
        "preliminary_notice": (
            "Preliminary regional screening based on spatial proximity (<=50 km) of projects currently registered "
            "in EcoGuard AI. Full cumulative EIA requires basin-wide statutory datasets."
        ),
        "nearby_project_count": len(nearby),
        "nearby_projects": nearby,
        "cumulative_pressure_summary": pressure_areas,
    }


def answer_environmental_question(
    question: str,
    project: Dict[str, Any],
    analysis: Dict[str, Any],
    route_comparison: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    Module 4C: Grounded AI Environmental Assistant.
    Uses ONLY verified numbers and findings from the active project's analysis.
    """
    q = question.lower().strip()
    risk = analysis.get("risk_prediction", {})
    cats = risk.get("categories", [])
    geo = analysis.get("geo_metrics", {})
    mitigations = analysis.get("mitigations", [])
    bio = analysis.get("biodiversity", {})
    shap_list = risk.get("global_shap_importance", [])

    high_cats = [c for c in cats if c["level"] == "High"]
    med_cats = [c for c in cats if c["level"] == "Medium"]

    if any(w in q for w in ("route", "alternative", "compare", "best", "option")):
        if route_comparison:
            answer = (
                f"Based on GeoPandas/Shapely spatial analysis, '{route_comparison['recommended_route_name']}' "
                f"is recommended. {route_comparison['recommendation_explanation']}"
            )
        else:
            answer = (
                f"The current primary alignment for '{project['name']}' is {project.get('length_km', 0)} km long "
                f"with an overall risk score of {risk.get('overall_risk_score', 'N/A')}/100 ({risk.get('overall_risk_level', 'N/A')}). "
                "Open the Route Optimization tab to compare 2-3 alternative alignments."
            )
    elif any(w in q for w in ("mitigat", "recommend", "reduce", "solution", "measure")):
        if mitigations:
            lines = [f"- [{m['priority']}] {m['title']} ({m['linked_risk']}): {m['action']}" for m in mitigations[:4]]
            answer = f"Top mitigation recommendations for '{project['name']}':\n" + "\n".join(lines)
        else:
            answer = "No active mitigation records found yet for this project."
    elif any(w in q for w in ("inspect", "field", "verify", "audit", "ecological", "biodiversity")):
        flagged = [m["title"] for m in mitigations if m.get("inspection_required")]
        zones = bio.get("intersecting_zones", []) or ["corridor water crossings and woodland edges"]
        answer = (
            f"Areas requiring expert field inspection: {', '.join(zones)}. "
            f"Flagged mitigation items requiring verification: {', '.join(flagged) or 'Standard environmental audit'}. "
            f"{bio.get('expert_verification_notice', '')}"
        )
    elif any(w in q for w in ("why", "high risk", "driver", "shap", "explain", "reason")):
        top_feats = [f"{s['label']} (value={s['observed_value']}, mean |SHAP|={s['mean_abs_shap']})" for s in shap_list[:3]]
        reasons = []
        for c in (high_cats or med_cats)[:2]:
            reasons.append(f"{c['category']} ({c['level']}, {c['score']}/100): {c['reasons'][0]}")
        answer = (
            f"For '{project['name']}', the primary SHAP risk drivers are: {'; '.join(top_feats)}. "
            + ("Key category findings: " + " | ".join(reasons) if reasons else "")
        )
    else:
        cat_summary = ", ".join(f"{c['category']}: {c['level']} ({c['score']}/100)" for c in cats)
        answer = (
            f"Project '{project['name']}' ({project.get('length_km', 0)} km {project.get('infrastructure_type', 'Highway')} in "
            f"{project.get('location_name', '')}) has an overall risk rating of {risk.get('overall_risk_level', 'N/A')} "
            f"({risk.get('overall_risk_score', 'N/A')}/100). Category breakdown — {cat_summary}. "
            f"Forest corridor overlap is {geo.get('forest_overlap_pct', 0)}%, floodplain overlap is {geo.get('flood_overlap_pct', 0)}%, "
            f"and minimum distance to water bodies is {geo.get('min_distance_to_water_m', 0)} m."
        )

    return {
        "question": question,
        "answer": answer,
        "grounded_in_project_id": project["id"],
        "is_demonstration_data": analysis.get("is_demonstration_data", True),
        "note": "Response strictly derived from recorded EcoGuard AI spatial and ML analysis results.",
    }
