from __future__ import annotations

from typing import Any, Dict, List

from app.ai_ml.change_detector import detect_satellite_changes
from app.ai_ml.landcover_classifier import classify_baseline_landcover
from app.ai_ml.mitigation_engine import assess_biodiversity, generate_mitigations
from app.ai_ml.risk_predictor import risk_engine
from app.db.database import db
from app.geospatial.gis_engine import (
    analyze_route_geometry,
    build_local_environmental_layers,
    compare_alternative_routes,
    compute_geodesic_length_km,
    gdf_to_geojson,
)
from app.geospatial.qgis_integration import export_qgis_project
from app.satellite.gee_client import satellite_client


SAMPLE_PROJECTS: List[Dict[str, Any]] = [
    {
        "id": "proj-sahayadri-01",
        "name": "Western Ghats Green Corridor Highway (NH-66 Spur)",
        "infrastructure_type": "Highway",
        "location_name": "Ratnagiri–Chiplun Sector, Maharashtra",
        "description": "4-lane climate-resilient expressway upgrade connecting coastal logistics hubs with upland valley towns.",
        "start_date": "2027-02-01",
        "expected_completion_date": "2029-11-30",
        "route_coordinates": [
            [17.505, 73.480],
            [17.522, 73.505],
            [17.535, 73.532],
            [17.548, 73.558],
            [17.560, 73.585],
        ],
        "buffer_meters": 500.0,
    },
    {
        "id": "proj-brahma-02",
        "name": "Brahmaputra Valley Flood-Resilient Bypass",
        "infrastructure_type": "Highway",
        "location_name": "Guwahati–Nalbari Corridor, Assam",
        "description": "Elevated arterial bypass engineered to cross seasonal alluvial floodplains and reduce urban congestion.",
        "start_date": "2027-04-10",
        "expected_completion_date": "2030-03-15",
        "route_coordinates": [
            [26.185, 91.610],
            [26.202, 91.642],
            [26.215, 91.676],
            [26.230, 91.708],
        ],
        "buffer_meters": 500.0,
    },
    {
        "id": "proj-deccan-03",
        "name": "Deccan Ridge Solar Logistics Expressway",
        "infrastructure_type": "Highway",
        "location_name": "Pune–Satara Foothills, Maharashtra",
        "description": "2-lane freight corridor linking renewable energy parks to national rail sidings along low-sensitivity ridges.",
        "start_date": "2027-01-20",
        "expected_completion_date": "2028-12-20",
        "route_coordinates": [
            [18.240, 73.850],
            [18.248, 73.882],
            [18.255, 73.914],
            [18.260, 73.945],
        ],
        "buffer_meters": 500.0,
    },
]


