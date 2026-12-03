from __future__ import annotations

from typing import List
from pydantic import BaseModel, Field


class MitigationToggles(BaseModel):
    permeable_shoulders: bool = False
    drainage_viaducts: bool = False
    green_buffers: bool = False


class SimulationRequest(BaseModel):
    alignment_id: str = Field(default="A", pattern="^(A|B|C)$")
    climate_scenario: str = Field(default="normal", pattern="^(normal|heavy|extreme)$")
    mitigations: MitigationToggles = Field(default_factory=MitigationToggles)


class HarmonizerRecordCreate(BaseModel):
    source_type: str = Field(..., description="Consultant Report | Rainfall Log | Groundwater Observation")
    title: str = Field(..., min_length=3, max_length=200)
    organization: str = Field(default="Field Survey Team")
    observation_date: str = Field(..., description="YYYY-MM-DD")
    spatial_coverage_pct: float = Field(..., ge=5.0, le=100.0)
    alignment_scope: str = Field(default="All Alignments (A/B/C)")
    key_finding: str = Field(..., min_length=5, max_length=500)
    linked_risks: List[str] = Field(default_factory=lambda: ["Groundwater Recharge"])
