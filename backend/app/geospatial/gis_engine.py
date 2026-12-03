from __future__ import annotations

import math
from typing import Any, Dict, List

from shapely.geometry import LineString, Point, Polygon, mapping
from shapely.ops import unary_union


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def compute_route_length_km(coords_lat_lng: List[List[float]]) -> float:
    total = 0.0
    for i in range(len(coords_lat_lng) - 1):
        total += _haversine_km(
            coords_lat_lng[i][0],
            coords_lat_lng[i][1],
            coords_lat_lng[i + 1][0],
            coords_lat_lng[i + 1][1],
        )
    return round(total, 2)


# Spatial polygons around a synthetic peri-urban transport valley (18.92N, 73.35E)
SPATIAL_LAYERS: Dict[str, List[Dict[str, Any]]] = {
    "agriculture": [
        {
            "name": "East Basin Irrigated Cropland",
            "category": "Prime Agricultural Land",
            "geometry": Polygon([
                (73.318, 18.922), (73.352, 18.920), (73.355, 18.936), (73.320, 18.938)
            ]),
        },
        {
            "name": "South Terrace Orchards",
            "category": "Seasonal Agriculture",
            "geometry": Polygon([
                (73.358, 18.905), (73.390, 18.907), (73.388, 18.922), (73.356, 18.920)
            ]),
        },
    ],
    "drainage": [
        {
            "name": "Central Valley Storm Drain Channel",
            "category": "Primary Natural Drainage",
            "geometry": LineString([
                (73.305, 18.928), (73.335, 18.925), (73.368, 18.927), (73.398, 18.923)
            ]).buffer(0.0022),
        },
        {
            "name": "North Tributary Runoff Swale",
            "category": "Seasonal Stream",
            "geometry": LineString([
                (73.325, 18.948), (73.348, 18.937), (73.368, 18.927)
            ]).buffer(0.0016),
        },
    ],
    "vegetation": [
        {
            "name": "Riparian Woodland & Canopy Belt",
            "category": "Dense Vegetation",
            "geometry": Polygon([
                (73.326, 18.922), (73.366, 18.921), (73.368, 18.934), (73.328, 18.935)
            ]),
        },
        {
            "name": "Northern Foothill Scrub Forest",
            "category": "Mixed Vegetation",
            "geometry": Polygon([
                (73.310, 18.940), (73.342, 18.942), (73.340, 18.953), (73.312, 18.951)
            ]),
        },
    ],
    "settlements": [
        {
            "name": "Valley Gate Township",
            "category": "Peri-Urban Settlement (Pop ~6,400)",
            "population": 6400,
            "geometry": Point(73.344, 18.924).buffer(0.0042),
        },
        {
            "name": "Ridgeview Hamlet",
            "category": "Rural Cluster (Pop ~1,200)",
            "population": 1200,
            "geometry": Point(73.376, 18.940).buffer(0.0028),
        },
    ],
    "groundwater": [
        {
            "name": "Core Alluvial Aquifer Recharge Zone",
            "category": "High-Permeability Recharge Basin",
            "geometry": Polygon([
                (73.322, 18.918), (73.372, 18.917), (73.374, 18.933), (73.324, 18.934)
            ]),
        },
    ],
}

ALIGNMENTS: Dict[str, Dict[str, Any]] = {
    "A": {
        "id": "A",
        "name": "Alignment A — Direct Valley Corridor",
        "summary": "Lowest upfront construction cost, cuts directly through core alluvial groundwater recharge zone, riparian vegetation, and drainage channels.",
        "upfront_cost_musd": 42.0,
        "color": "#dc2626",
        "coordinates": [
            [18.926, 73.306],
            [18.927, 73.332],
            [18.926, 73.356],
            [18.925, 73.382],
            [18.926, 73.400],
        ],
    },
    "B": {
        "id": "B",
        "name": "Alignment B — Moderate Contour Bypass",
        "summary": "Moderate upfront cost; curves north of the primary valley settlement and reduces core aquifer overlap while retaining moderate drainage crossings.",
        "upfront_cost_musd": 56.0,
        "color": "#d97706",
        "coordinates": [
            [18.926, 73.306],
            [18.935, 73.330],
            [18.937, 73.356],
            [18.934, 73.382],
            [18.926, 73.400],
        ],
    },
    "C": {
        "id": "C",
        "name": "Alignment C — Eco-Aligned Ridge Bypass",
        "summary": "Higher upfront engineering cost; avoids the core alluvial aquifer, riparian canopy, and central flood channel, minimizing long-term ecological damage.",
        "upfront_cost_musd": 74.0,
        "color": "#15803d",
        "coordinates": [
            [18.926, 73.306],
            [18.944, 73.328],
            [18.947, 73.356],
            [18.942, 73.384],
            [18.926, 73.400],
        ],
    },
}


def get_spatial_geojson_layers() -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    layer_colors = {
        "agriculture": "#eab308",
        "drainage": "#0284c7",
        "vegetation": "#16a34a",
        "settlements": "#ea580c",
        "groundwater": "#0ea5e9",
    }
    for key, items in SPATIAL_LAYERS.items():
        features = []
        for item in items:
            features.append({
                "type": "Feature",
                "properties": {
                    "name": item["name"],
                    "category": item["category"],
                    "layer": key,
                    "color": layer_colors[key],
                },
                "geometry": mapping(item["geometry"]),
            })
        out[key] = {"type": "FeatureCollection", "features": features}
    return out


def compute_alignment_spatial_metrics(alignment_id: str) -> Dict[str, Any]:
    aln = ALIGNMENTS[alignment_id]
    coords = aln["coordinates"]
    line = LineString([(pt[1], pt[0]) for pt in coords])
    corridor_500m = line.buffer(0.0046)  # ~500m corridor buffer
    corridor_area = max(corridor_500m.area, 1e-9)

    def overlap_pct(layer_key: str) -> float:
        union_geom = unary_union([item["geometry"] for item in SPATIAL_LAYERS[layer_key]])
        inter = corridor_500m.intersection(union_geom)
        return round(min(100.0, (inter.area / corridor_area) * 100.0), 1)

    affected_pop = 0
    for item in SPATIAL_LAYERS["settlements"]:
        if corridor_500m.intersects(item["geometry"]):
            affected_pop += int(item.get("population", 0))

    length_km = compute_route_length_km(coords)
    return {
        "alignment_id": alignment_id,
        "name": aln["name"],
        "summary": aln["summary"],
        "upfront_cost_musd": aln["upfront_cost_musd"],
        "color": aln["color"],
        "length_km": length_km,
        "coordinates": coords,
        "corridor_polygon_coords": [[c[1], c[0]] for c in corridor_500m.exterior.coords],
        "agriculture_overlap_pct": overlap_pct("agriculture"),
        "drainage_overlap_pct": overlap_pct("drainage"),
        "vegetation_overlap_pct": overlap_pct("vegetation"),
        "settlement_overlap_pct": overlap_pct("settlements"),
        "groundwater_overlap_pct": overlap_pct("groundwater"),
        "affected_population": affected_pop,
    }


def get_all_alignments_summary() -> List[Dict[str, Any]]:
    return [compute_alignment_spatial_metrics(aid) for aid in ("A", "B", "C")]
