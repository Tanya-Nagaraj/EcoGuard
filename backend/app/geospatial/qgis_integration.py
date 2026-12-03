from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List
import xml.etree.ElementTree as ET

from app.config import DATA_DIR


def export_qgis_project(
    project: Dict[str, Any],
    geojson_layers: Dict[str, Any],
) -> Dict[str, str]:
    """
    Exports GeoJSON spatial layers and a valid QGIS (.qgs) project file so
    environmental officers can open EcoGuard AI outputs directly in QGIS Desktop.
    """
    qgis_dir = DATA_DIR / "qgis" / project["id"]
    qgis_dir.mkdir(parents=True, exist_ok=True)

    layer_files: Dict[str, Path] = {}
    for layer_name, fc in geojson_layers.items():
        layer_path = qgis_dir / f"{layer_name}.geojson"
        layer_path.write_text(json.dumps(fc, indent=2), encoding="utf-8")
        layer_files[layer_name] = layer_path

    qgs_root = ET.Element("qgis", version="3.34.0-Prizren", projectname=f"EcoGuard AI - {project['name']}")
    title_el = ET.SubElement(qgs_root, "title")
    title_el.text = f"EcoGuard AI: {project['name']}"

    project_layers = ET.SubElement(qgs_root, "projectlayers")
    for idx, (layer_name, layer_path) in enumerate(layer_files.items()):
        ml = ET.SubElement(project_layers, "maplayer", type="vector", geometry="Unknown")
        ET.SubElement(ml, "id").text = f"{layer_name}_{idx}"
        ET.SubElement(ml, "layername").text = layer_name.replace("_", " ").title()
        ET.SubElement(ml, "datasource").text = str(layer_path)
        ET.SubElement(ml, "provider").text = "ogr"

    qgs_path = qgis_dir / f"{project['id']}_ecoguard.qgs"
    ET.ElementTree(qgs_root).write(qgs_path, encoding="utf-8", xml_declaration=True)

    return {
        "qgs_project_file": str(qgs_path),
        "layer_count": str(len(layer_files)),
        "layers_dir": str(qgis_dir),
    }
