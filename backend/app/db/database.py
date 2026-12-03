from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import Column, DateTime, Float, String, Text, Boolean, create_engine, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL, DATA_DIR

Base = declarative_base()

LOCAL_STORE_PATH = DATA_DIR / "ecoguard_store.json"


class ProjectORM(Base):
    __tablename__ = "projects"

    id = Column(String(64), primary_key=True)
    name = Column(String(255), nullable=False)
    infrastructure_type = Column(String(64), nullable=False, default="Highway")
    location_name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    start_date = Column(String(32))
    expected_completion_date = Column(String(32))
    length_km = Column(Float, default=0.0)
    overall_risk = Column(String(32), default="Medium")
    data_mode = Column(String(32), default="demonstration")
    route_wkt = Column(Text)
    metadata_json = Column(Text, default="{}")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class DatabaseManager:
    """
    PostgreSQL + PostGIS database manager with automatic local demonstration store
    fallback when a live PostgreSQL/PostGIS instance is not running or configured.
    """

    def __init__(self) -> None:
        self.db_mode = "local_json_fallback"
        self.postgis_available = False
        self.engine = None
        self.SessionLocal = None
        self._init_connection()

    def _init_connection(self) -> None:
        try:
            engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={"connect_timeout": 2})
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                postgis_ver = conn.execute(text("SELECT PostGIS_Version()")).scalar()
                if postgis_ver:
                    self.postgis_available = True
                    self.db_mode = "postgresql_postgis"
            self.engine = engine
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
            self._ensure_postgis_schema()
        except Exception:
            self.db_mode = "local_json_fallback"
            self.postgis_available = False
            self._ensure_local_store()

    def _ensure_postgis_schema(self) -> None:
        schema_file = Path(__file__).resolve().parent / "schema.sql"
        if schema_file.exists() and self.engine is not None:
            sql_text = schema_file.read_text(encoding="utf-8")
            with self.engine.begin() as conn:
                for stmt in sql_text.split(";"):
                    s = stmt.strip()
                    if s:
                        conn.execute(text(s))

    def _ensure_local_store(self) -> None:
        if not LOCAL_STORE_PATH.exists():
            initial = {"projects": {}, "analyses": {}, "routes": {}, "changes": {}, "iot": {}}
            LOCAL_STORE_PATH.write_text(json.dumps(initial, indent=2), encoding="utf-8")

    def _load_local(self) -> Dict[str, Any]:
        self._ensure_local_store()
        return json.loads(LOCAL_STORE_PATH.read_text(encoding="utf-8"))

    def _save_local(self, payload: Dict[str, Any]) -> None:
        LOCAL_STORE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def list_projects(self) -> List[Dict[str, Any]]:
        if self.db_mode == "postgresql_postgis" and self.engine is not None:
            with self.engine.connect() as conn:
                rows = conn.execute(
                    text(
                        "SELECT id, name, infrastructure_type, location_name, description, "
                        "start_date::text, expected_completion_date::text, length_km, overall_risk, "
                        "data_mode, ST_AsGeoJSON(route_geom) AS route_geojson, metadata_json, created_at::text "
                        "FROM projects ORDER BY created_at DESC"
                    )
                ).mappings().all()
                results = []
                for r in rows:
                    meta = r["metadata_json"] if isinstance(r["metadata_json"], dict) else json.loads(r["metadata_json"] or "{}")
                    geom = json.loads(r["route_geojson"]) if r["route_geojson"] else None
                    coords = [[c[1], c[0]] for c in geom["coordinates"]] if geom and "coordinates" in geom else meta.get("route_coordinates", [])
                    results.append({
                        "id": r["id"],
                        "name": r["name"],
                        "infrastructure_type": r["infrastructure_type"],
                        "location_name": r["location_name"],
                        "description": r["description"],
                        "start_date": r["start_date"],
                        "expected_completion_date": r["expected_completion_date"],
                        "length_km": r["length_km"],
                        "overall_risk": r["overall_risk"],
                        "data_mode": r["data_mode"],
                        "route_coordinates": coords,
                        "metadata": meta,
                        "created_at": r["created_at"],
                    })
                return results

        store = self._load_local()
        projects = list(store["projects"].values())
        projects.sort(key=lambda p: p.get("created_at", ""), reverse=True)
        return projects

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        if self.db_mode == "postgresql_postgis" and self.engine is not None:
            for p in self.list_projects():
                if p["id"] == project_id:
                    return p
            return None
        store = self._load_local()
        return store["projects"].get(project_id)

    def save_project(self, project: Dict[str, Any]) -> Dict[str, Any]:
        if "id" not in project or not project["id"]:
            project["id"] = f"proj-{uuid.uuid4().hex[:8]}"
        if "created_at" not in project:
            project["created_at"] = datetime.now(timezone.utc).isoformat()

        if self.db_mode == "postgresql_postgis" and self.engine is not None:
            coords = project.get("route_coordinates", [])
            wkt_pts = ", ".join(f"{lng} {lat}" for lat, lng in coords)
            wkt = f"LINESTRING({wkt_pts})" if len(coords) >= 2 else None
            meta = dict(project.get("metadata", {}))
            meta["route_coordinates"] = coords
            with self.engine.begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO projects (
                            id, name, infrastructure_type, location_name, description,
                            start_date, expected_completion_date, length_km, overall_risk,
                            data_mode, route_geom, metadata_json
                        ) VALUES (
                            :id, :name, :infrastructure_type, :location_name, :description,
                            NULLIF(:start_date, '')::date, NULLIF(:expected_completion_date, '')::date,
                            :length_km, :overall_risk, :data_mode,
                            CASE WHEN :wkt IS NOT NULL THEN ST_GeomFromText(:wkt, 4326) ELSE NULL END,
                            CAST(:meta AS jsonb)
                        )
                        ON CONFLICT (id) DO UPDATE SET
                            name = EXCLUDED.name,
                            infrastructure_type = EXCLUDED.infrastructure_type,
                            location_name = EXCLUDED.location_name,
                            description = EXCLUDED.description,
                            length_km = EXCLUDED.length_km,
                            overall_risk = EXCLUDED.overall_risk,
                            route_geom = EXCLUDED.route_geom,
                            metadata_json = EXCLUDED.metadata_json,
                            updated_at = NOW()
                        """
                    ),
                    {
                        "id": project["id"],
                        "name": project["name"],
                        "infrastructure_type": project.get("infrastructure_type", "Highway"),
                        "location_name": project["location_name"],
                        "description": project.get("description", ""),
                        "start_date": project.get("start_date", "2027-01-15"),
                        "expected_completion_date": project.get("expected_completion_date", "2029-06-30"),
                        "length_km": float(project.get("length_km", 0.0)),
                        "overall_risk": project.get("overall_risk", "Medium"),
                        "data_mode": project.get("data_mode", "demonstration"),
                        "wkt": wkt,
                        "meta": json.dumps(meta),
                    },
                )
            return project

        store = self._load_local()
        store["projects"][project["id"]] = project
        self._save_local(store)
        return project

    def save_analysis(self, project_id: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        analysis["project_id"] = project_id
        analysis["analyzed_at"] = datetime.now(timezone.utc).isoformat()
        if self.db_mode == "postgresql_postgis" and self.engine is not None:
            aid = analysis.get("id") or f"ana-{uuid.uuid4().hex[:8]}"
            analysis["id"] = aid
            with self.engine.begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO environmental_analyses (
                            id, project_id, satellite_source, observation_date,
                            is_demonstration_data, baseline_json, risk_prediction_json,
                            shap_explanation_json, biodiversity_json, mitigation_json
                        ) VALUES (
                            :id, :project_id, :satellite_source, :observation_date,
                            :is_demo, CAST(:baseline AS jsonb), CAST(:risk AS jsonb),
                            CAST(:shap AS jsonb), CAST(:bio AS jsonb), CAST(:mit AS jsonb)
                        )
                        """
                    ),
                    {
                        "id": aid,
                        "project_id": project_id,
                        "satellite_source": analysis.get("satellite_source", ""),
                        "observation_date": analysis.get("observation_date", ""),
                        "is_demo": bool(analysis.get("is_demonstration_data", True)),
                        "baseline": json.dumps(analysis.get("baseline", {})),
                        "risk": json.dumps(analysis.get("risk_prediction", {})),
                        "shap": json.dumps(analysis.get("shap_explanation", {})),
                        "bio": json.dumps(analysis.get("biodiversity", {})),
                        "mit": json.dumps(analysis.get("mitigations", [])),
                    },
                )
            return analysis

        store = self._load_local()
        store["analyses"][project_id] = analysis
        self._save_local(store)
        return analysis

    def get_analysis(self, project_id: str) -> Optional[Dict[str, Any]]:
        if self.db_mode == "postgresql_postgis" and self.engine is not None:
            with self.engine.connect() as conn:
                row = conn.execute(
                    text(
                        "SELECT * FROM environmental_analyses WHERE project_id = :pid "
                        "ORDER BY created_at DESC LIMIT 1"
                    ),
                    {"pid": project_id},
                ).mappings().first()
                if not row:
                    return None
                return {
                    "id": row["id"],
                    "project_id": row["project_id"],
                    "satellite_source": row["satellite_source"],
                    "observation_date": row["observation_date"],
                    "is_demonstration_data": row["is_demonstration_data"],
                    "baseline": row["baseline_json"],
                    "risk_prediction": row["risk_prediction_json"],
                    "shap_explanation": row["shap_explanation_json"],
                    "biodiversity": row["biodiversity_json"],
                    "mitigations": row["mitigation_json"],
                    "analyzed_at": str(row["created_at"]),
                }
        store = self._load_local()
        return store["analyses"].get(project_id)

    def save_routes(self, project_id: str, comparison: Dict[str, Any]) -> None:
        store = self._load_local()
        store["routes"][project_id] = comparison
        self._save_local(store)

    def get_routes(self, project_id: str) -> Optional[Dict[str, Any]]:
        store = self._load_local()
        return store["routes"].get(project_id)

    def save_change_detection(self, project_id: str, payload: Dict[str, Any]) -> None:
        store = self._load_local()
        store["changes"][project_id] = payload
        self._save_local(store)

    def get_change_detection(self, project_id: str) -> Optional[Dict[str, Any]]:
        store = self._load_local()
        return store["changes"].get(project_id)

    def get_status(self) -> Dict[str, Any]:
        return {
            "db_mode": self.db_mode,
            "postgis_available": self.postgis_available,
            "database_url_configured": bool(DATABASE_URL),
            "note": (
                "Connected to live PostgreSQL + PostGIS database."
                if self.postgis_available
                else "Using local JSON geospatial store fallback (Demonstration Mode). Configure DATABASE_URL for live PostgreSQL + PostGIS."
            ),
        }


db = DatabaseManager()
