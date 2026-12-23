"""P3 batch 3: preview-driven low-poly volumetric models for manifest items[180:270].

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p3_batch3.py
Optional filter:
  ... p3_batch3.py -- carus02c causfgl
"""
from __future__ import annotations

import json
import math
import os
import sys
import traceback

import bpy
import numpy as np
from mathutils import Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

ASSETS_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, ".."))
MANIFEST = os.path.join(ASSETS_ROOT, "p3_manifest.json")
DATA_ROOT = os.path.join(ASSETS_ROOT, "ra2_explorer_data", "data")
OUT_ROOT = os.path.join(ASSETS_ROOT, "p3_3d")
BATCH_START, BATCH_END = 180, 270

KMEANS_ITERS = 12
MAX_CLUSTERS = 8


def pick_preview(item):
    for key in ("thumbs", "frames"):
        for rel in item.get(key) or []:
            p = os.path.join(DATA_ROOT, rel.replace("/", os.sep))
            if os.path.isfile(p):
                return p
    return None


def load_pixels(path):
    img = bpy.data.images.load(path, check_existing=False)
    try:
        w, h = img.size
        if w <= 0 or h <= 0:
            raise RuntimeError("empty image")
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        pix = buf.reshape(h, w, 4)[::-1].copy()
    finally:
        bpy.data.images.remove(img)
    return pix[..., :3], pix[..., 3]


