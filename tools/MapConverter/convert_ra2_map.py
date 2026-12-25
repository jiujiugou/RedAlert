#!/usr/bin/env python3
"""Convert an original Red Alert 2 / Yuri's Revenge map (OpenRA/ra2 repo layout)
into the compact terrain JSON consumed by the Godot Terrain3D map showcase.

Source inputs (NOT redistributed by this repo; download them yourself):
  map.bin   - OpenRA/ra2 `mods/ra2/maps/<map>/map.bin`
              (column-major grid, 3 bytes/tile + 1 byte/cell height + 1 byte/cell resource)
  map.yaml  - OpenRA/ra2 `mods/ra2/maps/<map>/map.yaml` (Title, Author, MapSize, Bounds, Actors)
  tileset   - OpenRA/ra2 `mods/ra2/tilesets/temperat.yaml` (template -> terrain/category mapping)

Example:
  python tools/MapConverter/convert_ra2_map.py \
      --map-dir data/ra2_maps/raw/openra/tournament-2A \
      --tileset data/ra2_maps/tilesets/ra2_temperat.yaml \
      --out data/ra2_maps/converted/ra2_tournament_a.json \
      --preview data/ra2_maps/previews/ra2_tournament_a_preview.png
"""
from __future__ import annotations

import argparse
import json
import math
import re
import struct
from collections import Counter, deque
from pathlib import Path

# Surface codes exported to the Godot generator.
GRASS, DIRT, ROAD, ROCK, SAND, WATER = 0, 1, 2, 3, 4, 5


# --------------------------------------------------------------------------- tileset parsing

def parse_tileset(path: Path) -> dict[int, dict]:
    """Parse OpenRA tileset YAML (tab indented) into template dicts.

    Each template: {id, cats: [str], size: (w, h), tiles: {index: {terrain, Height, RampType}}}
    """
    templates: dict[int, dict] = {}
    section = None
    cur = None
    cur_sub = None
    in_tiles = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip("\r")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip("\t"))
        if indent == 0:
            section = stripped.split(":")[0]
            cur = None
            continue
        if section != "Templates":
            continue
        if indent == 1 and stripped.startswith("Template@"):
            tid = int(stripped.split("@")[1].rstrip(":"))
            cur = {"id": tid, "cats": [], "size": None, "tiles": {}}
            templates[tid] = cur
            in_tiles = False
            cur_sub = None
            continue
        if cur is None:
            continue
        if indent == 2:
            if stripped.startswith("Categories:"):
                cur["cats"] = [x.strip() for x in stripped.split(":", 1)[1].split(",") if x.strip()]
            elif stripped.startswith("Size:"):
                cur["size"] = tuple(int(x) for x in stripped.split(":", 1)[1].split(","))
            elif stripped.startswith("Tiles:"):
                in_tiles = True
            else:
                in_tiles = False
        elif indent == 3 and in_tiles:
            m = re.match(r"(\d+):\s*(\w+)", stripped)
            if m:
                cur_sub = int(m.group(1))
                cur["tiles"][cur_sub] = {"terrain": m.group(2)}
            else:
                in_tiles = False
        elif indent == 4 and in_tiles and cur_sub is not None and ":" in stripped:
            k, v = stripped.split(":", 1)
            cur["tiles"][cur_sub][k.strip()] = v.strip()
    return templates


# --------------------------------------------------------------------------- map parsing

def load_map_bin(path: Path):
    """Returns (w, h, cells) with cells[x][y] = (template_id, sub_index, level, resource)."""
    data = path.read_bytes()
    fmt = data[0]
    if fmt != 2:
        raise ValueError(f"unsupported map.bin tile format {fmt}")
    w, h = struct.unpack_from("<HH", data, 1)
    tiles_off, heights_off, resources_off = struct.unpack_from("<III", data, 5)
    need = max(tiles_off + 3 * w * h, heights_off + w * h if heights_off else 0,
               resources_off + w * h if resources_off else 0)
    if len(data) < need:
        raise ValueError(f"truncated map.bin: {len(data)} < {need}")
    cells = [[None] * h for _ in range(w)]
    for x in range(w):
        col_base = tiles_off + 3 * x * h
        for y in range(h):
            idx = x * h + y
            t, sub = struct.unpack_from("<HB", data, col_base + 3 * y)
            level = data[heights_off + idx] if heights_off else 0
            res = data[resources_off + idx] if resources_off else 0
            cells[x][y] = (t, sub, level, res)
    return w, h, cells


