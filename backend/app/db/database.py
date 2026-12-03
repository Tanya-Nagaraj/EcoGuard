from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.config import DB_PATH


DEFAULT_HARMONIZER_RECORDS: List[Dict[str, Any]] = [
    {
        "id": "CONS-2023-04",
        "source_type": "Consultant Report",
        "title": "Baseline Ecological & Soil Permeability Survey",
        "organization": "TerraConsult Environmental LLP",
        "observation_date": "2023-06-14",
        "spatial_coverage_pct": 68.0,
        "alignment_scope": "All Alignments (A/B/C)",
        "key_finding": "Identified clay-loam compacted zones in valley floor and 42 ha riparian scrub along Alignment A.",
        "linked_risks": ["Vegetation/Land-Use Loss", "Biodiversity Fragmentation"],
    },
    {
        "id": "CONS-2025-11",
        "source_type": "Consultant Report",
        "title": "Peri-Urban Settlement & Microclimate Audit",
        "organization": "GreenGrid Urban Advisors",
        "observation_date": "2025-11-08",
        "spatial_coverage_pct": 84.0,
        "alignment_scope": "Alignments A & B",
        "key_finding": "Measured +1.4 C baseline daytime surface heat island near eastern peri-urban clusters.",
        "linked_risks": ["Urban Temperature/Heat"],
    },
    {
        "id": "RAIN-2026-09",
        "source_type": "Rainfall Log",
        "title": "Regional AWS Gauge Network Daily Series (2018-2026)",
        "organization": "State Hydromet Observatory",
        "observation_date": "2026-09-20",
        "spatial_coverage_pct": 92.0,
        "alignment_scope": "All Alignments (A/B/C)",
        "key_finding": "24h peak storm intensity rose 18% over 2018-2026; seasonal runoff spikes concentrate along central drainage.",
        "linked_risks": ["Flooding/Drainage Risk"],
    },
    {
        "id": "RAIN-2022-07",
        "source_type": "Rainfall Log",
        "title": "Upstream Sub-Basin Micro-Watershed Pluviograph",
        "organization": "Basin Water Board",
        "observation_date": "2022-07-11",
        "spatial_coverage_pct": 44.0,
        "alignment_scope": "Alignment C Ridge",
        "key_finding": "Sparse upland gauge coverage leaves ridge flash-runoff variance elevated (+/- 22%).",
        "linked_risks": ["Flooding/Drainage Risk"],
    },
    {
        "id": "GW-2024-03",
        "source_type": "Groundwater Observation",
        "title": "Piezometer Network Depth-to-Water Monitoring (14 Wells)",
        "organization": "Central Groundwater Cell",
        "observation_date": "2024-03-19",
        "spatial_coverage_pct": 58.0,
        "alignment_scope": "Alignment A Core Aquifer",
        "key_finding": "Pre-monsoon water table declined 1.8 m during 2023 drought; high recharge sensitivity in valley alluvium.",
        "linked_risks": ["Groundwater Recharge"],
    },
    {
        "id": "GW-2026-05",
        "source_type": "Groundwater Observation",
        "title": "Post-Monsoon Aquifer Recharge Slug Test",
        "organization": "HydroTech Field Unit",
        "observation_date": "2026-05-04",
        "spatial_coverage_pct": 79.0,
        "alignment_scope": "Alignments B & C",
        "key_finding": "Confirmed moderate infiltration rate (38 mm/hr) along Alignment B terrace; lower disturbance than valley core.",
        "linked_risks": ["Groundwater Recharge"],
    },
]


class SQLiteStore:
    """Lightweight SQLite + JSON persistence for the 24-hour hackathon MVP."""

    def __init__(self) -> None:
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS harmonizer_records (
                    id TEXT PRIMARY KEY,
                    source_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    organization TEXT NOT NULL,
                    observation_date TEXT NOT NULL,
                    spatial_coverage_pct REAL NOT NULL,
                    alignment_scope TEXT NOT NULL,
                    key_finding TEXT NOT NULL,
                    linked_risks_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM harmonizer_records").fetchone()[0]
            if count == 0:
                now = datetime.now(timezone.utc).isoformat()
                for rec in DEFAULT_HARMONIZER_RECORDS:
                    conn.execute(
                        """
                        INSERT INTO harmonizer_records (
                            id, source_type, title, organization, observation_date,
                            spatial_coverage_pct, alignment_scope, key_finding,
                            linked_risks_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            rec["id"],
                            rec["source_type"],
                            rec["title"],
                            rec["organization"],
                            rec["observation_date"],
                            float(rec["spatial_coverage_pct"]),
                            rec["alignment_scope"],
                            rec["key_finding"],
                            json.dumps(rec["linked_risks"]),
                            now,
                        ),
                    )
            conn.commit()

    def list_harmonizer_records(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM harmonizer_records ORDER BY observation_date DESC"
            ).fetchall()
        return [
            {
                "id": r["id"],
                "source_type": r["source_type"],
                "title": r["title"],
                "organization": r["organization"],
                "observation_date": r["observation_date"],
                "spatial_coverage_pct": r["spatial_coverage_pct"],
                "alignment_scope": r["alignment_scope"],
                "key_finding": r["key_finding"],
                "linked_risks": json.loads(r["linked_risks_json"]),
            }
            for r in rows
        ]

    def add_harmonizer_record(self, rec: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO harmonizer_records (
                    id, source_type, title, organization, observation_date,
                    spatial_coverage_pct, alignment_scope, key_finding,
                    linked_risks_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec["id"],
                    rec["source_type"],
                    rec["title"],
                    rec["organization"],
                    rec["observation_date"],
                    float(rec["spatial_coverage_pct"]),
                    rec["alignment_scope"],
                    rec["key_finding"],
                    json.dumps(rec["linked_risks"]),
                    now,
                ),
            )
            conn.commit()
        return rec


db = SQLiteStore()
