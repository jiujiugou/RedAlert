"""P2 building batch 3: CAOUTP, CAPOWR, CASYDN01, CATHOSP, NAPSYB, YACOMD, YAROCK.
Blender 5.3, background-safe. Low-poly stylized-realistic massing from RA2 SHP previews.
1 unit = 1 m, +X forward, base on Z=0.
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

# extra palette entries (runtime only, p0_common.py untouched)
pc.PALETTE["SYSDN_GREEN"] = (92, 156, 62)
pc.PALETTE["SYSDN_YELLOW"] = (238, 232, 112)
pc.PALETTE["SYSDN_BLUE"] = (22, 58, 146)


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


def prism(name, pts, thick, mat, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Extruded polygon: pts (CCW) in local XY, thickness along local Z."""
    n = len(pts)
    verts = [(x, y, -thick / 2.0) for (x, y) in pts] + [(x, y, thick / 2.0) for (x, y) in pts]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    pc.finalize(ob, 0.0)
    ob.data.materials.append(pc.make_material(mat))
    return ob


def yellow_flag(prefix, x, y, z, w=1.30, h=0.74):
    pc.add_box(prefix + "_flag", (x, y + w / 2.0 + 0.05, z), (0.07, w, h), "HAZARD")
    pc.add_box(prefix + "_flag_emb", (x, y + w * 0.52, z + 0.02), (0.09, w * 0.30, h * 0.46), "CRIMSON")
    pc.add_box(prefix + "_flag_band", (x, y + w * 0.28, z - h * 0.30), (0.09, w * 0.40, h * 0.16), "ORANGE")
    pc.add_box(prefix + "_flag_tip", (x, y + w * 0.86, z - h * 0.12), (0.09, w * 0.20, h * 0.52), "HAZARD")