def parse_map_yaml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    info = {}
    for key in ("Title", "Author", "Tileset", "MapSize", "Bounds", "Visibility", "Categories"):
        m = re.search(rf"^{key}:\s*(.*)$", text, re.M)
        if m:
            info[key] = m.group(1).strip()
    info["Actors"] = parse_actors(text)
    return info


def parse_actors(text: str) -> list[tuple[str, int, int]]:
    actors: list[tuple[str, int, int]] = []
    in_actors = False
    cur = None
    for line in text.splitlines():
        s = line.strip()
        if s == "Actors:":
            in_actors = True
            continue
        if in_actors and line and not line[0].isspace():
            in_actors = False
        if not in_actors:
            continue
        if line.startswith("\t") and not line.startswith("\t\t") and s.startswith("Actor"):
            cur = s.split(":", 1)[1].strip()
        elif line.startswith("\t\t") and s.startswith("Location:") and cur:
            try:
                x, y = (int(v) for v in s.split(":", 1)[1].split(","))
                actors.append((cur, x, y))
            except ValueError:
                pass
    return actors


# --------------------------------------------------------------------------- classification

def classify_surface(terrain: str, cats: list[str]) -> int:
    cat_text = " | ".join(cats)
    if terrain == "Water" or "Water" in cat_text or "Shore Pieces" in cat_text or "beach" in cat_text.lower():
        # Shore Pieces on land (Rough/Clear) are sandy beach cells; Water terrain is water.
        if terrain == "Water" or "Shore Pieces" in cat_text or "beach" in cat_text.lower():
            if terrain == "Water":
                return WATER
            return SAND
    if terrain == "Cliff" or "Cliff Set" in cat_text or "Cliff/Water" in cat_text:
        return ROCK
    if terrain in ("Road", "DirtRoad"):
        return ROAD
    if "Sand" in cat_text:
        return SAND
    if "Pavement" in cat_text:
        return ROAD
    if terrain == "Rough" or "GrassRough" in cat_text:
        return DIRT
    return GRASS


def distance_field(mask: list[list[bool]], w: int, h: int) -> list[list[float]]:
    """8-neighbour BFS distance (in cells) to the nearest True cell. Cap 50."""
    inf = 99.0
    dist = [[inf] * h for _ in range(w)]
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in range(h):
            if mask[x][y]:
                dist[x][y] = 0.0
                q.append((x, y))
    while q:
        x, y = q.popleft()
        d = dist[x][y] + 1.0
        if d >= 50:
            continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and dist[nx][ny] > d + 1e-6:
                    dist[nx][ny] = d
                    q.append((nx, ny))
    return dist


def mirror_missing_resources(surface, resource, w, h, mirror: bool):
    """OpenRA/ra2's imported resource layer can miss the 180-degree mirror copies of ore
    fields (the original RA2 preview shows four symmetric fields while map.bin carries two).
    Detect the map's own 180-degree symmetry axis from water cells and fill in the mirror
    copies only where the mirrored cell is empty land. This restores a fair 2-player layout."""
    if not mirror:
        return 0, None
    best = (-1.0, w - 1, h - 1)
    for sx in range(max(0, w - 9), w + 8):
        for sy in range(max(0, h - 9), h + 8):
            ok = tot = 0
            for j in range(h):
                for i in range(w):
                    ni, nj = sx - i, sy - j
                    if 0 <= ni < w and 0 <= nj < h:
                        tot += 1
                        if (surface[i][j] == WATER) == (surface[ni][nj] == WATER):
                            ok += 1
            sc = ok / tot if tot else 0.0
            if sc > best[0]:
                best = (sc, sx, sy)
    _, sx, sy = best
    added = 0
    for j in range(h):
        for i in range(w):
            if resource[i][j] <= 0:
                continue
            ni, nj = sx - i, sy - j
            if 0 <= ni < w and 0 <= nj < h and surface[ni][nj] != WATER and resource[ni][nj] == 0:
                resource[ni][nj] = resource[i][j]
                added += 1
    return added, (sx / 2.0, sy / 2.0, round(best[0], 4))


