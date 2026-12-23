"""P3 batch 2 (items[90:180]): 90 civilian buildings/infantry from SHP previews.

Unified low-poly volumetric scheme:
- load preferred preview (thumb, else first existing frame, else placeholder)
- foreground = alpha mask (fallback: corner background colour)
- strip baked "replace" label boxes (dark band with blue text) when present
- sample silhouette + colour on a 10..16 grid
- grow depth layers from a distance-to-edge field (real volume, base Z=0, +X front)
- welded voxel-column mesher (exposed faces only), k-means quantized materials
Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p3_batch2.py
Optional ids:  ... p3_batch2.py -- CANEWY01 CAPOFGL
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
REPORT = os.path.join(TOOLS_DIR, "p3_batch2_report.json")
START, END = 90, 180

# id -> (width_Y, height_Z, depth_X, max_layers)
SPECIAL = {
    "CAPOFGL": (4.2, 8.5, 0.45, 1),
    "CARUFGL": (4.2, 8.5, 0.45, 1),
    "CAPOL01E": (2.4, 6.0, 1.0, 2),
    "CAPOL01N": (2.4, 6.0, 1.0, 2),
    "CAPOL01S": (2.4, 6.0, 1.0, 2),
    "CAPOL01W": (2.4, 6.0, 1.0, 2),
    "CANEWY04": (5.2, 13.0, 4.0, 4),
    "CANEWY05": (5.0, 18.0, 4.5, 4),
    "CARUS02A": (4.6, 10.0, 3.6, 4),
    "CARUS02B": (4.0, 9.0, 3.2, 4),
    "CAML": (0.55, 1.8, 0.36, 3),
}
SMALL_IDS = {
    "CAMSC01", "CAMSC02", "CAMSC03", "CAMSC04", "CAMSC05", "CAMSC11",
    "CAMSC12", "CAMSC12A", "CAMSC13", "CAMSC06",
}

FACE_QUADS = (
    ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),  # +X (front)
    ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),  # -X
    ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),  # +Y
    ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),  # -Y
    ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),  # +Z
    ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)),  # -Z
)
FACE_NORMALS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def _linear(rgb):
    out = []
    for value in rgb:
        c = max(0.0, min(255.0, float(value))) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def make_mat(name, srgb, rough=0.82, metal=0.0):
    lin = _linear(srgb)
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
    try:
        w, h = img.size
        if w < 2 or h < 2:
            raise RuntimeError("invalid image size")
        ch = img.channels
        buf = np.empty(w * h * ch, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, ch)[:, :, :4].copy()
        if ch < 4:
            arr[:, :, 3] = 1.0
    finally:
        bpy.data.images.remove(img)
    return arr


def strip_label(arr, mask):
    """Remove a baked 'replace' placeholder label box (dark band + blue text)."""
    rgb = arr[:, :, :3]
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    lum = rgb.mean(axis=2)
    blue = mask & (b > r + 0.16) & (b > g + 0.06) & (b > 0.2) & (lum < 0.68)
    if int(blue.sum()) < 40:
        return mask, False
    ys, xs = np.where(mask)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    bh = y1 - y0
    dark = mask & (lum < 0.22)
    row_frac = dark[y0:y1, x0:x1].mean(axis=1)
    band_end = y0
    for k in range(bh):
        if row_frac[k] > 0.45:
            band_end = y0 + k + 1
        else:
            break
    if band_end - y0 < max(4, 0.07 * bh):
        return mask, False
    bys = np.where(blue[y0:band_end, :])[0]
    if len(bys) < 40:
        return mask, False
    out = mask.copy()
    out[y0:band_end, :] = False
    return out, True


def foreground_mask(arr):
    alpha = arr[:, :, 3]
    if alpha.min() < 0.5:
        mask = alpha >= 0.5
    else:
        k = max(2, min(arr.shape[0], arr.shape[1]) // 12)
        corners = np.concatenate([
            arr[:k, :k, :3].reshape(-1, 3), arr[:k, -k:, :3].reshape(-1, 3),
            arr[-k:, :k, :3].reshape(-1, 3), arr[-k:, -k:, :3].reshape(-1, 3),
        ])
        bg = np.median(corners, axis=0)
        mask = np.abs(arr[:, :, :3] - bg).max(axis=2) > 0.12
    mask, cropped = strip_label(arr, mask)
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None, None, cropped
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    return mask, (x0, x1, y0, y1), cropped


def grid_dims(bw, bh):
    if bh >= bw:
        gh = 16
        gw = max(8, min(16, int(round(16.0 * bw / bh))))
    else:
        gw = 16
        gh = max(8, min(16, int(round(16.0 * bh / bw))))
    return gw, gh


def sample_grid(arr, mask, bbox, gw, gh):
    x0, x1, y0, y1 = bbox
    bw, bh = x1 - x0, y1 - y0
    col_list = []
    for r in range(gh):
        py0 = y0 + int(round(r * bh / gh))
        py1 = max(py0 + 1, y0 + int(round((r + 1) * bh / gh)))
        for c in range(gw):
            px0 = x0 + int(round(c * bw / gw))
            px1 = max(px0 + 1, x0 + int(round((c + 1) * bw / gw)))
            m = mask[py0:py1, px0:px1]
            if m.size == 0 or m.sum() < max(1, 0.25 * m.size):
                continue
            sub = arr[py0:py1, px0:px1]
            a = sub[:, :, 3][m]
            wsum = float(a.sum())
            if wsum <= 1e-6:
                continue
            rgb = (sub[:, :, :3][m] * a[:, None]).sum(axis=0) / wsum
            col_list.append((r, c, rgb * 255.0))
    return col_list


def quantize(colors, k=8, iters=12):
    cols = np.asarray(colors, dtype=np.float32)
    n = len(cols)
    k = max(1, min(k, n))
    lum = cols @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    order = np.argsort(lum)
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
    cent = np.clip(cent * 1.04, 0.0, 255.0)
    return lab, cent


def fit_mass(kind, aspect, asset_id):
    name = asset_id.upper()
    if name in SPECIAL:
        return SPECIAL[name]
    if kind == "infantry":
        h = 1.8
        w = max(0.35, min(0.95, h * aspect))
        return w, h, 0.38, 3
    if name in SMALL_IDS:
        if aspect >= 1.0:
            w = max(1.8, min(4.5, 2.6 * aspect))
            h = max(1.2, min(3.5, w / aspect))
        else:
            h = 3.2
            w = max(1.4, h * aspect)
        return w, h, max(0.9, min(2.0, w * 0.5)), 3
    if "PARK" in name:
        if aspect >= 1.0:
            w = max(3.0, min(6.0, 4.0 * aspect))
            h = max(1.2, min(4.0, w / aspect))
        else:
            h = 4.0
            w = max(2.2, h * aspect)
        return w, h, max(1.2, min(3.0, w * 0.5)), 3
    if "MISC" in name:
        if aspect >= 1.0:
            w = max(2.0, min(5.0, 3.0 * aspect))
            h = max(1.0, min(4.0, w / aspect))
        else:
            h = 3.2
            w = max(1.6, h * aspect)
        return w, h, max(0.9, min(2.0, w * 0.5)), 3
    if aspect >= 1.0:
        w = max(6.0, min(20.0, 6.0 + 2.2 * (aspect - 1.0)))
        h = max(3.2, min(12.0, w / aspect))
        d = max(2.4, min(6.5, w * 0.5))
        return w, h, d, 4
    h = min(14.0, 5.5 / max(aspect, 0.35))
    w = max(2.6, h * aspect)
    d = max(2.0, min(5.0, w * 0.6))
    return w, h, d, 4


def depth_layers(labels, gw, gh, max_layers):
    dist = [[0] * gw for _ in range(gh)]
    for r in range(gh):
        for c in range(gw):
            if labels[r][c] >= 0:
                dist[r][c] = 99
    changed = True
    while changed:
        changed = False
        for r in range(gh):
            for c in range(gw):
                d = dist[r][c]
                if d == 0:
                    continue
                best = 99
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < gh and 0 <= cc < gw:
                        best = min(best, dist[rr][cc])
                    else:
                        best = 1
                nd = min(d, best + 1)
                if nd < d:
                    dist[r][c] = nd
                    changed = True
    frac = {1: 0.5, 2: 0.75, 3: 0.92}
    out = [[0] * gw for _ in range(gh)]
    for r in range(gh):
        for c in range(gw):
            d = dist[r][c]
            if d <= 0:
                continue
            n = max(1, min(max_layers, int(max_layers * frac.get(d, 1.0) + 0.5)))
            out[r][c] = n
    return out


def build_voxels(labels, colors, gw, gh, layers, width, height, depth, max_layers, kind):
    dx = depth / float(max_layers)
    dy = width / float(gw)
    dz = height / float(gh)
    rough = 0.72 if kind == "infantry" else 0.84
    mats = [make_mat("MAT_C%d" % i, rgb, rough=rough) for i, rgb in enumerate(colors)]

    occ = {}
    for r in range(gh):
        for c in range(gw):
            n = layers[r][c]
            if n <= 0:
                continue
            l0 = (max_layers - n) // 2
            for l in range(l0, l0 + n):
                occ[(c, r, l)] = labels[r][c]

    def pos(ci, ri, li):
        return (-depth * 0.5 + li * dx, -width * 0.5 + ci * dy, ri * dz)

    verts = []
    vmap = {}
    faces = []
    fmat = []
    for (c, r, l), lab in occ.items():
        for quad, (nx, ny, nz) in zip(FACE_QUADS, FACE_NORMALS):
            if (c + nx, r + ny, l + nz) in occ:
                continue
            poly = []
            for ci, ri, li in quad:
                key = (c + ci, r + ri, l + li)
                idx = vmap.get(key)
                if idx is None:
                    idx = len(verts)
                    vmap[key] = idx
                    verts.append(pos(*key))
                poly.append(idx)
            faces.append(tuple(poly))
            fmat.append(lab)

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
        pc.add_box("Head", (0.0, 0.0, 1.65 * s), (0.26 * s, 0.26 * s, 0.28 * s), m_body)
        return
    width, height, depth = width or 9.0, height or 6.0, depth or 5.0
    m_body = make_mat("MAT_PH_BODY", rgb)
    m_roof = make_mat("MAT_PH_ROOF", tuple(c * 0.7 for c in rgb))
    pc.add_box("Base", (0.0, 0.0, height * 0.36), (depth, width, height * 0.72), m_body)
    pc.add_box("Upper", (-depth * 0.05, 0.0, height * 0.86), (depth * 0.6, width * 0.62, height * 0.28), m_roof)
    pc.add_box("Plinth", (0.0, 0.0, height * 0.04), (depth * 1.08, width * 1.06, height * 0.08), m_roof)


def build_asset(item):
    asset_id = item["id"]
    low = asset_id.lower()
    kind = (item.get("kind") or "building").lower()
    note = ""
    used_placeholder = False
    grid = None
    path = pick_preview(item)
    if path is None:
        used_placeholder = True
        note = "no preview file"
        rgb = (128, 132, 122) if kind == "building" else (120, 104, 84)
        build_placeholder(kind, rgb)
    else:
        try:
            arr = load_rgba(path)
            mask, bbox, cropped = foreground_mask(arr)
            if mask is None:
                raise RuntimeError("empty foreground")
            if cropped:
                note = "stripped replace-label"
            x0, x1, y0, y1 = bbox
            bw, bh = x1 - x0, y1 - y0
            aspect = bw / float(bh)
            gw, gh = grid_dims(bw, bh)
            grid = (gw, gh)
            col_list = sample_grid(arr, mask, bbox, gw, gh)
            if len(col_list) < 2:
                col_list = sample_grid(arr, mask, bbox, gw, gh)  # re-sample
                raise RuntimeError("too few foreground cells")
            colors = np.array([c for (_, _, c) in col_list], dtype=np.float32)
            lab, cent = quantize(colors, k=8)
            labels = [[-1] * gw for _ in range(gh)]
            for (r, c, _), lb in zip(col_list, lab):
                labels[r][c] = int(lb)
            width, height, depth, max_layers = fit_mass(kind, aspect, asset_id)
            layers = depth_layers(labels, gw, gh, max_layers)
            build_voxels(labels, cent, gw, gh, layers, width, height, depth, max_layers, kind)
        except Exception as exc:
            used_placeholder = True
            note = (note + "; " if note else "") + "preview decode/build failed: %s" % exc
            print("PLACEHOLDER %s: %s" % (asset_id, note))
            try:
                pc.reset_scene()
            except Exception:
                pass
            rgb = (128, 132, 122) if kind == "building" else (120, 104, 84)
            build_placeholder(kind, rgb)
    pc.finish_asset(low, out_root=OUT_ROOT, preview_size=(640, 480), top_size=(512, 512))
    bak = os.path.join(OUT_ROOT, low, low + ".blend1")
    if os.path.exists(bak):
        os.remove(bak)
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    verts = sum(len(o.data.vertices) for o in objs)
    return {"id": asset_id, "low": low, "kind": kind, "status": "placeholder" if used_placeholder else "ok",
            "note": note, "objects": len(objs), "tris": tris, "verts": verts, "grid": list(grid) if grid else None}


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
            res = build_asset(item)
        except Exception as exc:
            traceback.print_exc()
            res = {"id": item["id"], "low": item["id"].lower(), "kind": item.get("kind"), "status": "failed",
                   "note": "%s" % exc, "objects": 0, "tris": 0, "verts": 0, "grid": None}
            try:
                pc.reset_scene()
                kind = (item.get("kind") or "building").lower()
                build_placeholder(kind, (128, 132, 122) if kind == "building" else (120, 104, 84))
                pc.finish_asset(item["id"].lower(), out_root=OUT_ROOT, preview_size=(640, 480), top_size=(512, 512))
                res["status"] = "placeholder"
                res["note"] = "fallback after error: %s" % exc
            except Exception:
                traceback.print_exc()
        results.append(res)
        print("BATCH2 %d/%d %s %s tris=%d %s" % (i + 1, len(items), res["id"], res["status"], res["tris"], res["note"]))
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=1)
    ok = sum(1 for r in results if r["status"] == "ok")
    ph = sum(1 for r in results if r["status"] == "placeholder")
    bad = [r["id"] for r in results if r["status"] == "failed"]
    print("BATCH2_SUMMARY total=%d ok=%d placeholder=%d failed=%d elapsed=%.1fs" % (
        len(results), ok, ph, len(bad), time.time() - t0))
    if bad:
        print("BATCH2_FAILED " + ",".join(bad))


if __name__ == "__main__":
    main()
