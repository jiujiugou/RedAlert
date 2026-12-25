"""Freeze the modeled asset inventory into JSON + CSV.

Sources:
  - data/ra2_assets/data/ra2_assets_inventory.xlsx (asset detail sheet)
  - data/ra2_assets/p1p2_manifest.json / p3_manifest.json
  - data/ra2_assets/ra2_explorer_data/data/entities/zh-CN/*.json
  - GLB node transforms + POSITION accessor bounds

Outputs:
  - data/assets/asset_inventory.json
  - docs/asset_inventory.csv
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import struct
from collections import Counter

import numpy as np
import openpyxl

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS_DIR)
ASSETS = os.path.join(ROOT, "data/ra2_assets")
DATA_ROOT = os.path.join(ASSETS, "ra2_explorer_data", "data")
ENTITY_ROOT = os.path.join(DATA_ROOT, "entities", "zh-CN")
XLSX = os.path.join(ASSETS, "data/ra2_assets_inventory.xlsx")
OUT_JSON = os.path.join(ROOT, "data", "assets", "asset_inventory.json")
OUT_CSV = os.path.join(ROOT, "docs", "asset_inventory.csv")

TYPE_MAP = {
    "建筑": "building",
    "步兵": "infantry",
    "载具": "vehicle",
    "地形": "terrain",
    "特效": "fx",
    "building": "building",
    "infantry": "infantry",
    "vehicle": "vehicle",
    "aircraft": "aircraft",
}


def rel(path: str) -> str:
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def read_glb(path: str):
    with open(path, "rb") as fh:
        magic, version, _length = struct.unpack("<4sII", fh.read(12))
        if magic != b"glTF":
            raise ValueError("not a GLB file")
        chunk_len, chunk_type = struct.unpack("<I4s", fh.read(8))
        if chunk_type != b"JSON":
            raise ValueError("first chunk is not JSON")
        return json.loads(fh.read(chunk_len))


def node_matrix(node: dict) -> np.ndarray:
    if "matrix" in node:
        return np.array(node["matrix"], dtype=float).reshape(4, 4).T
    t = np.array(node.get("translation", [0.0, 0.0, 0.0]), dtype=float)
    x, y, z, w = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    rot = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ],
        dtype=float,
    )
    scale = np.array(node.get("scale", [1.0, 1.0, 1.0]), dtype=float)
    m = np.eye(4)
    m[:3, :3] = rot @ np.diag(scale)
    m[:3, 3] = t
    return m


def glb_bounds(path: str):
    """Return min/max in Blender-style axes from a GLB (glTF Y-up -> Blender Z-up)."""
    js = read_glb(path)
    lo = np.array([1e30, 1e30, 1e30], dtype=float)
    hi = np.array([-1e30, -1e30, -1e30], dtype=float)
    found = 0

    def walk(node_index: int, parent: np.ndarray):
        nonlocal lo, hi, found
        node = js["nodes"][node_index]
        matrix = parent @ node_matrix(node)
        if "mesh" in node:
            for primitive in js["meshes"][node["mesh"]].get("primitives", []):
                accessor_index = primitive.get("attributes", {}).get("POSITION")
                if accessor_index is None:
                    continue
                acc = js["accessors"][accessor_index]
                if "min" not in acc or "max" not in acc:
                    continue
                mn = np.array(acc["min"], dtype=float)
                mx = np.array(acc["max"], dtype=float)
                for bx in (mn[0], mx[0]):
                    for by in (mn[1], mx[1]):
                        for bz in (mn[2], mx[2]):
                            world = matrix @ np.array([bx, by, bz, 1.0])
                            lo = np.minimum(lo, world[:3])
                            hi = np.maximum(hi, world[:3])
                            found += 1
        for child in node.get("children", []):
            walk(child, matrix)

    for root_index in js.get("scenes", [{}])[0].get("nodes", []):
        walk(root_index, np.eye(4))
    if found == 0:
        return None
    # glTF (x, y_up, z) -> Blender (x, -z, y_up)
    bmin = [float(lo[0]), float(-hi[2]), float(lo[1])]
    bmax = [float(hi[0]), float(-lo[2]), float(hi[1])]
    return bmin, bmax


def parse_foundation(value):
    if not value:
        return None
    match = re.match(r"^\s*(\d+)\s*[xX*]\s*(\d+)\s*$", str(value))
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def load_sheet_rows():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    ws = wb["资产明细"]
    rows = list(ws.iter_rows(values_only=True))
    headers = list(rows[0])
    out = []
    for values in rows[1:]:
        if not values or values[0] is None:
            continue
        out.append(dict(zip(headers, values)))
    return out


def main():
    p1p2 = {it["id"].upper(): it for it in json.load(open(os.path.join(ASSETS, "p1p2_manifest.json"), encoding="utf-8"))["items"]}
    p3 = {it["id"].upper(): it for it in json.load(open(os.path.join(ASSETS, "p3_manifest.json"), encoding="utf-8"))["items"]}

    assets = []
    errors = []
    for row in load_sheet_rows():
        if row.get("建模状态") != "已建模":
            continue
        phase = str(row["阶段"])
        source_id = str(row["资产ID"]).upper()
        aid = source_id.lower()
        kind = TYPE_MAP.get(str(row["类型"]), str(row["类型"]))
        entity_path = os.path.join(ENTITY_ROOT, source_id + ".json")
        entity = json.load(open(entity_path, encoding="utf-8")) if os.path.exists(entity_path) else None
        art = (entity or {}).get("art") or {}
        rules = (entity or {}).get("rules") or {}

        # Footprint: source foundation for P1-P3 buildings; inferred 1x1 for units; P0 building mapping pending.
        footprint = {"width_cells": None, "depth_cells": None, "source": "not_available"}
        foundation_raw = art.get("foundation")
        parsed = parse_foundation(foundation_raw)
        if kind == "building" and parsed:
            footprint = {"width_cells": parsed[0], "depth_cells": parsed[1], "source": "ra2_art_foundation"}
        elif kind == "building" and phase == "P0":
            footprint = {"width_cells": None, "depth_cells": None, "source": "pending_p0_source_mapping"}
        elif kind == "terrain":
            footprint = {"width_cells": 1, "depth_cells": 1, "source": "terrain_tile_convention"}
        elif kind in ("infantry", "vehicle", "aircraft"):
            footprint = {"width_cells": 1, "depth_cells": 1, "source": "inferred_unit"}
        elif kind == "fx":
            footprint = {"width_cells": None, "depth_cells": None, "source": "not_applicable"}
        elif kind == "building":
            footprint = {"width_cells": None, "depth_cells": None, "source": "missing_art_foundation"}

        # Source references.
        dims = None
        bmin = bmax = None
        glb_rel = f"data/ra2_assets/{phase.lower()}_3d/{aid}/{aid}.glb"
        glb_path = os.path.join(ROOT, glb_rel)
        if os.path.exists(glb_path):
            try:
                bounds = glb_bounds(glb_path)
                if bounds:
                    bmin, bmax = bounds
                    dims = {
                        "x": round(bmax[0] - bmin[0], 3),
                        "y": round(bmax[1] - bmin[1], 3),
                        "z": round(bmax[2] - bmin[2], 3),
                    }
            except Exception as exc:  # noqa: BLE001
                errors.append({"id": aid, "error": f"glb bounds: {exc}"})
        else:
            errors.append({"id": aid, "error": "missing glb"})

        source = {
            "kind": "p0_baseline" if phase == "P0" else "ra2_explorer_derived",
            "entity_json": rel(entity_path) if os.path.exists(entity_path) else None,
            "original_asset": None,
            "model_files": [],
            "preview": None,
            "derivation": "p0_procedural_baseline" if phase == "P0" else ("vxl_voxel" if (entity or {}).get("body_format") == "vxl" else "preview_volumetric_lowpoly"),
        }
        if phase in ("P1", "P2") and source_id in p1p2:
            item = p1p2[source_id]
            source["model_files"] = item.get("model_files") or []
            previews = item.get("preview_files") or []
            source["preview"] = previews[0] if previews else None
        elif phase == "P3" and source_id in p3:
            item = p3[source_id]
            source["model_files"] = []
            for key in ("thumbs", "frames"):
                if item.get(key):
                    source["preview"] = item[key][0]
                    break
        if entity:
            for component in entity.get("components") or []:
                if component.get("role") == "body":
                    asset = component.get("asset") or {}
                    source["original_asset"] = asset.get("virtual_path")
                    break

        preview_meta = (entity or {}).get("preview") or {}
        frames = preview_meta.get("frame_count")
        media_kinds = (entity or {}).get("media_kinds") or []
        source_has_animation = bool((isinstance(frames, int) and frames > 1) or ("animation" in media_kinds))

        rig_pose_rel = f"data/ra2_assets/{phase.lower()}_3d/{aid}/rig_pose.png"
        files = {
            "blend": f"data/ra2_assets/{phase.lower()}_3d/{aid}/{aid}.blend",
            "glb": glb_rel,
            "preview": f"data/ra2_assets/{phase.lower()}_3d/{aid}/preview.png",
            "top": f"data/ra2_assets/{phase.lower()}_3d/{aid}/top.png",
            "rig_pose": rig_pose_rel if os.path.exists(os.path.join(ROOT, rig_pose_rel)) else None,
        }
        display_name = (entity or {}).get("display_name") or row.get("名称") or source_id
        internal_name = (entity or {}).get("internal_name") or row.get("名称") or source_id
        assets.append(
            {
                "id": aid,
                "source_id": source_id,
                "phase": phase,
                "kind": kind,
                "usage": (entity or {}).get("usage") or row.get("用途"),
                "display_name": display_name,
                "internal_name": internal_name,
                "original_format": (entity or {}).get("body_format") or row.get("原始格式"),
                "dimensions_m": dims,
                "bbox_m": {"min": [round(v, 3) for v in bmin], "max": [round(v, 3) for v in bmax]} if bmin else None,
                "footprint": footprint,
                "footprint_raw": foundation_raw,
                "source": source,
                "has_animation": False,
                "rigged": files["rig_pose"] is not None,
                "source_has_animation": source_has_animation,
                "source_animation_frames": frames if isinstance(frames, int) else None,
                "source_media_kinds": media_kinds,
                "files": files,
                "rule_hints": {k: rules.get(k) for k in ("cost", "strength", "speed", "tech_level", "prerequisite", "primary", "armor") if rules.get(k) is not None},
            }
        )

    assets.sort(key=lambda a: (a["phase"], a["kind"], a["id"]))
    counts = {
        "total": len(assets),
        "by_phase": dict(sorted(Counter(a["phase"] for a in assets).items())),
        "by_kind": dict(sorted(Counter(a["kind"] for a in assets).items())),
        "by_phase_kind": {f"{p}:{k}": v for (p, k), v in sorted(Counter((a["phase"], a["kind"]) for a in assets).items())},
        "with_source_foundation": sum(1 for a in assets if a["footprint"]["source"] == "ra2_art_foundation"),
        "footprint_pending": sum(1 for a in assets if a["footprint"]["width_cells"] is None and a["kind"] == "building"),
        "source_has_animation": sum(1 for a in assets if a["source_has_animation"]),
        "has_animation": sum(1 for a in assets if a["has_animation"]),
        "rigged": sum(1 for a in assets if a["rigged"]),
        "dimension_errors": len(errors),
    }

    payload = {
        "schema_version": 1,
        "frozen_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "units": "1 unit = 1 meter",
        "axes": "Blender axes: +X forward, +Y left, +Z up; GLB is imported as Godot Y-up",
        "notes": [
            "has_animation=false means the shipped .blend/.glb is static; source_has_animation only records source preview/media metadata.",
            "rigged means rig_pose.png exists; it does not imply an animation clip.",
            "P0 building footprints are pending source/rules mapping; do not guess them.",
            "Original RA2 files are not included; entity_json and original_asset are provenance references only.",
        ],
        "counts": counts,
        "errors": errors,
        "assets": assets,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "id", "phase", "kind", "usage", "display_name", "original_format",
                "size_x_m", "size_y_m", "size_z_m", "footprint_x", "footprint_y", "footprint_source",
                "has_animation", "source_has_animation", "source_animation_frames", "rigged",
                "source_entity_json", "original_asset", "output_dir",
            ]
        )
        for a in assets:
            dims = a["dimensions_m"] or {}
            fp = a["footprint"]
            writer.writerow(
                [
                    a["id"], a["phase"], a["kind"], a["usage"], a["display_name"], a["original_format"],
                    dims.get("x"), dims.get("y"), dims.get("z"),
                    fp.get("width_cells"), fp.get("depth_cells"), fp.get("source"),
                    str(a["has_animation"]).lower(), str(a["source_has_animation"]).lower(), a["source_animation_frames"],
                    str(a["rigged"]).lower(),
                    a["source"]["entity_json"], a["source"]["original_asset"], f"data/ra2_assets/{a['phase'].lower()}_3d/{a['id']}",
                ]
            )

    print(json.dumps(counts, ensure_ascii=False, indent=2))
    if errors:
        print("ERRORS", len(errors), errors[:10])
    print("WROTE", OUT_JSON)
    print("WROTE", OUT_CSV)


if __name__ == "__main__":
    main()
