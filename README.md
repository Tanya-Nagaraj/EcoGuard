# EcoGuard AI — AI 07 Environmental Impact Prediction MVP

A lean 24-hour hackathon MVP strictly aligned to **AI 07 (Environmental Impact Prediction of Infrastructure Projects)**.

> **Mandatory Notice — Synthetic / Illustrative Demonstration Data:** All spatial corridors, consultant logs, Monte Carlo projections, and causal benchmarks use synthetic/illustrative data for demonstration. Outputs provide **preliminary decision support only** and do **not** constitute legal Environmental Impact Assessment (EIA) approvals.

## Lean Stack

- **Frontend:** React, Tailwind CSS, Leaflet, Recharts (`frontend/`)
- **Backend:** Python, FastAPI, Uvicorn, Pydantic, Shapely, NumPy, Pandas, Scikit-learn, ReportLab, SQLite/JSON (`backend/`)

## 5 Consolidated Pages

1. **Corridor Map & 3-Alignment Comparison:** Interactive Leaflet map comparing Alignments A, B, and C across toggleable spatial layers (agriculture, drainage, vegetation, settlements, groundwater), 10-year coupled projections with 90% Monte Carlo confidence intervals across all 5 metrics, live mitigation toggles, and Cost vs. Damage trade-offs.
2. **Causal Impact vs. Association:** Difference-in-Differences (DiD) comparing 0–2 km corridor buffers vs. 5–10 km matched control zones to isolate true road impact from regional drought trends, plus Scikit-learn feature-attribution charts.
3. **Consultant Data Harmonizer & Evidence Trace:** Harmonizes consultant reports, rainfall logs, and groundwater observations with mismatched dates & coverage, displaying a Data Freshness & Coverage Matrix and evidence trace links.
4. **Climate Scenarios, Mitigations & PDF Report:** Normal/Heavy/Extreme rainfall scenario simulations (explicitly labelled as simulations, not forecasts), rule-linked mitigations, and downloadable ReportLab PDF reports.
5. **Validation & Limitations:** Live benchmark from `backend/app/validation.py` testing 30 synthetic ground-truth historical corridor cases (Prediction RMSE, 90% Uncertainty Calibration Coverage, False-Causality Rejection Rate).

## Quick Start

### Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run standalone 30-case validation benchmark:
```powershell
cd backend
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m app.validation
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.