def run_full_project_pipeline(project_input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes the complete EcoGuard AI workflow for a project:
    1. Geodesic route length & GeoPandas/Shapely spatial overlays
    2. Satellite imagery fetch (GEE or Rasterio Demonstration GeoTIFFs)
    3. Scikit-learn Random Forest baseline land-cover classification
    4. XGBoost + Random Forest multi-hazard risk prediction + SHAP explanations
    5. Sentinel-1/2/Landsat satellite change detection
    6. Biodiversity assessment + Mitigation recommendations
    7. QGIS .qgs + GeoJSON project export
    """
    coords = project_input["route_coordinates"]
    length_km = project_input.get("length_km") or compute_geodesic_length_km(coords)
    buffer_m = float(project_input.get("buffer_meters", 500.0))

    project_record = dict(project_input)
    project_record["length_km"] = length_km
    project_record = db.save_project(project_record)
    pid = project_record["id"]

    # 1. Geospatial layers & corridor analysis
    layers = build_local_environmental_layers(coords, pid)
    geo_metrics = analyze_route_geometry(coords, layers, buffer_meters=buffer_m)

    # 2. Satellite imagery stack
    sat_meta = satellite_client.fetch_project_imagery_stack(pid, coords)
    raster_paths = sat_meta.get("raster_paths", {})

    # 3. Baseline land-cover classification
    baseline = classify_baseline_landcover(raster_paths["baseline_tif"], sat_meta)

    # 4. Multi-hazard ML risk prediction + SHAP
    rainfall_default = 2150.0 if "brahma" in pid or "sahayadri" in pid else 1180.0
    slope_default = 13.5 if "sahayadri" in pid else 7.2
    risk_prediction = risk_engine.predict(
        geo_metrics=geo_metrics,
        baseline=baseline,
        rainfall_mm=rainfall_default,
        slope_deg=slope_default,
    )

    # Update project overall risk & mode
    project_record["overall_risk"] = risk_prediction["overall_risk_level"]
    project_record["data_mode"] = "demonstration" if sat_meta.get("is_demonstration_data", True) else "live"
    db.save_project(project_record)

    # 5. Biodiversity & Mitigations
    bio_geojson = gdf_to_geojson(layers["biodiversity"])
    biodiversity = assess_biodiversity(geo_metrics, bio_geojson)
    mitigations = generate_mitigations(risk_prediction, geo_metrics, biodiversity)

    # 6. Satellite Change Detection
    changes = detect_satellite_changes(
        raster_paths["baseline_tif"],
        raster_paths["latest_tif"],
        sat_meta,
    )
    changes["imagery_previews"] = satellite_client.render_comparison_images(pid)
    db.save_change_detection(pid, changes)

    # 7. Export GeoJSON layers & QGIS .qgs project
    geojson_layers = {
        "forest": gdf_to_geojson(layers["forest"]),
        "water": gdf_to_geojson(layers["water"]),
        "flood_zone": gdf_to_geojson(layers["flood_zone"]),
        "settlements": gdf_to_geojson(layers["settlements"]),
        "biodiversity": bio_geojson,
        "landcover": baseline["landcover_geojson"],
        "changes": changes["detected_changes_geojson"],
    }
    qgis_info = export_qgis_project(project_record, geojson_layers)

    analysis = {
        "project_id": pid,
        "is_demonstration_data": sat_meta.get("is_demonstration_data", True),
        "satellite_source": ", ".join(baseline.get("satellite_sources", [])),
        "observation_date": baseline.get("observation_date", ""),
        "satellite_metadata": {k: v for k, v in sat_meta.items() if k != "raster_paths"},
        "geo_metrics": geo_metrics,
        "geojson_layers": geojson_layers,
        "baseline": baseline,
        "risk_prediction": risk_prediction,
        "shap_explanation": risk_prediction.get("global_shap_importance", []),
        "biodiversity": biodiversity,
        "mitigations": mitigations,
        "qgis_export": qgis_info,
    }
    db.save_analysis(pid, analysis)

    # Seed default alternative route comparison for immediate exploration
    lats = [c[0] for c in coords]
    lngs = [c[1] for c in coords]
    alt_b = [[c[0] + 0.011, c[1] - 0.004] if 0 < idx < len(coords) - 1 else c for idx, c in enumerate(coords)]
    alt_c = [[c[0] - 0.012, c[1] + 0.003] if 0 < idx < len(coords) - 1 else c for idx, c in enumerate(coords)]
    comparison = compare_alternative_routes(
        [
            {"route_name": "Route A (Proposed Direct Alignment)", "route_coordinates": coords},
            {"route_name": "Route B (Northern Forest-Edge Shift)", "route_coordinates": alt_b},
            {"route_name": "Route C (Southern Low-Impact Bypass)", "route_coordinates": alt_c},
        ],
        layers,
        buffer_meters=buffer_m,
    )
    db.save_routes(pid, comparison)

    return {"project": project_record, "analysis": analysis, "routes": comparison, "changes": changes}


def seed_initial_projects() -> None:
    existing = db.list_projects()
    if existing:
        return
    for proj in SAMPLE_PROJECTS:
        run_full_project_pipeline(proj)
