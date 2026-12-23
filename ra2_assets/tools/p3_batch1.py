"""P3 batch 1: generic low-poly volumetric models from preview sprites.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p3_batch1.py
Optional filter (ids or lowercase substrings):
  ... p3_batch1.py -- adog caarmy
"""
from __future__ import annotations

import json
import math
import os
import sys
import traceback

import bpy
import numpy as np

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

ASSETS_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, ".."))
DATA_ROOT = os.path.join(ASSETS_ROOT, "ra2_explorer_data", "data")
MANIFEST = os.path.join(ASSETS_ROOT, "p3_manifest.json")
OUT_ROOT = os.path.join(ASSETS_ROOT, "p3_3d")
REPORT = os.path.join(ASSETS_ROOT, "p3_batch1_report.json")

GRID = 14
BATCH = 90

BOX_FACES = (
    (0, 3, 2, 1),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (3, 2, 6, 7),
    (0, 4, 7, 3),
    (1, 2, 6, 5),
)


def pick_preview(item):
    for key in ("thumbs", "frames"):
        for rel in item.get(key) or []:
            path = os.path.join(DATA_ROOT, rel.replace("/", os.sep))
            if os.path.exists(path):
                return path
    return None


def load_image(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    if w <= 0 or h <= 0:
        raise RuntimeError("empty image")
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    arr = arr.reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(img)
    return arr


def quantize(v):
    v = int(round(float(v) / 64.0)) * 64
    return max(0, min(255, v))


def make_flat_material(rgb, rough=0.78):
    name = "P3Q_%02X%02X%02X" % rgb
    if name in pc.MATS:
        return pc.MATS[name]
    mat = bpy.data.materials.new("MAT_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    lin = pc._linear(rgb)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = 0.0
    mat.diffuse_color = (*lin, 1.0)
    mat.roughness = rough
    pc.MATS[name] = mat
    return mat


def analyze(arr, grid):
    h, w = arr.shape[:2]
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    use_alpha = float(alpha.min()) < 0.6
    if use_alpha:
        mask = alpha > 0.25
        bg = None
    else:
        corners = np.concatenate([
            rgb[:3, :3].reshape(-1, 3), rgb[:3, -3:].reshape(-1, 3),
            rgb[-3:, :3].reshape(-1, 3), rgb[-3:, -3:].reshape(-1, 3),
        ])
        bg = np.median(corners, axis=0)
        dist = np.abs(rgb - bg).max(axis=2)
        mask = dist > 0.10
    if mask.mean() < 0.005:
        lum = rgb.mean(axis=2)
        mask = np.abs(lum - np.median(lum)) > 0.06
    if mask.mean() < 0.005:
        mask = np.ones((h, w), dtype=bool)
    rows, cols = np.where(mask)
    if len(rows) == 0:
        return None
    y0, y1 = rows.min(), rows.max() + 1
    x0, x1 = cols.min(), cols.max() + 1
    # trim a little empty padding keeping silhouette tight
    crop_mask = mask[y0:y1, x0:x1]
    crop_rgb = rgb[y0:y1, x0:x1]
    ch, cw = crop_mask.shape
    occ = np.zeros((grid, grid), dtype=bool)
    col = np.zeros((grid, grid, 3), dtype=np.float32)
    for gy in range(grid):
        sy0 = int(gy * ch / grid)
        sy1 = max(sy0 + 1, int((gy + 1) * ch / grid))
        for gx in range(grid):
            sx0 = int(gx * cw / grid)
            sx1 = max(sx0 + 1, int((gx + 1) * cw / grid))
            m = crop_mask[sy0:sy1, sx0:sx1]
            if m.mean() >= 0.32:
                occ[gy, gx] = True
                px = crop_rgb[sy0:sy1, sx0:sx1][m]
                col[gy, gx] = np.median(px, axis=0)
    if occ.sum() < 3:
        # fallback: keep all cells with any foreground
        for gy in range(grid):
            sy0 = int(gy * ch / grid)
            sy1 = max(sy0 + 1, int((gy + 1) * ch / grid))
            for gx in range(grid):
                sx0 = int(gx * cw / grid)
                sx1 = max(sx0 + 1, int((gx + 1) * cw / grid))
                m = crop_mask[sy0:sy1, sx0:sx1]
                if m.any():
                    occ[gy, gx] = True
                    px = crop_rgb[sy0:sy1, sx0:sx1][m]
                    col[gy, gx] = np.median(px, axis=0)
    if occ.sum() == 0:
        occ[grid // 2, grid // 2] = True
        col[grid // 2, grid // 2] = (0.6, 0.6, 0.6)
    return occ, col, cw / float(ch), bg


def fill_gaps(occ, col, kind):
    grid = occ.shape[0]
    grow = 2 if kind != "infantry" else 1
    out = occ.copy()
    for gy in range(grid):
        xs = np.where(occ[gy])[0]
        if len(xs) < 2:
            continue
        for gx in range(int(xs.min()), int(xs.max()) + 1):
            if not occ[gy, gx]:
                lo = gx - 1
                while lo >= 0 and not occ[gy, lo]:
                    lo -= 1
                hi = gx + 1
                while hi < grid and not occ[gy, hi]:
                    hi += 1
                if lo >= 0 and hi < grid and (hi - lo - 1) <= grow:
                    out[gy, gx] = True
                    arr = col[gy, gx]
                    for c in range(3):
                        arr[c] = 0.5 * (col[gy, lo, c] + col[gy, hi, c])
    if kind != "infantry":
        for gx in range(grid):
            ys = np.where(out[:, gx])[0]
            if len(ys) < 2:
                continue
            for gy in range(int(ys.min()), int(ys.max()) + 1):
                if not out[gy, gx]:
                    out[gy, gx] = True
                    col[gy, gx] = col[ys.min(), gx]
    return out


def build_relief(asset_id, item, occ, col, aspect, failed=False):
    kind = item.get("kind", "building")
    grid = occ.shape[0]
    if failed:
        width_y = 6.0
        height_z = 3.0
        depth = 4.0
        occ = np.zeros((grid, grid), dtype=bool)
        occ[grid - 4:grid - 1, 2:grid - 2] = True
        col = np.zeros((grid, grid, 3), dtype=np.float32)
        col[:] = (0.55, 0.55, 0.55)
    elif kind == "infantry":
        height_z = 1.8
        width_y = max(0.35, min(1.8, 1.8 * aspect))
        depth = max(0.32, min(0.75, width_y * 0.6))
    else:
        long_side = 12.0
        if aspect >= 1.0:
            width_y = long_side
            height_z = max(2.0, min(14.0, long_side / aspect))
        else:
            height_z = long_side
            width_y = max(2.0, min(12.0, long_side * aspect))
        depth = max(2.0, min(8.0, width_y * 0.55))
        # very small props (lamp posts, hydrants, flags) stay slender
        if height_z > width_y * 2.0:
            depth = max(0.6, min(depth, width_y * 0.8))

    cy = width_y / grid
    cz = height_z / grid
    used = {}
    verts = []
    faces = []
    face_mat = []

    row_width = np.array([int(occ[gy].sum()) for gy in range(grid)], dtype=np.float32)
    max_width = max(1.0, float(row_width.max()))
    row_thick = depth * (0.76 + 0.24 * np.sqrt(row_width / max_width))

    for gy in range(grid):
        row = occ[gy]
        xs = np.where(row)[0]
        if len(xs) == 0:
            continue
        rmin, rmax = int(xs.min()), int(xs.max())
        rmid = 0.5 * (rmin + rmax)
        rhalf = max(0.5, 0.5 * (rmax - rmin + 1))
        z0 = (grid - 1 - gy) * cz
        z1 = z0 + cz
        for gx in xs:
            rgb01 = col[gy, gx]
            lum = float(rgb01.mean())
            q = (quantize(rgb01[0] * 255.0), quantize(rgb01[1] * 255.0), quantize(rgb01[2] * 255.0))
            mi = used.get(q)
            if mi is None:
                mi = len(used)
                used[q] = mi
            thick = max(depth * 0.25, float(row_thick[gy]) * (0.9 + 0.2 * lum))
            y0 = -width_y * 0.5 + gx * cy
            y1 = y0 + cy
            x0 = -thick * 0.5
            x1 = thick * 0.5
            base = len(verts)
            verts.extend([
                (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
            ])
            for f in BOX_FACES:
                faces.append(tuple(base + i for i in f))
                face_mat.append(mi)

    mesh = bpy.data.meshes.new(asset_id + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for q, _ in sorted(used.items(), key=lambda kv: kv[1]):
        mesh.materials.append(make_flat_material(q))
    for poly, mi in zip(mesh.polygons, face_mat):
        poly.material_index = mi
    ob = bpy.data.objects.new(asset_id, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def asset_stats(asset_id, ob):
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for c in ob.bound_box:
        p = c
        for i in range(3):
            lo[i] = min(lo[i], p[i])
            hi[i] = max(hi[i], p[i])
    print(f"P3_STATS {asset_id} objects=1 tris={tris} size=({hi[0]-lo[0]:.2f},{hi[1]-lo[1]:.2f},{hi[2]-lo[2]:.2f}) z=[{lo[2]:.2f},{hi[2]:.2f}]")
    return tris


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    with open(MANIFEST, "r", encoding="utf-8") as fh:
        items = json.load(fh)["items"][:BATCH]
    if argv:
        items = [it for it in items if any(a.lower() in it["id"].lower() for a in argv)]

    results = []
    ok = 0
    failed = 0
    for idx, item in enumerate(items):
        aid = item["id"].lower()
        entry = {"id": item["id"], "kind": item.get("kind"), "status": "ok"}
        try:
            pc.reset_scene()
            path = pick_preview(item)
            if path is None:
                raise FileNotFoundError("no preview image")
            arr = load_image(path)
            grid = 12 if item.get("kind") == "infantry" else GRID
            res = analyze(arr, grid)
            if res is None:
                raise RuntimeError("no foreground pixels")
            occ, col, aspect, bg = res
            occ = fill_gaps(occ, col, item.get("kind", "building"))
            ob = build_relief(aid, item, occ, col, aspect)
            entry["preview"] = os.path.basename(path)
        except Exception as exc:
            traceback.print_exc()
            entry["error"] = str(exc)
            try:
                pc.reset_scene()
            except Exception:
                pass
            ob = build_relief(aid, item, None, None, 1.0, failed=True)
            entry["status"] = "placeholder"
            failed += 1
        try:
            tris = asset_stats(aid, ob)
            entry["tris"] = tris
            out_dir = pc.finish_asset(aid, out_root=OUT_ROOT, preview_size=(640, 480), top_size=(512, 512))
            bak = os.path.join(out_dir, aid + ".blend1")
            if os.path.exists(bak):
                os.remove(bak)
            if entry["status"] == "ok":
                ok += 1
        except Exception as exc:
            traceback.print_exc()
            entry["status"] = "failed"
            entry["error"] = entry.get("error", "") + " | finish: " + str(exc)
            failed += 1
        results.append(entry)
        print(f"P3_PROGRESS {idx + 1}/{len(items)} {aid} {entry['status']}")

    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump({"total": len(items), "ok": ok, "failed": failed, "items": results}, fh, ensure_ascii=False, indent=2)
    print(f"P3_BATCH_DONE total={len(items)} ok={ok} failed={failed}")


if __name__ == "__main__":
    main()
