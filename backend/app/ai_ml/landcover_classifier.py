from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import rasterio
from sklearn.ensemble import RandomForestClassifier
from shapely.geometry import box, mapping
from shapely.ops import unary_union


LAND_COVER_CLASSES = [
    {"id": 0, "name": "Forest Areas", "color": "#14532d"},
    {"id": 1, "name": "Vegetation-Covered Land", "color": "#22c55e"},
    {"id": 2, "name": "Agricultural Land", "color": "#eab308"},
    {"id": 3, "name": "Water Bodies", "color": "#2563eb"},
    {"id": 4, "name": "Rivers and Lakes", "color": "#0284c7"},
    {"id": 5, "name": "Built-up Areas", "color": "#64748b"},
    {"id": 6, "name": "Residential Settlements", "color": "#ea580c"},
    {"id": 7, "name": "Open and Barren Land", "color": "#a8a29e"},
]


def _train_spectral_classifier() -> RandomForestClassifier:
    """
    Trains a Scikit-learn RandomForestClassifier on multi-spectral Sentinel-2 / Landsat
    feature vectors: [Blue, Green, Red, NIR, SWIR, NDVI, NDWI, NDBI, Elevation].
    """
    rng = np.random.default_rng(42)
    X_list: List[np.ndarray] = []
    y_list: List[np.ndarray] = []

    def add_samples(cls_id: int, n: int, b, g, r, nir, swir, elev):
        b_s = rng.normal(b, 0.012, n)
        g_s = rng.normal(g, 0.015, n)
        r_s = rng.normal(r, 0.015, n)
        nir_s = rng.normal(nir, 0.025, n)
        swir_s = rng.normal(swir, 0.02, n)
        elev_s = rng.normal(elev, 18.0, n)
        ndvi = (nir_s - r_s) / (nir_s + r_s + 1e-5)
        ndwi = (g_s - nir_s) / (g_s + nir_s + 1e-5)
        ndbi = (swir_s - nir_s) / (swir_s + nir_s + 1e-5)
        feats = np.column_stack([b_s, g_s, r_s, nir_s, swir_s, ndvi, ndwi, ndbi, elev_s])
        X_list.append(feats)
        y_list.append(np.full(n, cls_id, dtype=int))

    # 0: Forest Areas
    add_samples(0, 80, 0.055, 0.08, 0.045, 0.53, 0.11, 170)
    # 1: Vegetation-Covered Land (shrubs/grassland)
    add_samples(1, 80, 0.07, 0.11, 0.085, 0.37, 0.18, 125)
    # 2: Agricultural Land
    add_samples(2, 80, 0.075, 0.12, 0.13, 0.38, 0.22, 105)
    # 3: Water Bodies (wetlands/ponds)
    add_samples(3, 60, 0.11, 0.10, 0.065, 0.035, 0.025, 65)
    # 4: Rivers and Lakes
    add_samples(4, 60, 0.13, 0.115, 0.058, 0.022, 0.015, 58)
    # 5: Built-up Areas (roads/industrial)
    add_samples(5, 60, 0.18, 0.19, 0.22, 0.20, 0.28, 115)
    # 6: Residential Settlements
    add_samples(6, 70, 0.20, 0.21, 0.24, 0.22, 0.30, 120)
    # 7: Open and Barren Land
    add_samples(7, 70, 0.14, 0.18, 0.26, 0.26, 0.34, 210)

    X = np.vstack(X_list)
    y = np.concatenate(y_list)
    clf = RandomForestClassifier(n_estimators=80, max_depth=10, random_state=42)
    clf.fit(X, y)
    return clf


_CLASSIFIER = _train_spectral_classifier()


