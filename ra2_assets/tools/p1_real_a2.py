"""Realistic P1 Allied building batch A2 (GASPYSAT, GATECH, GAWALL, GAWEAP).

Style anchor: tools/p1_bld_gapill.py + tools/realistic_common.py.
Run:
  "D:/Blender/blender.exe" --background --python D:/Code/RedAlert/ra2_assets/tools/p1_real_a2.py
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realistic_common as rc
import p1_real_a1 as A

OUT_ROOT = A.OUT_ROOT
r = A.r
PI = A.PI


# ============================================================================
# GASPYSAT — Allied SpySat Uplink (2x2)
# ============================================================================
def build_gaspysat():
    rc.reset_scene()
    M = A.mats(1500)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    BLUE, CY, HAZ = M["BLUE"], M["CYAN"], M["HAZ"]

    # shared rocky concrete pad with two round pedestals
    A.rocky_oct_pad("pad", 4.80, 0.26, CD, seed=501, segs=18, jitter=0.10)
    A.chamfer_pad("apron", 7.6, 4.8, 0.32, C, bevel=0.10, loc=(0, 0, 0.05), seed=502)
    mast_x, dish_x = -2.05, 1.85
    for cx, tag in ((mast_x, "mast"), (dish_x, "dish")):
        rc.lathe(tag + "_base", [
            (0.0, 0.35), (1.72, 0.35), (1.82, 0.46), (1.80, 0.64),
            (1.66, 0.74), (1.50, 0.78), (0.0, 0.78),
        ], C, segments=36, loc=(cx, 0, 0))
        rc.add_torus(tag + "_red_ring", (cx, 0, 0.58), 1.78, 0.065, RD,
                     major_segments=36, minor_segments=8)
        A.ring_bolts(tag + "_base_bolts", (cx, 0), 1.62, 0.76, 24, SD, 0.035)

    # ---- left: tall comms / telemetry mast with red collar fins
    rc.lathe("mast_body", [
        (0.0, 0.76), (1.10, 0.76), (1.14, 0.94), (0.96, 1.16),
        (0.72, 1.50), (0.68, 3.20), (0.64, 5.60), (0.58, 6.90),
        (0.70, 7.15), (0.68, 7.35), (0.0, 7.35),
    ], GUN, segments=32, loc=(mast_x, 0, 0))
    rc.add_cyl("mast_white_sleeve", (mast_x, 0, 4.55), 0.72, 4.30, IVL,
               vertices=32, bevel=0.02)
    rc.add_cyl("mast_red_collar", (mast_x, 0, 6.85), 0.80, 0.32, RD,
               vertices=32, bevel=0.02)
    rc.add_torus("mast_collar_trim", (mast_x, 0, 7.02), 0.80, 0.05, RDL,
                 major_segments=32, minor_segments=8)
    A.ring_bolts("mast_collar_bolts", (mast_x, 0), 0.78, 7.03, 18, SL, 0.028)
    # 8 red vertical armor fins around lower mast
    for i in range(8):
        a = i * 2 * PI / 8
        rc.add_box("mast_red_fin_%02d" % i,
                   (mast_x + math.cos(a) * 0.78, math.sin(a) * 0.78, 1.55),
                   (0.22, 0.14, 1.15), RD if i % 2 == 0 else RDD,
                   bevel=0.02, rot=(0, 0, a))
        rc.add_box("mast_bolt_plate_%02d" % i,
                   (mast_x + math.cos(a) * 0.78, math.sin(a) * 0.78, 1.55),
                   (0.10, 0.18, 0.18), SL, bevel=0.01, rot=(0, 0, a))
    # white vertical flutes on sleeve
    for i in range(12):
        a = i * 2 * PI / 12
        rc.add_box("mast_flute_%02d" % i,
                   (mast_x + math.cos(a) * 0.73, math.sin(a) * 0.73, 4.55),
                   (0.05, 0.08, 4.00), IVD, bevel=0.008, rot=(0, 0, a))
    # top sensor head with dark housing and antenna
    rc.add_box("mast_head", (mast_x, 0, 7.68), (0.96, 0.82, 0.72), BLK, bevel=0.05)
    rc.add_box("mast_head_cap", (mast_x, 0, 8.08), (1.04, 0.90, 0.10), IVL, bevel=0.02)
    rc.add_sphere("mast_sensor", (mast_x + 0.49, 0, 7.72), 0.14, CY, segments=12, rings=7)
    rc.rod("mast_whip", (mast_x - 0.32, 0.25, 8.10), (mast_x - 0.55, 0.25, 9.00),
           0.025, SL, vertices=8)
    A.bolt_batch("mast_head_bolts", [
        (mast_x + 0.50, sy * 0.32, 7.75 + sz * 0.24) for sy in (-1, 1) for sz in (-1, 1)
    ], 0.03, 0.02, SL)

    # ---- right: dark pedestal + large tilted parabolic dish
    rc.lathe("dish_pedestal", [
        (0.0, 0.76), (1.28, 0.76), (1.34, 0.94), (1.18, 1.12),
        (1.05, 2.10), (1.00, 3.05), (1.12, 3.25), (1.06, 3.45), (0.0, 3.45),
    ], GUN, segments=32, loc=(dish_x, 0, 0))
    rc.add_torus("dish_ped_ring", (dish_x, 0, 3.20), 1.12, 0.06, SL,
                 major_segments=32, minor_segments=8)
    for i in range(8):
        a = i * 2 * PI / 8
        rc.add_box("dish_ped_rib_%02d" % i,
                   (dish_x + math.cos(a) * 1.08, math.sin(a) * 1.08, 2.10),
                   (0.07, 0.12, 1.65), SD, bevel=0.01, rot=(0, 0, a))
    vent_louver = A.vent_louver("dish_vent", (dish_x + 1.05, 0, 1.65),
                                (0.12, 0.70, 0.55), SD, slats=6)
    # tilt dish toward +X and upward
    tilt = r(38)
    dish_c = Vector((dish_x - 0.10, 0.0, 3.55))
    rot = (0.0, r(90 - 38), 0.0)
    A.dish("dish_reflector", tuple(dish_c), 2.55, 0.72, IVL,
           rot=rot, segs=40, rings=12, thick=0.14)
    # radial ribs + rim ring on the parabolic face
    axis = Vector((math.sin(tilt), 0.0, math.cos(tilt)))
    tang_u = Vector((math.cos(tilt), 0.0, -math.sin(tilt)))
    tang_v = Vector((0.0, 1.0, 0.0))
    for i in range(12):
        a = i * 2 * PI / 12
        radial = tang_u * math.cos(a) + tang_v * math.sin(a)
        pts = []
        for k in range(7):
            t = 0.08 + 0.90 * k / 6
            pts.append(tuple(dish_c + radial * (2.55 * t) + axis * (0.72 * t * t + 0.05)))
        rc.pipe("dish_rib_%02d" % i, pts, 0.032, IVD, bevel_res=2)
    rim_pts = [tuple(dish_c + (tang_u * math.cos(i * 2 * PI / 40) +
                               tang_v * math.sin(i * 2 * PI / 40)) * 2.55 + axis * 0.77)
               for i in range(41)]
    rc.pipe("dish_rim", rim_pts, 0.075, SD, bevel_res=3)
    # central feed horn and tripod struts
    feed = dish_c + axis * 1.65
    rc.lathe("feed_horn", [
        (0.0, -0.20), (0.22, -0.20), (0.30, 0.0), (0.18, 0.28), (0.10, 0.42), (0.0, 0.42),
    ], BLK, segments=20, loc=tuple(feed), rot=rot)
    rc.add_sphere("feed_optic", tuple(feed + axis * 0.42), 0.10, CY, segments=10, rings=6)
    for i in range(3):
        a = i * 2 * PI / 3 + r(30)
        p0 = dish_c + (tang_u * math.cos(a) + tang_v * math.sin(a)) * 2.35 + axis * 0.68
        rc.rod("feed_strut_%d" % i, tuple(p0), tuple(feed), 0.032, SD, vertices=8)

    # connecting conduit, maintenance ladder and warning strip
    rc.pipe("link_conduit", [
        (mast_x + 1.05, -0.60, 0.80), (-0.10, -0.85, 0.74), (dish_x - 1.20, -0.60, 0.82),
    ], 0.075, SL)
    rc.ladder("mast_ladder", (mast_x - 0.85, 0.0, 0.78), 5.50, 0.42, SD, rungs=16)
    A.hazard_strip("front_hazard", (-3.10, -2.20, 0.38), (3.10, -2.20, 0.38), 0.24, segments=22)

    rc.finish_asset("gaspysat", out_root=OUT_ROOT)


# ============================================================================
# GATECH — Allied Battle Lab (3x2)
# ============================================================================
def build_gatech():
    rc.reset_scene()
    M = A.mats(1600)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["GUN"], M["BLACK"]
    CY, HAZ, ORG = M["CYAN"], M["HAZ"], M["ORANGE"]

    A.rocky_oct_pad("pad", 5.10, 0.28, CD, seed=601, segs=20, jitter=0.09)
    base = rc.lathe("base", [
        (0.0, 0.0), (3.95, 0.0), (4.12, 0.12), (4.12, 0.34),
        (3.92, 0.46), (3.55, 0.50), (3.40, 0.62), (2.55, 0.68), (0.0, 0.68),
    ], C, segments=48)
    rc.weathering_noise(base, amount=0.007, seed=610)
    rc.add_torus("base_red_ring", (0, 0, 0.32), 4.08, 0.07, RD,
                 major_segments=48, minor_segments=8)
    A.ring_bolts("base_bolts", (0, 0), 3.80, 0.47, 36, SD, 0.04)

    # tall dark central shaft with white fluted ribs
    core = rc.lathe("core_shaft", [
        (0.0, 0.65), (1.72, 0.65), (1.78, 0.90), (1.56, 1.15),
        (1.52, 4.00), (1.48, 7.00), (1.44, 10.00), (1.36, 11.60),
        (1.20, 12.10), (0.0, 12.10),
    ], GUN, segments=36)
    rc.weathering_noise(core, amount=0.006, seed=611)
    for i in range(16):
        a = i * 2 * PI / 16
        rc.add_box("core_flute_%02d" % i, (math.cos(a) * 1.52, math.sin(a) * 1.52, 5.80),
                   (0.08, 0.11, 10.00), SD if i % 2 else IVD, bevel=0.01, rot=(0, 0, a))
    for zz in (2.10, 7.30, 10.80):
        rc.add_torus("core_ring_%d" % int(zz * 10), (0, 0, zz), 1.52, 0.05, SL,
                     major_segments=36, minor_segments=8)

    # lower broad white armored drum balcony (tier 1)
    t1 = rc.lathe("tier1_drum", [
        (0.0, 3.60), (2.70, 3.60), (3.10, 3.82), (3.28, 4.20),
        (3.26, 5.85), (3.34, 6.15), (3.20, 6.55), (2.85, 6.78),
        (2.55, 6.82), (0.0, 6.82),
    ], IVL, segments=48)
    rc.weathering_noise(t1, amount=0.007, seed=612)
    for zz, rr, mm in ((3.86, 3.16, SD), (4.72, 3.28, IVD), (5.60, 3.28, IVD), (6.48, 3.24, SD)):
        rc.add_torus("t1_band_%d" % int(zz * 100), (0, 0, zz), rr, 0.035, mm,
                     major_segments=48, minor_segments=8)
    for i in range(24):
        a = i * 2 * PI / 24
        rc.rod("t1_seam_%02d" % i,
               (math.cos(a) * 3.29, math.sin(a) * 3.29, 4.20),
               (math.cos(a) * 3.29, math.sin(a) * 3.29, 6.16),
               0.022, IVD, vertices=6)
    A.ring_bolts("t1_bolts_low", (0, 0), 3.24, 4.15, 36, SD, 0.032)
    A.ring_bolts("t1_bolts_high", (0, 0), 3.24, 6.20, 36, SD, 0.032)
    # horizontal armor plate lap joints
    for i in range(12):
        a = i * 2 * PI / 12
        rc.add_box("t1_panel_%02d" % i, (math.cos(a) * 3.29, math.sin(a) * 3.29, 5.18),
                   (0.06, 0.72, 1.45), IV if i % 2 else IVD, bevel=0.02, rot=(0, 0, a))

    # upper tier drum (tier 2)
    t2 = rc.lathe("tier2_drum", [
        (0.0, 7.40), (2.10, 7.40), (2.46, 7.62), (2.62, 7.95),
        (2.60, 9.55), (2.66, 9.85), (2.50, 10.18), (2.15, 10.35), (0.0, 10.35),
    ], IV, segments=40)
    rc.weathering_noise(t2, amount=0.007, seed=613)
    for zz, rr, mm in ((7.66, 2.50, SD), (8.60, 2.62, IVD), (9.55, 2.62, IVD), (10.02, 2.58, SD)):
        rc.add_torus("t2_band_%d" % int(zz * 100), (0, 0, zz), rr, 0.035, mm,
                     major_segments=40, minor_segments=8)
    for i in range(20):
        a = i * 2 * PI / 20
        rc.rod("t2_seam_%02d" % i,
               (math.cos(a) * 2.62, math.sin(a) * 2.62, 7.95),
               (math.cos(a) * 2.62, math.sin(a) * 2.62, 9.80),
               0.022, IVD, vertices=6)
    A.ring_bolts("t2_bolts_low", (0, 0), 2.54, 7.90, 28, SD, 0.030)
    # crown cap with dark vent ring
    rc.lathe("crown", [
        (0.0, 10.30), (1.65, 10.30), (1.78, 10.52), (1.60, 10.90),
        (1.30, 11.20), (1.10, 11.55), (0.0, 11.55),
    ], IVL, segments=32)
    rc.add_torus("crown_trim", (0, 0, 10.55), 1.74, 0.05, RD,
                 major_segments=32, minor_segments=8)

    # four tall thin antenna spires with red coil stacks
    antenna_specs = [(-1.10, -0.95, 13.6), (1.05, -0.80, 14.2), (-0.85, 1.05, 12.8), (0.95, 1.10, 13.2)]
    for i, (ax, ay, ht) in enumerate(antenna_specs):
        tag = "ant_%d" % i
        rc.add_cyl(tag + "_base", (ax, ay, 11.45), 0.16, 0.35, SD, vertices=12, bevel=0.01)
        rc.add_cone(tag + "_mast", (ax, ay, (11.55 + ht) * 0.5), 0.055, 0.015, ht - 11.55,
                    BLK, vertices=10)
        for k in range(3):
            rc.add_torus(tag + "_coil_%d" % k, (ax, ay, 12.05 + k * 0.18), 0.11, 0.038,
                         RD, major_segments=14, minor_segments=6)
        rc.add_sphere(tag + "_tip", (ax, ay, ht), 0.055, CY, segments=8, rings=5)

    # crimson vertical spine on +X face and lower entrance bay
    rc.add_box("red_spine", (3.10, 0.0, 5.20), (0.40, 0.92, 5.20), RD, bevel=0.04)
    rc.add_box("red_spine_cap", (3.15, 0.0, 7.90), (0.46, 1.04, 0.24), RDL, bevel=0.02)
    A.face_bolts("red_spine_bolts", (3.32, -0.30, 0.0), (3.32, 0.30, 0.0), 4.50, 6, SD, 0.035) if False else None
    A.bolt_batch("red_spine_bolts", [(3.32, sy * 0.32, 2.8 + k * 0.75)
                                     for sy in (-1, 1) for k in range(6)], 0.032, 0.022, SD)
    # entrance portal with glowing cyan triangle and red steps
    rc.add_box("entry_block", (3.35, 0.0, 1.55), (1.45, 2.30, 1.80), RD, bevel=0.08)
    rc.add_box("entry_recess", (4.10, 0.0, 1.45), (0.16, 1.45, 1.25), BLK, bevel=0.02)
    rc.add_box("entry_screen", (4.19, 0.0, 1.45), (0.04, 1.05, 0.85), CY, bevel=0.01)
    rc.add_box("entry_canopy", (3.75, 0.0, 2.55), (1.60, 2.50, 0.18), IVL, bevel=0.03)
    for k in range(4):
        rc.add_box("entry_step_%d" % k, (4.25 + k * 0.28, 0.0, 0.14 + k * 0.11),
                   (0.26, 1.85, 0.20), RD if k % 2 == 0 else RDD, bevel=0.015)
    # rear service vents and ladder
    for sy in (-1, 1):
        A.vent_louver("lab_vent_%s" % ("P" if sy > 0 else "N"),
                      (-2.60, sy * 1.60, 2.15), (0.60, 0.75, 0.55), SD, slats=6)
        rc.pipe("lab_pipe_%s" % ("P" if sy > 0 else "N"), [
            (-2.10, sy * 1.90, 0.80), (-2.80, sy * 2.10, 1.50),
            (-2.60, sy * 2.00, 2.20),
        ], 0.07, SL)
    rc.ladder("lab_ladder", (-3.15, 0.0, 0.65), 6.40, 0.46, SD, rungs=18)
    A.hazard_strip("front_hazard", (3.85, -2.60, 0.42), (3.85, 2.60, 0.42), 0.24, segments=18)

    rc.finish_asset("gatech", out_root=OUT_ROOT)


# ============================================================================
# GAWALL — Allied Wall (1x1)
# ============================================================================
def build_gawall():
    rc.reset_scene()
    M = A.mats(1700)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDD = M["RED"], M["RED_D"]
    SD, SL, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["GUN"], M["BLACK"]
    BLUE, CY, HAZ = M["BLUE"], M["CYAN"], M["HAZ"]

    A.rocky_oct_pad("pad", 2.15, 0.16, CD, seed=701, segs=12, jitter=0.08)
    # central octagonal plinth
    rc.lathe("post_plinth", [
        (0.0, 0.0), (1.10, 0.0), (1.20, 0.10), (1.18, 0.28),
        (1.02, 0.38), (0.94, 0.48), (0.0, 0.48),
    ], C, segments=8, rot=(0, 0, r(22.5)))
    A.ring_bolts("plinth_bolts", (0, 0), 1.04, 0.39, 16, SD, 0.030)

    # four diagonal armored concrete buttress wings (lofted wedges)
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        tx, ty = -sa, ca
        rings = []
        for rad, half_w, z0, z1 in ((0.68, 0.42, 0.0, 0.44), (1.30, 0.48, 0.0, 0.36),
                                    (1.85, 0.34, 0.0, 0.20)):
            cx, cy = ca * rad, sa * rad
            rings.append([
                (cx - tx * half_w, cy - ty * half_w, z0),
                (cx + tx * half_w, cy + ty * half_w, z0),
                (cx + tx * half_w * 0.85, cy + ty * half_w * 0.85, z1),
                (cx - tx * half_w * 0.85, cy - ty * half_w * 0.85, z1),
            ])
        A.loft("wing_%d" % i, rings, IVL if i % 2 == 0 else IV, cap=True, smooth=False)
        rc.add_box("wing_cap_%d" % i, (ca * 1.35, sa * 1.35, 0.37),
                   (0.72, 0.74, 0.06), SD, bevel=0.012, rot=(0, 0, a))
        A.bolt_batch("wing_bolts_%d" % i, [
            (ca * 1.35 + tx * sx * 0.26 - sa * 0.0, sa * 1.35 + ty * sx * 0.26, 0.41)
            for sx in (-1, 1)
        ], 0.032, 0.020, SL)
        rc.add_box("wing_trim_%d" % i, (ca * 1.76, sa * 1.76, 0.23),
                   (0.10, 0.62, 0.09), RD if i % 2 == 0 else SD, bevel=0.01, rot=(0, 0, a))

    # dark steel middle tower with chamfered armor panels
    rc.lathe("tower_body", [
        (0.0, 0.44), (0.84, 0.44), (0.90, 0.56), (0.86, 0.82),
        (0.70, 0.98), (0.68, 1.68), (0.76, 1.82), (0.72, 1.98), (0.0, 1.98),
    ], GUN, segments=8, rot=(0, 0, r(22.5)))
    for i in range(8):
        a = i * 2 * PI / 8 + r(22.5)
        rc.add_box("tower_panel_%d" % i, (math.cos(a) * 0.72, math.sin(a) * 0.72, 1.35),
                   (0.08, 0.44, 0.78), SD if i % 2 else IVD, bevel=0.015, rot=(0, 0, a))
        rc.add_box("tower_boltbar_%d" % i, (math.cos(a) * 0.77, math.sin(a) * 0.77, 1.72),
                   (0.04, 0.40, 0.06), SL, bevel=0.006, rot=(0, 0, a))
    rc.add_cyl("tower_red_band", (0, 0, 1.00), 0.74, 0.13, RD, vertices=8, bevel=0.012,
               rot=(0, 0, r(22.5)))

    # upper octagonal collar and domed sensor/lens cap
    rc.lathe("cap_collar", [
        (0.0, 1.94), (0.86, 1.94), (0.94, 2.04), (0.94, 2.22),
        (0.84, 2.32), (0.72, 2.34), (0.0, 2.34),
    ], SD, segments=8, rot=(0, 0, r(22.5)))
    A.ring_bolts("cap_bolts", (0, 0), 0.82, 2.33, 16, SL, 0.028)
    dom = rc.lathe("cap_dome", [
        (0.0, 2.32), (0.68, 2.32), (0.66, 2.44), (0.58, 2.56),
        (0.42, 2.66), (0.0, 2.70),
    ], IVL, segments=32)
    rc.weathering_noise(dom, amount=0.004, seed=710)
    rc.add_torus("cap_glow_ring", (0, 0, 2.36), 0.70, 0.035, CY,
                 major_segments=24, minor_segments=6)
    rc.add_cyl("cap_blue_lens", (0, 0, 2.72), 0.26, 0.06, BLUE, vertices=20, bevel=0.01)
    A.vent_louver("post_vent", (0.82, 0.0, 1.42), (0.10, 0.42, 0.36), SD, slats=4)
    A.hazard_strip("front_hazard", (1.15, -0.45, 0.42), (1.15, 0.45, 0.42), 0.14, segments=5)

    # extra armored detailing: perimeter rivets, wing bolt rows, tie rods, corner merlons
    A.ring_bolts("perimeter_rivets", (0, 0), 1.92, 0.17, 48, SD, 0.028, phase=r(7.5))
    A.ring_bolts("collar_rivets", (0, 0), 0.96, 2.24, 32, SL, 0.024)
    A.ring_bolts("dome_rivets", (0, 0), 0.74, 2.35, 24, SD, 0.022)
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        tx, ty = -sa, ca
        tag = "wing_detail_%d" % i
        # bolted seams along both wing edges
        pts = []
        for k in range(8):
            rad = 0.95 + k * 0.125
            hw = 0.44 - k * 0.018
            zz = 0.44 - k * 0.028
            for sy in (-1, 1):
                pts.append((ca * rad + tx * sy * hw, sa * rad + ty * sy * hw, zz))
        A.bolt_batch(tag + "_edge_bolts", pts, 0.024, 0.016, SL, sides=8)
        # diagonal tension brace from wing to tower collar
        rc.rod(tag + "_brace", (ca * 1.48, sa * 1.48, 0.40),
               (ca * 0.86, sa * 0.86, 1.92), 0.042, SD, vertices=8)
        rc.add_box(tag + "_brace_foot", (ca * 1.48, sa * 1.48, 0.42),
                   (0.24, 0.28, 0.14), GUN, bevel=0.015, rot=(0, 0, a))
        # small reinforced concrete merlon between wings
        ma = a + r(45)
        mx, my = math.cos(ma) * 1.42, math.sin(ma) * 1.42
        rc.add_box("merlon_%d" % i, (mx, my, 0.42), (0.38, 0.48, 0.32),
                   IVD, bevel=0.03, rot=(0, 0, ma))
        rc.add_box("merlon_cap_%d" % i, (mx, my, 0.59), (0.30, 0.40, 0.04),
                   SD, bevel=0.008, rot=(0, 0, ma))
        A.bolt_batch("merlon_bolts_%d" % i, [
            (mx + math.cos(ma) * 0.08, my + math.sin(ma) * 0.08, 0.62)
        ], 0.028, 0.018, SL)
        # small conduit pipe on flank
        rc.pipe(tag + "_conduit", [
            (ca * 1.10 + tx * 0.38, sa * 1.10 + ty * 0.38, 0.45),
            (ca * 1.05 + tx * 0.42, sa * 1.05 + ty * 0.42, 1.10),
            (ca * 0.78 + tx * 0.34, sa * 0.78 + ty * 0.34, 1.75),
        ], 0.032, SL, bevel_res=2)
    for k in range(4):
        rc.add_box("tower_lap_%d" % k, (0.0, math.cos(k * PI / 2) * 0.0, 0.0), (0.01, 0.01, 0.01),
                   SD, bevel=0.001) if False else None
    for k in range(16):
        a = k * 2 * PI / 16 + r(11.25)
        rc.rod("tower_seam_%02d" % k,
               (math.cos(a) * 0.73, math.sin(a) * 0.73, 1.06),
               (math.cos(a) * 0.73, math.sin(a) * 0.73, 1.66),
               0.016, SL, vertices=6)
    A.ring_bolts("tower_band_bolts", (0, 0), 0.76, 1.02, 24, SL, 0.022)

    rc.finish_asset("gawall", out_root=OUT_ROOT)


# ============================================================================
# GAWEAP — Allied War Factory (5x3)
# ============================================================================
def build_gaweap():
    rc.reset_scene()
    M = A.mats(1800)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    HAZ, ORG, BLUE, CY = M["HAZ"], M["ORANGE"], M["BLUE"], M["CYAN"]

    # long concrete slab with rocky fringe
    A.rocky_oct_pad("pad_rock", 10.8, 0.22, CD, seed=801, segs=22, jitter=0.05)
    A.chamfer_pad("slab", 19.4, 11.6, 0.48, C, bevel=0.12, loc=(0, 0, 0.06), seed=802)
    rc.add_box("side_rim_P", (0, 5.68, 0.32), (19.3, 0.16, 0.14), RD, bevel=0.015)
    rc.add_box("side_rim_N", (0, -5.68, 0.32), (19.3, 0.16, 0.14), RD, bevel=0.015)
    A.hazard_strip("front_hazard", (9.35, -5.10, 0.55), (9.35, 5.10, 0.55), 0.32, segments=30)

    # main hangar body: dark lower walls + arched white segmented roof
    rc.add_box("hangar_core", (-0.60, 0, 2.05), (13.4, 8.00, 3.10), GUN, bevel=0.06)
    rc.add_box("hangar_red_skirt", (-0.60, 0, 0.85), (13.6, 8.20, 0.55), RD, bevel=0.04)
    rc.add_box("hangar_red_stripe_N", (-0.60, -4.06, 1.30), (13.4, 0.12, 0.22), RDL, bevel=0.01)
    rc.add_box("hangar_red_stripe_P", (-0.60, 4.06, 1.30), (13.4, 0.12, 0.22), RDL, bevel=0.01)
    A.barrel_vault("hangar_vault", 13.6, 4.10, 3.15, IVL, segs=22, thickness=0.30,
                   a0=0.0, a1=PI, axis="X", center=(-0.60, 0, 0), steps=10)
    # transverse white/steel rib arches and panel seam lines
    for k in range(9):
        ux = -7.0 + k * 1.60
        segs = 16
        pts = [(ux, math.cos(PI * j / segs) * 4.12, 3.15 + math.sin(PI * j / segs) * 4.12)
               for j in range(segs + 1)]
        rc.pipe("vault_arch_%d" % k, pts, 0.075, SD, bevel_res=3)
        for j in (2, 5, 8, 11, 14):
            px, py, pz = pts[j]
            A.bolt_batch("arch_bolt_%d_%d" % (k, j), [(ux + 0.08, py, pz)], 0.030, 0.020, SL)
    for j in (3, 7, 11, 15):
        a = PI * j / 16
        rc.rod("vault_long_seam_%02d" % j,
               (-7.30, math.cos(a) * 4.13, 3.15 + math.sin(a) * 4.13),
               (6.10, math.cos(a) * 4.13, 3.15 + math.sin(a) * 4.13),
               0.025, IVD, vertices=6)
    # side wall paneling, buttresses, vent stacks
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        for k in range(7):
            ux = -6.50 + k * 1.95
            A.panel_box("side_panel_%s_%d" % (tag, k),
                        (ux, sy * 4.12, 2.45), (1.70, 0.14, 1.55),
                        IV if k % 2 else IVD, SD, bolts=3)
            rc.add_box("side_buttress_%s_%d" % (tag, k), (ux + 0.85, sy * 4.25, 1.95),
                       (0.24, 0.42, 2.60), SD, bevel=0.03)
        # tall exhaust vents along the flank
        for k in range(4):
            ux = -5.40 + k * 3.10
            rc.add_box("flank_vent_%s_%d" % (tag, k), (ux, sy * 4.35, 2.75),
                       (0.55, 0.40, 0.85), BLK, bevel=0.025)
            A.vent_louver("flank_louver_%s_%d" % (tag, k),
                          (ux, sy * 4.58, 2.75), (0.46, 0.08, 0.68), SD, slats=5)
        rc.pipe("flank_pipe_%s" % tag, [
            (-7.0, sy * 4.42, 0.90), (-3.0, sy * 4.42, 0.90),
            (1.0, sy * 4.42, 0.90), (5.4, sy * 4.42, 0.90),
        ], 0.08, SL)

    # front (+X) arched portal with red-white arch segments and amber interior
    rc.add_box("portal_frame", (6.45, 0, 2.75), (1.00, 8.60, 4.60), SD, bevel=0.08)
    rc.add_box("portal_void", (6.98, 0, 2.10), (0.20, 6.40, 3.20), BLK, bevel=0.03)
    rc.add_box("portal_glow", (6.86, 0, 1.55), (0.06, 5.60, 1.90), ORG, bevel=0.01)
    arch_pts = [(6.95, math.cos(PI * j / 18) * 3.95, 3.10 + math.sin(PI * j / 18) * 3.95)
                for j in range(19)]
    rc.pipe("portal_arch", arch_pts, 0.22, RD, bevel_res=4)
    for j in range(1, 18, 2):
        px, py, pz = arch_pts[j]
        rc.add_box("portal_arch_block_%02d" % j, (px + 0.03, py, pz),
                   (0.30, 0.52, 0.52), IVL if (j // 2) % 2 else RD,
                   bevel=0.03, rot=(r(90) - PI * j / 18, 0, 0))
    for sy in (-1, 1):
        rc.add_box("portal_jamb_%s" % ("P" if sy > 0 else "N"),
                   (7.00, sy * 3.95, 1.80), (0.42, 0.70, 3.40), RD, bevel=0.04)
        rc.add_box("portal_lamp_%s" % ("P" if sy > 0 else "N"),
                   (7.22, sy * 3.95, 3.30), (0.12, 0.30, 0.30), CY, bevel=0.015)
    # exit ramp with treads
    ramp = A.loft("exit_ramp", [
        [(7.00, -3.40, 0.56), (9.20, -3.40, 0.56), (9.20, 3.40, 0.56), (7.00, 3.40, 0.56)],
        [(7.00, -3.40, 0.62), (9.20, -3.40, 0.12), (9.20, 3.40, 0.12), (7.00, 3.40, 0.62)],
    ], CD, cap=True, smooth=False)
    for k in range(10):
        rc.add_box("ramp_tread_%d" % k, (7.20 + k * 0.20, 0, 0.60 - k * 0.048),
                   (0.07, 6.50, 0.03), SD if k % 2 else HAZ, bevel=0.005)

    # rear-left cylindrical control tower with red armored crescent and flag
    tx, ty = -7.60, -3.10
    rc.lathe("tower_base", [
        (0.0, 0.52), (1.85, 0.52), (1.95, 0.66), (1.85, 0.90),
        (1.55, 1.15), (1.42, 1.45), (0.0, 1.45),
    ], C, segments=32, loc=(tx, ty, 0))
    rc.add_torus("tower_red_ring", (tx, ty, 0.72), 1.90, 0.06, RD,
                 major_segments=32, minor_segments=8)
    A.ring_bolts("tower_base_bolts", (tx, ty), 1.70, 0.92, 20, SD, 0.034)
    rc.lathe("tower_shaft", [
        (0.0, 1.40), (1.34, 1.40), (1.28, 4.40), (1.20, 6.40),
        (1.30, 6.65), (1.22, 6.90), (0.0, 6.90),
    ], IVL, segments=32, loc=(tx, ty, 0))
    rc.add_cyl("tower_collar", (tx, ty, 6.55), 1.32, 0.18, GUN, vertices=32, bevel=0.015)
    for i in range(12):
        a = i * 2 * PI / 12
        rc.add_box("tower_flute_%02d" % i,
                   (tx + math.cos(a) * 1.30, ty + math.sin(a) * 1.30, 3.90),
                   (0.07, 0.12, 4.60), IVD, bevel=0.01, rot=(0, 0, a))
    # red armored crescent on tower front
    A.arc_buttress("tower_crescent", (tx, ty), 1.25, 1.72, 4.20, 6.65,
                   r(-55), r(55), RD, segs=12)
    A.bolt_batch("tower_crescent_bolts", [
        (tx + math.cos(a) * 1.74, ty + math.sin(a) * 1.74, 5.15)
        for a in [r(-40 + k * 10) for k in range(9)]
    ], 0.035, 0.022, SL)
    rc.add_cyl("tower_flagpole", (tx, ty, 8.30), 0.045, 2.90, BLK, vertices=10)
    flag = A.loft("tower_flag", [
        [(tx, ty, 9.55), (tx + 0.95, ty + 0.12, 9.38), (tx + 0.95, ty + 0.12, 8.85), (tx, ty, 9.00)],
        [(tx, ty, 9.55), (tx + 0.90, ty + 0.10, 9.36), (tx + 0.90, ty + 0.10, 8.87), (tx, ty, 9.00)],
    ], BLUE, cap=True, smooth=False)
    rc.add_sphere("flag_tip", (tx, ty, 9.78), 0.07, CY, segments=10, rings=6)
    A.vent_louver("tower_vent", (tx + 1.32, ty, 2.40), (0.12, 0.65, 0.50), SD, slats=5)
    rc.ladder("tower_ladder", (tx - 1.45, ty, 1.45), 5.20, 0.44, SD, rungs=14)

    rc.finish_asset("gaweap", out_root=OUT_ROOT)


BUILDERS = {
    "gaspysat": build_gaspysat,
    "gatech": build_gatech,
    "gawall": build_gawall,
    "gaweap": build_gaweap,
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1].lower() if "--only" in argv else None
    for key, fn in BUILDERS.items():
        if only is None or key == only:
            print("=== BUILD", key, "===")
            fn()


if __name__ == "__main__":
    main()
