from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import rasterio
from shapely.geometry import box, mapping
from shapely.ops import unary_union


def detect_satellite_changes(
    baseline_tif: str,
    latest_tif: str,
    satellite_meta: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Compares historical vs. latest available Sentinel-2 (NDVI), Sentinel-1 (SAR VV),
    and Landsat indicators to detect vegetation reduction, flood inundation,
    and unusual environmental changes flagged for human verification.
    """
    with rasterio.open(baseline_tif) as src_b, rasterio.open(latest_tif) as src_l:
        b = src_b.read()
        l = src_l.read()
        transform = src_b.transform
        h, w = b.shape[1], b.shape[2]

    ndvi_b = (b[3] - b[2]) / (b[3] + b[2] + 1e-5)
    ndvi_l = (l[3] - l[2]) / (l[3] + l[2] + 1e-5)
    ndvi_diff = ndvi_l - ndvi_b

    sar_b = b[6]
    sar_l = l[6]
    sar_diff = sar_l - sar_b

    veg_loss_mask = ndvi_diff < -0.12
    flood_inundation_mask = sar_diff < -5.5
    land_cover_shift_mask = np.abs(ndvi_diff) > 0.16

    total_px = float(h * w)
    veg_loss_pct = round(float(veg_loss_mask.sum() / total_px * 100.0), 2)
    flood_pct = round(float(flood_inundation_mask.sum() / total_px * 100.0), 2)
    land_shift_pct = round(float(land_cover_shift_mask.sum() / total_px * 100.0), 2)

    def mask_to_geojson_feature(mask: np.ndarray, label: str, sensor: str, color: str) -> Dict[str, Any] | None:
        polys = []
        step = 3
        for r0 in range(0, h, step):
            for c0 in range(0, w, step):
                if mask[r0:r0 + step, c0:c0 + step].mean() > 0.35:
                    x0, y1 = rasterio.transform.xy(transform, r0, c0, offset="ul")
                    x1, y0 = rasterio.transform.xy(transform, min(h - 1, r0 + step - 1), min(w - 1, c0 + step - 1), offset="lr")
                    polys.append(box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        if not polys:
            return None
        geom = unary_union(polys)
        centroid = geom.centroid
        return {
            "type": "Feature",
            "properties": {
                "change_type": label,
                "sensor": sensor,
                "color": color,
                "centroid_lat": round(centroid.y, 5),
                "centroid_lng": round(centroid.x, 5),
            },
            "geometry": mapping(geom),
        }

    features: List[Dict[str, Any]] = []
    veg_feat = mask_to_geojson_feature(veg_loss_mask, "Vegetation Reduction", "Sentinel-2 MSI", "#dc2626")
    flood_feat = mask_to_geojson_feature(flood_inundation_mask, "Flood Inundation Expansion", "Sentinel-1 SAR", "#2563eb")
    if veg_feat:
        features.append(veg_feat)
    if flood_feat:
        features.append(flood_feat)

    s2 = satellite_meta.get("sources", {}).get("sentinel_2", {})
    s1 = satellite_meta.get("sources", {}).get("sentinel_1", {})
    ls = satellite_meta.get("sources", {}).get("landsat", {})

    alerts = []
    if veg_feat:
        p = veg_feat["properties"]
        alerts.append({
            "id": "chg-veg-01",
            "title": "Unexpected Vegetation Canopy Reduction",
            "sensor": "Sentinel-2 MSI (NDVI Delta)",
            "severity": "High" if veg_loss_pct > 2.5 else "Medium",
            "affected_area_pct": veg_loss_pct,
            "location": f"{p['centroid_lat']}, {p['centroid_lng']}",
            "observation_window": f"{s2.get('historical_observation_date', '2024-10-22')} to {s2.get('latest_observation_date', '2026-10-18')}",
            "verification_status": "Flagged for Human Verification (Requires field inspection; not automatically classified as illegal activity)",
        })
    if flood_feat:
        p = flood_feat["properties"]
        alerts.append({
            "id": "chg-flood-02",
            "title": "All-Weather Flood Inundation & Water-Edge Shift",
            "sensor": "Sentinel-1 SAR GRD (VV Backscatter)",
            "severity": "Medium",
            "affected_area_pct": flood_pct,
            "location": f"{p['centroid_lat']}, {p['centroid_lng']}",
            "observation_window": f"{s1.get('historical_observation_date', '2025-11-10')} to {s1.get('latest_observation_date', '2026-11-12')}",
            "verification_status": "Flagged for Hydrological Review",
        })

    alerts.append({
        "id": "chg-landsat-03",
        "title": "Multi-Year Corridor Land-Cover Transition",
        "sensor": "Landsat 8/9 Historical Archive",
        "severity": "Low" if land_shift_pct < 3.0 else "Medium",
        "affected_area_pct": land_shift_pct,
        "location": "Project Corridor Perimeter",
        "observation_window": f"{ls.get('historical_observation_date', '2021-10-04')} to {ls.get('latest_observation_date', '2026-09-29')}",
        "verification_status": "Baseline Trend Indicator (Latest available satellite imagery)",
    })

    return {
        "is_demonstration_data": satellite_meta.get("is_demonstration_data", True),
        "terminology_note": "Comparisons use the latest available satellite imagery rather than continuous live satellite feeds.",
        "sensors": {
            "sentinel_2": s2,
            "sentinel_1": s1,
            "landsat": ls,
        },
        "metrics": {
            "vegetation_reduction_pct": veg_loss_pct,
            "flood_inundation_change_pct": flood_pct,
            "land_cover_change_pct": land_shift_pct,
            "mean_ndvi_before": round(float(np.mean(ndvi_b)), 3),
            "mean_ndvi_after": round(float(np.mean(ndvi_l)), 3),
        },
        "detected_changes_geojson": {
            "type": "FeatureCollection",
            "features": features,
        },
        "unauthorized_change_flags": alerts,
    }