# =====================================================================
# CAOUTP  Tech Outpost (missile turret bunker + snowy silo + landing pad)
# =====================================================================
def build_caoutp():
    pc.reset_scene()
    SNOW = "IVORY_LIGHT"

    pc.add_box("slab", (0, 0, 0.15), (13.6, 10.2, 0.30), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("deck", (0, 0, 0.32), (13.2, 9.8, 0.08), "CONCRETE")
    for i, (x, y, sx, sy) in enumerate(((0, -4.95, 12.6, 0.35), (0, 4.95, 12.6, 0.35),
                                        (6.65, 0, 0.35, 9.4), (-6.65, 0, 0.35, 9.4))):
        pc.add_box("snow_rim_%d" % i, (x, y, 0.40), (sx, sy, 0.12), SNOW, bevel=0.04)

    # ---- left concrete silo tower
    TX, TY = -3.4, 1.3
    pc.add_cyl("tw_base", (TX, TY, 1.02), 2.55, 1.35, "CONCRETE_LIGHT", vertices=20, bevel=0.05)
    pc.add_cyl("tw_body", (TX, TY, 3.5), 2.05, 4.1, "CONCRETE", vertices=20, bevel=0.05)
    for k, z in enumerate((1.9, 3.0, 4.1)):
        pc.add_cyl("tw_band%d" % k, (TX, TY, z), 2.13, 0.16, "CONCRETE_DARK", vertices=20)
    for k in range(6):
        a = r(k * 60 + 15)
        pc.add_box("tw_rib%d" % k, (TX + 2.02 * math.cos(a), TY + 2.02 * math.sin(a), 3.5),
                   (0.30, 0.30, 4.0), "CONCRETE_LIGHT", bevel=0.02, rot=(0, 0, a))
    pc.add_cyl("tw_cap_ring", (TX, TY, 5.42), 2.12, 0.24, "STEEL_DARK", vertices=20)
    pc.add_sphere("tw_snow", (TX, TY, 5.50), 1.85, SNOW, segments=20, rings=8, scale=(1, 1, 0.58))
    pc.add_cyl("tw_dome_drum", (TX + 0.55, TY - 1.05, 5.45), 0.95, 0.40, "GUNMETAL", vertices=14)
    pc.add_box("tw_dome", (TX + 0.55, TY - 1.15, 6.05), (1.7, 1.5, 1.15), "ALLIED_BLUE_DARK", bevel=0.25)
    pc.add_box("tw_dome_fin", (TX + 0.05, TY - 1.25, 6.62), (0.5, 1.4, 0.35), "STEEL_DARK", bevel=0.05)

    # ---- tall red banner slabs in front of the silo
    pc.add_box("red_a", (-2.15, -0.55, 3.20), (0.85, 1.15, 5.7), "CRIMSON", bevel=0.06, rot=(0, 0, r(-18)))
    pc.add_box("red_b", (-1.25, 0.60, 2.65), (0.85, 1.0, 4.6), "CRIMSON_LIGHT", bevel=0.06, rot=(0, 0, r(-18)))

    # ---- central gunmetal hub
    CX, CY = 1.2, 0.2
    pc.add_box("hub_base", (CX, CY, 0.66), (6.1, 5.1, 0.56), "STEEL_DARK", bevel=0.08)
    pc.add_box("hub", (CX, CY, 2.05), (5.8, 4.8, 3.4), "GUNMETAL", bevel=0.45)
    pc.add_box("hub_trim2", (CX, CY, 1.28), (5.9, 4.9, 0.16), "STEEL_LIGHT")
    pc.add_box("hub_trim1", (CX, CY, 3.22), (5.9, 4.9, 0.14), "STEEL_LIGHT")
    pc.add_box("hub_cap", (CX, CY, 3.82), (5.4, 4.4, 0.28), "STEEL_DARK", bevel=0.10)
    for k, (dx, dy, sx, sy) in enumerate(((0, -2.43, 3.6, 0.10), (0, 2.43, 3.6, 0.10),
                                          (2.93, 0, 0.10, 3.0), (-2.93, 0, 0.10, 3.0))):
        pc.add_box("hub_win%d" % k, (CX + dx, CY + dy, 2.35), (sx, sy, 0.62), "BLACK")
    pc.add_box("hub_door", (CX + 2.92, CY + 0.7, 1.62), (0.12, 1.2, 2.3), "BLACK")
    pc.add_box("hub_deck", (CX + 0.1, CY - 0.1, 3.98), (4.6, 3.8, 0.12), "CONCRETE_LIGHT")
    pc.add_box("hub_vent1", (CX - 1.6, CY + 1.2, 4.22), (0.7, 0.7, 0.4), "STEEL_DARK", bevel=0.05)
    pc.add_box("hub_vent2", (CX - 1.7, CY - 0.8, 4.18), (0.5, 0.5, 0.3), "STEEL", bevel=0.04)

    # ---- orange missile turret on the roof (front-right)
    UX, UY = 2.3, -0.85
    pc.add_cyl("tur_base", (UX, UY, 4.22), 1.25, 0.42, "STEEL_DARK", vertices=12, bevel=0.04)
    pc.add_cyl("tur_collar", (UX, UY, 4.56), 0.9, 0.32, "GUNMETAL", vertices=12)
    pc.add_box("tur_body", (UX + 0.20, UY, 5.06), (1.9, 1.9, 1.25), "HAZARD", bevel=0.22, rot=(0, r(-8), 0))
    pc.add_box("tur_side", (UX + 0.50, UY - 0.93, 5.0), (1.3, 0.14, 0.75), "CRIMSON_LIGHT")
    pc.add_box("tur_top", (UX + 0.02, UY, 5.72), (1.35, 1.1, 0.22), "GOLD", bevel=0.06, rot=(0, r(-8), 0))
    for i, (dy, dz) in enumerate(((-0.45, 0.10), (-0.45, -0.42), (0.45, 0.10), (0.45, -0.42))):
        yy = UY + dy
        zz = 5.06 + dz
        pc.add_cyl("tur_tube%d" % i, (UX + 1.20, yy, zz), 0.25, 1.75, "ORANGE", vertices=12, rot=(0, r(80), 0))
        pc.add_cyl("tur_tip%d" % i, (UX + 1.20 + 0.88 * 0.985, yy, zz + 0.88 * 0.174), 0.27, 0.22, "BLACK",
                   vertices=12, rot=(0, r(80), 0))
    pc.add_cyl("tur_sensor_a", (UX + 0.30, UY - 1.01, 5.22), 0.15, 0.10, "ALLIED_BLUE_DARK", axis="Y", vertices=10)
    pc.add_cyl("tur_sensor_b", (UX - 0.35, UY - 1.01, 5.08), 0.13, 0.10, "ALLIED_BLUE_DARK", axis="Y", vertices=10)
    pc.add_box("tur_ammo", (UX - 0.95, UY + 0.9, 4.45), (0.75, 0.9, 0.6), "ORANGE", bevel=0.08)

    # ---- flag pole
    FX, FY = -0.7, 1.9
    pc.add_cyl("flag_foot", (FX, FY, 4.15), 0.28, 0.5, "STEEL_DARK", vertices=10)
    pc.add_cyl("flag_pole", (FX, FY, 6.5), 0.07, 6.6, "STEEL_LIGHT", vertices=10)
    pc.add_sphere("flag_finial", (FX, FY, 9.86), 0.11, "GOLD", segments=10, rings=6)
    yellow_flag("of", FX, FY, 9.1, w=1.35, h=0.80)

    # ---- circular landing pad (front-right)
    PX, PY = 4.15, -3.15
    pc.add_cyl("pad_disc", (PX, PY, 0.39), 1.75, 0.10, "CONCRETE_LIGHT", vertices=28)
    pc.add_cyl("pad_inner", (PX, PY, 0.44), 1.30, 0.06, "CONCRETE", vertices=28)
    pc.add_torus("pad_ring", (PX, PY, 0.47), 1.48, 0.085, "HAZARD", major_segments=28, minor_segments=6)

    # ---- truss gantry on the left
    GX, GY = -5.7, -2.2
    for li, dy in enumerate((-1.05, 1.05)):
        lx = GX
        ly = GY + dy
        pc.add_box("gan_post_a%d" % li, (lx - 0.25, ly, 1.95), (0.16, 0.16, 3.7), "STEEL_DARK")
        pc.add_box("gan_post_b%d" % li, (lx + 0.25, ly, 1.95), (0.16, 0.16, 3.7), "STEEL_DARK")
        for k in range(4):
            zz = 0.95 + k * 0.82
            pc.add_box("gan_brace_a%d_%d" % (li, k), (lx, ly, zz), (0.07, 0.62, 0.10), "STEEL_LIGHT", rot=(r(35), 0, 0))
            pc.add_box("gan_brace_b%d_%d" % (li, k), (lx, ly, zz), (0.07, 0.62, 0.10), "STEEL_LIGHT", rot=(r(-35), 0, 0))
    pc.add_box("gan_beam", (GX, GY, 3.95), (0.55, 2.9, 0.42), "CONCRETE_LIGHT", bevel=0.05)
    pc.add_box("gan_beam_haz", (GX, GY, 3.95), (0.58, 2.5, 0.22), "HAZARD")

    # ---- snow patches / crates
    for i, (x, y, sx, sy) in enumerate(((-5.4, 3.6, 1.8, 1.2), (0.6, -4.2, 2.0, 0.9),
                                        (5.6, 3.9, 1.5, 1.1), (-1.4, 4.4, 1.6, 0.8))):
        pc.add_box("snow_patch_%d" % i, (x, y, 0.40), (sx, sy, 0.16), SNOW, bevel=0.06)
    pc.add_box("crate_a", (-1.1, -3.3, 0.72), (1.1, 1.0, 0.75), "GUNMETAL", bevel=0.05, rot=(0, 0, r(12)))
    pc.add_box("crate_b", (-0.15, -3.65, 0.62), (0.8, 0.8, 0.55), "CONCRETE_LIGHT", bevel=0.05)

    pc.finish_asset("caoutp", out_root=OUT_ROOT, preview_size=(800, 720))
    report("caoutp")


# =====================================================================
# CAPOWR  Tech Civilian Power Plant (twin stacks + pylon + tanks)
# =====================================================================
def smokestack(tag, x, y, z0, rad, top):
    pc.add_cyl(tag + "_base", (x, y, z0 + 0.55), rad * 1.35, 1.1, "CONCRETE_LIGHT", vertices=18, bevel=0.05)
    pc.add_cyl(tag + "_band0", (x, y, z0 + 1.15), rad * 1.15, 0.22, "CONCRETE_DARK", vertices=18)
    z1 = z0 + 1.2
    zt = top - 0.45
    pc.add_cyl(tag + "_shaft", (x, y, (z1 + zt) / 2.0), rad, zt - z1, "GUNMETAL", vertices=18)
    pc.add_cone(tag + "_taper", (x, y, zt + 0.10), rad, rad * 0.80, 0.34, "GUNMETAL", vertices=18)
    rb = z0 + (top - z0) * 0.66
    pc.add_cyl(tag + "_red1", (x, y, rb), rad * 1.06, 0.55, "CRIMSON", vertices=18)
    pc.add_cyl(tag + "_blk1", (x, y, rb + 0.42), rad * 1.04, 0.30, "BLACK", vertices=18)
    rb2 = z0 + (top - z0) * 0.84
    pc.add_cyl(tag + "_red2", (x, y, rb2), rad * 1.05, 0.32, "CRIMSON", vertices=18)
    pc.add_cyl(tag + "_bandtop", (x, y, top - 0.06), rad * 0.86, 0.26, "STEEL_DARK", vertices=18)
    pc.add_cyl(tag + "_snow", (x, y, top + 0.09), rad * 0.80, 0.10, "IVORY_LIGHT", vertices=18)


def build_capowr():
    pc.reset_scene()
    SNOW = "IVORY_LIGHT"

    pc.add_box("slab", (0, 0, 0.15), (7.4, 7.4, 0.30), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("deck", (0, 0, 0.33), (7.0, 7.0, 0.08), "CONCRETE")
    for i, (x, y, sx, sy) in enumerate(((0, -3.55, 6.7, 0.3), (0, 3.55, 6.7, 0.3),
                                        (3.55, 0, 0.3, 6.4), (-3.55, 0, 0.3, 6.4))):
        pc.add_box("snow_rim_%d" % i, (x, y, 0.40), (sx, sy, 0.12), SNOW, bevel=0.04)
    pc.add_box("haz_f", (0.0, -3.48, 0.38), (3.0, 0.12, 0.10), "HAZARD")

    # ---- twin smokestacks (left-rear)
    smokestack("stk_a", -2.35, 1.45, 0.36, 0.62, 8.15)
    smokestack("stk_b", -0.95, 2.05, 0.36, 0.56, 7.45)

    # ---- stepped main block
    pc.add_box("main_lo", (0.35, 0.75, 1.75), (4.7, 4.3, 2.85), "CONCRETE", bevel=0.12)
    pc.add_box("main_trim_lo", (0.35, 0.75, 0.74), (4.95, 4.55, 0.22), "CONCRETE_DARK", bevel=0.04)
    pc.add_box("main_mid", (0.45, 0.8, 3.65), (3.7, 3.4, 1.25), "CONCRETE_LIGHT", bevel=0.10)
    pc.add_box("main_trim_mid", (0.45, 0.8, 3.06), (3.9, 3.6, 0.16), "KHAKI")
    pc.add_box("main_top", (0.45, 0.8, 4.55), (3.0, 2.7, 0.72), "CONCRETE", bevel=0.08)
    pc.add_box("roof_snow", (0.45, 0.8, 4.95), (3.05, 2.75, 0.14), SNOW, bevel=0.04)

    # dark slots on main_lo (-Y and +X faces)
    for k in range(4):
        pc.add_box("win_f%d" % k, (-1.25 + 0.95 * k, -1.41, 1.95), (0.36, 0.10, 1.85), "BLACK")
    for k in range(3):
        pc.add_box("win_r%d" % k, (2.71, 0.05 + 0.72 * k, 1.95), (0.10, 0.36, 1.85), "BLACK")
    for k in range(3):
        pc.add_box("win_m%d" % k, (-0.55 + 0.95 * k, -0.92, 3.70), (0.34, 0.10, 0.72), "GUNMETAL")
    pc.add_cyl("pipe_a", (2.72, -0.9, 1.6), 0.13, 2.4, "CRIMSON", vertices=10)
    pc.add_cyl("pipe_b", (2.72, -0.45, 1.6), 0.10, 2.4, "CRIMSON_DARK", vertices=10)

    # roof red/black machinery
    for k in range(3):
        rx = 0.45 - 0.72 + 0.72 * k
        pc.add_box("roof_red%d" % k, (rx, 0.65, 5.32), (0.52, 1.85, 0.62), "CRIMSON", bevel=0.08)
        for j in range(5):
            pc.add_box("roof_rib%d_%d" % (k, j), (rx, 0.65 - 0.72 + 0.36 * j, 5.60), (0.44, 0.12, 0.18), "BLACK")

    # ---- four small tanks (front-right)
    for i, (tx, ty) in enumerate(((0.0, -2.45), (0.85, -2.6), (1.7, -2.45), (2.5, -1.95))):
        pc.add_cyl("tan%d_base" % i, (tx, ty, 0.44), 0.46, 0.16, "STEEL_DARK", vertices=14)
        pc.add_cyl("tan%d" % i, (tx, ty, 0.98), 0.40, 0.95, "IVORY", vertices=14)
        pc.add_cyl("tan%d_red" % i, (tx, ty, 1.22), 0.415, 0.16, "CRIMSON", vertices=14)
        pc.add_sphere("tan%d_cap" % i, (tx, ty, 1.46), 0.40, SNOW, segments=14, rings=6, scale=(1, 1, 0.55))

    # ---- front-left low annex
    pc.add_box("annex", (-2.55, -2.35, 0.95), (1.9, 1.5, 1.25), "CONCRETE_LIGHT", bevel=0.08)
    pc.add_box("annex_snow", (-2.55, -2.35, 1.63), (1.95, 1.55, 0.14), SNOW, bevel=0.04)
    pc.add_box("annex_door", (-2.55, -3.12, 0.85), (0.9, 0.10, 0.95), "STEEL_DARK")
    pc.add_box("annex_valve1", (-2.95, -2.2, 1.88), (0.42, 0.42, 0.36), "CRIMSON", bevel=0.05)
    pc.add_box("annex_valve2", (-2.2, -2.5, 1.82), (0.34, 0.34, 0.26), "CRIMSON_DARK", bevel=0.05)

    # ---- lattice transmission pylon (right-rear)
    PX, PY = 2.9, 2.3
    H = 5.0
    bw0, bw1 = 0.80, 0.30
    for i, (sx_, sy_) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        rod("pyl_leg%d" % i, (PX + sx_ * bw0 / 2, PY + sy_ * bw0 / 2, 0.40),
            (PX + sx_ * bw1 / 2, PY + sy_ * bw1 / 2, 0.40 + H), 0.065, "BLACK", vertices=6)
    for k, (fr, zz) in enumerate(((0.05, 0.9), (0.30, 1.9), (0.52, 3.0), (0.72, 4.0), (0.88, 4.7))):
        bw = bw0 + (bw1 - bw0) * fr
        for sy_ in (-1, 1):
            pc.add_box("pyl_fx%d_%d" % (k, sy_), (PX, PY + sy_ * bw / 2, zz), (bw, 0.07, 0.07), "BLACK")
        for sx_ in (-1, 1):
            pc.add_box("pyl_fy%d_%d" % (k, sx_), (PX + sx_ * bw / 2, PY, zz), (0.07, bw, 0.07), "BLACK")
    for k, (zz, ln) in enumerate(((4.15, 2.3), (4.85, 2.0), (5.5, 1.6))):
        pc.add_box("pyl_arm%d" % k, (PX, PY, zz), (ln, 0.10, 0.10), "BLACK")
        for j, jx in enumerate((-ln / 2 + 0.08, 0.0, ln / 2 - 0.08)):
            pc.add_cyl("pyl_ins%d_%d" % (k, j), (PX + jx, PY, zz - 0.20), 0.075, 0.30, SNOW, vertices=8)
    pc.add_box("pyl_tip", (PX, PY, 5.85), (0.10, 0.10, 0.6), "BLACK")

    # ---- flag pole
    FX, FY = -0.8, 1.72
    pc.add_cyl("flag_pole", (FX, FY, 6.35), 0.07, 4.2, "STEEL_LIGHT", vertices=10)
    pc.add_sphere("flag_finial", (FX, FY, 8.53), 0.11, "GOLD", segments=10, rings=6)
    yellow_flag("pf", FX, FY, 7.78, w=1.30, h=0.78)

    # snow patches
    for i, (x, y, sx, sy) in enumerate(((-2.6, 2.9, 1.2, 0.8), (3.1, -0.9, 0.8, 1.4), (-3.1, 0.0, 0.6, 1.3))):
        pc.add_box("snow_patch_%d" % i, (x, y, 0.40), (sx, sy, 0.14), SNOW, bevel=0.05)

    pc.finish_asset("capowr", out_root=OUT_ROOT, preview_size=(800, 800))
    report("capowr")


# =====================================================================
# CASYDN01  placeholder dyna-light test pillar (green column, yellow cap, "Front")
# =====================================================================
def build_casydn01():
    pc.reset_scene()
    W = 1.30
    H = 4.32
    pc.add_box("body", (0, 0, H / 2.0), (W, W, H), "SYSDN_GREEN", bevel=0.02)
    pc.add_box("cap", (0, 0, H + 0.06), (W, W, 0.12), "SYSDN_YELLOW", bevel=0.01)

    h = 0.34
    w = 0.20
    t = 0.055
    gap = 0.05
    yf = -W / 2.0 - 0.035
    zb = 1.32

    def bar(name, cx, cz, sx, sz):
        pc.add_box("txt_" + name, (cx, yf, cz), (sx, 0.07, sz), "SYSDN_BLUE")

    x = -(5 * w + 4 * gap) / 2.0
    bar("F_v", x + t / 2, zb + h / 2, t, h)
    bar("F_t", x + w / 2, zb + h - t / 2, w, t)
    bar("F_m", x + w * 0.45, zb + h * 0.48, w * 0.82, t)
    x += w + gap
    bar("r_v", x + t / 2, zb + h / 2, t, h)
    bar("r_t", x + w / 2, zb + h - t / 2, w, t)
    bar("r_r", x + w - t / 2, zb + h - t - t * 0.6, t, t * 1.3)
    x += w + gap
    bar("o_l", x + t / 2, zb + h / 2, t, h)
    bar("o_r", x + w - t / 2, zb + h / 2, t, h)
    bar("o_t", x + w / 2, zb + h - t / 2, w - t * 0.6, t)
    bar("o_b", x + w / 2, zb + t / 2, w - t * 0.6, t)
    x += w + gap
    bar("n_l", x + t / 2, zb + h / 2, t, h)
    bar("n_r", x + w - t / 2, zb + h / 2, t, h)
    bar("n_t", x + w / 2, zb + h - t / 2, w - t, t)
    x += w + gap
    bar("t_v", x + w * 0.5, zb + h / 2, t, h * 0.92)
    bar("t_c", x + w * 0.5, zb + h * 0.74, w, t)

    pc.finish_asset("casydn01", out_root=OUT_ROOT, preview_size=(700, 800))
    report("casydn01")


# =====================================================================
# CATHOSP  Tech Hospital (multi-wing block complex, rooftop helipad)
# =====================================================================
def hwing(tag, cx, cy, sx, sy, h, z0=0.25, mat="CONCRETE"):
    zc = z0 + h / 2.0
    pc.add_box(tag + "_body", (cx, cy, zc), (sx, sy, h), mat, bevel=0.05)
    for i, (ix, iy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        pc.add_box(tag + "_pier%d" % i, (cx + ix * (sx / 2.0 - 0.22), cy + iy * (sy / 2.0 - 0.22), zc),
                   (0.56, 0.56, h + 0.06), "CONCRETE_LIGHT", bevel=0.02)
    top = z0 + h
    pc.add_box(tag + "_roof", (cx, cy, top + 0.11), (sx + 0.22, sy + 0.22, 0.22), "IVORY_LIGHT", bevel=0.05)
    zt = top + 0.24
    for k, (ox, oy, lx, ly) in enumerate(((0, sy / 2.0 + 0.03, sx + 0.30, 0.14), (0, -sy / 2.0 - 0.03, sx + 0.30, 0.14),
                                          (sx / 2.0 + 0.03, 0, 0.14, sy + 0.30), (-sx / 2.0 - 0.03, 0, 0.14, sy + 0.30))):
        pc.add_box(tag + "_trim%d" % k, (cx + ox, cy + oy, zt), (lx, ly, 0.14), "CRIMSON")
    nf = max(2, int((h - 2.0) / 1.55))
    for f in range(nf):
        wz = z0 + 1.55 + f * 1.55
        pc.add_box(tag + "_wa%d" % f, (cx, cy + sy / 2.0 + 0.03, wz), (sx - 0.95, 0.10, 0.74), "GUNMETAL")
        pc.add_box(tag + "_wb%d" % f, (cx, cy - sy / 2.0 - 0.03, wz), (sx - 0.95, 0.10, 0.74), "GUNMETAL")
        pc.add_box(tag + "_wc%d" % f, (cx + sx / 2.0 + 0.03, cy, wz), (0.10, sy - 0.95, 0.74), "GUNMETAL")
        pc.add_box(tag + "_wd%d" % f, (cx - sx / 2.0 - 0.03, cy, wz), (0.10, sy - 0.95, 0.74), "GUNMETAL")
        pc.add_box(tag + "_sa%d" % f, (cx, cy - sy / 2.0 - 0.07, wz - 0.45), (sx - 0.75, 0.16, 0.09), "IVORY_LIGHT")
        pc.add_box(tag + "_sb%d" % f, (cx, cy + sy / 2.0 + 0.07, wz - 0.45), (sx - 0.75, 0.16, 0.09), "IVORY_LIGHT")
    for yy, sy_ in ((1, 1), (-1, -1)):
        for i in range(3):
            mx = cx + (i - 1) * (sx - 1.3) / 4.0
            pc.add_box(tag + "_my%d_%d" % (yy, i), (mx, cy + sy_ * (sy / 2.0 + 0.06), z0 + 1.0 + (h - 1.7) / 2.0),
                       (0.22, 0.18, h - 1.8), "CONCRETE_LIGHT")
    for xx, sx_ in ((1, 1), (-1, -1)):
        for i in range(3):
            my = cy + (i - 1) * (sy - 1.3) / 4.0
            pc.add_box(tag + "_mx%d_%d" % (xx, i), (cx + sx_ * (sx / 2.0 + 0.06), my, z0 + 1.0 + (h - 1.7) / 2.0),
                       (0.18, 0.22, h - 1.8), "CONCRETE_LIGHT")
    return top + 0.22


def red_dome(name, x, y, z, rad=0.42):
    pc.add_cyl(name + "_base", (x, y, z + 0.11), rad * 1.10, 0.22, "STEEL_DARK", vertices=12)
    pc.add_sphere(name, (x, y, z + 0.24), rad, "CRIMSON", segments=14, rings=7, scale=(1, 1, 0.80))


def hvac_box(tag, x, y, z, sx, sy, sz, mat="IVORY_LIGHT"):
    pc.add_box(tag, (x, y, z + sz / 2.0), (sx, sy, sz), mat, bevel=0.05)
    pc.add_box(tag + "_cap", (x, y, z + sz + 0.06), (sx + 0.14, sy + 0.14, 0.12), "IVORY_DARK", bevel=0.03)


def red_cross(tag, x, y, z, face="Y", s=1.0, t=0.14):
    a = 0.5 * s
    b = 1.5 * s
    if face == "Y":
        pc.add_box(tag + "_v", (x, y, z), (a, t, b), "CRIMSON")
        pc.add_box(tag + "_h", (x, y - 0.012, z), (b, t, a), "CRIMSON")
    else:
        pc.add_box(tag + "_v", (x, y, z), (t, a, b), "CRIMSON")
        pc.add_box(tag + "_h", (x + 0.012, y, z), (t, b, a), "CRIMSON")


def build_cathosp():
    pc.reset_scene()
    Z0 = 0.25
    pc.add_box("plinth", (-0.6, 0.0, 0.125), (20.4, 12.8, 0.25), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("plinth_top", (-0.6, 0.0, 0.255), (20.0, 12.4, 0.04), "CONCRETE")

    t1 = hwing("w1", -7.0, 3.5, 4.6, 4.4, 12.6, Z0)
    t2 = hwing("w2", -6.7, -2.0, 4.4, 4.8, 9.4, Z0)
    hwing("w12", -6.9, 0.85, 3.2, 1.8, 5.0, Z0)
    t3 = hwing("w3", -2.2, -2.6, 4.8, 5.2, 10.2, Z0)
    t4 = hwing("w4", -2.0, 1.9, 4.8, 4.6, 8.0, Z0)
    t5 = hwing("w5", 2.3, -0.2, 4.6, 4.6, 9.0, Z0)
    t6 = hwing("w6", 5.0, -3.3, 5.2, 4.4, 7.2, Z0)
    t7 = hwing("w7", 6.2, 2.2, 4.4, 4.6, 8.4, Z0)

    # ---- helipad on rear-left tower
    HZ = t1 + 0.05
    pc.add_cyl("heli_disc", (-7.0, 3.5, HZ + 0.09), 1.90, 0.18, "IVORY_LIGHT", vertices=24, bevel=0.03)
    pc.add_torus("heli_ring_blue", (-7.0, 3.5, HZ + 0.20), 1.62, 0.10, "ALLIED_BLUE", major_segments=24, minor_segments=6)
    pc.add_torus("heli_ring_cyan", (-7.0, 3.5, HZ + 0.21), 1.18, 0.075, "CYAN", major_segments=24, minor_segments=6)
    pc.add_cyl("heli_center", (-7.0, 3.5, HZ + 0.20), 1.10, 0.05, "ALLIED_BLUE_DARK", vertices=24)
    pc.add_box("heli_h_l", (-7.42, 3.5, HZ + 0.26), (0.28, 0.10, 1.24), "WHITE")
    pc.add_box("heli_h_r", (-6.58, 3.5, HZ + 0.26), (0.28, 0.10, 1.24), "WHITE")
    pc.add_box("heli_h_c", (-7.0, 3.5, HZ + 0.26), (0.84, 0.10, 0.26), "WHITE")

    # ---- red crosses
    red_cross("cross_w3", -2.2, -2.6 - 2.6 - 0.11, 4.75, face="Y", s=0.85, t=0.16)
    red_cross("cross_w6", 7.6 + 0.11, -3.3, 3.9, face="X", s=0.72, t=0.16)

    # ---- entrance canopies (w3 front, w6 front, w2 left)
    pc.add_box("can_w3_roof", (-2.2, -5.2 - 0.75, 2.45), (2.5, 1.6, 0.22), "IVORY_LIGHT", bevel=0.05)
    pc.add_box("can_w3_edge", (-2.2, -5.2 - 1.56, 2.40), (2.6, 0.10, 0.24), "CRIMSON")
    pc.add_box("can_w3_snow", (-2.2, -5.2 - 0.75, 2.60), (2.35, 1.45, 0.08), "WHITE")
    for k, ix in enumerate((-1, 1)):
        pc.add_box("can_w3_post%d" % k, (-2.2 + ix * 1.0, -5.2 - 1.35, 1.32), (0.16, 0.16, 2.15), "STEEL")
    pc.add_box("door_w3", (-2.2, -5.2 - 0.05, 1.25), (1.5, 0.14, 1.9), "BLACK")
    pc.add_box("door_w3_lamp", (-2.2, -5.2 - 0.13, 2.20), (0.9, 0.10, 0.14), "CYAN_LIGHT")

    pc.add_box("can_w6_roof", (7.6 + 0.8, -3.3, 2.45), (1.6, 2.5, 0.22), "IVORY_LIGHT", bevel=0.05)
    pc.add_box("can_w6_edge", (7.6 + 1.61, -3.3, 2.40), (0.10, 2.6, 0.24), "CRIMSON")
    pc.add_box("can_w6_snow", (7.6 + 0.8, -3.3, 2.60), (1.45, 2.35, 0.08), "WHITE")
    for k, iy in enumerate((-1, 1)):
        pc.add_box("can_w6_post%d" % k, (7.6 + 1.40, -3.3 + iy * 1.0, 1.32), (0.16, 0.16, 2.15), "STEEL")
    pc.add_box("door_w6", (7.6 + 0.05, -3.3, 1.25), (0.14, 1.5, 1.9), "BLACK")
    pc.add_box("door_w6_lamp", (7.6 + 0.13, -3.3, 2.20), (0.10, 0.9, 0.14), "CYAN_LIGHT")

    pc.add_box("can_w2_roof", (-6.7, -4.4 - 0.7, 2.35), (2.1, 1.4, 0.22), "IVORY_LIGHT", bevel=0.05)
    pc.add_box("can_w2_edge", (-6.7, -4.4 - 1.41, 2.30), (2.2, 0.10, 0.24), "CRIMSON")
    for k, ix in enumerate((-1, 1)):
        pc.add_box("can_w2_post%d" % k, (-6.7 + ix * 0.8, -4.4 - 1.2, 1.28), (0.16, 0.16, 2.05), "STEEL")
    pc.add_box("door_w2", (-6.7, -4.4 - 0.05, 1.25), (1.3, 0.14, 1.9), "BLACK")

    # ---- rooftop domes / hvac / snow
    red_dome("rd_w4a", -3.0, 2.5, t4, 0.42)
    red_dome("rd_w4b", -0.9, 1.6, t4, 0.40)
    red_dome("rd_w4c", -2.1, 3.5, t4, 0.34)
    red_dome("rd_w5a", 1.3, 0.7, t5, 0.42)
    red_dome("rd_w5b", 3.2, -1.0, t5, 0.38)
    red_dome("rd_w6a", 3.7, -4.1, t6, 0.40)
    red_dome("rd_w6b", 6.2, -2.5, t6, 0.36)
    red_dome("rd_w7", 7.2, 3.0, t7, 0.38)
    red_dome("rd_w2", -5.5, -2.7, t2, 0.36)
    hvac_box("hvac_w2", -8.0, -0.8, t2, 1.1, 0.9, 0.75)
    hvac_box("hvac_w5", 1.9, 1.5, t5, 1.2, 0.9, 0.70, "CONCRETE_LIGHT")
    hvac_box("hvac_w7", 5.1, 3.2, t7, 0.95, 0.85, 0.65)
    hvac_box("hvac_w6", 6.7, -4.3, t6, 0.9, 0.8, 0.55, "CONCRETE_LIGHT")
    for i, (x, y, z, sx, sy) in enumerate(((-7.3, 4.7, t1, 1.2, 0.8), (2.9, -2.3, t5, 1.6, 1.0),
                                            (4.6, -2.2, t6, 1.6, 0.9), (7.0, 1.2, t7, 1.2, 1.3),
                                            (-1.6, -4.2, t3, 1.5, 0.9))):
        pc.add_box("roof_snow_%d" % i, (x, y, z + 0.05), (sx, sy, 0.08), "WHITE", bevel=0.04)
    pc.add_cyl("ant_w7", (8.1, 4.0, t7 + 0.95), 0.05, 1.9, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("ant_w7_tip", (8.1, 4.0, t7 + 1.94), 0.09, "CRIMSON", segments=8, rings=5)

    # ---- flagpole (right rear)
    FX, FY = 9.3, 5.6
    pc.add_box("flag_base", (FX, FY, 0.62), (0.7, 0.7, 0.74), "CONCRETE", bevel=0.06)
    pc.add_cyl("flag_pole", (FX, FY, 7.25), 0.08, 13.0, "STEEL_LIGHT", vertices=10)
    pc.add_sphere("flag_finial", (FX, FY, 13.83), 0.12, "GOLD", segments=10, rings=6)
    yellow_flag("hf", FX, FY, 13.0, w=1.35, h=0.78)

    # ---- plinth snow piles
    for i, (x, y, sx, sy) in enumerate(((7.8, -5.9, 2.0, 0.7), (-9.8, -5.8, 1.6, 0.7),
                                        (8.9, 2.0, 0.7, 1.8), (-9.9, 0.0, 0.7, 1.6), (0.6, 5.9, 2.2, 0.7))):
        pc.add_box("snow_pile_%d" % i, (x, y, 0.33), (sx, sy, 0.14), "IVORY_LIGHT", bevel=0.05)

    pc.finish_asset("cathosp", out_root=OUT_ROOT, preview_size=(900, 720))
    report("cathosp")


# =====================================================================
# NAPSYB  Psychic Beacon (snow disc + red fins + tall antenna spire)
# =====================================================================
def build_napsyb():
    pc.reset_scene()
    SNOW = "IVORY_LIGHT"
    pc.add_cyl("base", (0, 0, 0.22), 3.5, 0.44, "CONCRETE_LIGHT", vertices=16, bevel=0.06)
    pc.add_cyl("base_rim", (0, 0, 0.42), 3.15, 0.14, SNOW, vertices=16, bevel=0.04)
    pc.add_cyl("base_mid", (0, 0, 0.60), 2.55, 0.34, "CONCRETE", vertices=16, bevel=0.05)
    pc.add_cyl("base_in", (0, 0, 0.85), 1.85, 0.30, "CONCRETE_DARK", vertices=16, bevel=0.04)
    for k in range(8):
        a = r(k * 45 + 20)
        pc.add_box("snow_%d" % k, (2.85 * math.cos(a), 2.85 * math.sin(a), 0.52), (0.8, 0.55, 0.22), SNOW,
                   bevel=0.06, rot=(0, 0, a))
    for k in range(4):
        a = r(k * 90 + 45)
        px, py = 1.55 * math.cos(a), 1.55 * math.sin(a)
        pc.add_cyl("post_%d" % k, (px, py, 1.25), 0.16, 1.0, SNOW, vertices=10)
        pc.add_sphere("postcap_%d" % k, (px, py, 1.80), 0.14, "GOLD", segments=10, rings=5)

    # ---- four red fins
    for k in range(4):
        a = r(k * 90)
        ca, sa = math.cos(a), math.sin(a)
        pc.add_box("fin_wall%d" % k, (1.35 * ca, 1.35 * sa, 1.55), (1.15, 0.55, 1.75), "CRIMSON", bevel=0.08, rot=(0, 0, a))
        pc.add_box("fin_arm%d" % k, (2.05 * ca, 2.05 * sa, 0.95), (1.55, 0.62, 0.45), "CRIMSON_LIGHT", bevel=0.06,
                   rot=(0, r(24), a))
        pc.add_box("fin_foot%d" % k, (2.68 * ca, 2.68 * sa, 0.74), (0.52, 0.52, 0.46), "CRIMSON", bevel=0.05, rot=(0, 0, a))
        pc.add_box("fin_cap%d" % k, (1.35 * ca, 1.35 * sa, 2.48), (1.20, 0.60, 0.14), "HAZARD", rot=(0, 0, a))

    # ---- flared white pedestal
    pc.add_cone("ped_flare", (0, 0, 1.45), 1.25, 0.62, 1.7, SNOW, vertices=16)
    pc.add_torus("ped_ring2", (0, 0, 1.30), 1.18, 0.08, "STEEL", major_segments=20, minor_segments=6)
    pc.add_cyl("ped_neck", (0, 0, 2.55), 0.72, 0.55, "IVORY", vertices=16, bevel=0.05)
    pc.add_torus("ped_ring", (0, 0, 2.36), 0.86, 0.10, "STEEL_LIGHT", major_segments=20, minor_segments=6)
    pc.add_cyl("ped_collar", (0, 0, 3.05), 0.48, 0.55, "STEEL_DARK", vertices=14, bevel=0.04)

    # ---- mast
    pc.add_cone("mast", (0, 0, 9.05), 0.26, 0.10, 12.2, "STEEL", vertices=12)
    pc.add_sphere("mast_finial", (0, 0, 15.22), 0.15, "STEEL_LIGHT", segments=10, rings=5)
    pc.add_cyl("mast_sleeve", (0, 0, 4.9), 0.34, 0.9, "GUNMETAL", vertices=12, bevel=0.04)
    pc.add_cyl("mast_sleeve2", (0, 0, 6.1), 0.24, 0.7, "STEEL_DARK", vertices=12)

    # ---- dark frond cluster
    for k in range(8):
        a = r(k * 45 + 22.5)
        leaf = [(0, -0.18), (1.15, -0.55), (2.3, 0), (1.15, 0.55), (0, 0.18)]
        prism("frond_%d" % k, leaf, 0.14, "RUST", loc=(0.3 * math.cos(a), 0.3 * math.sin(a), 4.55),
              rot=(0, r(18), a))
    for k in range(8):
        a = r(k * 45)
        leaf = [(0, -0.13), (0.75, -0.42), (1.5, 0), (0.75, 0.42), (0, 0.13)]
        prism("frond2_%d" % k, leaf, 0.11, "OLIVE_DARK", loc=(0.3 * math.cos(a), 0.3 * math.sin(a), 5.0),
              rot=(0, r(8), a))
    pc.add_cyl("frond_hub", (0, 0, 4.75), 0.42, 0.7, "STEEL_DARK", vertices=12, bevel=0.04)

    # ---- crossarms with vertical rods + gold tips
    for k, (zz, ang, ln) in enumerate(((6.75, 20, 2.3), (7.55, 110, 1.9))):
        pc.add_box("arm%d" % k, (0, 0, zz), (ln, 0.16, 0.14), "STEEL_DARK", rot=(0, 0, r(ang)))
        for j, side in enumerate((-1, 1)):
            ex = side * ln / 2.0 * math.cos(r(ang))
            ey = side * ln / 2.0 * math.sin(r(ang))
            pc.add_cyl("arm%d_post%d" % (k, j), (ex, ey, zz + 0.85), 0.05, 1.7, "BLACK", vertices=8)
            pc.add_sphere("arm%d_tip%d" % (k, j), (ex, ey, zz + 1.74), 0.10, "GOLD", segments=8, rings=5)

    # ---- tall thin antenna rods
    rods = [(0.55, 0.25, 7.95, 4.3), (-0.55, 0.15, 7.95, 4.0), (0.15, -0.55, 7.95, 3.6),
            (-0.30, -0.45, 6.05, 3.4), (0.45, 0.40, 6.05, 3.1)]
    for k, (x, y, z0, ln) in enumerate(rods):
        pc.add_cyl("ant%d" % k, (x, y, z0 + ln / 2.0), 0.045, ln, "BLACK", vertices=8)
        pc.add_sphere("ant%d_tip" % k, (x, y, z0 + ln + 0.06), 0.095, "GOLD", segments=8, rings=5)
        pc.add_cyl("ant%d_col" % k, (x, y, z0 + 0.32), 0.075, 0.16, "GOLD", vertices=8)
        ang = math.atan2(y, x)
        dist = math.hypot(x, y)
        pc.add_box("ant%d_hold" % k, (x / 2.0, y / 2.0, z0), (dist + 0.06, 0.07, 0.07), "STEEL_DARK", rot=(0, 0, ang))

    pc.finish_asset("napsyb", out_root=OUT_ROOT, preview_size=(760, 900))
    report("napsyb")


# =====================================================================
# YACOMD  Yuri Command Center (ochre stepped base, 4 glass domes, horn blades)
# =====================================================================
def yuri_dome(tag, x, y, zb, rad):
    pc.add_cyl(tag + "_drum", (x, y, zb - 0.18), rad * 1.06, 0.5, "CONCRETE_DARK", vertices=16, bevel=0.04)
    pc.add_torus(tag + "_ring", (x, y, zb + 0.05), rad * 1.02, 0.10, "CRIMSON", major_segments=20, minor_segments=6)
    pc.add_sphere(tag + "_glass", (x, y, zb + 0.06), rad, "GUNMETAL", segments=12, rings=6, scale=(1, 1, 0.82))
    pc.add_torus(tag + "_lat", (x, y, zb + 0.06 + rad * 0.50), rad * 0.82, 0.045, "STEEL_LIGHT",
                 major_segments=16, minor_segments=5)
    for k in range(3):
        pc.add_torus(tag + "_mer%d" % k, (x, y, zb + 0.06), rad * 1.005, 0.04, "STEEL_LIGHT",
                     rot=(r(90), 0, r(k * 60)), major_segments=14, minor_segments=4)
    pc.add_sphere(tag + "_hub", (x, y, zb + 0.06 + rad * 0.82), rad * 0.16, "STEEL_LIGHT", segments=8, rings=5)


def barrel(tag, x, y, z0, rad=0.27, h=0.62, mat="CRIMSON"):
    pc.add_cyl(tag + "_b", (x, y, z0 + h / 2.0), rad, h, mat, vertices=12)
    pc.add_cyl(tag + "_t", (x, y, z0 + h + 0.035), rad * 1.06, 0.07, "HAZARD", vertices=12)


def build_yacomd():
    pc.reset_scene()
    oct_rot = (0, 0, r(22.5))

    # ---- octagonal ochre base
    pc.add_cyl("base_lo", (0, 0, 0.30), 7.0, 0.60, "RUST", vertices=8, rot=oct_rot, bevel=0.05)
    pc.add_cyl("base_mid", (0, 0, 0.72), 6.6, 0.36, "KHAKI", vertices=8, rot=oct_rot, bevel=0.05)
    pc.add_cyl("base_hi", (0, 0, 1.02), 5.7, 0.34, "CONCRETE_DARK", vertices=8, rot=oct_rot, bevel=0.04)
    for k in range(8):
        a = r(45 * k)
        ca, sa = math.cos(a), math.sin(a)
        for s in (-0.95, 0.95):
            pc.add_box("trim_%d_%s" % (k, "a" if s < 0 else "b"),
                       (ca * 6.0 - sa * s, sa * 6.0 + ca * s, 0.945), (0.42, 1.5, 0.09), "GOLD", rot=(0, 0, a))

    # ---- stepped octagonal core tiers
    pc.add_cyl("tier1", (0, 0, 1.95), 4.0, 1.6, "KHAKI", vertices=8, rot=oct_rot, bevel=0.06)
    pc.add_cyl("tier1_band", (0, 0, 1.42), 4.12, 0.22, "GOLD", vertices=8, rot=oct_rot)
    pc.add_cyl("tier1_top", (0, 0, 2.86), 3.55, 0.24, "CONCRETE_DARK", vertices=8, rot=oct_rot)
    pc.add_cyl("tier2", (0, 0, 3.75), 3.0, 1.6, "CONCRETE", vertices=8, rot=oct_rot, bevel=0.06)
    pc.add_cyl("tier2_band", (0, 0, 3.28), 3.12, 0.20, "GOLD", vertices=8, rot=oct_rot)
    pc.add_cyl("tier2_top", (0, 0, 4.66), 2.55, 0.24, "RUST", vertices=8, rot=oct_rot)
    pc.add_cyl("tier3", (0, 0, 5.45), 2.05, 1.4, "CONCRETE_DARK", vertices=8, rot=oct_rot, bevel=0.05)
    pc.add_cyl("tier3_band", (0, 0, 5.72), 2.12, 0.16, "GOLD", vertices=8, rot=oct_rot)
    pc.add_cyl("tier3_top", (0, 0, 6.22), 1.85, 0.22, "KHAKI", vertices=8, rot=oct_rot)
    pc.add_box("upper", (0.0, 0.35, 7.25), (2.3, 2.1, 1.9), "CONCRETE_DARK", bevel=0.10)
    pc.add_box("upper_trim", (0.0, 0.35, 7.90), (2.4, 2.2, 0.14), "GOLD")
    pc.add_box("upper_top", (0.0, 0.35, 8.25), (2.5, 2.3, 0.20), "KHAKI", bevel=0.04)

    # ---- four geo domes
    pc.add_cyl("d1_drum", (-2.9, -3.0, 1.80), 1.55, 1.3, "CONCRETE_DARK", vertices=16, bevel=0.05)
    yuri_dome("d1", -2.9, -3.0, 2.45, 1.45)
    pc.add_cyl("d2_drum", (-2.45, 1.85, 3.10), 1.38, 0.5, "CONCRETE_DARK", vertices=16, bevel=0.04)
    yuri_dome("d2", -2.45, 1.85, 3.50, 1.30)
    pc.add_cyl("d3_drum", (2.35, -1.75, 3.12), 1.42, 0.5, "CONCRETE_DARK", vertices=16, bevel=0.04)
    yuri_dome("d3", 2.35, -1.75, 3.55, 1.35)
    pc.add_cyl("d4_drum", (2.05, 1.60, 4.95), 1.22, 0.75, "CONCRETE_DARK", vertices=16, bevel=0.04)
    yuri_dome("d4", 2.05, 1.60, 5.25, 1.15)

    # ---- tall horn blades on the upper block
    horn1 = [(-0.75, 0.0), (0.55, 0.0), (0.95, 2.2), (0.35, 5.2), (-0.15, 5.0), (-0.55, 2.4)]
    prism("horn1", horn1, 0.50, "OLIVE_DARK", loc=(0.05, 0.55, 8.30), rot=(r(90), 0, 0))
    horn2 = [(-0.50, 0.0), (0.50, 0.0), (0.55, 1.8), (-0.10, 4.7), (-0.55, 4.5), (-0.75, 2.0)]
    prism("horn2", horn2, 0.46, "OLIVE_DARK", loc=(-0.35, 0.05, 8.25), rot=(r(90), 0, r(-10)))
    pc.add_box("horn_base", (0.0, 0.35, 8.45), (1.5, 1.2, 0.35), "KHAKI", bevel=0.05)

    # ---- leaning solar panel on the front-left of the upper block
    sp_rot = (r(-28), 0, 0)
    sx, sy, sz = -0.30, -1.05, 7.95
    pc.add_box("solar_back", (sx, sy, sz), (1.72, 0.10, 2.42), "CONCRETE_DARK", rot=sp_rot)
    pc.add_box("solar", (sx, sy - 0.06, sz), (1.56, 0.08, 2.24), "ALLIED_BLUE_DARK", rot=sp_rot)
    for k, ox in enumerate((-0.52, 0.0, 0.52)):
        pc.add_box("solar_v%d" % k, (sx + ox, sy - 0.10, sz), (0.07, 0.06, 2.24), "STEEL_LIGHT", rot=sp_rot)
    for k, dz in enumerate((-0.78, -0.26, 0.26, 0.78)):
        pc.add_box("solar_h%d" % k, (sx, sy - 0.10 + 0.469 * dz, sz + 0.883 * dz), (1.56, 0.06, 0.07),
                   "STEEL_LIGHT", rot=sp_rot)
    pc.add_box("solar_frame_f", (sx, sy + 0.40, sz - 0.35), (1.6, 0.12, 0.12), "STEEL_DARK", rot=sp_rot)

    # ---- gold prongs on the right
    pc.add_box("prong1", (1.95, 0.15, 6.85), (0.42, 0.42, 2.6), "GOLD", rot=(r(-22), r(35), 0))
    pc.add_box("prong2", (1.55, -0.55, 6.65), (0.40, 0.40, 2.2), "HAZARD", rot=(r(28), r(-25), 0))
    pc.add_box("prong3", (2.35, 0.85, 6.6), (0.36, 0.36, 1.9), "GOLD", rot=(r(15), r(40), 0))

    # ---- vents / pipes
    for i, (x, y, z, mat) in enumerate(((1.3, -2.75, 1.35, "ALLIED_BLUE_DARK"), (-1.6, -3.35, 1.30, "ALLIED_BLUE_DARK"),
                                        (2.95, -0.55, 1.55, "CONCRETE_DARK"), (-3.55, -0.55, 1.35, "ALLIED_BLUE_DARK"))):
        pc.add_box("vent_%d" % i, (x, y, z), (0.9, 0.5, 0.5), mat, bevel=0.05, rot=(0, r(20), 0))
    pc.add_cyl("pipe_a", (1.30, -2.72, 2.05), 0.085, 1.7, "STEEL_LIGHT", vertices=8)
    pc.add_cyl("pipe_a2", (1.55, -2.55, 2.86), 0.085, 0.75, "STEEL_LIGHT", vertices=8, rot=(r(90), 0, r(35)))
    pc.add_cyl("pipe_b", (2.85, 0.15, 2.15), 0.085, 2.0, "STEEL_LIGHT", vertices=8)
    pc.add_cyl("pipe_b2", (2.60, -0.10, 3.10), 0.085, 0.75, "STEEL_LIGHT", vertices=8, rot=(r(90), 0, r(-30)))
    pc.add_cyl("pipe_c", (-3.15, -1.75, 1.95), 0.085, 1.55, "STEEL_LIGHT", vertices=8)

    # ---- thin antenna masts
    pc.add_cyl("ant_l", (-1.65, 0.25, 8.9), 0.055, 5.0, "BLACK", vertices=8)
    pc.add_sphere("ant_l_tip", (-1.65, 0.25, 11.44), 0.09, "GOLD", segments=8, rings=5)
    pc.add_box("ant_l_base", (-1.65, 0.25, 6.55), (0.42, 0.42, 0.5), "STEEL_DARK")
    pc.add_cyl("ant_r", (2.45, 1.05, 7.6), 0.055, 4.8, "BLACK", vertices=8)
    pc.add_sphere("ant_r_tip", (2.45, 1.05, 10.04), 0.09, "GOLD", segments=8, rings=5)
    pc.add_box("ant_r_base", (2.45, 1.05, 5.25), (0.40, 0.40, 0.45), "STEEL_DARK")

    # ---- black console on the left
    pc.add_box("console", (-4.35, -2.40, 1.62), (1.7, 1.4, 0.85), "GUNMETAL", bevel=0.12)
    pc.add_box("console_top", (-4.35, -2.40, 2.14), (1.25, 1.05, 0.26), "BLACK", bevel=0.06)
    pc.add_box("console_gold", (-4.55, -2.45, 2.36), (0.45, 0.38, 0.22), "HAZARD", bevel=0.04)
    pc.add_cyl("console_ant", (-4.05, -2.15, 2.95), 0.045, 1.5, "BLACK", vertices=8)
    pc.add_sphere("console_ant_tip", (-4.05, -2.15, 3.72), 0.07, "GOLD", segments=8, rings=5)

    # ---- barrels, crates, gold ramps
    for i, (bx, by) in enumerate(((3.65, -3.25), (4.20, -2.85), (3.55, -3.90), (-3.75, -3.35), (-4.30, -2.85),
                                   (0.75, -4.65), (-0.15, -4.75), (4.35, -2.15))):
        barrel("bar_%d" % i, bx, by, 1.19)
    for i, (bx, by, s, rz) in enumerate(((-1.05, -4.35, 0.55, 15), (-0.45, -4.15, 0.45, -10), (1.75, -4.35, 0.5, 25),
                                          (3.35, -1.75, 0.46, 40))):
        pc.add_box("crate_%d" % i, (bx, by, 1.19 + s / 2.0), (s, s, s), "GUNMETAL", bevel=0.04, rot=(0, 0, r(rz)))
    pc.add_box("ramp_a", (1.55, -3.95, 1.24), (2.0, 0.5, 0.09), "GOLD", rot=(0, 0, r(30)))
    pc.add_box("ramp_b", (-1.95, -3.75, 1.24), (2.0, 0.5, 0.09), "GOLD", rot=(0, 0, r(-35)))
    pc.add_box("ramp_c", (0.15, -4.35, 1.24), (0.55, 2.0, 0.09), "HAZARD", rot=(0, 0, r(0)))

    pc.finish_asset("yacomd", out_root=OUT_ROOT, preview_size=(820, 820))
    report("yacomd")


# =====================================================================
# YAROCK  Rocket Launch Pad (round pad, red gantry ring, gantry towers)
# =====================================================================
def build_yarock():
    pc.reset_scene()
    pc.add_cyl("base_lo", (0, 0, 0.28), 5.2, 0.56, "OLIVE_DARK", vertices=28, bevel=0.06)
    pc.add_cyl("base_ring", (0, 0, 0.62), 5.02, 0.16, "CONCRETE_DARK", vertices=28)
    pc.add_cyl("base_top", (0, 0, 0.66), 4.70, 0.20, "KHAKI", vertices=28)
    pc.add_cyl("field_outer", (0, 0, 0.78), 3.50, 0.10, "RUST", vertices=28)
    pc.add_cyl("field_inner", (0, 0, 0.81), 3.10, 0.08, "CONCRETE", vertices=28)
    for k in range(12):
        a = r(k * 30 + 15)
        pc.add_box("tick_%d" % k, (4.28 * math.cos(a), 4.28 * math.sin(a), 0.785), (0.55, 0.16, 0.05), "HAZARD",
                   rot=(0, 0, a + math.pi / 2.0))
    for r_ in (1.35, 2.25):
        pc.add_torus("grate_ring_%s" % str(r_).replace(".", "_"), (0, 0, 0.86), r_, 0.045, "STEEL_DARK",
                     major_segments=24, minor_segments=5)
    for k in (-2, -1, 1, 2):
        half = math.sqrt(max(0.0, 3.0 ** 2 - (k * 1.1) ** 2))
        pc.add_box("grate_y%d" % k, (k * 1.1, 0, 0.865), (0.08, 2.0 * half, 0.04), "STEEL_DARK")
        pc.add_box("grate_x%d" % k, (0, k * 1.1, 0.865), (2.0 * half, 0.08, 0.04), "STEEL_DARK")

    # ---- red gantry ring + supports
    pc.add_torus("ring_red", (0, 0, 2.35), 2.55, 0.24, "CRIMSON", major_segments=28, minor_segments=8)
    pc.add_torus("ring_red_hi", (0, 0, 2.60), 2.55, 0.11, "CRIMSON_LIGHT", major_segments=28, minor_segments=6)
    for k in range(6):
        a = r(k * 60 + 30)
        px, py = 2.55 * math.cos(a), 2.55 * math.sin(a)
        pc.add_cyl("ring_post%d" % k, (px, py, 1.52), 0.075, 1.55, "STEEL_DARK", vertices=8)
        pc.add_box("ring_foot%d" % k, (px, py, 0.95), (0.34, 0.34, 0.24), "CONCRETE_DARK", bevel=0.03, rot=(0, 0, a))
    pc.add_box("center_equip", (0.1, 0.15, 1.05), (1.15, 0.75, 0.46), "STEEL_LIGHT", bevel=0.06)
    pc.add_box("center_red", (-0.2, 0.25, 1.38), (0.45, 0.45, 0.26), "CRIMSON", bevel=0.04)

    # ---- rear-right gantry towers
    for tag, (tx, ty, th) in (("tA", (1.3, 3.0, 3.5)), ("tB", (2.4, 2.3, 2.8))):
        z0 = 0.80
        pc.add_box(tag + "_core", (tx, ty, z0 + th / 2.0), (0.62, 0.62, th), "RUST", bevel=0.04)
        for k, (ix, iy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            pc.add_box(tag + "_post%d" % k, (tx + ix * 0.36, ty + iy * 0.36, z0 + th / 2.0),
                       (0.13, 0.13, th + 0.06), "KHAKI", bevel=0.02)
        nb = int(th / 0.72)
        for b in range(nb):
            zz = z0 + 0.42 + b * 0.72
            mat = "CRIMSON" if b % 2 == 0 else "CONCRETE_DARK"
            pc.add_box(tag + "_band%d" % b, (tx, ty, zz), (0.84, 0.84, 0.20), mat, bevel=0.03)
        pc.add_box(tag + "_cap", (tx, ty, z0 + th + 0.12), (0.92, 0.92, 0.24), "GOLD", bevel=0.05)
        pc.add_cyl(tag + "_spike", (tx, ty, z0 + th + 0.48), 0.05, 0.5, "GOLD", vertices=8)
    # gantry hut linking
    pc.add_box("hut", (0.35, 3.25, 1.50), (0.95, 0.9, 1.4), "RUST", bevel=0.06)
    pc.add_box("hut_top", (0.35, 3.25, 2.26), (1.05, 1.0, 0.16), "KHAKI", bevel=0.04)
    pc.add_box("hut_panel", (0.83, 3.20, 1.55), (0.06, 0.6, 0.95), "CRIMSON")
    pc.add_box("hut_link", (0.82, 3.12, 2.05), (0.55, 0.18, 0.18), "CONCRETE_DARK")

    # ---- gold dome behind towers
    pc.add_cyl("gd_base", (2.10, 3.55, 1.05), 0.55, 0.5, "CONCRETE_DARK", vertices=14, bevel=0.04)
    pc.add_sphere("gd_dome", (2.10, 3.55, 1.52), 0.58, "GOLD", segments=14, rings=7, scale=(1, 1, 0.9))
    pc.add_cyl("gd_nub", (2.10, 3.55, 2.08), 0.09, 0.26, "GOLD", vertices=8)

    # ---- grey tank on the left rim (axis X)
    TX, TY, TZ = -0.4, -3.55, 1.42
    pc.add_cyl("tank", (TX, TY, TZ), 0.62, 2.1, "STEEL_LIGHT", axis="X", vertices=16)
    pc.add_sphere("tank_cap_a", (TX - 1.05, TY, TZ), 0.62, "STEEL_LIGHT", segments=16, rings=6, scale=(0.45, 1, 1))
    pc.add_sphere("tank_cap_b", (TX + 1.05, TY, TZ), 0.62, "STEEL_LIGHT", segments=16, rings=6, scale=(0.45, 1, 1))
    pc.add_torus("tank_band", (TX, TY, TZ), 0.63, 0.05, "STEEL_DARK", rot=(0, r(90), 0), major_segments=16, minor_segments=5)
    for k, dx in enumerate((-0.65, 0.65)):
        pc.add_box("tank_cradle%d" % k, (TX + dx, TY, 1.07), (0.26, 1.3, 0.86), "GUNMETAL", bevel=0.04)
    pc.add_cyl("tank_hatch", (TX + 0.05, TY, TZ + 0.66), 0.28, 0.16, "CRIMSON", vertices=12)
    pc.add_torus("tank_hatch_ring", (TX + 0.05, TY, TZ + 0.72), 0.29, 0.06, "CRIMSON_DARK", major_segments=16, minor_segments=5)

    # ---- front-right radar / white gate with chevrons
    pc.add_box("gate_base", (2.35, -3.35, 1.08), (1.5, 0.8, 0.56), "IVORY_LIGHT", bevel=0.08)
    for k, ox in enumerate((-0.45, 0.0, 0.45)):
        pc.add_box("gate_chev%d" % k, (2.35 + ox, -3.35, 1.39), (0.24, 0.82, 0.08), "HAZARD")
    pc.add_box("radar_base", (3.25, -2.35, 1.05), (0.8, 0.7, 0.5), "STEEL_DARK", bevel=0.05)
    pc.add_cyl("radar_mast", (3.25, -2.35, 1.80), 0.07, 1.2, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("radar_dish", (3.38, -2.45, 2.42), 0.45, "STEEL_LIGHT", segments=12, rings=6, scale=(1, 1, 0.35),
                  rot=(0, r(55), r(-20)))
    pc.add_cyl("radar_pipe", (2.85, -2.55, 0.95), 0.11, 1.3, "STEEL_LIGHT", vertices=8, rot=(0, r(90), r(28)))

    # ---- pipes on the right rim
    pc.add_cyl("pipe_r1", (3.55, 0.45, 1.00), 0.11, 1.5, "STEEL_LIGHT", vertices=8, rot=(0, r(90), r(-55)))
    pc.add_cyl("pipe_r2", (3.35, -0.65, 1.00), 0.09, 1.2, "CONCRETE_DARK", vertices=8, rot=(0, r(90), r(-25)))

    pc.finish_asset("yarock", out_root=OUT_ROOT, preview_size=(860, 680))
    report("yarock")


if __name__ == "__main__":
    which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    builds = [("caoutp", build_caoutp), ("capowr", build_capowr), ("casydn01", build_casydn01),
              ("cathosp", build_cathosp), ("napsyb", build_napsyb), ("yacomd", build_yacomd),
              ("yarock", build_yarock)]
    for key, fn in builds:
        if not which or key in which:
            fn()
