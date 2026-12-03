from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CoordinatePoint(BaseModel):
    lat: float
    lng: float


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    infrastructure_type: str = Field(default="Highway")
    location_name: str = Field(..., min_length=2, max_length=255)
    description: str = Field(default="")
    start_date: str = Field(default="2027-01-15")
    expected_completion_date: str = Field(default="2029-06-30")
    length_km: Optional[float] = None
    route_coordinates: List[List[float]] = Field(
        ..., description="List of [lat, lng] waypoints defining the proposed route"
    )
    buffer_meters: float = Field(default=500.0, ge=100.0, le=5000.0)


class AlternativeRouteInput(BaseModel):
    route_name: str
    route_coordinates: List[List[float]]


class RouteComparisonRequest(BaseModel):
    routes: List[AlternativeRouteInput] = Field(..., min_length=2, max_length=3)
    buffer_meters: float = Field(default=500.0, ge=100.0, le=5000.0)


class ClimateScenarioRequest(BaseModel):
    scenario: str = Field(
        default="heavy",
        description="normal | heavy | extreme",
    )


class AssistantQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)


class SettingsUpdateRequest(BaseModel):
    eco_mode: Optional[str] = None
    gee_project_id: Optional[str] = None
    buffer_meters: Optional[float] = None


class RiskCategoryResult(BaseModel):
    category: str
    level: str  # Low | Medium | High
    score: float  # 0-100
    model_used: str
    prediction_type: str  # "ML Model Prediction (Demonstration Dataset)" etc.
    reasons: List[str]
    key_indicators: Dict[str, Any]
    shap_contributions: List[Dict[str, Any]] = []
