from __future__ import annotations

import uuid
from typing import Any, Dict

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.ai_ml.causal_engine import (
    CLIMATE_SCENARIOS,
    compare_all_alignments_tradeoffs,
    compute_causal_did_and_attributions,
    get_rule_linked_mitigations,
    run_coupled_projection,
)
from app.ai_ml.harmonizer import build_harmonized_evidence
from app.db.database import db
from app.geospatial.gis_engine import get_all_alignments_summary, get_spatial_geojson_layers
from app.models.schemas import HarmonizerRecordCreate, SimulationRequest
from app.reports.pdf_generator import generate_mvp_pdf
from app.validation import run_30_case_validation

app = FastAPI(
    title="EcoGuard AI (AI 07) – Infrastructure Environmental Impact Prediction API",
    version="2.0.0-mvp",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "track": "AI 07 – Environmental Impact Prediction of Infrastructure Projects",
        "data_mode": "Synthetic / Illustrative Demonstration Data",
        "disclaimer": "Preliminary decision support only; not a replacement for statutory EIA approvals.",
    }


@app.get("/api/corridor/overview")
def corridor_overview() -> Dict[str, Any]:
    return {
        "alignments": get_all_alignments_summary(),
        "layers": get_spatial_geojson_layers(),
        "climate_scenarios": list(CLIMATE_SCENARIOS.values()),
    }


@app.post("/api/corridor/simulate")
def simulate_corridor(payload: SimulationRequest) -> Dict[str, Any]:
    mit_dict = payload.mitigations.model_dump()
    projection = run_coupled_projection(
        alignment_id=payload.alignment_id,
        climate_scenario=payload.climate_scenario,
        mitigations=mit_dict,
    )
    tradeoffs = compare_all_alignments_tradeoffs(
        climate_scenario=payload.climate_scenario,
        mitigations=mit_dict,
    )
    mitigations = get_rule_linked_mitigations(
        alignment_id=payload.alignment_id,
        climate_scenario=payload.climate_scenario,
        mitigations=mit_dict,
    )
    return {
        "projection": projection,
        "alignment_tradeoffs": tradeoffs,
        "rule_linked_mitigations": mitigations,
    }


@app.post("/api/causal/did")
def causal_did_analysis(payload: SimulationRequest) -> Dict[str, Any]:
    return compute_causal_did_and_attributions(
        alignment_id=payload.alignment_id,
        climate_scenario=payload.climate_scenario,
        mitigations=payload.mitigations.model_dump(),
    )


@app.get("/api/harmonizer")
def get_harmonizer() -> Dict[str, Any]:
    return build_harmonized_evidence()


@app.post("/api/harmonizer/records")
def add_harmonizer_record(payload: HarmonizerRecordCreate) -> Dict[str, Any]:
    prefix = "CONS" if "Consultant" in payload.source_type else ("RAIN" if "Rain" in payload.source_type else "GW")
    rec = {
        "id": f"{prefix}-{uuid.uuid4().hex[:6].upper()}",
        **payload.model_dump(),
    }
    db.add_harmonizer_record(rec)
    return build_harmonized_evidence()


@app.get("/api/validation")
def get_validation_benchmark() -> Dict[str, Any]:
    return run_30_case_validation()


@app.get("/api/report/pdf")
def download_pdf_report(
    alignment_id: str = Query(default="A", pattern="^(A|B|C)$"),
    climate_scenario: str = Query(default="normal", pattern="^(normal|heavy|extreme)$"),
    permeable_shoulders: bool = Query(default=False),
    drainage_viaducts: bool = Query(default=False),
    green_buffers: bool = Query(default=False),
):
    mit_dict = {
        "permeable_shoulders": permeable_shoulders,
        "drainage_viaducts": drainage_viaducts,
        "green_buffers": green_buffers,
    }
    sim_data = run_coupled_projection(alignment_id, climate_scenario, mit_dict)
    did_data = compute_causal_did_and_attributions(alignment_id, climate_scenario, mit_dict)
    harmonized = build_harmonized_evidence()
    mit_list = get_rule_linked_mitigations(alignment_id, climate_scenario, mit_dict)
    pdf_path = generate_mvp_pdf(sim_data, did_data, harmonized, mit_list)
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"EcoGuard_AI07_Alignment_{alignment_id}_{climate_scenario}.pdf",
    )
