"""P2 building batch 2: CAEAST01, CALA02, CALOND02, CAMACH, CAOILD (Blender 5.3, background-safe).

Low-poly stylized-realistic 3D massing based on the RA2 explorer previews.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p2_3d"))
r = math.radians

# runtime palette extensions for the placeholder-cube scenario buildings
pc.PALETTE["CUBE_GREEN"] = (98, 160, 62)
pc.PALETTE["CUBE_YELLOW"] = (238, 232, 96)
pc.PALETTE["CUBE_BLUE"] = (40, 60, 150)
pc.ROUGHNESS["CUBE_GREEN"] = 0.72
pc.ROUGHNESS["CUBE_YELLOW"] = 0.62
pc.ROUGHNESS["CUBE_BLUE"] = 0.5
pc.PALETTE["MOAI_STONE"] = (158, 142, 126)
pc.PALETTE["MOAI_STONE2"] = (124, 108, 96)
pc.PALETTE["MOAI_PINK"] = (176, 124, 114)
pc.PALETTE["MOAI_DARK"] = (88, 78, 74)
pc.PALETTE["MOAI_BASE"] = (150, 130, 96)
for _k in ("MOAI_STONE", "MOAI_STONE2", "MOAI_PINK", "MOAI_DARK", "MOAI_BASE"):
    pc.ROUGHNESS[_k] = 0.86


def report(asset_id):
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    verts = sum(len(o.data.vertices) for o in objs)
    print("TRIS %s objects=%d tris=%d verts=%d" % (asset_id, len(objs), tris, verts))


def rod(name, p0, p1, radius, mat, vertices=10):
    a = Vector(p0)
    b = Vector(p1)
    d = b - a
    ob = pc.add_cyl(name, (a + b) * 0.5, radius, d.length, mat, vertices=vertices)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


def taper(name, cx, cy, z0, z1, bx, by, tx, ty, mat, dx=0.0, dy=0.0, bevel=0.0):
    """Tapered box: bottom footprint bx*by at (cx,cy,z0), top tx*ty at (cx+dx,cy+dy,z1)."""
    b = [(cx - bx / 2, cy - by / 2, z0), (cx + bx / 2, cy - by / 2, z0), (cx + bx / 2, cy + by / 2, z0), (cx - bx / 2, cy + by / 2, z0)]
    t = [(cx + dx - tx / 2, cy + dy - ty / 2, z1), (cx + dx + tx / 2, cy + dy - ty / 2, z1),
         (cx + dx + tx / 2, cy + dy + ty / 2, z1), (cx + dx - tx / 2, cy + dy + ty / 2, z1)]
    verts = b + t
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    pc.activate(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    pc.finalize(ob, bevel)
    ob.data.materials.append(pc.make_material(mat))
    return ob


def snow_cap(prefix, x, y, z_top, sx, sy, thick=0.12, mat="WHITE"):
    pc.add_box(prefix, (x, y, z_top + thick / 2.0 - 0.02), (sx, sy, thick), mat, bevel=0.04)


def yellow_flag(prefix, x, y, z, w=1.60, h=0.96, emblem="BLACK"):
    pc.add_box(prefix + "_flag", (x, y + w / 2.0 + 0.06, z), (0.08, w, h), "HAZARD")
    pc.add_box(prefix + "_emb", (x + 0.01, y + w * 0.50, z + 0.02), (0.10, w * 0.40, h * 0.44), emblem, rot=(r(45), 0, 0))
    pc.add_box(prefix + "_emb2", (x + 0.01, y + w * 0.22, z - h * 0.28), (0.10, w * 0.18, h * 0.30), emblem)
    pc.add_box(prefix + "_emb3", (x + 0.01, y + w * 0.82, z - h * 0.10), (0.10, w * 0.18, h * 0.46), emblem)
    pc.add_box(prefix + "_emb4", (x + 0.01, y + w * 0.50, z + h * 0.33), (0.10, w * 0.30, h * 0.14), emblem)


# =====================================================================
# CAEAST01  Easter Island Statue (Moai monolith on round stone base)
# =====================================================================
def build_caeast01():
    pc.reset_scene()
    STONE = "MOAI_STONE"
    STONE_D = "MOAI_STONE2"
    PINK = "MOAI_PINK"
    DARK = "MOAI_DARK"
    KHAKI = "MOAI_BASE"

    # ---- stepped circular stone base
    pc.add_cyl("base_lo", (0, 0, 0.18), 2.55, 0.36, "OLIVE_DARK", vertices=24, bevel=0.05)
    pc.add_cyl("base_rim", (0, 0, 0.50), 2.30, 0.30, KHAKI, vertices=24, bevel=0.05)
    pc.add_cyl("base_ring", (0, 0, 0.665), 2.12, 0.07, "MOAI_STONE2", vertices=24)
    pc.add_cyl("base_top", (0, 0, 0.72), 1.95, 0.10, DARK, vertices=24)
    for i in range(8):
        a = i * math.pi / 4.0 + 0.2
        pc.add_box("base_chip_%d" % i, (math.cos(a) * 2.30, math.sin(a) * 2.30, 0.46),
                   (0.40, 0.26, 0.20), "OLIVE_DARK", bevel=0.03, rot=(0, 0, a))
    Z0 = 0.74

    # ---- torso (leaning slightly forward toward +X)
    taper("torso", 0.0, 0.0, Z0, 5.45, 2.05, 2.70, 1.80, 2.50, STONE, dx=0.10, dy=0.0)
    taper("torso_skirt", 0.0, 0.0, Z0, 1.25, 2.20, 2.85, 2.10, 2.74, STONE_D, dx=0.0)
    taper("shoulders", 0.10, 0.0, 5.45, 5.95, 1.86, 2.54, 1.44, 2.10, STONE, dx=0.02)
    pc.add_box("seam_a", (0.06, 0.0, 2.35), (2.01, 2.64, 0.07), STONE_D)
    pc.add_box("seam_b", (0.09, 0.0, 3.85), (1.91, 2.55, 0.07), STONE_D)
    # arms hinted along the sides
    for k, sy in enumerate((-1, 1)):
        pc.add_box("arm_%d" % k, (0.10, sy * 1.27, 3.30), (0.85, 0.20, 1.55), STONE_D, bevel=0.05)
        pc.add_box("hand_%d" % k, (0.36, sy * 1.25, 2.50), (0.62, 0.22, 0.34), STONE, bevel=0.05)

    # weathering patches (pinkish / dark / pale stone), flush sheeting
    patches = [
        ("p0", 1.02, -0.55, 1.75, 0.05, 0.82, 1.15, PINK),
        ("p1", 1.00, 0.42, 3.05, 0.05, 0.72, 1.35, KHAKI),
        ("p2", 0.99, -0.15, 4.45, 0.05, 0.95, 0.85, PINK),
        ("p3", 0.50, -1.36, 2.10, 0.78, 0.05, 1.5, PINK),
        ("p4", -0.38, -1.34, 3.55, 0.62, 0.05, 1.0, STONE_D),
        ("p5", 0.42, 1.36, 2.70, 0.82, 0.05, 1.7, KHAKI),
        ("p6", -0.45, 1.35, 4.30, 0.58, 0.05, 0.9, PINK),
        ("p7", 1.02, 0.10, 1.15, 0.05, 0.62, 0.55, DARK),
    ]
    for tag, x, y, z, sx, sy, sz, mat in patches:
        pc.add_box("patch_" + tag, (x, y, z), (sx, sy, sz), mat)

    # ---- head (elongated monolith with heavy brow, long nose, thin lips, long ears)
    HZ0, HZ1 = 5.95, 10.05
    taper("head", 0.12, 0.0, HZ0, HZ1, 1.50, 2.12, 1.42, 2.00, STONE, dx=0.22)
    taper("head_jaw", 0.16, 0.0, HZ0 - 0.25, HZ0 + 0.9, 1.54, 2.04, 1.52, 2.10, STONE_D, dx=0.06)

    # heavy brow ridge
    pc.add_box("brow", (1.10, 0.0, 8.36), (0.64, 1.90, 0.44), STONE, bevel=0.06, rot=(0, r(-8), 0))
    pc.add_box("brow_lo", (1.04, 0.0, 8.08), (0.42, 1.78, 0.22), DARK, rot=(0, r(-8), 0))
    # deep-set eyes + cheeks
    for k, sy in enumerate((-1, 1)):
        pc.add_box("eye_%d" % k, (0.94, sy * 0.44, 7.92), (0.24, 0.48, 0.28), DARK)
        pc.add_box("cheek_%d" % k, (1.00, sy * 0.66, 7.15), (0.38, 0.54, 0.64), STONE, bevel=0.07)
    # long straight nose
    taper("nose", 1.24, 0.0, 6.55, 8.40, 0.50, 0.46, 0.32, 0.34, STONE, dx=0.10)
    pc.add_box("nose_bridge", (1.08, 0.0, 8.22), (0.38, 0.32, 0.58), STONE_D, rot=(0, r(-10), 0))
    pc.add_box("nose_tip", (1.44, 0.0, 6.62), (0.38, 0.52, 0.28), STONE_D, bevel=0.05)
    for k, sy in enumerate((-1, 1)):
        pc.add_box("nostril_%d" % k, (1.50, sy * 0.17, 6.52), (0.16, 0.17, 0.12), DARK)
    # thin lips + chin
    pc.add_box("lip_up", (1.02, 0.0, 6.22), (0.30, 0.88, 0.16), STONE_D, bevel=0.03)
    pc.add_box("lip_lo", (1.05, 0.0, 6.02), (0.28, 0.76, 0.16), STONE_D, bevel=0.03)
    pc.add_box("mouth_line", (1.09, 0.0, 6.12), (0.12, 0.72, 0.05), DARK)
    pc.add_box("chin", (1.05, 0.0, 5.64), (0.42, 0.94, 0.46), STONE, bevel=0.08)
    # long ears
    for k, sy in enumerate((-1, 1)):
        pc.add_box("ear_%d" % k, (0.22, sy * 1.04, 7.55), (0.36, 0.15, 1.55), STONE_D, bevel=0.03)
        pc.add_box("ear_lo_%d" % k, (0.24, sy * 1.05, 6.85), (0.20, 0.17, 0.34), DARK)
    # head weathering patches
    hpatch = [
        ("h0", 0.86, 0.46, 9.0, 0.05, 0.60, 0.74, PINK),
        ("h1", 0.84, -0.52, 9.35, 0.05, 0.52, 0.55, PINK),
        ("h2", 0.80, 0.12, 6.62, 0.05, 0.55, 0.40, PINK),
        ("h3", 0.05, -1.05, 8.5, 0.72, 0.05, 0.85, STONE_D),
        ("h4", 0.15, 1.05, 7.0, 0.66, 0.05, 0.95, KHAKI),
        ("h5", 0.0, -1.03, 6.5, 0.60, 0.05, 0.55, PINK),
        ("h6", 0.10, 1.04, 9.2, 0.55, 0.05, 0.50, PINK),
    ]
    for tag, x, y, z, sx, sy, sz, mat in hpatch:
        pc.add_box("hpatch_" + tag, (x, y, z), (sx, sy, sz), mat)

    # ---- dark band + rounded crown (topknot / pukao)
    pc.add_box("crown_band", (0.32, 0.0, 10.02), (1.62, 2.28, 0.30), DARK, bevel=0.06)
    pc.add_box("crown_band_hi", (0.32, 0.0, 10.21), (1.70, 2.34, 0.10), STONE_D, bevel=0.04)
    pc.add_sphere("crown", (0.36, 0.0, 10.24), 1.0, STONE, segments=20, rings=10, scale=(1.00, 1.12, 1.02))
    pc.add_sphere("crown_patch_a", (0.96, 0.34, 10.66), 0.42, PINK, segments=12, rings=6, scale=(0.45, 0.9, 0.7))
    pc.add_sphere("crown_patch_b", (1.06, -0.40, 10.48), 0.34, STONE_D, segments=12, rings=6, scale=(0.45, 0.8, 0.8))
    pc.add_sphere("crown_patch_c", (0.42, 0.0, 11.18), 0.42, STONE_D, segments=12, rings=6, scale=(0.9, 0.9, 0.25))

    pc.finish_asset("caeast01", out_root=OUT_ROOT)
    report("caeast01")


# =====================================================================
# CALA02 / CALOND02  Scenario placeholder blocks (reference preview = "Front" cube)
# =====================================================================
LETTERS = {
    "F": (1.0, [(0, 0, 0.19, 1), (0, 0.81, 0.95, 1), (0, 0.40, 0.78, 0.59)]),
    "r": (0.82, [(0, 0, 0.20, 1), (0, 0.80, 0.82, 1), (0.62, 0.58, 0.82, 0.85)]),
    "o": (1.0, [(0, 0, 0.20, 1), (0.80, 0, 1.0, 1), (0, 0, 1.0, 0.19), (0, 0.81, 1.0, 1)]),
    "n": (1.0, [(0, 0, 0.20, 1), (0, 0.81, 1.0, 1), (0.80, 0, 1.0, 1)]),
    "t": (1.0, [(0.40, 0, 0.60, 1), (0, 0.71, 1.0, 0.90)]),
}


def front_sign(prefix, face_x, zc, h, text="Front"):
    w = h * 0.56
    t = h * 0.17
    gap = h * 0.22
    total = sum(LETTERS[c][0] * w for c in text) + gap * (len(text) - 1)
    y = -total / 2.0
    for c in text:
        fac, strokes = LETTERS[c]
        for i, (u0, v0, u1, v1) in enumerate(strokes):
            sw = (u1 - u0) * fac * w
            sh = (v1 - v0) * h
            pc.add_box("%s_%s_%d" % (prefix, c, i),
                       (face_x + t / 2.0, y + (u0 + u1) * 0.5 * fac * w, zc - h / 2.0 + (v0 + v1) * 0.5 * h),
                       (t, sw, sh), "CUBE_BLUE", bevel=0.02)
        y += fac * w + gap


def build_cala02():
    pc.reset_scene()
    S = 7.0
    pc.add_box("plinth", (0, 0, 0.14), (S + 0.5, S + 0.5, 0.28), "OLIVE_DARK", bevel=0.05)
    pc.add_box("body", (0, 0, 0.28 + (S - 0.4) / 2.0), (S - 0.08, S - 0.08, S - 0.4), "CUBE_GREEN", bevel=0.07)
    pc.add_box("roof_slab", (0, 0, 0.28 + S - 0.4 + 0.22), (S + 0.04, S + 0.04, 0.44), "CUBE_YELLOW", bevel=0.07)
    pc.add_box("roof_inner", (0, 0, 0.28 + S - 0.4 + 0.45), (S - 0.3, S - 0.3, 0.05), "CUBE_YELLOW")
    front_sign("sign", S / 2.0 + 0.02, 3.85, 1.15)
    pc.add_box("base_trim", (0, 0, 0.36), (S + 0.02, S + 0.02, 0.16), "OLIVE_DARK", bevel=0.03)
    pc.finish_asset("cala02", out_root=OUT_ROOT)
    report("cala02")


def build_calond02():
    pc.reset_scene()
    WX, WY, H = 5.8, 4.9, 7.7
    pc.add_box("plinth", (0, 0, 0.14), (WX + 0.6, WY + 0.6, 0.28), "OLIVE_DARK", bevel=0.05)
    pc.add_box("body", (0, 0, 0.28 + (H - 0.4) / 2.0), (WX, WY, H - 0.4), "CUBE_GREEN", bevel=0.07)
    pc.add_box("roof_slab", (0, 0, 0.28 + H - 0.4 + 0.20), (WX + 0.06, WY + 0.06, 0.40), "CUBE_YELLOW", bevel=0.07)
    front_sign("sign", WX / 2.0 + 0.02, 4.25, 0.98)
    pc.add_box("base_trim", (0, 0, 0.36), (WX + 0.02, WY + 0.02, 0.16), "OLIVE_DARK", bevel=0.03)
    pc.finish_asset("calond02", out_root=OUT_ROOT)
    report("calond02")


# =====================================================================
# CAMACH  Tech Machine Shop (snowy concrete yard, red arches, gantry + red cap)
# =====================================================================
def leaky_arch(tag, x, yc, z0):
    pc.add_box(tag + "_open", (x - 0.06, yc, z0 + 0.98), (0.20, 1.44, 1.96), "BLACK")
    for k, sy in enumerate((-1, 1)):
        pc.add_box("%s_post_%d" % (tag, k), (x + 0.10, yc + sy * 1.03, z0 + 1.10), (0.50, 0.42, 2.20), "CRIMSON", bevel=0.04)
        pc.add_box("%s_post_hi_%d" % (tag, k), (x + 0.16, yc + sy * 1.03, z0 + 1.10), (0.42, 0.14, 2.18), "CRIMSON_LIGHT")
    pc.add_box(tag + "_top", (x + 0.10, yc, z0 + 2.40), (0.52, 2.66, 0.42), "CRIMSON", bevel=0.05)
    pc.add_box(tag + "_top_hi", (x + 0.17, yc, z0 + 2.42), (0.44, 2.30, 0.14), "CRIMSON_LIGHT")
    pc.add_box(tag + "_sill", (x + 0.08, yc, z0 + 0.06), (0.46, 1.44, 0.12), "CONCRETE_DARK")


def build_camach():
    pc.reset_scene()
    SNOW = "WHITE"
    Z0 = 0.34

    # ---- snow-dusted concrete pad
    pc.add_box("pad_base", (0.5, 0, 0.09), (16.0, 15.0, 0.18), "CONCRETE_DARK", bevel=0.06)
    pc.add_box("pad_top", (0.5, 0, 0.26), (15.4, 14.4, 0.16), "CONCRETE_LIGHT", bevel=0.03)
    for i, (sx, sy, x, y) in enumerate(((6.0, 1.6, 0.5, -6.2), (3.2, 4.6, -5.6, 4.6), (4.4, 1.3, 5.4, 6.3),
                                         (2.0, 2.6, -6.4, 0.2), (3.4, 1.1, 1.4, 6.6), (2.6, 1.0, 6.3, -2.2),
                                         (3.0, 1.5, -1.0, -6.6))):
        pc.add_box("pad_snow_%d" % i, (x, y, Z0 + 0.015), (sx, sy, 0.06), SNOW, bevel=0.04)
    for k in range(6):
        pc.add_box("pad_haz_f_%d" % k, (7.55, -6.3 + 2.3 * k, Z0 + 0.02), (0.46, 1.1, 0.05), "HAZARD")
        pc.add_box("pad_haz_s_%d" % k, (-6.9 + 2.3 * k, -6.9, Z0 + 0.02), (0.46, 1.0, 0.05), "HAZARD")
    for k in range(3):
        pc.add_box("pad_tile_%d" % k, (6.4, -5.6 + 0.95 * k, Z0 + 0.02), (1.5, 0.72, 0.05), "STEEL_LIGHT")
    pc.add_box("step_front", (8.55, -1.5, 0.15), (1.0, 6.2, 0.30), "CONCRETE", bevel=0.04)
    pc.add_box("step_front2", (9.05, -1.5, 0.08), (1.0, 6.6, 0.16), "CONCRETE_DARK", bevel=0.04)

    # ---- front block with the two red arches (+X face)
    pc.add_box("front_block", (4.05, -3.25, Z0 + 1.48), (3.1, 5.4, 2.96), "CONCRETE_DARK", bevel=0.06)
    pc.add_box("front_ledge", (4.05, -3.25, Z0 + 3.03), (3.36, 5.66, 0.26), "CONCRETE_LIGHT", bevel=0.04)
    snow_cap("front_snow", 4.05, -3.25, Z0 + 3.16, 3.05, 5.2, 0.12)
    leaky_arch("arch_a", 5.62, -4.35, Z0)
    leaky_arch("arch_b", 5.62, -2.05, Z0)
    for k, yy in enumerate((-5.85, -3.4, -0.65)):
        pc.add_box("front_pier_%d" % k, (5.66, yy, Z0 + 1.40), (0.42, 0.5, 2.80), "CONCRETE", bevel=0.04)
        snow_cap("front_pier_snow_%d" % k, 5.66, yy, Z0 + 2.80, 0.48, 0.55, 0.12)

    # ---- left wing wall with piers
    pc.add_box("left_wall", (-1.55, -5.40, Z0 + 1.32), (8.5, 0.82, 2.64), "CONCRETE_DARK", bevel=0.05)
    pc.add_box("left_ledge", (-1.55, -5.40, Z0 + 2.72), (8.7, 1.04, 0.24), "CONCRETE_LIGHT", bevel=0.04)
    snow_cap("left_snow", -1.55, -5.40, Z0 + 2.84, 8.2, 0.9, 0.12)
    for k, xx in enumerate((-5.55, -3.0, -0.45, 2.15)):
        pc.add_box("left_pier_%d" % k, (xx, -5.52, Z0 + 1.38), (0.74, 1.06, 2.76), "CONCRETE", bevel=0.04)
        snow_cap("left_pier_snow_%d" % k, xx, -5.52, Z0 + 2.76, 0.78, 1.0, 0.13)
    for k, xx in enumerate((-4.3, -1.7, 0.9)):
        pc.add_box("left_win_%d" % k, (xx, -4.98, Z0 + 1.6), (1.5, 0.08, 0.62), "GRIME")

    # ---- rear-left tall block with red/black machine logo
    pc.add_box("logo_block", (-4.05, -2.95, Z0 + 2.25), (3.7, 4.3, 4.5), "CONCRETE_DARK", bevel=0.06)
    pc.add_box("logo_ledge", (-4.05, -2.95, Z0 + 4.60), (4.0, 4.6, 0.28), "CONCRETE_LIGHT", bevel=0.04)
    snow_cap("logo_snow", -4.05, -2.95, Z0 + 4.74, 3.7, 4.2, 0.13)
    for k, xx in enumerate((-5.55, -2.55)):
        pc.add_box("logo_pier_%d" % k, (xx, -4.85, Z0 + 2.25), (0.66, 0.7, 4.5), "CONCRETE", bevel=0.04)
    LX = -2.17
    pc.add_box("logo_panel", (LX, -2.95, Z0 + 3.10), (0.10, 2.65, 1.72), "BLACK")
    pc.add_box("logo_frame_t", (LX + 0.05, -2.95, Z0 + 4.02), (0.16, 2.95, 0.26), "CRIMSON", bevel=0.03)
    pc.add_box("logo_frame_b", (LX + 0.05, -2.95, Z0 + 2.18), (0.16, 2.95, 0.22), "CRIMSON", bevel=0.03)
    for k, yy in enumerate((-4.30, -1.60)):
        pc.add_box("logo_frame_s_%d" % k, (LX + 0.05, yy, Z0 + 3.10), (0.16, 0.24, 1.98), "CRIMSON")
    for k, yy in enumerate((-3.65, -2.95, -2.25)):
        pc.add_box("logo_bar_%d" % k, (LX + 0.08, yy, Z0 + 3.10), (0.14, 0.42, 1.60), "CRIMSON", rot=(r(30), 0, 0))
    pc.add_box("logo_core", (LX + 0.13, -2.95, Z0 + 3.10), (0.12, 0.86, 0.86), "GRIME", rot=(r(45), 0, 0))

    # ---- flagpole + yellow flag
    pc.add_box("flag_base", (-5.35, -4.45, Z0 + 4.9 + 0.15), (0.55, 0.55, 0.30), "STEEL_DARK", bevel=0.04)
    pc.add_cyl("flag_pole", (-5.35, -4.45, Z0 + 4.9 + 4.7), 0.085, 9.3, "STEEL_DARK", vertices=10)
    pc.add_sphere("flag_finial", (-5.35, -4.45, 14.42), 0.14, "GOLD", segments=10, rings=6)
    yellow_flag("mf", -5.35, -4.45, 13.55, w=1.95, h=1.15)

    # ---- gantry portal + red cap assembly
    for k, xx in enumerate((-0.25, 2.75)):
        pc.add_box("gantry_col_%d" % k, (xx, 2.35, Z0 + 2.35), (0.96, 0.96, 4.70), "CONCRETE", bevel=0.05)
        snow_cap("gantry_col_snow_%d" % k, xx, 2.35, Z0 + 4.70, 0.9, 0.9, 0.12)
        pc.add_box("gantry_foot_%d" % k, (xx, 2.35, Z0 + 0.22), (1.22, 1.22, 0.44), "CONCRETE_DARK", bevel=0.04)
    pc.add_box("gantry_beam", (1.25, 2.35, Z0 + 4.72 + 0.36), (4.85, 1.04, 0.72), "CONCRETE_LIGHT", bevel=0.05)
    snow_cap("gantry_beam_snow", 1.25, 2.35, Z0 + 5.08 + 0.36, 4.4, 0.94, 0.13)
    pc.add_box("gantry_brace_a", (0.15, 2.35, Z0 + 4.52), (1.9, 0.34, 0.36), "CONCRETE", rot=(0, r(-38), 0))
    pc.add_box("gantry_brace_b", (2.45, 2.35, Z0 + 4.52), (1.9, 0.34, 0.36), "CONCRETE", rot=(0, r(38), 0))
    pc.add_box("gantry_drop", (0.75, 2.35, Z0 + 3.95), (0.70, 0.70, 0.90), "GRIME", bevel=0.04)
    # red cap drum + goggle lobes
    CZ = Z0 + 5.08 + 0.36
    pc.add_cyl("cap_drum", (1.35, 2.35, CZ + 0.42), 0.78, 0.36, "GRIME", vertices=16, bevel=0.03)
    pc.add_cyl("cap_band", (1.35, 2.35, CZ + 0.60), 0.86, 0.14, "STEEL_DARK", vertices=16)
    pc.add_sphere("cap_dome", (1.35, 2.35, CZ + 0.70), 0.74, "CRIMSON", segments=16, rings=8, scale=(1.0, 1.0, 0.78))
    pc.add_box("cap_brow", (1.95, 2.35, CZ + 0.86), (0.42, 1.38, 0.30), "CRIMSON_LIGHT", bevel=0.05)
    for k, sy in enumerate((-1, 1)):
        pc.add_box("cap_ear_%d" % k, (1.55, 2.35 + sy * 0.70, CZ + 0.88), (0.62, 0.30, 0.62), "CRIMSON", bevel=0.05, rot=(r(sy * 14), 0, 0))
    pc.add_box("cap_lens", (2.14, 2.35, CZ + 0.86), (0.10, 0.72, 0.18), "BLACK")
    snow_cap("cap_snow", 0.95, 2.60, CZ + 1.02, 0.55, 0.62, 0.16)

    # ---- central yellow grate walkway
    pc.add_box("grate", (1.65, -0.35, Z0 + 0.52), (3.1, 2.0, 0.16), "HAZARD", bevel=0.03)
    for k in range(6):
        pc.add_box("grate_slat_%d" % k, (0.42 + 0.48 * k, -0.35, Z0 + 0.52), (0.12, 1.84, 0.19), "BLACK")
    pc.add_box("grate_rail_a", (1.65, 0.62, Z0 + 0.64), (3.1, 0.12, 0.10), "HAZARD")
    pc.add_box("grate_rail_b", (1.65, -1.32, Z0 + 0.64), (3.1, 0.12, 0.10), "HAZARD")
    for k, (gx, gy) in enumerate(((0.35, 0.5), (2.95, 0.5), (0.35, -1.2), (2.95, -1.2))):
        pc.add_box("grate_leg_%d" % k, (gx, gy, Z0 + 0.22), (0.20, 0.20, 0.44), "CONCRETE_DARK")
    pc.add_box("grate_ramp", (3.85, -0.35, Z0 + 0.30), (1.1, 1.5, 0.12), "HAZARD", rot=(0, r(22), 0))

    # ---- right wing wall
    pc.add_box("right_wall", (2.40, 5.20, Z0 + 1.30), (8.5, 0.82, 2.60), "CONCRETE_DARK", bevel=0.05)
    pc.add_box("right_ledge", (2.40, 5.20, Z0 + 2.68), (8.7, 1.04, 0.24), "CONCRETE_LIGHT", bevel=0.04)
    snow_cap("right_snow", 2.40, 5.20, Z0 + 2.80, 8.2, 0.9, 0.12)
    for k, xx in enumerate((-1.65, 0.85, 3.35, 5.85, 6.55)):
        pc.add_box("right_pier_%d" % k, (xx, 5.32, Z0 + 1.36), (0.74, 1.06, 2.72), "CONCRETE", bevel=0.04)
        snow_cap("right_pier_snow_%d" % k, xx, 5.32, Z0 + 2.72, 0.78, 1.0, 0.13)
    pc.add_box("back_wall", (-1.75, 2.20, Z0 + 1.30), (0.82, 6.1, 2.60), "CONCRETE_DARK", bevel=0.05)
    pc.add_box("back_ledge", (-1.75, 2.20, Z0 + 2.68), (1.04, 6.3, 0.24), "CONCRETE_LIGHT", bevel=0.04)
    snow_cap("back_snow", -1.75, 2.20, Z0 + 2.80, 0.9, 5.9, 0.12)
    for k, yy in enumerate((0.2, 3.9)):
        pc.add_box("back_pier_%d" % k, (-1.87, yy, Z0 + 1.36), (1.06, 0.74, 2.72), "CONCRETE", bevel=0.04)
        snow_cap("back_pier_snow_%d" % k, -1.87, yy, Z0 + 2.72, 1.0, 0.78, 0.13)
    for k, xx in enumerate((0.9, 2.6, 4.3)):
        pc.add_box("right_win_%d" % k, (xx, 4.78, Z0 + 1.55), (1.25, 0.08, 0.66), "GRIME")

    # ---- machinery cluster (front-right)
    TX, TY = 5.95, 3.15
    pc.add_cyl("drum_base", (TX, TY, Z0 + 0.16), 0.98, 0.32, "CONCRETE_DARK", vertices=18, bevel=0.03)
    pc.add_cyl("drum_body", (TX, TY, Z0 + 1.20), 0.82, 1.80, "CONCRETE_LIGHT", vertices=18, bevel=0.04)
    pc.add_cyl("drum_band_lo", (TX, TY, Z0 + 0.52), 0.86, 0.18, "STEEL_DARK", vertices=18)
    pc.add_cyl("drum_band_hi", (TX, TY, Z0 + 1.86), 0.86, 0.18, "HAZARD", vertices=18)
    pc.add_cyl("drum_snow", (TX, TY, Z0 + 2.16), 0.80, 0.14, SNOW, vertices=18)
    pc.add_box("mach_box_a", (6.75, 1.35, Z0 + 0.72), (1.55, 2.0, 1.44), "GRIME", bevel=0.05)
    pc.add_box("mach_top_a", (6.75, 1.35, Z0 + 1.50), (1.35, 1.8, 0.16), "STEEL_LIGHT", bevel=0.03)
    snow_cap("mach_snow_a", 6.85, 1.55, Z0 + 1.58, 0.9, 1.1, 0.12)
    pc.add_box("mach_box_b", (3.60, 4.05, Z0 + 0.55), (1.7, 1.6, 1.10), "CONCRETE_DARK", bevel=0.05)
    snow_cap("mach_snow_b", 3.60, 4.05, Z0 + 1.10, 1.5, 1.4, 0.13)
    pc.add_cyl("pipe_tower", (3.55, -0.65, Z0 + 1.65), 0.34, 3.30, "CONCRETE", vertices=14, bevel=0.03)
    pc.add_cyl("pipe_tower_snow", (3.55, -0.65, Z0 + 3.40), 0.42, 0.20, SNOW, vertices=14)
    pc.add_cyl("pipe_tower_band", (3.55, -0.65, Z0 + 2.10), 0.38, 0.28, "CRIMSON", vertices=14)
    pc.add_cyl("h_drum", (4.65, -0.05, Z0 + 0.48), 0.46, 1.45, "STEEL_DARK", axis="X", vertices=14, bevel=0.03)
    pc.add_cyl("h_drum_band", (4.65, -0.05, Z0 + 0.48), 0.49, 0.26, "HAZARD", axis="X", vertices=14)
    for k, yy in enumerate((0.45, 1.35)):
        pc.add_box("chute_%d" % k, (6.20, yy, Z0 + 1.00), (0.32, 0.34, 2.35), "CRIMSON", bevel=0.04, rot=(0, r(27), 0))
        pc.add_box("chute_hi_%d" % k, (6.26, yy, Z0 + 1.04), (0.18, 0.36, 1.95), "CRIMSON_LIGHT", rot=(0, r(27), 0))
    pc.add_box("crate_a", (7.15, -6.05, Z0 + 0.42), (1.15, 1.15, 0.84), "STEEL", bevel=0.04)
    snow_cap("crate_snow", 7.15, -6.05, Z0 + 0.84, 1.0, 1.0, 0.12)
    for k, (bx, by) in enumerate(((7.4, 6.7), (7.5, -7.0), (-6.4, 6.9), (-6.5, -6.9))):
        pc.add_cyl("bollard_%d" % k, (bx, by, Z0 + 0.34), 0.16, 0.68, "STEEL_DARK", vertices=10)
        pc.add_cyl("bollard_snow_%d" % k, (bx, by, Z0 + 0.73), 0.20, 0.12, SNOW, vertices=10)

    pc.finish_asset("camach", out_root=OUT_ROOT)
    report("camach")


# =====================================================================
# CAOILD  Tech Oil Derrick (domed tank tower, pumpjack, red shed, yellow flag)
# =====================================================================
def build_caolid():
    pc.reset_scene()
    SNOW = "IVORY_LIGHT"
    Z0 = 0.34

    # ---- pad
    pc.add_box("pad_base", (0, 0, 0.09), (10.4, 9.8, 0.18), "CONCRETE_DARK", bevel=0.06)
    pc.add_box("pad_top", (0, 0, 0.26), (9.8, 9.2, 0.16), "CONCRETE_LIGHT", bevel=0.03)
    for i, (sx, sy, x, y) in enumerate(((5.6, 1.4, 0.8, -3.95), (2.2, 2.2, -4.05, 0.9), (2.4, 1.2, 3.4, 4.0),
                                         (1.8, 1.6, -1.2, 3.9), (3.0, 0.7, 1.2, 4.35))):
        pc.add_box("pad_snow_%d" % i, (x, y, Z0 + 0.015), (sx, sy, 0.06), SNOW, bevel=0.04)
    for k in range(5):
        pc.add_box("pad_haz_f_%d" % k, (4.98, -4.0 + 2.0 * k, Z0 + 0.02), (0.30, 0.95, 0.05), "HAZARD")
    for k in range(5):
        pc.add_box("pad_haz_s_%d" % k, (-4.6 + 2.0 * k, -4.42, Z0 + 0.02), (0.95, 0.30, 0.05), "HAZARD")
    for k in range(4):
        pc.add_box("pad_tile_%d" % k, (4.85, -4.0 + 2.3 * k, Z0 + 0.02), (0.4, 0.5, 0.05), "ALLIED_BLUE")
    pc.add_box("step_front", (5.4, -0.4, 0.16), (0.8, 4.6, 0.32), "CONCRETE", bevel=0.04)

    # ---- tall domed tank tower
    TX, TY = -0.55, 1.75
    pc.add_cyl("tank_base", (TX, TY, Z0 + 0.24), 1.86, 0.48, "CONCRETE_DARK", vertices=24, bevel=0.04)
    pc.add_cyl("tank_body", (TX, TY, Z0 + 2.60), 1.58, 4.25, "CONCRETE_LIGHT", vertices=24, bevel=0.05)
    pc.add_cyl("tank_band_lo", (TX, TY, Z0 + 0.78), 1.62, 0.26, "RUST", vertices=24)
    pc.add_cyl("tank_band_mid", (TX, TY, Z0 + 2.65), 1.62, 0.18, "STEEL_LIGHT", vertices=24)
    pc.add_cyl("tank_band_hi", (TX, TY, Z0 + 4.35), 1.63, 0.24, "STEEL_DARK", vertices=24)
    for i in range(6):
        a = i * math.pi / 3.0 + 0.25
        pc.add_box("tank_seam_%d" % i, (TX + math.cos(a) * 1.58, TY + math.sin(a) * 1.58, Z0 + 2.60),
                   (0.16, 0.22, 4.0), "IVORY_DARK", rot=(0, 0, a), bevel=0.02)
    # dome: pale blue-gray shell + snow cap
    pc.add_cyl("dome_rim", (TX, TY, Z0 + 4.72), 1.72, 0.24, "STEEL", vertices=24, bevel=0.03)
    pc.add_sphere("dome", (TX, TY, Z0 + 4.86), 1.62, "ALLIED_BLUE_LIGHT", segments=24, rings=12, scale=(1.0, 1.0, 0.98))
    pc.add_sphere("dome_snow", (TX, TY, Z0 + 5.28), 1.44, SNOW, segments=24, rings=10, scale=(1.0, 1.0, 0.86))
    pc.add_torus("dome_snow_ring", (TX, TY, Z0 + 5.05), 1.56, 0.10, "STEEL_LIGHT", major_segments=24, minor_segments=6)
    pc.add_cyl("dome_neck", (TX, TY, Z0 + 6.28), 0.52, 0.36, "STEEL_DARK", vertices=16)
    pc.add_cyl("dome_cap", (TX, TY, Z0 + 6.58), 0.68, 0.24, "STEEL_LIGHT", vertices=16)
    pc.add_sphere("dome_knob", (TX, TY, Z0 + 6.80), 0.26, "CONCRETE", segments=12, rings=6)
    pc.add_cone("dome_spike", (TX, TY, Z0 + 7.05), 0.08, 0.02, 0.55, "STEEL_DARK", vertices=8)
    pc.add_box("dome_pennant", (TX - 0.28, TY, Z0 + 7.10), (0.10, 0.42, 0.26), "CRIMSON")
    # ladder + pipe on the tank (-Y side)
    LY = TY - 1.66
    for k, sx in enumerate((-0.26, 0.26)):
        pc.add_box("tank_ladder_rail_%d" % k, (TX + sx, LY, Z0 + 2.65), (0.08, 0.10, 4.10), "RUST")
    for k in range(9):
        pc.add_box("tank_ladder_rung_%d" % k, (TX, LY, Z0 + 0.85 + 0.44 * k), (0.54, 0.07, 0.07), "RUST")
    pc.add_cyl("tank_pipe", (TX + 1.10, TY - 1.25, Z0 + 3.60), 0.14, 2.4, "STEEL_DARK", vertices=10)

    # ---- red shed (front-left)
    SX, SY = -3.15, -2.15
    pc.add_box("shed_body", (SX, SY, Z0 + 1.10), (3.2, 2.9, 2.20), "CRIMSON_DARK", bevel=0.05)
    for k, (px, py) in enumerate(((SX + 1.62, SY - 0.72), (SX + 1.62, SY + 0.72), (SX - 0.6, SY - 1.47))):
        pc.add_box("shed_panel_%d" % k, (px, py, Z0 + 1.15),
                   (0.10, 1.15, 1.75) if k < 2 else (1.15, 0.10, 1.75), "CRIMSON", bevel=0.03)
    pc.add_box("shed_door", (SX + 1.64, SY - 0.72, Z0 + 0.95), (0.08, 0.72, 1.45), "BLACK")
    for k, sx in enumerate((SX - 0.9, SX + 0.9)):
        pc.add_box("shed_corner_%d" % k, (sx, SY + 1.48, Z0 + 1.10), (0.22, 0.14, 2.10), "BLACK")
    pc.add_box("shed_sill", (SX, SY, Z0 + 0.14), (3.34, 3.04, 0.28), "GRIME", bevel=0.03)
    # snow roof with red top block
    pc.add_box("shed_roof", (SX, SY, Z0 + 2.34), (3.75, 3.40, 0.30), SNOW, bevel=0.06)
    pc.add_box("shed_roof_snow", (SX - 0.75, SY - 0.75, Z0 + 2.56), (1.9, 1.6, 0.18), "WHITE", bevel=0.05)
    pc.add_box("shed_roof_red", (SX + 0.35, SY + 0.20, Z0 + 2.62), (2.05, 1.85, 0.28), "CRIMSON", bevel=0.05)
    pc.add_box("shed_roof_red_hi", (SX + 0.35, SY + 0.20, Z0 + 2.78), (1.75, 1.55, 0.10), "CRIMSON_LIGHT", bevel=0.03)

    # ---- flagpole + yellow flag (far left)
    FX, FY = -4.65, -3.05
    pc.add_box("flag_base", (FX, FY, Z0 + 0.22), (0.7, 0.7, 0.44), "CONCRETE", bevel=0.05)
    pc.add_cyl("flag_pole", (FX, FY, Z0 + 4.95), 0.085, 9.4, "STEEL_DARK", vertices=10)
    pc.add_sphere("flag_finial", (FX, FY, Z0 + 9.74), 0.14, "GOLD", segments=10, rings=6)
    yellow_flag("of", FX, FY, Z0 + 8.55, w=2.05, h=1.22)

    # ---- pumpjack: A-frame tower, tan walking beam, horsehead, wellhead
    PX, PY = 1.15, 1.25
    apex = (PX, PY, Z0 + 3.55)
    for k, (ox, oy) in enumerate(((0.95, 0.85), (0.95, -0.85), (-0.95, 0.85), (-0.95, -0.85))):
        rod("derrick_leg_%d" % k, (PX + ox, PY + oy, Z0), apex, 0.11, "STEEL_DARK", vertices=8)
    for k, zz in enumerate((1.1, 2.1, 3.0)):
        hw = 0.95 * (1.0 - (zz - 0.3) / 3.9)
        pc.add_box("derrick_brace_x_%d" % k, (PX, PY + (0.85 * (1.0 - (zz - 0.3) / 3.7)), Z0 + zz), (hw * 2.1, 0.10, 0.10), "STEEL_DARK")
        pc.add_box("derrick_brace_y_%d" % k, (PX + (0.95 * (1.0 - (zz - 0.3) / 3.7)), PY, Z0 + zz), (0.10, hw * 1.9, 0.10), "STEEL_DARK")
    # red ladder up the tower (-Y face)
    for k, sx in enumerate((-0.22, 0.22)):
        pc.add_box("derrick_ladder_rail_%d" % k, (PX + sx, PY - 0.96, Z0 + 1.85), (0.07, 0.08, 3.5), "RUST", rot=(r(-9), 0, 0))
    for k in range(7):
        pc.add_box("derrick_ladder_rung_%d" % k, (PX, PY - 1.00 + 0.028 * (k * 0.45), Z0 + 0.35 + 0.46 * k), (0.46, 0.06, 0.06), "RUST")
    # walking beam (tan) angled up toward +X
    tilt = r(14.5)
    BL = 5.0
    bc = (PX + 0.85, PY, Z0 + 3.95)
    pc.add_box("beam_main", bc, (BL, 0.62, 0.56), "KHAKI", bevel=0.08, rot=(0, -tilt, 0))
    pc.add_box("beam_top", (bc[0], bc[1], bc[2] + 0.30), (BL - 0.3, 0.48, 0.10), "WOOD", bevel=0.03, rot=(0, -tilt, 0))
    pc.add_box("beam_tail", (bc[0] - 2.75, bc[1], bc[2] - 0.64), (0.9, 0.78, 0.95), "STEEL_DARK", bevel=0.06)
    pc.add_box("beam_tail_snow", (bc[0] - 2.75, bc[1], bc[2] - 0.12), (0.8, 0.7, 0.12), SNOW, bevel=0.04)
    pc.add_cyl("beam_pivot", (PX, PY, Z0 + 3.85), 0.30, 1.1, "STEEL", axis="Y", vertices=12)
    # horsehead at the +X end
    HH = (bc[0] + 2.42, PY, bc[2] + 0.66)
    pc.add_box("horsehead", (HH[0] + 0.10, HH[1], HH[2] - 0.25), (0.72, 1.05, 2.05), "KHAKI", bevel=0.12, rot=(0, r(-10), 0))
    pc.add_box("horsehead_face", (HH[0] + 0.36, HH[1], HH[2] - 0.75), (0.34, 0.92, 1.05), "WOOD", bevel=0.10, rot=(0, r(-22), 0))
    pc.add_box("horsehead_snow", (HH[0] - 0.05, HH[1], HH[2] + 0.76), (0.62, 0.9, 0.14), SNOW, bevel=0.04)
    # bridle + rod down to wellhead
    for k, sy in enumerate((-0.32, 0.32)):
        rod("bridle_%d" % k, (HH[0] + 0.32, PY + sy, HH[2] - 1.05), (3.55, PY + sy * 0.4, Z0 + 1.55), 0.055, "STEEL_DARK", vertices=6)
    pc.add_cyl("pump_rod", (3.55, PY, Z0 + 0.95), 0.09, 1.45, "STEEL_LIGHT", vertices=8)
    # wellhead
    WX2, WY2 = 3.55, PY
    pc.add_box("well_base", (WX2, WY2, Z0 + 0.36), (1.45, 1.45, 0.72), "CONCRETE_DARK", bevel=0.05)
    pc.add_box("well_body", (WX2, WY2, Z0 + 1.05), (0.95, 0.95, 0.72), "STEEL_DARK", bevel=0.05)
    pc.add_cyl("well_top", (WX2, WY2, Z0 + 1.50), 0.36, 0.26, "STEEL_LIGHT", vertices=14, bevel=0.03)
    pc.add_torus("well_wheel", (WX2 + 0.42, WY2, Z0 + 1.15), 0.36, 0.06, "CRIMSON", rot=(0, r(90), 0), major_segments=16, minor_segments=6)
    pc.add_box("well_wheel_spoke_a", (WX2 + 0.42, WY2, Z0 + 1.15), (0.07, 0.70, 0.07), "CRIMSON")
    pc.add_box("well_wheel_spoke_b", (WX2 + 0.42, WY2, Z0 + 1.15), (0.07, 0.07, 0.70), "CRIMSON")
    pc.add_cyl("well_pipe_a", (WX2, WY2 - 0.95, Z0 + 0.52), 0.16, 1.7, "RUST", axis="Y", vertices=10)
    pc.add_cyl("well_pipe_b", (WX2 + 0.90, WY2, Z0 + 0.50), 0.14, 1.4, "RUST", axis="X", vertices=10)

    # ---- front horizontal tank + pipes
    pc.add_box("htank_saddle_a", (0.35, -1.35, Z0 + 0.22), (0.36, 1.5, 0.44), "CONCRETE_DARK", bevel=0.03)
    pc.add_box("htank_saddle_b", (1.35, -1.35, Z0 + 0.22), (0.36, 1.5, 0.44), "CONCRETE_DARK", bevel=0.03)
    pc.add_cyl("htank_body", (0.85, -1.35, Z0 + 0.90), 0.62, 2.45, "STEEL_LIGHT", axis="X", vertices=16, bevel=0.04)
    for k, xx in enumerate((0.05, 0.85, 1.65)):
        pc.add_cyl("htank_band_%d" % k, (xx, -1.35, Z0 + 0.90), 0.65, 0.14, "STEEL_DARK", axis="X", vertices=16)
    pc.add_cyl("htank_snow", (0.85, -1.35, Z0 + 1.40), 0.50, 2.1, "WHITE", axis="X", vertices=12, bevel=0.05)
    pc.add_cyl("htank_pipe", (2.35, -1.10, Z0 + 0.65), 0.13, 2.2, "RUST", axis="X", vertices=10)
    pc.add_cyl("htank_stack", (2.35, -1.10, Z0 + 1.25), 0.20, 1.3, "STEEL_DARK", vertices=12)

    # ---- right side machinery block
    pc.add_box("mach_block", (3.55, 3.45, Z0 + 1.05), (2.15, 1.95, 2.10), "CONCRETE_DARK", bevel=0.06)
    pc.add_box("mach_cap", (3.55, 3.45, Z0 + 2.16), (2.35, 2.15, 0.22), "STEEL_DARK", bevel=0.04)
    snow_cap("mach_snow", 3.45, 3.45, Z0 + 2.27, 1.95, 1.75, 0.14)
    pc.add_box("mach_panel", (4.64, 3.45, Z0 + 1.15), (0.10, 1.35, 1.25), "GRIME")
    pc.add_cyl("mach_drum", (1.95, 3.60, Z0 + 0.95), 0.55, 1.75, "STEEL_DARK", vertices=16, bevel=0.04)
    pc.add_cyl("mach_drum_snow", (1.95, 3.60, Z0 + 1.88), 0.52, 0.14, SNOW, vertices=16)
    pc.add_cyl("mach_drum_band", (1.95, 3.60, Z0 + 1.35), 0.59, 0.18, "HAZARD", vertices=16)
    pc.add_box("crate", (4.35, -3.55, Z0 + 0.38), (1.15, 1.0, 0.76), "STEEL", bevel=0.04)
    snow_cap("crate_snow", 4.35, -3.55, Z0 + 0.76, 1.0, 0.86, 0.12)
    for k, (bx, by) in enumerate(((4.85, 4.35), (4.9, -4.3), (-4.8, 4.35), (-4.8, -4.3))):
        pc.add_cyl("bollard_%d" % k, (bx, by, Z0 + 0.34), 0.16, 0.68, "STEEL_DARK", vertices=10)
        pc.add_cyl("bollard_snow_%d" % k, (bx, by, Z0 + 0.73), 0.20, 0.12, SNOW, vertices=10)

    pc.finish_asset("caoild", out_root=OUT_ROOT)
    report("caoild")


if __name__ == "__main__":
    which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    builds = [("caeast01", build_caeast01), ("cala02", build_cala02), ("calond02", build_calond02),
              ("camach", build_camach), ("caoild", build_caolid)]
    for key, fn in builds:
        if not which or key in which:
            fn()