def connected_components(mask: list[list[bool]], w: int, h: int, min_size: int = 1):
    seen = [[False] * h for _ in range(w)]
    comps = []
    for x in range(w):
        for y in range(h):
            if not mask[x][y] or seen[x][y]:
                continue
            q = deque([(x, y)])
            seen[x][y] = True
            comp = []
            while q:
                cx, cy = q.popleft()
                comp.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and mask[nx][ny] and not seen[nx][ny]:
                            seen[nx][ny] = True
                            q.append((nx, ny))
            if len(comp) >= min_size:
                comps.append(comp)
    return comps


# --------------------------------------------------------------------------- conversion

def convert(map_dir: Path, tileset_path: Path, map_id: str, mirror_resources: bool = True) -> dict:
    tileset = parse_tileset(tileset_path)
    yaml_info = parse_map_yaml(map_dir / "map.yaml")
    fw, fh, full = load_map_bin(map_dir / "map.bin")

    bounds = [int(v) for v in yaml_info.get("Bounds", f"0,0,{fw},{fh}").split(",")]
    bx, by, bw, bh = bounds
    bx = max(0, min(bx, fw - 1))
    by = max(0, min(by, fh - 1))
    bw = max(1, min(bw, fw - bx))
    bh = max(1, min(bh, fh - by))

    # Crop to bounds. Grid arrays are [x][y] internally.
    levels = [[0] * bh for _ in range(bw)]
    surface = [[GRASS] * bh for _ in range(bw)]
    resource = [[0] * bh for _ in range(bw)]
    unknown = Counter()
    for i in range(bw):
        for j in range(bh):
            t, sub, level, res = full[bx + i][by + j]
            tp = tileset.get(t)
            tt = tp["tiles"].get(sub) if tp else None
            if tp is None or tt is None:
                unknown[(t, sub)] += 1
                terrain = ""
                cats: list[str] = []
            else:
                terrain = tt.get("terrain", "")
                cats = tp.get("cats", [])
            surf = classify_surface(terrain, cats)
            levels[i][j] = level
            surface[i][j] = surf
            # Only land resources become ore fields; water "resources" are ignored.
            resource[i][j] = res if surf != WATER else 0
    if unknown:
        raise ValueError(f"unmapped tiles in tileset: {unknown.most_common(8)}")

    # World mapping: uniform cell size; long side maps to 192 m (half extent 96 m).
    half_m = 96.0
    cell_m = (2.0 * half_m) / max(bw, bh)
    width_m = bw * cell_m
    height_m = bh * cell_m
    origin_x = -width_m / 2.0
    origin_z = -height_m / 2.0

    def to_world(i: float, j: float) -> tuple[float, float]:
        return origin_x + (i + 0.5) * cell_m, origin_z + (j + 0.5) * cell_m

    # ---- ore fields: resource columns are one cell apart -> dilate to recover the field blobs.
    added_res, sym = mirror_missing_resources(surface, resource, bw, bh, mirror_resources)
    res_mask = [[resource[i][j] > 0 for j in range(bh)] for i in range(bw)]
    res_dist = distance_field(res_mask, bw, bh)
    ore_mask = [[res_dist[i][j] <= 1.45 and surface[i][j] != WATER for j in range(bh)] for i in range(bw)]
    ore_comps = connected_components(ore_mask, bw, bh, min_size=24)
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

    # ---- actors -> grid cells. Original RA2 actor coordinates are isometric cell coords;
    # auto-fit the affine map (i, j) = ((u+v)/2 + a, (u-v)/2 + b) by scoring tree actors on land.
    actors = yaml_info["Actors"]
    trees_raw = [(x, y, k) for (k, x, y) in actors if k.startswith("tree") or k.startswith("tibtre")]
    spawns_raw = [(x, y) for (k, x, y) in actors if k == "mpspawn"]
    specials_raw = [(k, x, y) for (k, x, y) in actors if k in ("caoild", "caoutp", "caairp", "cahosp")]

    def fit_actor_transform() -> tuple[int, int]:
        if not trees_raw:
            return 0, 0
        us = [u for u, _, _ in trees_raw]
        vs = [v for _, v, _ in trees_raw]
        cu = (min(us) + max(us)) / 2.0
        cv = (min(vs) + max(vs)) / 2.0
        a0 = round(bw / 2.0 - (cu + cv) / 2.0)
        b0 = round(bh / 2.0 - (cu - cv) / 2.0)
        best = (-1.0, a0, b0)
        for a in range(a0 - 8, a0 + 9):
            for b in range(b0 - 8, b0 + 9):
                score = 0.0
                for u, v, _ in trees_raw:
                    i = (u + v) // 2 + a - bx
                    j = (u - v) // 2 + b - by
                    if 0 <= i < bw and 0 <= j < bh:
                        s = surface[i][j]
                        if s in (GRASS, DIRT, SAND):
                            score += 1.0
                        elif s == ROAD:
                            score += 0.25
                if score > best[0]:
                    best = (score, a, b)
        return best[1], best[2]

    act_a, act_b = fit_actor_transform()

    def actor_to_bounds(u: int, v: int) -> tuple[int, int]:
        return (u + v) // 2 + act_a - bx, (u - v) // 2 + act_b - by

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

    tree_cells: dict[tuple[int, int], int] = {}
    tree_skipped = 0
    for u, v, kind in trees_raw:
        i, j = actor_to_bounds(u, v)
        snapped = snap_to_ground(i, j)
        if snapped is None:
            tree_skipped += 1
            continue
        k = 1 if kind.startswith("tibtre") else 0
        tree_cells.setdefault(snapped, k)
    trees = []
    for (i, j), kind in sorted(tree_cells.items()):
        wx, wz = to_world(i, j)
        trees.append({"x": round(wx, 2), "z": round(wz, 2), "kind": kind})

    spawns = []
    for u, v in spawns_raw:
        i, j = actor_to_bounds(u, v)
        if 0 <= i < bw and 0 <= j < bh:
            wx, wz = to_world(i, j)
            spawns.append({"x": round(wx, 3), "z": round(wz, 3), "cell": [i, j]})

    specials = []
    for kind, u, v in specials_raw:
        i, j = actor_to_bounds(u, v)
        if 0 <= i < bw and 0 <= j < bh:
            wx, wz = to_world(i, j)
            specials.append({"type": kind, "x": round(wx, 3), "z": round(wz, 3)})

    # ---- compact export: rows indexed by z (j), columns by x (i).
    heights_rows = [[levels[i][j] for i in range(bw)] for j in range(bh)]
    surface_rows = [[surface[i][j] for i in range(bw)] for j in range(bh)]
    resources_sparse = [
        [i, j, resource[i][j]]
        for i in range(bw) for j in range(bh) if resource[i][j] > 0
    ]

    surf_counts = Counter(surface[i][j] for i in range(bw) for j in range(bh))
    land_levels = Counter(levels[i][j] for i in range(bw) for j in range(bh) if surface[i][j] != WATER)

    data = {
        "format": "redalert-ra2-terrain-v1",
        "id": map_id,
        "title": yaml_info.get("Title", map_id),
        "author": yaml_info.get("Author", ""),
        "tileset": yaml_info.get("Tileset", "TEMPERATE"),
        "source": {
            "repository": "OpenRA/ra2",
            "path": f"mods/ra2/maps/{map_dir.name}",
            "files": ["map.yaml", "map.bin"],
            "tileset_definition": "mods/ra2/tilesets/temperat.yaml",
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
            "base_level": 2,
            "level_step_m": 1.0,
            "water_shallow_m": -0.25,
            "water_deep_step_m": 0.6,
            "water_deep_cells": 4,
        },
        "heights": heights_rows,
        "surface": surface_rows,
        "resources": resources_sparse,
        "ore_fields": ore_fields,
        "spawns": spawns,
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
            "actor_transform": {"a": act_a, "b": act_b},
        },
    }
    # Number of raw resource cells captured by ore fields (diagnostic).
    data["stats"]["ore_field_cells"] = sum(f["cells"] for f in ore_fields)
    return data


