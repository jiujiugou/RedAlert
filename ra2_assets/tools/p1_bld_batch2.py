"""P1 building batch 2: GAAIRC, GACSPH, GADEPT, GAFWLL, GAGAP (Blender 5.3, background-safe)."""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
r = math.radians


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


def beam_box(name, p0, p1, width, thick, mat, bevel=0.03, up="Z"):
    a = Vector(p0)
    b = Vector(p1)
    d = b - a
    ob = pc.add_box(name, (a + b) * 0.5, (d.length, width, thick), mat, bevel=bevel)
    ob.rotation_euler = d.to_track_quat("X", up).to_euler()
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


# =====================================================================
# GAAIRC  Allied Airforce Command Headquarters (tower cluster + air pad)
# =====================================================================
def build_gaairc():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    RED = "CRIMSON"
    RED_D = "CRIMSON_DARK"
    STEEL = "STEEL"
    KHAKI = "KHAKI"

    # ---- platform
    pc.add_box("base_slab", (0.6, 0.0, 0.14), (19.4, 13.0, 0.28), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("base_top", (0.6, 0.0, 0.30), (19.0, 12.6, 0.08), "CONCRETE", bevel=0.03)
    pc.add_box("base_stripe", (9.95, 0.0, 0.31), (0.10, 12.6, 0.08), "HAZARD")

    # ---- main octagonal tower
    TX, TY = -4.4, 0.3

    def octa(name, z0, z1, rad, mat, bevel=0.05):
        pc.add_cyl(name, (TX, TY, (z0 + z1) * 0.5), rad, z1 - z0, mat, vertices=8, bevel=bevel, rot=(0, 0, r(22.5)))

    octa("tw_plinth", 0.34, 0.72, 3.15, "CONCRETE_LIGHT", 0.07)
    octa("tw_tier1", 0.72, 1.95, 2.55, WHITE2, 0.05)
    octa("tw_tier1_base", 0.72, 1.02, 2.66, "CONCRETE", 0.03)
    octa("tw_tier1_red", 1.30, 1.58, 2.61, RED, 0.02)
    octa("tw_tier2", 1.95, 2.95, 2.05, WHITE, 0.05)
    octa("tw_tier2_red", 2.38, 2.60, 2.11, RED_D, 0.02)
    octa("tw_shaft", 2.95, 5.55, 1.38, WHITE2, 0.04)
    for i in range(8):
        a = i * math.pi / 4.0 + r(22.5)
        px, py = TX + math.cos(a) * 1.34, TY + math.sin(a) * 1.34
        pc.add_box("tw_shaft_rib_%d" % i, (px, py, 4.25), (0.15, 0.56, 2.4), "STEEL_DARK", rot=(0, 0, a + math.pi / 2))
    for z in (3.15, 5.32):
        pc.add_cyl("tw_band_%d" % int(z * 10), (TX, TY, z), 1.46, 0.18, STEEL, vertices=16)
    octa("tw_collar", 5.55, 6.25, 1.88, WHITE, 0.05)
    octa("tw_collar_red", 5.68, 5.94, 1.94, RED, 0.02)
    octa("tw_neck", 6.25, 7.35, 1.28, "IVORY_DARK", 0.03)
    octa("tw_top_plat", 7.35, 7.72, 1.72, "STEEL_DARK", 0.04)
    pc.add_torus("tw_top_ring", (TX, TY, 7.70), 1.66, 0.09, "STEEL_LIGHT", major_segments=24, minor_segments=6)

    # ---- radar / sensor array on top, tilted up-forward
    ang = r(50.0)
    C = Vector((TX + 0.2, TY, 10.15))
    u = Vector((math.cos(ang), 0.0, -math.sin(ang)))
    n = Vector((math.sin(ang), 0.0, math.cos(ang)))
    pc.add_cyl("top_mast", (TX, TY, 8.45), 0.36, 1.45, STEEL, vertices=12)
    pc.add_box("top_yoke", (TX, TY, 9.10), (1.0, 1.1, 0.55), "STEEL_DARK", bevel=0.04)
    pc.add_sphere("top_dish", C, 2.15, WHITE2, segments=20, rings=10, scale=(1, 1, 0.26), rot=(0, ang, 0))
    for k, (off, sx, sy) in enumerate(((-1.05, 0.52, 1.9), (-0.10, 0.58, 2.4), (0.90, 0.52, 2.0), (1.70, 0.44, 1.3))):
        pc.add_box("top_vane_%d" % k, C + u * off + n * 0.20, (sx, sy, 0.16), WHITE, bevel=0.04, rot=(0, ang, 0))
    pc.add_box("top_spine", C + n * 0.05, (4.4, 0.22, 0.22), "STEEL_LIGHT", rot=(0, ang, 0))
    pc.add_box("top_block", C - u * 1.6 + n * 0.35, (0.6, 0.55, 0.4), "STEEL_DARK", bevel=0.04, rot=(0, ang, 0))
    rod("top_strut_a", (TX, TY, 9.3), C - u * 1.5 + n * 0.2, 0.07, STEEL, vertices=8)
    rod("top_strut_b", (TX, TY, 9.3), C + u * 0.3 + n * 0.2, 0.07, STEEL, vertices=8)
    pc.add_cyl("top_antenna", (TX + 1.05, TY - 0.9, 8.6), 0.05, 2.4, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("top_beacon", (TX + 1.05, TY - 0.9, 9.82), 0.11, "ALLIED_BLUE_LIGHT", segments=10, rings=6)

    # ---- three satellite towers around the main tower
    SATS = ((-7.34, 1.85, 0.95), (-7.19, -1.65, 0.95), (-3.52, -2.98, 0.92))
    for i, (sx, sy, sc) in enumerate(SATS):
        tag = "sat%d" % i
        pc.add_cyl(tag + "_foot", (sx, sy, 0.46), 1.50 * sc, 0.30, "CONCRETE_LIGHT", vertices=18, bevel=0.04)
        pc.add_cyl(tag + "_body", (sx, sy, 1.15), 1.28 * sc, 1.45, WHITE2, vertices=18, bevel=0.05)
        pc.add_cyl(tag + "_red", (sx, sy, 1.62), 1.33 * sc, 0.30, RED, vertices=18)
        pc.add_cyl(tag + "_upper", (sx, sy, 2.25), 1.10 * sc, 0.80, WHITE, vertices=18, bevel=0.04)
        pc.add_cyl(tag + "_lip", (sx, sy, 2.66), 1.20 * sc, 0.18, "STEEL_DARK", vertices=18)
        pc.add_cyl(tag + "_deck", (sx, sy, 2.78), 0.98 * sc, 0.12, STEEL, vertices=16)
        pc.add_sphere(tag + "_dome", (sx, sy, 2.84), 0.42 * sc, WHITE, segments=12, rings=6, scale=(1, 1, 0.6))
        for k, (dx, dy, hh) in enumerate(((0.30, 0.12, 3.1), (-0.30, 0.18, 2.5), (0.02, -0.34, 2.8))):
            ax, ay = sx + dx * sc, sy + dy * sc
            pc.add_cyl(tag + "_ant_%d" % k, (ax, ay, 2.8 + hh * 0.5), 0.045, hh, "STEEL_LIGHT", vertices=8)
            pc.add_sphere(tag + "_ant_tip_%d" % k, (ax, ay, 2.8 + hh), 0.075, "ALLIED_BLUE_LIGHT", segments=8, rings=5)

    # ---- landing pad with 4 marked squares and yellow X
    PX, PY = 3.6, 0.0
    PS = 10.6
    pc.add_box("pad_slab", (PX, PY, 0.24), (PS, PS, 0.48), "CONCRETE_DARK", bevel=0.07)
    pc.add_box("pad_deck", (PX, PY, 0.50), (PS - 0.5, PS - 0.5, 0.06), "CONCRETE", bevel=0.02)
    for i, (ox, oy, sx, sy) in enumerate(((0, PS / 2 - 0.40, PS - 0.7, 0.22), (0, -PS / 2 + 0.40, PS - 0.7, 0.22),
                                          (PS / 2 - 0.40, 0, 0.22, PS - 0.7), (-PS / 2 + 0.40, 0, 0.22, PS - 0.7))):
        pc.add_box("pad_border_%d" % i, (PX + ox, PY + oy, 0.545), (sx, sy, 0.05), "STEEL_LIGHT")
    cell = 2.35
    for iy in (-1, 1):
        for ix in (-1, 1):
            cx, cy = PX + ix * cell, PY + iy * cell
            tag = "%s%s" % ("P" if ix > 0 else "N", "P" if iy > 0 else "N")
            pc.add_box("pad_frame_" + tag, (cx, cy, 0.555), (4.45, 4.45, 0.06), RED)
            pc.add_box("pad_in_" + tag, (cx, cy, 0.57), (3.85, 3.85, 0.05), KHAKI)
            pc.add_box("pad_in2_" + tag, (cx, cy, 0.585), (3.0, 3.0, 0.04), "OLIVE_DARK")
            for k, a in enumerate((0, 90)):
                pc.add_box("pad_bar_%s_%d" % (tag, k), (cx, cy, 0.60), (3.25, 0.50, 0.04), RED, rot=(0, 0, r(a)))
            pc.add_cyl("pad_hub_" + tag, (cx, cy, 0.625), 0.62, 0.06, "CONCRETE_LIGHT", vertices=14)
            pc.add_cyl("pad_hub2_" + tag, (cx, cy, 0.65), 0.34, 0.05, RED, vertices=12)

    for k, a in enumerate((45, -45)):
        pc.add_box("pad_x_%d" % k, (PX, PY, 0.63), (PS - 0.9, 0.42, 0.05), "HAZARD", rot=(0, 0, r(a)))
    pc.add_box("pad_center", (PX, PY, 0.66), (0.95, 0.95, 0.06), "HAZARD", rot=(0, 0, r(45)))
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        px, py = PX + sx * (PS / 2 - 0.28), PY + sy * (PS / 2 - 0.28)
        pc.add_box("pad_post_%d" % i, (px, py, 0.80), (0.32, 0.32, 0.72), "STEEL_DARK", bevel=0.03)
        pc.add_sphere("pad_lamp_%d" % i, (px, py, 1.22), 0.12, RED, segments=10, rings=6)
    pc.add_box("walkway", (-0.9, 0.0, 0.56), (1.8, 2.0, 0.26), "CONCRETE_LIGHT", bevel=0.04)

    pc.finish_asset("gaairc", out_root=OUT_ROOT)
    report("gaairc")


# =====================================================================
# GACSPH  Allied Chronosphere (faceted dome + three red curved fins)
# =====================================================================
def build_gacsph():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    RED = "CRIMSON"
    RED_L = "CRIMSON_LIGHT"

    # ---- elongated base platform
    pc.add_box("base_slab", (0.2, 0.0, 0.14), (16.6, 11.6, 0.28), "CONCRETE_DARK", bevel=0.15)
    pc.add_box("base_deck", (0.2, 0.0, 0.32), (16.1, 11.1, 0.10), "CONCRETE", bevel=0.06)
    pc.add_box("base_apron", (0.2, 0.0, 0.385), (15.5, 10.5, 0.05), "CONCRETE_LIGHT", bevel=0.04)
    for i, (ox, oy, sx, sy) in enumerate(((0, 5.55, 15.2, 0.30), (0, -5.55, 15.2, 0.30),
                                          (8.3, 0, 0.30, 10.8), (-7.9, 0, 0.30, 10.8))):
        pc.add_box("curb_%d" % i, (0.2 + ox, oy, 0.48), (sx, sy, 0.22), "CONCRETE_LIGHT", bevel=0.05)
    # red / pale hazard blocks near the front edge
    for k in range(6):
        pc.add_box("haz_%d" % k, (0.9 + 1.25 * k, -4.55, 0.44), (0.62, 0.42, 0.06), RED if k % 2 == 0 else WHITE, rot=(0, 0, r(32)))
    pc.add_box("edge_red", (7.55, -1.6, 0.44), (0.42, 3.2, 0.06), RED)

    # ---- dome
    DX, DY = 3.3, 0.0
    R = 4.25
    SZ = 0.74
    C = Vector((DX, DY, 0.42 + 0.35))
    pc.add_cyl("dome_skirt", (DX, DY, 0.62), R + 0.25, 0.56, "STEEL_DARK", vertices=28, bevel=0.05)
    pc.add_cyl("dome_band", (DX, DY, 0.86), R + 0.20, 0.34, RED, vertices=28, bevel=0.04)
    pc.add_cyl("dome_ring", (DX, DY, 1.10), R + 0.05, 0.16, "STEEL_LIGHT", vertices=28, bevel=0.03)
    pc.add_sphere("dome", C, R, "STEEL_LIGHT", segments=24, rings=12, scale=(1, 1, SZ))

    # meridian seams (darker thin ribs)
    for m in range(6):
        a = m * math.pi / 3.0 + r(30)
        for k in range(3):
            phi0, phi1 = r(12 + k * 26), r(12 + (k + 1) * 26)
            p0 = C + Vector((math.cos(a) * math.sin(phi0), math.sin(a) * math.sin(phi0), math.cos(phi0) * SZ)) * (R * 1.012)
            p1 = C + Vector((math.cos(a) * math.sin(phi1), math.sin(a) * math.sin(phi1), math.cos(phi1) * SZ)) * (R * 1.012)
            beam_box("dome_seam_%d_%d" % (m, k), p0, p1, 0.10, 0.08, "STEEL", bevel=0.02)

    # 7 red rectangular plates running down the dome's +Y side
    u = Vector((0.28, 0.96, 0.0)).normalized()
    zup = Vector((0.0, 0.0, 1.0))
    for k in range(7):
        phi = r(13 + 11.0 * k)
        surf = u * math.sin(phi) + zup * (math.cos(phi) * SZ)
        pos = C + surf * (R * 1.04)
        nrm = (u * math.sin(phi) + zup * (math.cos(phi) / SZ)).normalized()
        pc.add_box("dome_plate_%d" % k, pos, (1.02, 0.18, 0.60), RED, bevel=0.03, rot=nrm.to_track_quat("Y", "Z").to_euler())

    # ---- connector housing between fins and dome
    pc.add_box("conn_base", (-1.3, 0.0, 0.78), (5.0, 5.0, 0.76), "STEEL_DARK", bevel=0.08)
    pc.add_box("conn_deck", (-1.3, 0.0, 1.18), (4.7, 4.7, 0.10), "CONCRETE_LIGHT", bevel=0.03)
    for k in range(4):
        pc.add_box("conn_strip_%d" % k, (-2.75 + 0.95 * k, 0.0, 1.245), (0.5, 3.2, 0.05), "ORANGE")

    # ---- ribbed silver tubes on both sides
    for sy in (-1, 1):
        tag = "tube_%s" % ("P" if sy > 0 else "N")
        tx, ty = -2.2, sy * 2.75
        pc.add_cyl(tag, (tx, ty, 1.55), 0.72, 4.4, WHITE2, axis="X", vertices=16)
        for k in range(6):
            pc.add_cyl("%s_ring_%d" % (tag, k), (tx - 1.95 + 0.78 * k, ty, 1.55), 0.79, 0.22, "STEEL_LIGHT", axis="X", vertices=16)
        pc.add_sphere(tag + "_cap", (tx - 2.3, ty, 1.55), 0.72, WHITE, segments=14, rings=8)
        for k, (px, py) in enumerate(((tx - 1.6, ty), (tx + 1.6, ty))):
            pc.add_box("%s_foot_%d" % (tag, k), (px, py, 0.55), (0.55, 0.9, 0.5), "STEEL", bevel=0.04)

    # ---- three curved red fins with silver pylons
    def curved_fin(tag, x0, y, top_z, reach):
        segs = 6
        pts = []
        for k in range(segs + 1):
            t = k / float(segs)
            px = x0 + reach * (math.sin(t * math.pi * 0.5) ** 2)
            pz = 0.40 + (top_z - 0.40) * (1.0 - t ** 2.2)
            pts.append(Vector((px, y, pz)))
        for k in range(segs):
            beam_box("%s_seg%d" % (tag, k), pts[k], pts[k + 1], 0.62, 0.46, RED, bevel=0.05)
            beam_box("%s_hl%d" % (tag, k), pts[k] + Vector((0, 0.30, 0)), pts[k + 1] + Vector((0, 0.30, 0)), 0.16, 0.48, RED_L, bevel=0.03)
        pc.add_sphere("%s_top" % tag, (x0, y, top_z), 0.34, RED, segments=12, rings=8, scale=(1, 1.0, 0.6))
        # pylon behind the fin
        pc.add_box(tag + "_pylon", (x0 - 0.42, y, (top_z + 0.45) * 0.5), (0.64, 0.88, top_z + 0.05), WHITE2, bevel=0.06)
        pc.add_box(tag + "_pylon_head", (x0 - 0.36, y, top_z + 0.22), (1.0, 1.18, 0.82), WHITE, bevel=0.08)
        pc.add_box(tag + "_pylon_cap", (x0 - 0.36, y, top_z + 0.66), (0.66, 0.84, 0.14), "STEEL_LIGHT", bevel=0.04)
        pc.add_box(tag + "_pylon_foot", (x0 - 0.42, y, 0.44), (0.95, 1.15, 0.34), "STEEL_DARK", bevel=0.05)

    curved_fin("fin0", -6.05, 2.35, 4.85, 4.3)
    curved_fin("fin1", -4.95, 0.05, 4.45, 4.1)
    curved_fin("fin2", -3.85, -2.25, 4.05, 3.9)

    # small sensor block at the dome front
    pc.add_box("sensor", (7.35, 1.9, 0.60), (0.6, 0.7, 0.5), "STEEL_DARK", bevel=0.05)
    pc.add_sphere("sensor_light", (7.68, 1.9, 0.68), 0.13, "CYAN_LIGHT", segments=10, rings=6)

    pc.finish_asset("gacsph", out_root=OUT_ROOT)
    report("gacsph")


# =====================================================================
# GADEPT  Allied Service Depot (grille pad + orange garage building + arm)
# =====================================================================
def build_gadept():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    ORANGE = "ORANGE"
    YEL = "HAZARD"
    RED = "CRIMSON"
    GUNMETAL = "GUNMETAL"

    # ---- base
    pc.add_box("base_slab", (0.2, 0.0, 0.11), (16.2, 10.6, 0.22), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("base_deck", (0.2, 0.0, 0.20), (15.7, 10.1, 0.06), "CONCRETE", bevel=0.03)

    # ---- circular service pad
    PX, PY = 2.9, 0.1
    pc.add_cyl("pad_rim", (PX, PY, 0.34), 4.75, 0.30, ORANGE, vertices=32, bevel=0.04)
    pc.add_cyl("pad_rim_in", (PX, PY, 0.44), 4.40, 0.16, "CONCRETE_LIGHT", vertices=32, bevel=0.03)
    pc.add_cyl("pad_grille", (PX, PY, 0.50), 3.70, 0.14, "STEEL_DARK", vertices=32)
    pc.add_cyl("pad_grille_in", (PX, PY, 0.545), 3.50, 0.06, "GUNMETAL", vertices=32)
    for k, rr in enumerate((1.0, 1.95, 2.9)):
        pc.add_torus("grille_ring_%d" % k, (PX, PY, 0.585), rr, 0.075, "STEEL_LIGHT", major_segments=28, minor_segments=6)
    for k in range(12):
        a = k * math.pi / 6.0
        pc.add_box("grille_bar_%d" % k, (PX + math.cos(a) * 1.75, PY + math.sin(a) * 1.75, 0.57), (3.3, 0.14, 0.06), "STEEL", rot=(0, 0, a))
    pc.add_cyl("grille_hub", (PX, PY, 0.60), 0.55, 0.10, "STEEL_LIGHT", vertices=18, bevel=0.03)
    pc.add_cyl("grille_hub_cap", (PX, PY, 0.66), 0.24, 0.06, RED, vertices=14)
    for k, a in enumerate((0, 90, 180, 270)):
        ar = r(a)
        pc.add_box("pad_mark_%d_a" % k, (PX + math.cos(ar) * 3.98, PY + math.sin(ar) * 3.98, 0.56), (1.05, 0.55, 0.14), RED, bevel=0.03, rot=(0, 0, ar))
        pc.add_box("pad_mark_%d_b" % k, (PX + math.cos(ar) * 4.56, PY + math.sin(ar) * 4.56, 0.545), (0.55, 0.42, 0.12), RED, bevel=0.03, rot=(0, 0, ar))

    # ---- building body (rear-left)
    BX, BY = -3.9, 0.0
    pc.add_box("bld_body", (BX, BY, 1.42), (5.0, 4.2, 2.30), WHITE2, bevel=0.06)
    pc.add_box("bld_skirt", (BX, BY, 0.52), (5.3, 4.5, 0.60), "IVORY_DARK", bevel=0.05)
    pc.add_box("bld_skirt_low", (BX, BY, 0.31), (5.55, 4.75, 0.20), "CONCRETE_DARK", bevel=0.04)
    pc.add_box("bld_upper", (BX, BY, 2.92), (5.5, 4.8, 0.86), ORANGE, bevel=0.10)
    pc.add_box("bld_upper_band", (BX, BY, 3.36), (5.2, 4.5, 0.14), YEL, bevel=0.04)
    pc.add_cyl("bld_roof", (BX, BY, 3.42), 2.15, 5.45, ORANGE, axis="X", vertices=20, bevel=0.06)
    pc.add_cyl("bld_roof_band", (BX + 0.65, BY, 3.42), 2.18, 0.62, YEL, axis="X", vertices=20, bevel=0.03)
    pc.add_cyl("bld_roof_front", (BX + 2.66, BY, 3.42), 2.12, 0.24, ORANGE, axis="X", vertices=20, bevel=0.04)
    pc.add_cyl("bld_roof_rear", (BX - 2.66, BY, 3.42), 2.12, 0.24, ORANGE, axis="X", vertices=20, bevel=0.04)
    # roof details
    pc.add_box("roof_vent", (BX + 1.15, BY - 1.55, 4.72), (1.0, 0.75, 0.55), "STEEL_DARK", bevel=0.05)
    pc.add_box("roof_vent_top", (BX + 1.15, BY - 1.55, 5.02), (0.8, 0.55, 0.12), "STEEL_LIGHT", bevel=0.03)
    pc.add_box("roof_box", (BX - 1.1, BY + 0.5, 5.30), (1.2, 0.95, 0.52), ORANGE, bevel=0.06)
    pc.add_box("roof_box_cap", (BX - 1.1, BY + 0.5, 5.60), (1.0, 0.75, 0.10), YEL, bevel=0.03)
    pc.add_cyl("roof_pipe", (BX - 2.2, BY + 0.9, 4.90), 0.16, 2.0, "STEEL_LIGHT", axis="X", vertices=10)
    pc.add_cyl("roof_pipe_cap", (BX - 3.2, BY + 0.9, 4.90), 0.22, 0.16, "STEEL_DARK", axis="X", vertices=10)

    # ---- white garage bay on the -X end
    GX = BX - 2.5
    pc.add_box("garage_frame", (GX - 0.55, BY, 1.95), (1.3, 4.6, 3.30), WHITE, bevel=0.08)
    pc.add_box("garage_open", (GX - 1.10, BY, 1.78), (0.30, 3.5, 2.55), "STEEL_DARK", bevel=0.03)
    pc.add_box("garage_dark", (GX - 1.16, BY, 1.78), (0.20, 3.1, 2.35), "BLACK")
    pc.add_box("garage_base", (GX - 0.90, BY, 0.38), (1.7, 4.8, 0.30), "IVORY_DARK", bevel=0.05)
    pc.add_box("garage_pillar_l", (GX - 1.20, BY - 2.05, 1.78), (0.42, 0.50, 2.70), WHITE, bevel=0.05)
    pc.add_box("garage_pillar_r", (GX - 1.20, BY + 2.05, 1.78), (0.42, 0.50, 2.70), WHITE, bevel=0.05)
    pc.add_box("garage_roof_red", (GX - 0.75, BY, 3.68), (1.5, 4.3, 0.26), RED, bevel=0.05, rot=(0, r(-6), 0))
    pc.add_box("garage_roof_cap", (GX - 0.20, BY, 4.05), (1.7, 4.3, 0.34), WHITE, bevel=0.06, rot=(0, r(8), 0))
    pc.add_box("garage_bumper", (GX - 1.38, BY, 0.58), (0.28, 4.2, 0.22), "STEEL_LIGHT", bevel=0.03)
    pc.add_box("garage_lamp_l", (GX - 1.38, BY - 1.6, 2.92), (0.16, 0.5, 0.16), "CYAN_LIGHT")
    pc.add_box("garage_lamp_r", (GX - 1.38, BY + 1.6, 2.92), (0.16, 0.5, 0.16), "CYAN_LIGHT")

    # ---- side windows & stripes on the building
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        pc.add_box("bld_stripe_" + tag, (BX - 0.4, BY + sy * 2.11, 1.95), (3.2, 0.06, 0.34), ORANGE)
        for k in range(2):
            pc.add_box("bld_win_%s_%d" % (tag, k), (BX - 0.9 + 1.6 * k, BY + sy * 2.12, 1.35), (1.05, 0.08, 0.62), "STEEL_DARK", bevel=0.02)
            pc.add_box("bld_glass_%s_%d" % (tag, k), (BX - 0.9 + 1.6 * k, BY + sy * 2.16, 1.35), (0.85, 0.05, 0.44), "CYAN")

    # ---- coupling collar where the arm attaches
    pc.add_cyl("arm_collar", (BX + 2.75, BY - 0.3, 1.95), 1.05, 0.60, WHITE, axis="X", vertices=20, bevel=0.05)
    pc.add_cyl("arm_collar_in", (BX + 2.90, BY - 0.3, 1.95), 0.80, 0.40, "STEEL_DARK", axis="X", vertices=18)
    pc.add_cyl("arm_collar_ring", (BX + 3.06, BY - 0.3, 1.95), 0.92, 0.12, "STEEL_LIGHT", axis="X", vertices=20)

    # ---- mechanical arm reaching toward the pad
    A = Vector((BX + 3.1, BY - 0.6, 2.15))
    B = Vector((0.5, -0.55, 3.55))
    Cc = Vector((1.55, 0.35, 2.75))
    pc.add_sphere("arm_joint_a", A, 0.42, "GUNMETAL", segments=14, rings=8)
    beam_box("arm_upper", A, B, 0.34, 0.34, "GUNMETAL", bevel=0.05)
    beam_box("arm_upper_hi", A + Vector((0, 0.16, 0.16)), B + Vector((0, 0.16, 0.16)), 0.12, 0.12, "STEEL_LIGHT", bevel=0.03)
    pc.add_sphere("arm_joint_b", B, 0.40, "STEEL_DARK", segments=14, rings=8)
    pc.add_cyl("arm_joint_b_pin", (B.x, B.y - 0.35, B.z), 0.20, 0.70, "STEEL_LIGHT", axis="Y", vertices=14)
    beam_box("arm_fore", B, Cc, 0.26, 0.28, "STEEL_DARK", bevel=0.04)
    rod("arm_piston", A + Vector((0.0, 0.2, -0.45)), A.lerp(B, 0.55) + Vector((0, 0.2, -0.42)), 0.10, "STEEL_LIGHT", vertices=10)
    pc.add_sphere("arm_wrist", Cc, 0.32, GUNMETAL, segments=14, rings=8)
    pc.add_box("arm_head", Cc + Vector((0.25, 0.1, -0.25)), (0.70, 0.72, 0.52), "GUNMETAL", bevel=0.06)
    pc.add_cyl("arm_head_ring", (Cc.x + 0.78, Cc.y + 0.1, Cc.z - 0.25), 0.30, 0.16, "STEEL_LIGHT", axis="X", vertices=16)
    for sy in (-1, 1):
        p = Cc + Vector((0.62, 0.1 + sy * 0.32, -0.42))
        beam_box("arm_claw_%s" % ("P" if sy > 0 else "N"), p, p + Vector((0.55, sy * 0.10, -0.42)), 0.16, 0.20, "STEEL_LIGHT", bevel=0.04)

    # ---- props: crates, barrels, lamp post
    for i, (sx, sy, sz, mt) in enumerate(((-6.0, -4.5, 0.62, "STEEL"), (-5.1, -4.66, 0.55, "IVORY_DARK"), (7.4, 4.3, 0.6, "OLIVE"), (6.5, 4.55, 0.52, "KHAKI"))):
        pc.add_box("crate_%d" % i, (sx, sy, 0.23 + sz * 0.5), (0.82, 0.78, sz), mt, bevel=0.04, rot=(0, 0, r(14 * i)))
    for i, (sx, sy) in enumerate(((7.55, -4.2), (6.75, -4.5))):
        pc.add_cyl("barrel_%d" % i, (sx, sy, 0.58), 0.32, 0.70, "CRIMSON_DARK", vertices=14, bevel=0.03)
        pc.add_cyl("barrel_ring_%d" % i, (sx, sy, 0.72), 0.34, 0.09, "STEEL_DARK", vertices=14)
    pc.add_cyl("lamp_post", (7.6, 4.35, 1.55), 0.08, 2.3, "STEEL_DARK", vertices=10)
    pc.add_box("lamp_head", (7.35, 4.35, 2.72), (0.6, 0.28, 0.16), "STEEL_DARK", bevel=0.03)
    pc.add_sphere("lamp_glow", (7.12, 4.35, 2.66), 0.12, "CYAN_LIGHT", segments=10, rings=6)

    pc.finish_asset("gadept", out_root=OUT_ROOT)
    report("gadept")


# =====================================================================
# GAFWLL  Force Shield generator (4 splayed legs, deck, needle spire)
# =====================================================================
def build_gafwll():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    GOLDEN = "KHAKI"
    BROWN = "IVORY_DARK"
    BLUE = "ALLIED_BLUE_LIGHT"

    pc.add_cyl("base", (0, 0, 0.10), 2.45, 0.20, "CONCRETE_DARK", vertices=16, bevel=0.04)
    pc.add_cyl("base2", (0, 0, 0.24), 2.15, 0.10, "CONCRETE_LIGHT", vertices=16, bevel=0.03)

    # ---- 4 splayed buttress legs
    for i, a in enumerate((r(45), r(135), r(225), r(315))):
        dx, dy = math.cos(a), math.sin(a)
        p_top = Vector((dx * 0.55, dy * 0.55, 2.35))
        p_foot = Vector((dx * 2.05, dy * 2.05, 0.30))
        out = Vector((dx * 0.22, dy * 0.22, 0.0))
        tag = "leg%d" % i
        beam_box(tag + "_core", p_top, p_foot, 0.62, 0.72, BROWN, bevel=0.05, up="Z")
        beam_box(tag + "_gold", p_top + out, p_foot + out + Vector((0, 0, -0.02)), 0.40, 0.66, GOLDEN, bevel=0.04, up="Z")
        pc.add_box(tag + "_foot", (dx * 2.10, dy * 2.10, 0.28), (0.88, 0.88, 0.44), WHITE, bevel=0.05, rot=(0, 0, a))
        pc.add_box(tag + "_foot_gold", (dx * 2.10, dy * 2.10, 0.54), (0.58, 0.58, 0.14), GOLDEN, bevel=0.03, rot=(0, 0, a))
        for k, t in enumerate((0.36, 0.62)):
            p = p_top.lerp(p_foot, t)
            pc.add_box(tag + "_plate_%d" % k, p + out * 1.7, (0.34, 0.78 - 0.1 * k, 0.32), WHITE, bevel=0.04, rot=(0, 0, a))
            pc.add_box(tag + "_plate_g_%d" % k, p + out * 1.7 + Vector((0, 0, 0.20)), (0.24, 0.5 - 0.06 * k, 0.10), GOLDEN, bevel=0.02, rot=(0, 0, a))

    # ---- hub
    pc.add_cone("hub_low", (0, 0, 0.95), 1.25, 0.85, 1.40, BROWN, vertices=16)
    pc.add_cone("hub_mid", (0, 0, 1.95), 0.85, 0.62, 0.80, WHITE2, vertices=16)
    pc.add_cyl("hub_band", (0, 0, 2.42), 0.74, 0.22, GOLDEN, vertices=16, bevel=0.03)
    pc.add_cyl("hub_band2", (0, 0, 2.58), 0.66, 0.12, "STEEL_DARK", vertices=16)

    # ---- upper deck
    pc.add_cone("deck_under", (0, 0, 2.85), 0.66, 1.55, 0.50, BROWN, vertices=8, rot=(0, 0, r(22.5)))
    pc.add_cyl("deck", (0, 0, 3.16), 1.55, 0.24, WHITE, vertices=8, bevel=0.05, rot=(0, 0, r(22.5)))
    pc.add_torus("deck_ring", (0, 0, 3.04), 1.42, 0.08, "STEEL_LIGHT", major_segments=24, minor_segments=6)
    pc.add_box("deck_top", (0, 0, 3.34), (2.05, 2.05, 0.14), WHITE2, bevel=0.04)
    pc.add_box("deck_cap", (0, 0, 3.43), (1.30, 1.30, 0.08), GOLDEN, bevel=0.03)
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        px, py = math.cos(a) * 1.44, math.sin(a) * 1.44
        pc.add_box("deck_post_%d" % i, (px, py, 3.40), (0.24, 0.24, 0.36), "STEEL_DARK", bevel=0.03, rot=(0, 0, a))
        pc.add_sphere("deck_led_%d" % i, (px * 1.08, py * 1.08, 3.66), 0.085, BLUE, segments=8, rings=5)

    # ---- emitter collar + needle spire
    pc.add_cyl("emit_base", (0, 0, 3.62), 0.52, 0.34, "STEEL_DARK", vertices=16, bevel=0.03)
    pc.add_cyl("emit_ring", (0, 0, 3.86), 0.62, 0.14, WHITE, vertices=16, bevel=0.03)
    pc.add_cyl("emit_core", (0, 0, 4.15), 0.30, 0.50, WHITE2, vertices=14, bevel=0.03)
    pc.add_sphere("emit_orb", (0, 0, 4.46), 0.30, BLUE, segments=12, rings=8)
    pc.add_cone("spire_mid", (0, 0, 4.95), 0.25, 0.13, 1.00, WHITE, vertices=12)
    pc.add_cyl("spire_ring", (0, 0, 5.30), 0.27, 0.10, "STEEL_LIGHT", vertices=12)
    pc.add_cyl("spire_ring2", (0, 0, 5.74), 0.17, 0.07, "STEEL_LIGHT", vertices=10)
    pc.add_cone("spire", (0, 0, 6.16), 0.14, 0.015, 2.20, "STEEL_LIGHT", vertices=10)
    pc.add_sphere("spire_tip", (0, 0, 7.30), 0.06, BLUE, segments=8, rings=5)

    pc.finish_asset("gafwll", out_root=OUT_ROOT)
    report("gafwll")


# =====================================================================
# GAGAP  Allied Gap Generator (bulbous striped base, truss neck, prong cage)
# =====================================================================
def build_gagap():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    RED = "CRIMSON"
    RED_L = "CRIMSON_LIGHT"
    RED_D = "CRIMSON_DARK"
    GOLD = "GOLD"
    ORANGE = "ORANGE"

    pc.add_cyl("base", (0, 0, 0.16), 2.55, 0.32, "CONCRETE_DARK", vertices=20, bevel=0.05)
    pc.add_cyl("base_top", (0, 0, 0.38), 2.25, 0.14, "CONCRETE_LIGHT", vertices=20, bevel=0.04)

    # ---- bulbous main body
    pc.add_cyl("body_ring", (0, 0, 0.72), 2.02, 0.62, WHITE2, vertices=24, bevel=0.05)
    pc.add_sphere("body", (0, 0, 1.58), 1.98, WHITE, segments=24, rings=14, scale=(1, 1, 0.98))
    pc.add_cyl("body_upper", (0, 0, 2.55), 1.42, 0.55, "STEEL_LIGHT", vertices=24, bevel=0.04)
    pc.add_cyl("body_collar", (0, 0, 2.92), 1.12, 0.34, "STEEL_DARK", vertices=20, bevel=0.04)
    pc.add_cyl("body_collar_red", (0, 0, 3.06), 1.00, 0.12, RED, vertices=20)

    # ---- 6 red curved stripes + 6 silver claw ribs around the bulb
    for i in range(6):
        a = i * math.pi / 3.0 + r(30)
        ca, sa = math.cos(a), math.sin(a)
        for k, (rr, zz, hh, tilt, mat) in enumerate(((1.86, 1.02, 0.95, 16, RED), (1.97, 1.72, 0.85, 0, RED), (1.72, 2.38, 0.80, -18, RED_L))):
            px, py = ca * rr, sa * rr
            pc.add_box("stripe_%d_%d" % (i, k), (px, py, zz), (0.44, 0.72, hh), mat, bevel=0.05, rot=(r(tilt), 0, a + r(90)))

        a2 = i * math.pi / 3.0
        c2, s2 = math.cos(a2), math.sin(a2)
        p_low = Vector((c2 * 1.98, s2 * 1.98, 0.62))
        p_mid = Vector((c2 * 2.16, s2 * 2.16, 1.55))
        p_top = Vector((c2 * 1.30, s2 * 1.30, 2.72))
        beam_box("rib_%d_low" % i, p_low, p_mid, 0.42, 0.30, WHITE, bevel=0.04, up="Z")
        beam_box("rib_%d_high" % i, p_mid, p_top, 0.40, 0.28, WHITE2, bevel=0.04, up="Z")
        pc.add_box("rib_foot_%d" % i, (c2 * 2.08, s2 * 2.08, 0.42), (0.56, 0.62, 0.42), WHITE, bevel=0.05, rot=(0, 0, a2))
        pc.add_sphere("rib_tip_%d" % i, p_mid, 0.24, "STEEL_LIGHT", segments=10, rings=6)
        pc.add_box("rib_claw_%d" % i, (c2 * 2.20, s2 * 2.20, 1.55), (0.30, 0.34, 0.42), "STEEL_LIGHT", bevel=0.04, rot=(0, 0, a2))

    # ---- truss neck
    for i in range(6):
        a = i * math.pi / 3.0
        ca, sa = math.cos(a), math.sin(a)
        rod("truss_%d" % i, (ca * 0.86, sa * 0.86, 3.05), (ca * 0.62, sa * 0.62, 5.30), 0.085, "STEEL_LIGHT", vertices=8)
    for z, rr in ((3.40, 0.82), (4.20, 0.74), (5.05, 0.66)):
        pc.add_cyl("truss_ring_%d" % int(z * 10), (0, 0, z), rr, 0.14, "STEEL", vertices=16, bevel=0.03)
    pc.add_cyl("neck_core", (0, 0, 4.15), 0.36, 2.30, "STEEL_DARK", vertices=14)
    pc.add_sphere("neck_core_a", (0, 0, 3.90), 0.46, WHITE, segments=12, rings=6, scale=(1, 1, 0.8))
    pc.add_sphere("neck_core_b", (0, 0, 4.65), 0.42, WHITE2, segments=12, rings=6, scale=(1, 1, 0.8))
    for i in range(6):
        a0 = i * math.pi / 3.0
        a1 = a0 + math.pi / 3.0
        rod("brace_a_%d" % i, (math.cos(a0) * 0.82, math.sin(a0) * 0.82, 3.45), (math.cos(a1) * 0.70, math.sin(a1) * 0.70, 4.18), 0.06, "STEEL", vertices=6)
        rod("brace_b_%d" % i, (math.cos(a0) * 0.74, math.sin(a0) * 0.74, 4.24), (math.cos(a1) * 0.64, math.sin(a1) * 0.64, 5.02), 0.06, "STEEL", vertices=6)

    # ---- red band
    pc.add_cyl("band_red", (0, 0, 5.52), 0.92, 0.46, RED, vertices=20, bevel=0.05)
    pc.add_cyl("band_red_dark", (0, 0, 5.52), 0.945, 0.16, RED_D, vertices=20)
    pc.add_cyl("band_rim_a", (0, 0, 5.30), 0.98, 0.10, "STEEL_LIGHT", vertices=20, bevel=0.03)
    pc.add_cyl("band_rim_b", (0, 0, 5.76), 0.98, 0.10, "STEEL_LIGHT", vertices=20, bevel=0.03)

    # ---- prong cage head
    pc.add_cyl("head_base", (0, 0, 5.95), 0.98, 0.30, "STEEL_DARK", vertices=20, bevel=0.04)
    pc.add_cyl("head_base_rim", (0, 0, 6.10), 1.04, 0.10, WHITE, vertices=20, bevel=0.03)
    pc.add_cyl("head_core_low", (0, 0, 6.55), 0.62, 0.90, WHITE2, vertices=16, bevel=0.05)
    pc.add_sphere("head_bulb", (0, 0, 7.25), 0.78, WHITE, segments=16, rings=10, scale=(1, 1, 1.15))
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        for k, (rr0, z0, rr1, z1) in enumerate(((0.66, 6.15, 0.86, 7.25), (0.86, 7.25, 0.66, 8.45))):
            beam_box("prong_%d_%d" % (i, k), (ca * rr0, sa * rr0, z0), (ca * rr1, sa * rr1, z1), 0.34, 0.26, GOLD, bevel=0.04, up="Z")
        pc.add_box("prong_claw_%d" % i, (ca * 0.66, sa * 0.66, 8.52), (0.30, 0.30, 0.30), ORANGE, bevel=0.04, rot=(0, 0, a))
        pc.add_box("prong_base_%d" % i, (ca * 0.72, sa * 0.72, 6.08), (0.44, 0.34, 0.26), ORANGE, bevel=0.04, rot=(0, 0, a))
    for i in range(4):
        a = i * math.pi / 2.0
        ca, sa = math.cos(a), math.sin(a)
        p0 = Vector((ca * 0.92, sa * 0.92, 6.10))
        p1 = Vector((ca * 1.02, sa * 1.02, 7.30))
        p2 = Vector((ca * 0.72, sa * 0.72, 8.30))
        p3 = Vector((ca * 0.42, sa * 0.42, 8.78))
        rod("cage_%d_a" % i, p0, p1, 0.085, "STEEL_LIGHT", vertices=8)
        rod("cage_%d_b" % i, p1, p2, 0.085, WHITE2, vertices=8)
        rod("cage_%d_c" % i, p2, p3, 0.075, "STEEL_LIGHT", vertices=8)
        pc.add_sphere("cage_%d_knuckle" % i, p1, 0.16, "STEEL_LIGHT", segments=10, rings=6)
    pc.add_cyl("head_cap", (0, 0, 8.96), 0.56, 0.34, WHITE, vertices=16, bevel=0.05)
    pc.add_torus("head_cap_ring", (0, 0, 9.02), 0.60, 0.07, "STEEL_LIGHT", major_segments=20, minor_segments=6)
    pc.add_sphere("head_cap_dome", (0, 0, 9.18), 0.52, WHITE2, segments=14, rings=8, scale=(1, 1, 0.62))
    rod("finial_rod", (0, 0, 9.30), (0, 0, 10.15), 0.055, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("finial_tip", (0, 0, 10.18), 0.10, "STEEL_LIGHT", segments=10, rings=6)

    pc.finish_asset("gagap", out_root=OUT_ROOT)
    report("gagap")


if __name__ == "__main__":
    build_gaairc()
    build_gacsph()
    build_gadept()
    build_gafwll()
    build_gagap()
