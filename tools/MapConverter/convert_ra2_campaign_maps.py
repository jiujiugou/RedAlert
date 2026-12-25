#!/usr/bin/env python3
"""Batch-convert original Red Alert 2 campaign `.map` files into terrain JSON.

Usage:
  python tools/MapConverter/convert_ra2_campaign_maps.py \
      --input data/ra2_maps/raw/campaign \
      --tilesets data/ra2_maps/tilesets \
      --out-dir data/ra2_maps/converted/campaign \
      --preview-dir data/ra2_maps/previews/campaign

The output JSON matches the format consumed by Ra2OfficialMapGenerator.cs
(the same format produced by tools/MapConverter/convert_ra2_map.py for OpenRA map.bin).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_ra2_map as C  # noqa: E402
import ra2_map_parser as P  # noqa: E402

GRASS, DIRT, ROAD, ROCK, SAND, WATER = C.GRASS, C.DIRT, C.ROAD, C.ROCK, C.SAND, C.WATER

TILESET_FILES = {
    "TEMPERATE": "ra2_temperat.yaml",
    "URBAN": "ra2_urban.yaml",
    "SNOW": "ra2_snow.yaml",
}


def convert_map(map_path: Path, tileset_path: Path, map_id: str, mirror_resources: bool = False) -> dict:
    tileset = C.parse_tileset(tileset_path)
    parsed = P.parse_ra2_map(map_path, tileset)
    surf_full = P.tile_surface(parsed, tileset, C.classify_surface)

    fw, fh = parsed["grid_w"], parsed["grid_h"]
    # Campaign maps contain scripted/playable areas outside LocalSize (e.g. all11t has its
    # starting base below the LocalSize rectangle), so keep the complete map grid.
    bx, by, bw, bh = 0, 0, fw, fh

    levels = [[0] * bh for _ in range(bw)]
    surface = [[GRASS] * bh for _ in range(bw)]
    resource = [[0] * bh for _ in range(bw)]
    for i in range(bw):
        for j in range(bh):
            x, y = bx + i, by + j
            levels[i][j] = parsed["levels"][x][y]
            s = surf_full[x][y]
            surface[i][j] = s
            resource[i][j] = parsed["resource"][x][y] if s != WATER else 0

    half_m = 96.0
    cell_m = (2.0 * half_m) / max(bw, bh)
    width_m = bw * cell_m
    height_m = bh * cell_m
    origin_x = -width_m / 2.0
    origin_z = -height_m / 2.0

    def to_world(i: float, j: float) -> tuple[float, float]:
        return origin_x + (i + 0.5) * cell_m, origin_z + (j + 0.5) * cell_m

    added_res, sym = C.mirror_missing_resources(surface, resource, bw, bh, mirror_resources)
    res_mask = [[resource[i][j] > 0 for j in range(bh)] for i in range(bw)]
    res_dist = C.distance_field(res_mask, bw, bh)
    ore_mask = [[res_dist[i][j] <= 1.45 and surface[i][j] != WATER for j in range(bh)] for i in range(bw)]
    ore_comps = C.connected_components(ore_mask, bw, bh, min_size=16)
    ore_fields = []
    for comp in ore_comps:
        cx = sum(p[0] for p in comp) / len(comp)
        cy = sum(p[1] for p in comp) / len(comp)
        wx, wz = to_world(cx, cy)
        radius = math.sqrt(len(comp) / math.pi) * cell_m * 1.12
        res_vals = [resource[i][j] for i, j in comp if resource[i][j] > 0]
        non_ore = sum(1 for v in res_vals if v != 1)
        rich = bool(res_vals) and (non_ore / len(res_vals)) > 0.75
        ore_fields.append({
            "x": round(wx, 3), "z": round(wz, 3), "r": round(radius, 3),
            "rich": rich, "cells": len(comp), "samples": len(res_vals),
        })
    ore_fields.sort(key=lambda f: -f["cells"])

    def to_bounds(u: int, v: int) -> tuple[int, int] | None:
        i, j = u - bx, v - by
        if 0 <= i < bw and 0 <= j < bh:
            return i, j
        return None

    def snap_to_ground(i: int, j: int) -> tuple[int, int] | None:
        for r in (0, 1):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if r == 1 and abs(dx) != 1 and abs(dy) != 1:
                        continue
                    ni, nj = i + dx, j + dy
                    if 0 <= ni < bw and 0 <= nj < bh:
                        if surface[ni][nj] in (GRASS, DIRT, SAND) and not ore_mask[ni][nj]:
                            return ni, nj
        return None

    trees_raw = [
        (name, u, v)
        for (name, u, v) in parsed["terrain_actors"]
        if name.startswith("tree") or name.startswith("tibtre")
    ]
    tree_cells: dict[tuple[int, int], int] = {}
    tree_skipped = 0
    for name, u, v in trees_raw:
        ij = to_bounds(u, v)
        if ij is None:
            tree_skipped += 1
            continue
        snapped = snap_to_ground(*ij)
        if snapped is None:
            tree_skipped += 1
            continue
        tree_cells.setdefault(snapped, 1 if name.startswith("tibtre") else 0)
    trees = []
    for (i, j), kind in sorted(tree_cells.items()):
        wx, wz = to_world(i, j)
        trees.append({"x": round(wx, 2), "z": round(wz, 2), "kind": kind})

    # Campaign waypoints 0..7 are script waypoints, not multiplayer spawns. Keep them as
    # metadata only; the terrain showcase does not need spawn markers.
    spawns = []
    waypoints = []
    for wp, u, v in parsed["waypoints"]:
        ij = to_bounds(u, v)
        if ij is None:
            continue
        i, j = ij
        wx, wz = to_world(i, j)
        waypoints.append({"id": wp, "x": round(wx, 3), "z": round(wz, 3), "cell": [i, j]})
    waypoints.sort(key=lambda w: w["id"])

    specials = []
    for kind, u, v in parsed["specials"]:
        ij = to_bounds(u, v)
        if ij is None:
            continue
        i, j = ij
        wx, wz = to_world(i, j)
        specials.append({"type": kind, "x": round(wx, 3), "z": round(wz, 3)})

    heights_rows = [[levels[i][j] for i in range(bw)] for j in range(bh)]
    surface_rows = [[surface[i][j] for i in range(bw)] for j in range(bh)]
    resources_sparse = [
        [i, j, resource[i][j]]
        for i in range(bw) for j in range(bh) if resource[i][j] > 0
    ]

    surf_counts = Counter(surface[i][j] for i in range(bw) for j in range(bh))
    land_levels = Counter(levels[i][j] for i in range(bw) for j in range(bh) if surface[i][j] != WATER)
    if land_levels:
        min_land_level = min(land_levels)
        max_land_level = max(land_levels)
    else:
        min_land_level = max_land_level = 2
    base_level = min(2, min_land_level)
    level_span = max(1, max_land_level - base_level)
    level_step_m = max(0.5, min(4.0, (8.5 - 0.8) / level_span))
    basic = parsed["basic"]
    stem = map_path.stem.lower()
    title = basic.get("Name") or f"RA2 Campaign {stem.upper()}"
    group = map_path.parent.name
    tileset_info = tileset_path.name

    data = {
        "format": "redalert-ra2-terrain-v1",
        "id": map_id,
        "title": title,
        "author": "Westwood Studios",
        "tileset": parsed["theater"],
        "source": {
            "repository": "original RA2 campaign map",
            "path": f"ra2_maps/raw/campaign/{group}/{map_path.name}",
            "files": [map_path.name],
            "tileset_definition": tileset_info,
            "original_size": [parsed["full_w"], parsed["full_h"]],
            "local_size": parsed["local"],
            "theater": parsed["theater"],
        },
        "source_map_size": [fw, fh],
        "source_bounds": [bx, by, bw, bh],
        "grid": {"w": bw, "h": bh},
        "world": {
            "half_extent_m": half_m,
            "cell_m": round(cell_m, 6),
            "origin_x_m": round(origin_x, 5),
            "origin_z_m": round(origin_z, 5),
            "water_level_m": 0.0,
            "land_base_m": 0.8,
            "base_level": base_level,
            "level_step_m": round(level_step_m, 4),
            "water_shallow_m": -0.25,
            "water_deep_step_m": 0.6,
            "water_deep_cells": 4,
        },
        "heights": heights_rows,
        "surface": surface_rows,
        "resources": resources_sparse,
        "ore_fields": ore_fields,
        "spawns": spawns,
        "waypoints": waypoints,
        "trees": trees,
        "specials": specials,
        "stats": {
            "surface_counts": {
                "grass": surf_counts[GRASS], "dirt": surf_counts[DIRT], "road": surf_counts[ROAD],
                "rock": surf_counts[ROCK], "sand": surf_counts[SAND], "water": surf_counts[WATER],
            },
            "land_levels": {str(k): v for k, v in sorted(land_levels.items())},
            "resource_cells_land": len(resources_sparse),
            "resource_mirror_added": added_res,
            "symmetry_center_cells": sym,
            "trees_actors": len(trees_raw),
            "trees_placed": len(trees),
            "trees_skipped": tree_skipped,
            "waypoints_count": len(waypoints),
            "actor_transform": {"a": 0, "b": 0},
            "actor_mapping": "mapcell(U,V)",
            "unknown_tiles": int(sum(parsed["unknown_tiles"].values())),
            "overlay_types": {str(k): v for k, v in parsed["overlay_counts"].most_common(8)},
        },
    }
    data["stats"]["ore_field_cells"] = sum(f["cells"] for f in ore_fields)
    return data


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, help="root directory containing campaign map subdirectories")
    ap.add_argument("--tilesets", required=True, help="directory containing ra2_temperat/urban/snow.yaml")
    ap.add_argument("--out-dir", required=True, help="output directory for terrain JSON files")
    ap.add_argument("--preview-dir", default=None, help="optional directory for preview PNGs")
    ap.add_argument("--id-prefix", default="ra2_")
    ap.add_argument("--only", default=None, help="only convert maps whose stem matches (comma separated)")
    args = ap.parse_args()

    root = Path(args.input)
    tilesets_dir = Path(args.tilesets)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    only = set(x.lower() for x in args.only.split(",")) if args.only else None

    maps = sorted(p for p in root.rglob("*.map") if p.is_file())
    for map_path in maps:
        if only and map_path.stem.lower() not in only:
            continue
        # Quick theater pre-scan to choose the right tileset file.
        text = map_path.read_text(encoding="latin-1")
        sec = P.parse_ini_sections(text)
        theater = sec.get("Map", {}).get("Theater", "TEMPERATE").upper()
        ts_file = TILESET_FILES.get(theater)
        if ts_file is None:
            print(f"SKIP {map_path}: unknown theater {theater}")
            continue
        ts_path = tilesets_dir / ts_file
        if not ts_path.exists():
            raise FileNotFoundError(f"missing tileset {ts_path}")
        stem = map_path.stem.lower()
        map_id = args.id_prefix + stem
        try:
            data = convert_map(map_path, ts_path, map_id, mirror_resources=False)
        except Exception as exc:
            print(f"FAIL {map_path}: {exc}")
            raise
        out = out_dir / f"{map_id}.json"
        out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
        if args.preview_dir:
            prev = Path(args.preview_dir) / f"{map_id}.png"
            C.render_preview(data, prev, scale=4)
        st = data["stats"]
        print(
            f"{map_id}: {data['tileset']} grid={data['grid']['w']}x{data['grid']['h']} "
            f"surface={st['surface_counts']} oreFields={len(data['ore_fields'])} "
            f"trees={st['trees_placed']}/{st['trees_actors']} spawns={len(data['spawns'])} "
            f"unknown={st['unknown_tiles']} -> {out}"
        )


if __name__ == "__main__":
    main()