# --------------------------------------------------------------------------- preview image

def render_preview(data: dict, out_path: Path, scale: int = 6):
    from PIL import Image, ImageDraw

    w, h = data["grid"]["w"], data["grid"]["h"]
    heights = data["heights"]
    surface = data["surface"]
    water = data["world"]["water_level_m"]
    base = data["world"]["land_base_m"]
    step = data["world"]["level_step_m"]
    base_level = data["world"]["base_level"]
    palette = {
        GRASS: (92, 142, 78), DIRT: (150, 124, 84), ROAD: (122, 116, 106),
        ROCK: (132, 104, 76), SAND: (216, 196, 150), WATER: (52, 102, 168),
    }
    img = Image.new("RGB", (w * scale, h * scale))
    px = img.load()
    res = {(i, j): v for i, j, v in data["resources"]}
    ore = {(round(f["x"]), round(f["z"])) for f in data["ore_fields"]}
    for j in range(h):
        for i in range(w):
            s = surface[j][i]
            if s == WATER:
                # fake depth shading using distance to land
                c = (52, 102, 168)
            else:
                lvl = heights[j][i]
                m = base + (max(lvl, base_level) - base_level) * step
                shade = 0.80 + 0.045 * m
                c = tuple(min(255, int(ch * shade)) for ch in palette[s])
                if (i, j) in res:
                    c = (232, 184, 52) if res[(i, j)] % 2 else (176, 96, 232)
                elif s == GRASS:
                    # soft highlight for trees areas is omitted; preview is terrain only
                    pass
            for dy in range(scale):
                for dx in range(scale):
                    px[i * scale + dx, j * scale + dy] = c
    # contours: draw cliff edges (height jumps >= 2)
    draw = ImageDraw.Draw(img)
    for j in range(h):
        for i in range(w):
            if surface[j][i] == WATER:
                continue
            lv = heights[j][i]
            for dx, dy in ((1, 0), (0, 1)):
                ni, nj = i + dx, j + dy
                if ni < w and nj < h and surface[nj][ni] != WATER and abs(heights[nj][ni] - lv) >= 2:
                    x0 = (i + (0.5 if dx else 0)) * scale
                    y0 = (j + (0.5 if dy else 0)) * scale
                    x1 = x0 + (scale if dx else 0)
                    y1 = y0 + (scale if dy else 0)
                    draw.line((x0, y0, x1, y1), fill=(70, 52, 38), width=max(1, scale // 3))
    # spawns / trees markers
    wd = data["world"]
    for t in data["trees"]:
        ti = (t["x"] - wd["origin_x_m"]) / wd["cell_m"]
        tj = (t["z"] - wd["origin_z_m"]) / wd["cell_m"]
        draw.ellipse((ti * scale - 1, tj * scale - 1, ti * scale + 2, tj * scale + 2),
                     fill=(26, 68, 32))
    for sp in data["spawns"]:
        ti = (sp["x"] - wd["origin_x_m"]) / wd["cell_m"]
        tj = (sp["z"] - wd["origin_z_m"]) / wd["cell_m"]
        draw.ellipse((ti * scale - 4, tj * scale - 4, ti * scale + 4, tj * scale + 4),
                     outline=(255, 60, 60), width=2)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map-dir", required=True, help="directory with map.yaml and map.bin")
    ap.add_argument("--tileset", required=True, help="OpenRA/ra2 tileset yaml (temperat.yaml)")
    ap.add_argument("--out", required=True, help="output terrain JSON path")
    ap.add_argument("--id", default=None, help="map id (default: ra2_<dir name>)")
    ap.add_argument("--preview", default=None, help="optional preview PNG path")
    ap.add_argument("--no-mirror-resources", action="store_true",
                    help="do not fill 180-degree mirror copies of missing ore-field cells")
    args = ap.parse_args()

    map_dir = Path(args.map_dir)
    tileset = Path(args.tileset)
    map_id = args.id or ("ra2_" + re.sub(r"[^a-z0-9]+", "_", map_dir.name.lower()).strip("_"))
    data = convert(map_dir, tileset, map_id, mirror_resources=not args.no_mirror_resources)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    if args.preview:
        render_preview(data, Path(args.preview))

    st = data["stats"]
    print(f"converted {data['title']} ({data['author']}): grid={data['grid']['w']}x{data['grid']['h']} "
          f"cell={data['world']['cell_m']}m -> {out} ({out.stat().st_size / 1024:.1f} KiB)")
    print("  surfaces:", st["surface_counts"])
    print("  land levels:", st["land_levels"])
    print("  ore fields:", data["ore_fields"])
    print("  spawns:", data["spawns"])
    print("  trees:", st["trees_placed"], "/", st["trees_actors"], "skipped", st["trees_skipped"],
          "actor transform:", st["actor_transform"])
    print("  specials:", data["specials"])


if __name__ == "__main__":
    main()
