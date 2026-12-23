"""P3 batch 4 (items[270:342]): 72 civilian buildings / infantry from SHP previews.

Unified low-poly voxel scheme:
- load preferred preview (thumb, else first existing frame, else placeholder)
- segment foreground by alpha (fallback: corner background colour)
- sample silhouette + colour on a 5..16 x 16 grid
- extrude each filled cell into a rounded-depth voxel column (real volume, base Z=0, front +X)
- quantize cell colours into a few materials via k-means
Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p3_batch4.py
Optional ids:  ... p3_batch4.py -- CAWASH13 CLNT
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import traceback

import bpy
import numpy as np

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

ROOT = os.path.abspath(os.path.join(TOOLS_DIR, ".."))
MANIFEST = os.path.join(ROOT, "p3_manifest.json")
PREVIEW_ROOT = os.path.join(ROOT, "ra2_explorer_data", "data")
OUT_ROOT = os.path.join(ROOT, "p3_3d")
REPORT = os.path.join(TOOLS_DIR, "p3_batch4_report.json")
START, END = 270, 342

ANIMAL_HEIGHT = {"COW": 1.4, "DOG": 0.72, "YADOG": 0.72, "YDOG": 0.72, "DNOA": 2.5, "DNOB": 2.8}
LAMP_KEYS = ("LAMP", "LIGHT", "POST", "LANTERN", "POLE", "GALITE")


def _srgb_to_linear(rgb):
    out = []
    for value in rgb:
        c = max(0.0, min(255.0, float(value))) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def make_mat(name, srgb, rough=0.78, metal=0.0):
    lin = _srgb_to_linear(srgb)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
    mat.diffuse_color = (*lin, 1.0)
    mat.roughness = rough
    mat.metallic = metal
    return mat


def pick_preview(item):
    for rel in list(item.get("thumbs") or []) + list(item.get("frames") or []):
        path = os.path.join(PREVIEW_ROOT, rel.replace("/", os.sep))
        if os.path.isfile(path):
            return path
    return None


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    if w < 2 or h < 2:
        raise RuntimeError("invalid image size")
    buf = np.empty(w * h * img.channels, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(h, w, img.channels)[:, :, :4].copy()
    if img.channels < 4:
        arr[:, :, 3] = 1.0
    bpy.data.images.remove(img)
    return arr


def foreground_mask(arr):
    alpha = arr[:, :, 3]
    if alpha.min() < 0.5:
        mask = alpha >= 0.5
    else:
        corners = np.array([arr[0, 0, :3], arr[0, -1, :3], arr[-1, 0, :3], arr[-1, -1, :3]])
        bg = np.median(corners, axis=0)
        dist = np.abs(arr[:, :, :3] - bg).max(axis=2)
        mask = dist > 0.12
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None, None
    pad = 1
    y0, y1 = max(0, ys.min() - pad), min(arr.shape[0], ys.max() + 1 + pad)
    x0, x1 = max(0, xs.min() - pad), min(arr.shape[1], xs.max() + 1 + pad)
    return mask, (x0, x1, y0, y1)


def grid_dims(kind, bw, bh):
    if bh >= bw:
        gh = 16
        gw = max(5, min(12, int(round(16.0 * bw / bh))))
    else:
        gw = 16
        gh = max(5, min(16, int(round(16.0 * bh / bw))))
    if kind == "building" and bw >= bh:
        gh = max(6, gh)
    return gw, gh


def sample_grid(arr, mask, bbox, gw, gh):
    x0, x1, y0, y1 = bbox
    bw, bh = x1 - x0, y1 - y0
    cells = [[None] * gw for _ in range(gh)]
    col_list = []
    for r in range(gh):
        py0 = y0 + int(round(r * bh / gh))
        py1 = max(py0 + 1, y0 + int(round((r + 1) * bh / gh)))
        for c in range(gw):
            px0 = x0 + int(round(c * bw / gw))
            px1 = max(px0 + 1, x0 + int(round((c + 1) * bw / gw)))
            m = mask[py0:py1, px0:px1]
            if m.size == 0 or m.sum() < max(1, 0.22 * m.size):
                continue
            sub = arr[py0:py1, px0:px1]
            wsum = sub[:, :, 3][m].sum()
            if wsum <= 1e-6:
                continue
            rgb = (sub[:, :, :3][m] * sub[:, :, 3][m, None]).sum(axis=0) / wsum
            cells[r][c] = None
            col_list.append((r, c, rgb * 255.0))
    return cells, col_list


def quantize(colors, k=8, iters=10):
    cols = np.asarray(colors, dtype=np.float32)
    n = len(cols)
    k = max(1, min(k, n))
    order = np.argsort(cols.sum(axis=1))
    cent = cols[order[np.linspace(0, n - 1, k).astype(int)]].copy()
    lab = np.zeros(n, dtype=np.int32)
    for _ in range(iters):
        d = ((cols[:, None, :] - cent[None, :, :]) ** 2).sum(axis=2)
        lab = d.argmin(axis=1)
        for j in range(k):
            m = lab == j
            if m.any():
                cent[j] = cols[m].mean(axis=0)
    used = sorted(set(int(v) for v in lab))
    remap = {old: new for new, old in enumerate(used)}
    lab = np.array([remap[int(v)] for v in lab], dtype=np.int32)
    cent = cent[used]
    return lab, cent


def fit_mass(kind, aspect, asset_id):
    """Return (width_Y, height_Z, depth_X, layers)."""
    name = asset_id.upper()
    if kind == "infantry":
        h = ANIMAL_HEIGHT.get(name, 1.8)
        w = max(0.35, min(1.5, h * aspect))
        return w, h, 0.42 if name not in ANIMAL_HEIGHT else 0.7, 3 if name not in ("DNOA", "DNOB") else 4
    if name == "GASAND":
        return 2.6, 1.0, 1.0, 3
    if any(key in name for key in LAMP_KEYS):
        return 1.5, 2.9, 1.1, 4
    if name == "CAWASH18":
        return 5.0, 4.2, 4.0, 4
    if name == "CAWT01":
        return 6.0, 8.0, 4.5, 4
    w = 9.0
    h = max(2.2, min(16.0, w * aspect))
    if name in ("CAWSH12", "MAYAN", "NAPSYA"):
        h = max(10.0, min(16.0, w * aspect))
    d = max(3.0, min(6.5, w * 0.6))
    return w, h, d, 5


def depth_layers(mask_grid, gw, gh, max_layers):
    """Distance-to-edge bulge field -> occupied layer count per cell (0 = empty)."""
    dist = [[0] * gw for _ in range(gh)]
    for r in range(gh):
        for c in range(gw):
            if mask_grid[r][c]:
                dist[r][c] = 99
    changed = True
    while changed:
        changed = False
        for r in range(gh):
            for c in range(gw):
                if dist[r][c] == 0:
                    continue
                best = 99
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < gh and 0 <= cc < gw:
                        best = min(best, dist[rr][cc])
                    else:
                        best = 1
                nd = min(dist[r][c], best + 1)
                if nd < dist[r][c]:
                    dist[r][c] = nd
                    changed = True
    frac = {1: 0.55, 2: 0.8, 3: 0.95}
    out = [[0] * gw for _ in range(gh)]
    for r in range(gh):
        for c in range(gw):
            d = dist[r][c]
            if d <= 0:
                continue
            f = frac.get(d, 1.0)
            out[r][c] = max(1, min(max_layers, int(max_layers * f + 0.5)))
    return out


def build_voxels(labels, colors, mask_grid, layers, width, height, depth, max_layers, kind):
    gw = len(mask_grid[0])
    gh = len(mask_grid)
    dx = depth / float(max_layers)
    dy = width / float(gw)
    dz = height / float(gh)
    mats = []
    for i, rgb in enumerate(colors):
        rough = 0.74 if kind == "infantry" else 0.86
        mats.append(make_mat("MAT_C%d" % i, rgb, rough=rough))

    verts = []
    vmap = {}

    def vid(key, xyz):
        idx = vmap.get(key)
        if idx is None:
            idx = len(verts)
            vmap[key] = idx
            verts.append(xyz)
        return idx

    faces = []
    fmat = []
    occ = {}
    for r in range(gh):
        for c in range(gw):
            n = layers[r][c]
            if n <= 0:
                continue
            for l in range(n):
                occ[(c, r, l)] = labels[r][c]

    for (c, r, l), lab in occ.items():
        x0 = -depth + l * dx
        x1 = x0 + dx
        y0 = c * dy - width * 0.5
        y1 = y0 + dy
        z0 = r * dz
        z1 = z0 + dz
        corners = {
            (0, 0, 0): (x0, y0, z0), (1, 0, 0): (x1, y0, z0),
            (0, 1, 0): (x0, y1, z0), (1, 1, 0): (x1, y1, z0),
            (0, 0, 1): (x0, y0, z1), (1, 0, 1): (x1, y0, z1),
            (0, 1, 1): (x0, y1, z1), (1, 1, 1): (x1, y1, z1),
        }

        def put(quad, nkey):
            if nkey in occ:
                return
            faces.append(tuple(vid((c + yi, l + xi, r + zi), corners[(xi, yi, zi)]) for xi, yi, zi in quad))
            fmat.append(lab)

        put([(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (c, r, l + 1))
        put([(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], (c, r, l - 1))
        put([(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)], (c + 1, r, l))
        put([(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], (c - 1, r, l))
        put([(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (c, r + 1, l))
        put([(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)], (c, r - 1, l))

    mesh = bpy.data.meshes.new("VoxelBody")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    for poly, lab in zip(mesh.polygons, fmat):
        poly.material_index = int(lab)
    mesh.validate()
    ob = bpy.data.objects.new("Body", mesh)
    bpy.context.scene.collection.objects.link(ob)
    pc.finalize(ob, 0.0)
    return ob


def build_placeholder(kind, rgb, width=None, height=None, depth=None):
    if kind == "infantry":
        width, height, depth = width or 0.55, height or 1.8, depth or 0.4
        s = height / 1.8
        m_body = make_mat("MAT_PH_BODY", rgb)
        m_dark = make_mat("MAT_PH_DARK", tuple(c * 0.55 for c in rgb))
        pc.add_box("Legs", (0.0, 0.0, 0.42 * s), (depth * 0.7, width * 0.7, 0.84 * s), m_dark)
        pc.add_box("Torso", (0.0, 0.0, 1.15 * s), (depth, width, 0.66 * s), m_body)
        pc.add_box("ArmL", (0.0, -width * 0.62, 1.12 * s), (depth * 0.5, width * 0.24, 0.6 * s), m_body)
        pc.add_box("ArmR", (0.0, width * 0.62, 1.12 * s), (depth * 0.5, width * 0.24, 0.6 * s), m_body)
        pc.add_box("Head", (0.0, 0.0, 1.65 * s), (0.26 * s, 0.26 * s, 0.28 * s), m_body)
        return
    width, height, depth = width or 9.0, height or 6.0, depth or 5.0
    m_body = make_mat("MAT_PH_BODY", rgb)
    m_roof = make_mat("MAT_PH_ROOF", tuple(c * 0.7 for c in rgb))
    pc.add_box("Base", (0.0, 0.0, height * 0.36), (depth, width, height * 0.72), m_body)
    pc.add_box("Upper", (-depth * 0.05, 0.0, height * 0.86), (depth * 0.6, width * 0.62, height * 0.28), m_roof)
    pc.add_box("Plinth", (0.0, 0.0, height * 0.04), (depth * 1.08, width * 1.06, height * 0.08), m_roof)


def build_asset(item, idx):
    asset_id = item["id"]
    low = asset_id.lower()
    kind = (item.get("kind") or "building").lower()
    note = ""
    source = ""
    path = pick_preview(item)
    used_placeholder = False
    if path is None:
        used_placeholder = True
        note = "no preview file"
        rr, gg, bb = (128, 132, 122) if kind == "building" else (120, 104, 84)
        build_placeholder(kind, (rr, gg, bb))
    else:
        source = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(path)))))
        try:
            arr = load_rgba(path)
            mask, bbox = foreground_mask(arr)
            if mask is None:
                raise RuntimeError("empty foreground")
            x0, x1, y0, y1 = bbox
            bw, bh = x1 - x0, y1 - y0
            aspect = bw / float(bh)
            gw, gh = grid_dims(kind, bw, bh)
            cells, col_list = sample_grid(arr, mask, bbox, gw, gh)
            if len(col_list) < 2:
                raise RuntimeError("too few foreground cells")
            colors = np.array([c for (_, _, c) in col_list], dtype=np.float32)
            lab, cent = quantize(colors, k=8)
            labels = [[-1] * gw for _ in range(gh)]
            for (r, c, _), lb in zip(col_list, lab):
                labels[r][c] = int(lb)
            mask_grid = [[1 if labels[r][c] >= 0 else 0 for c in range(gw)] for r in range(gh)]
            width, height, depth, max_layers = fit_mass(kind, aspect, asset_id)
            layers = depth_layers(mask_grid, gw, gh, max_layers)
            build_voxels(labels, cent, mask_grid, layers, width, height, depth, max_layers, kind)
        except Exception as exc:
            used_placeholder = True
            note = "preview decode/build failed: %s" % exc
            print("PLACEHOLDER %s: %s" % (asset_id, note))
            try:
                pc.reset_scene()
            except Exception:
                pass
            rr, gg, bb = (128, 132, 122) if kind == "building" else (120, 104, 84)
            build_placeholder(kind, (rr, gg, bb))
    pc.finish_asset(low, out_root=OUT_ROOT, preview_size=(640, 480), top_size=(512, 512))
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    verts = sum(len(o.data.vertices) for o in objs)
    return {"id": asset_id, "low": low, "kind": kind, "status": "placeholder" if used_placeholder else "ok",
            "note": note, "objects": len(objs), "tris": tris, "verts": verts, "grid": (gw, gh) if not used_placeholder else None}


def main():
    with open(MANIFEST, "r", encoding="utf-8") as fh:
        items = json.load(fh)["items"][START:END]
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    wanted = set(a.upper() for a in argv)
    if wanted:
        items = [it for it in items if it["id"].upper() in wanted]
    results = []
    t0 = time.time()
    for i, item in enumerate(items):
        pc.reset_scene()
        try:
            res = build_asset(item, i)
        except Exception as exc:
            traceback.print_exc()
            res = {"id": item["id"], "low": item["id"].lower(), "kind": item.get("kind"), "status": "failed",
                   "note": "%s" % exc, "objects": 0, "tris": 0, "verts": 0, "grid": None}
            try:
                pc.reset_scene()
                build_placeholder((item.get("kind") or "building").lower(), (128, 132, 122) if item.get("kind") == "building" else (120, 104, 84))
                pc.finish_asset(item["id"].lower(), out_root=OUT_ROOT, preview_size=(640, 480), top_size=(512, 512))
                res["status"] = "placeholder"
                res["note"] = "fallback after error: %s" % exc
            except Exception:
                traceback.print_exc()
        results.append(res)
        print("BATCH4 %d/%d %s %s tris=%d %s" % (i + 1, len(items), res["id"], res["status"], res["tris"], res["note"]))
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=1)
    ok = sum(1 for r in results if r["status"] == "ok")
    ph = sum(1 for r in results if r["status"] == "placeholder")
    bad = [r["id"] for r in results if r["status"] == "failed"]
    print("BATCH4_SUMMARY total=%d ok=%d placeholder=%d failed=%d elapsed=%.1fs" % (len(results), ok, ph, len(bad), time.time() - t0))
    if bad:
        print("BATCH4_FAILED " + ",".join(bad))


if __name__ == "__main__":
    main()