def foreground_mask(rgb, alpha):
    if alpha.min() < 0.9 and float((alpha < 0.3).mean()) > 0.02:
        return alpha > 0.55
    h, w = alpha.shape
    k = max(2, min(h, w) // 12)
    corners = np.concatenate([
        rgb[:k, :k].reshape(-1, 3), rgb[:k, -k:].reshape(-1, 3),
        rgb[-k:, :k].reshape(-1, 3), rgb[-k:, -k:].reshape(-1, 3),
    ])
    bg = np.median(corners, axis=0)
    dist = np.abs(rgb - bg).max(axis=2)
    return dist > 0.10


def quantize_colors(cols, k=MAX_CLUSTERS):
    cols = np.asarray(cols, dtype=np.float64)
    n = len(cols)
    k = max(1, min(k, n))
    lum = cols @ np.array([0.299, 0.587, 0.114])
    order = np.argsort(lum)
    cent = cols[order[np.linspace(0, n - 1, k).astype(int)]].copy()
    labels = np.zeros(n, dtype=np.int64)
    for _ in range(KMEANS_ITERS):
        d = ((cols[:, None, :] - cent[None, :, :]) ** 2).sum(axis=2)
        labels = d.argmin(axis=1)
        for j in range(k):
            m = labels == j
            if m.any():
                cent[j] = cols[m].mean(axis=0)
    return cent, labels


def grid_dims(kind, aspect):
    if kind == "infantry":
        return 10, 13
    if aspect > 1.5:
        return 14, 10
    if aspect < 0.62:
        return 10, 14
    return 12, 12


def target_size(asset_id, kind, aspect):
    aid = asset_id.upper()
    if kind == "infantry":
        if aid in {"DNOA"}:
            return 3.2 * aspect, 3.2
        if aid in {"DNOB"}:
            return 4.2 * aspect, 4.2
        if aid in {"DOG", "YADOG", "YDOG"}:
            return 1.0 * aspect, 0.9
        if aid in {"COW"}:
            return 1.7 * aspect, 1.5
        if aid in {"POLARB"}:
            return 2.0 * aspect, 1.7
        if aid in {"JOSH"}:
            return 1.0 * aspect, 1.0
        return 1.8 * aspect * 0.55, 1.8
    if "FGL" in aid:
        height = 3.4
        return max(1.0, min(4.0, height * aspect)), height
    if aid in {"GASAND"}:
        return max(0.8, min(3.0, 1.0 * aspect)), 1.0
    if aid in {"CAWT01"}:
        height = 8.0
        return height * aspect, height
    if any(t in aid for t in ("URB", "LAMP", "LITE")):
        height = 2.2
        width = height * aspect
        if width > 4.0:
            width = 4.0
            height = width / max(aspect, 0.05)
        return max(0.5, width), height
    if aspect >= 1.0:
        width = min(18.0, 8.0 * aspect)
        height = width / aspect if aspect > 2.2 else 8.0
        return width, height
    width = 8.0 * aspect
    height = 8.0
    if aspect < 0.7:
        height = min(24.0, 8.0 * (0.7 / max(aspect, 0.1)) ** 0.9)
        width = height * aspect
    return width, height


def add_placeholder(asset_id, kind):
    if kind == "infantry":
        pc.add_box("PLACEHOLDER", (0.0, 0.0, 0.9), (0.45, 0.5, 1.8), "CRIMSON", 0.06)
        pc.add_box("PLACEHOLDER_HEAD", (0.0, 0.0, 1.72), (0.28, 0.28, 0.28), "SKIN", 0.06)
    else:
        pc.add_box("PLACEHOLDER", (0.0, 0.0, 2.0), (4.0, 4.0, 4.0), "CONCRETE", 0.12)
        pc.add_box("PLACEHOLDER_ROOF", (0.0, 0.0, 4.15), (4.4, 4.4, 0.3), "CRIMSON", 0.08)


def build_from_preview(item):
    asset_id = item["id"].upper()
    kind = item.get("kind", "building")
    preview = pick_preview(item)
    if not preview:
        return "placeholder", "no preview path"

    rgb, alpha = load_pixels(preview)
    mask = foreground_mask(rgb, alpha)
    ys, xs = np.nonzero(mask)
    if len(ys) < 40:
        return "placeholder", "empty foreground"
    r0, r1 = int(ys.min()), int(ys.max()) + 1
    c0, c1 = int(xs.min()), int(xs.max()) + 1
    bw, bh = c1 - c0, r1 - r0
    if bw < 2 or bh < 2:
        return "placeholder", "degenerate bbox"
    aspect = bw / float(bh)
    nx, nz = grid_dims(kind, aspect)
    width, height = target_size(asset_id, kind, aspect)
    width = float(max(width, 0.3))
    height = float(max(height, 0.3))
    depth = min(6.0, max(0.3, width * 0.55))
    if "FGL" in asset_id:
        depth = 0.35

    sub_rgb = rgb[r0:r1, c0:c1]
    sub_mask = mask[r0:r1, c0:c1]
    min_cov = 0.15
    cells = []
    for pass_idx in range(2):
        cells = []
        for j in range(nz):
            ya = int(j * bh / nz)
            yb = max(ya + 1, int((j + 1) * bh / nz))
            for i in range(nx):
                xa = int(i * bw / nx)
                xb = max(xa + 1, int((i + 1) * bw / nx))
                m = sub_mask[ya:yb, xa:xb]
                if m.size == 0:
                    continue
                cov = float(m.mean())
                if cov < min_cov:
                    continue
                col = sub_rgb[ya:yb, xa:xb][m].mean(axis=0) * 255.0
                cells.append((i, j, col))
        if cells:
            break
        min_cov = 0.04
    if not cells:
        return "placeholder", "no occupied cells"

    cols = np.array([c[2] for c in cells], dtype=np.float64)
    cent, labels = quantize_colors(cols)
    cent = np.clip(cent * 1.14, 0.0, 255.0)
    used = sorted(set(int(x) for x in labels))
    remap = {old: new for new, old in enumerate(used)}

    for new in range(len(used)):
        pc.PALETTE[f"P3C{new}"] = tuple(int(round(v)) for v in cent[used[new]])
        pc.ROUGHNESS[f"P3C{new}"] = 0.82

    verts = []
    faces = []
    face_mats = []
    cw = width / nx
    ch = height / nz
    eps = 1.002
    for (i, j, _col), lab in zip(cells, labels):
        zfrac = 1.0 - (j + 0.5) / nz
        d = depth * (0.76 + 0.24 * zfrac)
        x1 = depth * 0.5
        x0 = x1 - d
        y0 = -width * 0.5 + i * cw - cw * (eps - 1.0) * 0.5
        y1 = y0 + cw * eps
        z1 = (nz - j) * ch
        z0 = z1 - ch * eps
        if z0 < 0.0:
            z0 = 0.0
        base = len(verts)
        verts.extend([
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ])
        box_faces = [
            (0, 3, 2, 1), (4, 5, 6, 7), (1, 2, 6, 5),
            (0, 4, 7, 3), (0, 1, 5, 4), (3, 7, 6, 2),
        ]
        mi = remap[int(lab)]
        for f in box_faces:
            faces.append(tuple(base + k for k in f))
            face_mats.append(mi)

    mesh = bpy.data.meshes.new("P3_BODY")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new("P3_BODY", mesh)
    bpy.context.scene.collection.objects.link(ob)
    for new in range(len(used)):
        mesh.materials.append(pc.make_material(f"P3C{new}"))
    for poly, mi in zip(mesh.polygons, face_mats):
        poly.material_index = mi
    print(f"P3_BUILD {asset_id} cells={len(cells)} mats={len(used)} grid={nx}x{nz} "
          f"size=({width:.2f},{depth:.2f},{height:.2f}) preview={os.path.basename(preview)}")
    return "ok", ""


def stats(asset_id):
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for k in range(3):
                lo[k] = min(lo[k], p[k])
                hi[k] = max(hi[k], p[k])
    print(f"P3_STATS {asset_id} objects={len(meshes)} tris={tris} "
          f"size=({hi.x - lo.x:.2f},{hi.y - lo.y:.2f},{hi.z - lo.z:.2f}) z=[{lo.z:.2f},{hi.z:.2f}]")
    return tris


def process_item(item):
    aid = item["id"].lower()
    kind = item.get("kind", "building")
    status, note = "ok", ""
    try:
        pc.reset_scene()
        status, note = build_from_preview(item)
        if status != "ok":
            pc.reset_scene()
            add_placeholder(item["id"].upper(), kind)
    except Exception as exc:
        status, note = "placeholder", f"error: {exc}"
        print(f"P3_ERROR {item['id'].upper()}: {exc}")
        traceback.print_exc()
        try:
            pc.reset_scene()
        except Exception:
            pass
        add_placeholder(item["id"].upper(), kind)

    tris = stats(item["id"].upper())
    try:
        out_dir = pc.finish_asset(aid, out_root=OUT_ROOT, preview_size=(640, 480), top_size=(512, 512))
        bak = os.path.join(out_dir, aid + ".blend1")
        if os.path.exists(bak):
            os.remove(bak)
    except Exception as exc:
        print(f"P3_FINISH_ERROR {item['id'].upper()}: {exc}")
        traceback.print_exc()
        return item["id"].upper(), "finish_error", str(exc), tris
    return item["id"].upper(), status, note, tris


def main():
    with open(MANIFEST, "r", encoding="utf-8") as fh:
        items = json.load(fh)["items"][BATCH_START:BATCH_END]
    only = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            only = {a.upper() for a in extra}
    results = []
    for item in items:
        if only and item["id"].upper() not in only:
            continue
        aid, status, note, tris = process_item(item)
        results.append((aid, status, note, tris))
        print(f"P3_ITEM {aid} status={status} tris={tris} note={note}")
    ok = [r for r in results if r[1] == "ok"]
    bad = [r for r in results if r[1] != "ok"]
    print("P3_SUMMARY total=%d ok=%d placeholder=%d bad=%d" % (len(results), len(ok), len(results) - len(ok), len(bad)))
    for r in bad:
        print("P3_BAD %s status=%s note=%s" % (r[0], r[1], r[2]))
    tris_list = [r[3] for r in results if r[3] > 0]
    if tris_list:
        print("P3_TRIS min=%d max=%d avg=%.0f" % (min(tris_list), max(tris_list), sum(tris_list) / len(tris_list)))
    print("ALL_P3_BATCH3_DONE")


if __name__ == "__main__":
    main()
