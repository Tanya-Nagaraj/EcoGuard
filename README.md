# EcoGuard AI – Environmental Impact Prediction & Decision Support Platform

EcoGuard AI is an AI-powered environmental impact prediction, route optimization, and decision-support system built for highway and infrastructure planning.

> **Advisory Disclaimer:** EcoGuard AI acts as an environmental decision-support and screening tool. It is **not** a replacement for legally required Environmental Impact Assessments (EIAs) or expert field inspections. When external satellite credentials or live PostgreSQL/PostGIS connections are unavailable, the platform runs in a clearly labelled **Demonstration Mode** using Rasterio-generated sample datasets.

## Technology Stack

- **Frontend:** React, Tailwind CSS, Leaflet, Recharts
- **Backend:** Python, FastAPI
- **AI / ML:** Scikit-learn (Random Forest), XGBoost
- **Explainable AI:** SHAP (`TreeExplainer`)
- **Satellite Data & Imagery:** Google Earth Engine (`earthengine-api`), Sentinel-1 SAR, Sentinel-2 MSI, Landsat 8/9
- **Geospatial Processing:** GeoPandas, Shapely, Rasterio, QGIS (`.qgs` + GeoJSON export)
- **Database:** PostgreSQL with PostGIS (`schema.sql` + automatic local JSON fallback for standalone demo)
- **PDF Reports:** ReportLab + Matplotlib

## Project Structure

```text
EcoGuard/
├── backend/
│   ├── app/
│   │   ├── ai_ml/
│   │   │   ├── landcover_classifier.py   # Scikit-learn Random Forest 8-class classifier
│   │   │   ├── risk_predictor.py         # XGBoost + Random Forest + SHAP TreeExplainer
│   │   │   ├── change_detector.py        # Sentinel-2 NDVI & Sentinel-1 SAR change detection
│   │   │   └── mitigation_engine.py      # Mitigations, Climate Sim, Biodiversity, IoT, Assistant
│   │   ├── geospatial/
│   │   │   ├── gis_engine.py             # GeoPandas & Shapely corridor overlays + Route Optimization
│   │   │   └── qgis_integration.py       # QGIS (.qgs) project & GeoJSON layer exporter
│   │   ├── satellite/
│   │   │   └── gee_client.py             # Google Earth Engine + Rasterio GeoTIFF generator
│   │   ├── reports/
│   │   │   └── pdf_generator.py          # 15-section ReportLab + Matplotlib PDF generator
│   │   ├── db/
│   │   │   ├── schema.sql                # PostgreSQL + PostGIS spatial tables & GIST indexes
│   │   │   └── database.py               # PostGIS DB manager + transparent local fallback
│   │   ├── data/
│   │   │   └── seed_data.py              # Initial sample highway projects & full pipeline runner
│   │   ├── models/
│   │   │   └── schemas.py                # Pydantic request/response schemas
│   │   ├── config.py
│   │   └── main.py                       # FastAPI REST API
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── api/client.js
    │   ├── components/
    │   │   ├── EcoMap.jsx
    │   │   ├── Sidebar.jsx
    │   │   ├── DashboardView.jsx
    │   │   ├── NewProjectView.jsx
    │   │   ├── BaselineAnalysisView.jsx
    │   │   ├── RiskPredictionView.jsx
    │   │   ├── SatelliteMonitoringView.jsx
    │   │   ├── RouteOptimizationView.jsx
    │   │   ├── ClimateBiodiversityViews.jsx
    │   │   └── AdvancedModulesViews.jsx
    │   ├── App.jsx
    │   └── main.jsx
    ├── package.json
    └── vite.config.js
```

## Setup & Running Locally

### 1. Backend (FastAPI + AI/ML + Geospatial)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env   # Optional: configure PostgreSQL/PostGIS and Google Earth Engine credentials
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (React + Tailwind + Leaflet + Recharts)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests directly to FastAPI at `http://127.0.0.1:8000`.

### 3. Optional PostgreSQL + PostGIS & Google Earth Engine Setup

- **PostgreSQL + PostGIS:** Create a database with `CREATE EXTENSION postgis;`, set `DATABASE_URL` in `backend/.env`, and EcoGuard AI will automatically apply `backend/app/db/schema.sql` and store `GEOMETRY(LineString, 4326)` routes in PostGIS.
- **Google Earth Engine:** Set `GEE_PROJECT_ID` (and optionally `GEE_SERVICE_ACCOUNT` + `GEE_PRIVATE_KEY_PATH`) in `backend/.env` to query live Sentinel-1/2 and Landsat metadata.
- **QGIS Desktop:** Open any generated `.qgs` file in `backend/app/data/qgis/<project_id>/` directly in QGIS Desktop to inspect all corridor and risk layers.