def classify_baseline_landcover(
    raster_path: str,
    satellite_meta: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Runs Scikit-learn RandomForest pixel classification on the project's Rasterio GeoTIFF
    and returns class breakdowns, spectral indices, and GeoJSON overlay polygons for Leaflet.
    """
    with rasterio.open(raster_path) as src:
        arr = src.read()  # (7, H, W)
        transform = src.transform
        h, w = arr.shape[1], arr.shape[2]

    blue, green, red, nir, swir, elev = arr[0], arr[1], arr[2], arr[3], arr[4], arr[5]
    ndvi = (nir - red) / (nir + red + 1e-5)
    ndwi = (green - nir) / (green + nir + 1e-5)
    ndbi = (swir - nir) / (swir + nir + 1e-5)

    features = np.column_stack([
        blue.ravel(),
        green.ravel(),
        red.ravel(),
        nir.ravel(),
        swir.ravel(),
        ndvi.ravel(),
        ndwi.ravel(),
        ndbi.ravel(),
        elev.ravel(),
    ])
    preds = _CLASSIFIER.predict(features).reshape(h, w)
    total_pixels = float(h * w)

    # Approximate total bounding box area in hectares
    min_lng, min_lat, max_lng, max_lat = (
        transform.c,
        transform.f + transform.e * h,
        transform.c + transform.a * w,
        transform.f,
    )
    approx_width_km = abs(max_lng - min_lng) * 111.32 * max(0.2, float(np.cos(np.radians((min_lat + max_lat) / 2.0))))
    approx_height_km = abs(max_lat - min_lat) * 111.32
    total_hectares = max(100.0, approx_width_km * approx_height_km * 100.0)

    class_summary: List[Dict[str, Any]] = []
    geojson_features: List[Dict[str, Any]] = []

    # Coarse 16x16 grid block aggregation so GeoJSON stays snappy in Leaflet
    step_y = max(1, h // 16)
    step_x = max(1, w // 16)

    for cls_info in LAND_COVER_CLASSES:
        cid = cls_info["id"]
        count = int((preds == cid).sum())
        pct = round((count / total_pixels) * 100.0, 2)
        ha = round((count / total_pixels) * total_hectares, 1)
        class_summary.append({
            "class_id": cid,
            "name": cls_info["name"],
            "color": cls_info["color"],
            "percentage": pct,
            "area_hectares": ha,
        })

        polys = []
        for r0 in range(0, h, step_y):
            for c0 in range(0, w, step_x):
                block = preds[r0:r0 + step_y, c0:c0 + step_x]
                vals, counts = np.unique(block, return_counts=True)
                dominant = int(vals[np.argmax(counts)])
                if dominant == cid:
                    x0, y1 = rasterio.transform.xy(transform, r0, c0, offset="ul")
                    x1, y0 = rasterio.transform.xy(
                        transform,
                        min(h - 1, r0 + step_y - 1),
                        min(w - 1, c0 + step_x - 1),
                        offset="lr",
                    )
                    polys.append(box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        if polys:
            merged = unary_union(polys)
            geojson_features.append({
                "type": "Feature",
                "properties": {
                    "class_id": cid,
                    "land_cover": cls_info["name"],
                    "color": cls_info["color"],
                    "percentage": pct,
                    "area_hectares": ha,
                },
                "geometry": mapping(merged),
            })

    s2_info = satellite_meta.get("sources", {}).get("sentinel_2", {})
    landsat_info = satellite_meta.get("sources", {}).get("landsat", {})

    return {
        "model_used": "Scikit-learn RandomForestClassifier (9 spectral & terrain features)",
        "is_demonstration_data": satellite_meta.get("is_demonstration_data", True),
        "data_source_label": satellite_meta.get("data_label", "Demonstration Sample Dataset"),
        "satellite_sources": [
            f"Sentinel-2 MSI ({s2_info.get('latest_observation_date', 'N/A')})",
            f"Landsat 8/9 ({landsat_info.get('latest_observation_date', 'N/A')})",
        ],
        "observation_date": s2_info.get("latest_observation_date", "2026-10-18"),
        "spectral_indices": {
            "mean_ndvi": round(float(np.mean(ndvi)), 3),
            "mean_ndwi": round(float(np.mean(ndwi)), 3),
            "mean_ndbi": round(float(np.mean(ndbi)), 3),
            "mean_elevation_m": round(float(np.mean(elev)), 1),
            "min_elevation_m": round(float(np.min(elev)), 1),
            "max_elevation_m": round(float(np.max(elev)), 1),
        },
        "total_analyzed_hectares": round(total_hectares, 1),
        "classes": class_summary,
        "landcover_geojson": {
            "type": "FeatureCollection",
            "features": geojson_features,
        },
    }
