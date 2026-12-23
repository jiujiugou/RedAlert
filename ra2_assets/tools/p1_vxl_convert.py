from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

import bpy

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import p0_common as common

ASSETS_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, ".."))
MODEL_ROOT = os.path.join(ASSETS_ROOT, "ra2_explorer_data", "data", "models", "entities")
ENTITY_ROOT = os.path.join(ASSETS_ROOT, "ra2_explorer_data", "data", "entities", "zh-CN")

PHASES = {
    "P1": ["AEGIS", "APOC", "BFRT", "BEAG", "AMCV"],
    "P2": ["AMBU", "APACHE", "CAR"],
}


def discover_vxl_ids():
    if not os.path.isdir(MODEL_ROOT):
        return []
    return sorted(
        name for name in os.listdir(MODEL_ROOT)
        if os.path.isdir(os.path.join(MODEL_ROOT, name))
        and os.path.isfile(os.path.join(MODEL_ROOT, name, "0.json"))
    )


def entity_phase(entity_id, info=None):
    if info is None:
        info = load_entity(entity_id)
    usage = info.get("usage")
    if usage in ("buildable", "hero"):
        return "P1"
    if usage in ("scenario", "tech"):
        return "P2"
    return "P1"


def phase_out_root(phase):
    return os.path.join(ASSETS_ROOT, phase.lower() + "_3d")


