from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.ai_ml.mitigation_engine import (
    answer_environmental_question,
    compute_cumulative_impacts,
    get_sample_iot_readings,
    simulate_climate_scenario,
)
from app.config import ENVIRONMENT_MODE
from app.data.seed_data import run_full_project_pipeline, seed_initial_projects
from app.db.database import db
from app.geospatial.gis_engine import build_local_environmental_layers, compare_alternative_routes
from app.models.schemas import (
    AssistantQueryRequest,
    ClimateScenarioRequest,
    ProjectCreate,
    RouteComparisonRequest,
    SettingsUpdateRequest,
)
from app.reports.pdf_generator import generate_assessment_pdf
from app.satellite.gee_client import satellite_client


RUNTIME_SETTINGS: Dict[str, Any] = {
    "eco_mode": ENVIRONMENT_MODE,
    "default_buffer_meters": 500.0,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_initial_projects()
    yield


app = FastAPI(
    title="EcoGuard AI – Environmental Impact Prediction & Decision Support API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "EcoGuard AI Backend",
        "database": db.get_status(),
        "satellite": satellite_client.get_status(),
        "models": {
            "baseline_classifier": "Scikit-learn RandomForestClassifier",
            "risk_models": "XGBoost Regressor + Scikit-learn RandomForestRegressor",
            "explainability": "SHAP TreeExplainer",
            "geospatial": "GeoPandas + Shapely + Rasterio + QGIS Export",
        },
    }


@app.get("/api/dashboard")
def get_dashboard_summary() -> Dict[str, Any]:
    projects = db.list_projects()
    analyses = {}
    changes_list = []

    risk_counts = {"High": 0, "Medium": 0, "Low": 0}
    forest_exposures = []
    water_exposures = []
    flood_exposures = []
    total_settlements = 0
    project_history = []

    for p in projects:
        pid = p["id"]
        r = p.get("overall_risk", "Medium")
        risk_counts[r] = risk_counts.get(r, 0) + 1

        ana = db.get_analysis(pid)
        if ana:
            analyses[pid] = ana
            geo = ana.get("geo_metrics", {})
            risk_pred = ana.get("risk_prediction", {})
            forest_exposures.append(float(geo.get("forest_overlap_pct", 0.0)))
            water_exposures.append(float(geo.get("water_overlap_pct", 0.0)))
            flood_exposures.append(float(geo.get("flood_overlap_pct", 0.0)))
            total_settlements += int(geo.get("affected_population_estimate", 0))

            project_history.append({
                "id": pid,
                "name": p["name"],
                "infrastructure_type": p.get("infrastructure_type", "Highway"),
                "location_name": p.get("location_name", ""),
                "length_km": p.get("length_km", 0.0),
                "overall_risk": r,
                "overall_score": risk_pred.get("overall_risk_score", 0.0),
                "forest_overlap_pct": geo.get("forest_overlap_pct", 0.0),
                "flood_overlap_pct": geo.get("flood_overlap_pct", 0.0),
                "water_overlap_pct": geo.get("water_overlap_pct", 0.0),
                "affected_population": geo.get("affected_population_estimate", 0),
                "analyzed_at": ana.get("analyzed_at", p.get("created_at", "")),
                "is_demonstration_data": ana.get("is_demonstration_data", True),
            })

        chg = db.get_change_detection(pid)
        if chg:
            for flag in chg.get("unauthorized_change_flags", [])[:2]:
                changes_list.append({
                    "project_id": pid,
                    "project_name": p["name"],
                    **flag,
                })

    n = max(1, len(forest_exposures))
    return {
        "total_projects": len(projects),
        "risk_distribution": [
            {"level": "High", "count": risk_counts.get("High", 0), "color": "#dc2626"},
            {"level": "Medium", "count": risk_counts.get("Medium", 0), "color": "#eab308"},
            {"level": "Low", "count": risk_counts.get("Low", 0), "color": "#16a34a"},
        ],
        "exposure_averages": {
            "avg_forest_exposure_pct": round(sum(forest_exposures) / n, 1),
            "avg_water_exposure_pct": round(sum(water_exposures) / n, 1),
            "avg_flood_risk_area_pct": round(sum(flood_exposures) / n, 1),
            "total_potentially_affected_residents": total_settlements,
        },
        "recent_environmental_changes": changes_list[:6],
        "project_history": project_history,
        "projects": projects,
        "system_status": {
            "database": db.get_status(),
            "satellite": satellite_client.get_status(),
        },
    }


@app.get("/api/projects")
def list_projects() -> Dict[str, Any]:
    return {"projects": db.list_projects()}


@app.post("/api/projects")
def create_and_analyze_project(payload: ProjectCreate) -> Dict[str, Any]:
    if len(payload.route_coordinates) < 2:
        raise HTTPException(status_code=400, detail="Route must contain at least 2 [lat, lng] waypoints.")
    result = run_full_project_pipeline(payload.model_dump())
    return result


@app.get("/api/projects/{project_id}")
def get_project_detail(project_id: str) -> Dict[str, Any]:
    project = db.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")

    analysis = db.get_analysis(project_id)
    if not analysis:
        result = run_full_project_pipeline(project)
        analysis = result["analysis"]

    routes = db.get_routes(project_id)
    changes = db.get_change_detection(project_id)
    iot = get_sample_iot_readings(project)

    all_projects = db.list_projects()
    analyses_by_id = {p["id"]: (db.get_analysis(p["id"]) or {}) for p in all_projects}
    cumulative = compute_cumulative_impacts(project, all_projects, analyses_by_id)

    return {
        "project": project,
        "analysis": analysis,
        "routes": routes,
        "changes": changes,
        "iot": iot,
        "cumulative": cumulative,
    }


@app.post("/api/projects/{project_id}/routes/compare")
def compare_project_routes(project_id: str, payload: RouteComparisonRequest) -> Dict[str, Any]:
    project = db.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    layers = build_local_environmental_layers(project["route_coordinates"], project_id)
    comparison = compare_alternative_routes(
        [r.model_dump() for r in payload.routes],
        layers,
        buffer_meters=payload.buffer_meters,
    )
    db.save_routes(project_id, comparison)
    return comparison


@app.post("/api/projects/{project_id}/climate-simulate")
def run_climate_simulation(project_id: str, payload: ClimateScenarioRequest) -> Dict[str, Any]:
    project = db.get_project(project_id)
    analysis = db.get_analysis(project_id)
    if not project or not analysis:
        raise HTTPException(status_code=404, detail="Project or analysis not found.")
    return simulate_climate_scenario(project, analysis, payload.scenario)


@app.post("/api/projects/{project_id}/assistant")
def query_assistant(project_id: str, payload: AssistantQueryRequest) -> Dict[str, Any]:
    project = db.get_project(project_id)
    analysis = db.get_analysis(project_id)
    if not project or not analysis:
        raise HTTPException(status_code=404, detail="Project or analysis not found.")
    routes = db.get_routes(project_id)
    return answer_environmental_question(payload.question, project, analysis, routes)


@app.get("/api/projects/{project_id}/iot")
def get_project_iot(project_id: str) -> Dict[str, Any]:
    project = db.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return get_sample_iot_readings(project)


@app.get("/api/projects/{project_id}/cumulative")
def get_project_cumulative(project_id: str) -> Dict[str, Any]:
    project = db.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    all_projects = db.list_projects()
    analyses_by_id = {p["id"]: (db.get_analysis(p["id"]) or {}) for p in all_projects}
    return compute_cumulative_impacts(project, all_projects, analyses_by_id)


@app.get("/api/projects/{project_id}/report/pdf")
def download_project_pdf(project_id: str):
    project = db.get_project(project_id)
    analysis = db.get_analysis(project_id)
    if not project or not analysis:
        raise HTTPException(status_code=404, detail="Project or analysis not found.")
    routes = db.get_routes(project_id)
    pdf_path = generate_assessment_pdf(project, analysis, routes)
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"EcoGuard_AI_Report_{project_id}.pdf",
    )


@app.get("/api/settings")
def get_settings() -> Dict[str, Any]:
    return {
        "runtime": RUNTIME_SETTINGS,
        "database": db.get_status(),
        "satellite": satellite_client.get_status(),
    }


@app.post("/api/settings")
def update_settings(payload: SettingsUpdateRequest) -> Dict[str, Any]:
    if payload.eco_mode in ("auto", "demonstration", "live"):
        RUNTIME_SETTINGS["eco_mode"] = payload.eco_mode
    if payload.buffer_meters is not None:
        RUNTIME_SETTINGS["default_buffer_meters"] = payload.buffer_meters
    return get_settings()
