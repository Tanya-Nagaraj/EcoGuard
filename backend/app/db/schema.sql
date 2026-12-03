-- EcoGuard AI PostgreSQL + PostGIS Spatial Schema
-- Run against a PostgreSQL database with the PostGIS extension enabled.

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS projects (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    infrastructure_type VARCHAR(64) NOT NULL DEFAULT 'Highway',
    location_name VARCHAR(255) NOT NULL,
    description TEXT,
    start_date DATE,
    expected_completion_date DATE,
    length_km DOUBLE PRECISION DEFAULT 0.0,
    overall_risk VARCHAR(32) DEFAULT 'Medium',
    data_mode VARCHAR(32) DEFAULT 'demonstration',
    route_geom GEOMETRY(LineString, 4326),
    corridor_geom GEOMETRY(Polygon, 4326),
    metadata_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_projects_route_geom
    ON projects USING GIST (route_geom);

CREATE INDEX IF NOT EXISTS idx_projects_corridor_geom
    ON projects USING GIST (corridor_geom);

CREATE TABLE IF NOT EXISTS project_routes (
    id VARCHAR(64) PRIMARY KEY,
    project_id VARCHAR(64) REFERENCES projects(id) ON DELETE CASCADE,
    route_name VARCHAR(128) NOT NULL,
    is_primary BOOLEAN DEFAULT FALSE,
    length_km DOUBLE PRECISION NOT NULL,
    route_geom GEOMETRY(LineString, 4326),
    metrics_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_project_routes_geom
    ON project_routes USING GIST (route_geom);

CREATE TABLE IF NOT EXISTS environmental_analyses (
    id VARCHAR(64) PRIMARY KEY,
    project_id VARCHAR(64) REFERENCES projects(id) ON DELETE CASCADE,
    satellite_source VARCHAR(128),
    observation_date VARCHAR(64),
    is_demonstration_data BOOLEAN DEFAULT TRUE,
    baseline_json JSONB DEFAULT '{}'::jsonb,
    risk_prediction_json JSONB DEFAULT '{}'::jsonb,
    shap_explanation_json JSONB DEFAULT '{}'::jsonb,
    biodiversity_json JSONB DEFAULT '{}'::jsonb,
    mitigation_json JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS change_detections (
    id VARCHAR(64) PRIMARY KEY,
    project_id VARCHAR(64) REFERENCES projects(id) ON DELETE CASCADE,
    sensor VARCHAR(64) NOT NULL,
    before_date VARCHAR(32) NOT NULL,
    after_date VARCHAR(32) NOT NULL,
    summary_json JSONB DEFAULT '{}'::jsonb,
    affected_geom GEOMETRY(MultiPolygon, 4326),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS iot_readings (
    id VARCHAR(64) PRIMARY KEY,
    project_id VARCHAR(64) REFERENCES projects(id) ON DELETE CASCADE,
    sensor_type VARCHAR(64) NOT NULL,
    station_name VARCHAR(128) NOT NULL,
    reading_value DOUBLE PRECISION NOT NULL,
    unit VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL,
    is_sample_reading BOOLEAN DEFAULT TRUE,
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