def srgb_to_linear(value):
    c = value / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def load_model(entity_id):
    path = os.path.join(MODEL_ROOT, entity_id, "0.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_entity(entity_id):
    path = os.path.join(ENTITY_ROOT, entity_id + ".json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


ALL_IDS = discover_vxl_ids() or (PHASES["P1"] + PHASES["P2"])
PHASE_OF = {eid: phase for phase, ids in PHASES.items() for eid in ids}
for _eid in ALL_IDS:
    PHASE_OF.setdefault(_eid, entity_phase(_eid))


def voxel_color(v):
    return (int(v[4]), int(v[5]), int(v[6]))


def voxel_grid(data):
    voxels = data.get("voxels") or []
    if not voxels:
        raise RuntimeError("model JSON has no voxels")
    size = float(voxels[0][3])
    bounds = data.get("bounds") or {}
    xmin = float(bounds["min"][0])
    ymin = float(bounds["min"][1])
    zmin = float(bounds["min"][2])
    grid = {}
    for v in voxels:
        s = float(v[3])
        if abs(s - size) > 1e-4:
            continue
        ix = int(round((float(v[0]) - xmin) / size - 0.5))
        iy = int(round((float(v[1]) - ymin) / size - 0.5))
        iz = int(round((float(v[2]) - zmin) / size - 0.5))
        grid[(ix, iy, iz)] = voxel_color(v)
    if not grid:
        raise RuntimeError("no usable voxels")
    return grid, size, (xmin, ymin, zmin)


def coarsen(grid, factor):
    if factor <= 1:
        return grid
    buckets = defaultdict(Counter)
    for (ix, iy, iz), col in grid.items():
        buckets[(ix // factor, iy // factor, iz // factor)][col] += 1
    return {key: cnt.most_common(1)[0][0] for key, cnt in buckets.items()}


def merge_faces(grid):
    axis_uv = {0: (1, 2), 1: (0, 2), 2: (0, 1)}
    plane_groups = defaultdict(set)
    for (ix, iy, iz), col in grid.items():
        pos = (ix, iy, iz)
        for axis in range(3):
            for sign in (1, -1):
                neighbor = list(pos)
                neighbor[axis] += sign
                if tuple(neighbor) in grid:
                    continue
                plane = pos[axis] + (1 if sign > 0 else 0)
                u, v = axis_uv[axis]
                plane_groups[(axis, sign, plane, col)].add((pos[u], pos[v]))
    rects = []
    for (axis, sign, plane, col), cells in plane_groups.items():
        visited = set()
        for u, v in sorted(cells):
            if (u, v) in visited:
                continue
            w = 1
            while (u + w, v) in cells and (u + w, v) not in visited:
                w += 1
            h = 1
            while True:
                row = [(u + du, v + h) for du in range(w)]
                if all(c in cells and c not in visited for c in row):
                    h += 1
                else:
                    break
            for du in range(w):
                for dv in range(h):
                    visited.add((u + du, v + dv))
            rects.append((axis, sign, plane, col, u, u + w, v, v + h))
    return rects


def build_mesh(entity_id, data, max_tris=100000):
    raw_grid, size, origin = voxel_grid(data)
    factor = 1
    grid = raw_grid
    rects = merge_faces(grid)
    tri_count = len(rects) * 2
    while tri_count > max_tris and factor < 8:
        factor += 1
        grid = coarsen(raw_grid, factor)
        rects = merge_faces(grid)
        tri_count = len(rects) * 2
    print(f"[{entity_id}] voxels={len(raw_grid)} coarsen={factor} quads={len(rects)} tris={tri_count}")

    scaled = size * factor
    colors = sorted({r[3] for r in rects})
    color_index = {c: i for i, c in enumerate(colors)}

    verts = []
    vert_index = {}

    def vid(key):
        idx = vert_index.get(key)
        if idx is None:
            idx = len(verts)
            vert_index[key] = idx
            verts.append((key[0] * scaled, key[1] * scaled, key[2] * scaled))
        return idx

    faces = []
    face_mat = []
    for axis, sign, plane, col, u0, u1, v0, v1 in rects:
        mat_idx = color_index[col]
        if axis == 0:
            quad = [(plane, u0, v0), (plane, u1, v0), (plane, u1, v1), (plane, u0, v1)]
        elif axis == 1:
            quad = [(u0, plane, v0), (u0, plane, v1), (u1, plane, v1), (u1, plane, v0)]
        else:
            quad = [(u0, v0, plane), (u1, v0, plane), (u1, v1, plane), (u0, v1, plane)]
        if sign < 0:
            quad.reverse()
        faces.append(tuple(vid(k) for k in quad))
        face_mat.append(mat_idx)

    xs = [p[0] for p in grid]
    ys = [p[1] for p in grid]
    zs = [p[2] for p in grid]
    min_x = min(xs) * scaled
    max_x = (max(xs) + 1) * scaled
    min_y = min(ys) * scaled
    max_y = (max(ys) + 1) * scaled
    min_z = min(zs) * scaled
    shift = (-(min_x + max_x) * 0.5, -(min_y + max_y) * 0.5, -min_z)

    verts = [(v[0] + shift[0], v[1] + shift[1], v[2] + shift[2]) for v in verts]

    mesh = bpy.data.meshes.new(entity_id + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.validate()

    for col in colors:
        mat = bpy.data.materials.new("VXL_RGB_%02X%02X%02X" % col)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        lin = tuple(srgb_to_linear(c) for c in col)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.68
            bsdf.inputs["Metallic"].default_value = 0.0
        mat.diffuse_color = (*lin, 1.0)
        mat.roughness = 0.68
        mat.metallic = 0.0
        mesh.materials.append(mat)

    for poly, mi in zip(mesh.polygons, face_mat):
        poly.material_index = mi
        poly.use_smooth = False

    ob = bpy.data.objects.new(entity_id, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob, {"quads": len(faces), "tris": len(faces) * 2, "factor": factor, "voxels": len(raw_grid), "colors": len(colors)}


def convert_entity(entity_id, out_root=None, max_tris=100000, render=True):
    eid = entity_id.upper()
    data = load_model(eid)
    info = load_entity(eid)

    common.reset_scene()
    ob, stats = build_mesh(eid, data, max_tris=max_tris)
    ob["source_entity"] = eid
    ob["display_name"] = str(info.get("display_name", ""))
    ob["internal_name"] = str(info.get("internal_name", ""))
    ob["voxel_count"] = stats["voxels"]
    ob["tri_count"] = stats["tris"]

    scene = bpy.context.scene
    scene["asset_id"] = eid
    scene["source_voxels"] = stats["voxels"]

    if out_root is None:
        out_root = phase_out_root(PHASE_OF.get(eid) or entity_phase(eid, info))
    out_root = os.path.abspath(out_root)
    os.makedirs(out_root, exist_ok=True)
    if render:
        out_dir = common.finish_asset(eid.lower(), out_root=out_root)
    else:
        out_dir = os.path.join(out_root, eid.lower())
        os.makedirs(out_dir, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, eid.lower() + ".blend"))
        bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, eid.lower() + ".glb"))
    stats["out_dir"] = out_dir
    return stats


def parse_args(argv):
    ap = argparse.ArgumentParser(description="Convert RA2 Explorer VXL JSON models to Blender assets")
    ap.add_argument("--ids", default="", help="comma separated entity ids, e.g. AEGIS,APOC")
    ap.add_argument("--phase", default="", choices=["", "P1", "P2", "ALL"], help="convert a preset phase list")
    ap.add_argument("--out-root", default="", help="override output root directory")
    ap.add_argument("--max-tris", type=int, default=100000)
    ap.add_argument("--no-render", action="store_true")
    return ap.parse_args(argv)


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    args = parse_args(argv)

    ids = []
    if args.ids:
        ids.extend([i.strip().upper() for i in args.ids.split(",") if i.strip()])
    if args.phase:
        if args.phase == "ALL":
            ids.extend(ALL_IDS)
        else:
            ids.extend([eid for eid in ALL_IDS if PHASE_OF.get(eid) == args.phase])
    if not ids:
        ids = list(ALL_IDS)
    seen = set()
    ids = [i for i in ids if not (i in seen or seen.add(i))]

    out_root = os.path.abspath(args.out_root) if args.out_root else None
    results = []
    for eid in ids:
        try:
            stats = convert_entity(eid, out_root=out_root, max_tris=args.max_tris, render=not args.no_render)
            stats["entity"] = eid
            results.append(stats)
            print(f"VXL_OK {eid} tris={stats['tris']} quads={stats['quads']} voxels={stats['voxels']} dir={stats['out_dir']}")
        except Exception as exc:
            import traceback
            traceback.print_exc()
            print(f"VXL_FAIL {eid} error={exc}")
            results.append({"entity": eid, "error": str(exc)})
    print("VXL_SUMMARY " + json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
