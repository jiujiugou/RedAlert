"""Realistic P1 building batch A3 (GAWEAT, GAYARD, GTGCAN, NASAM).

Style anchor: tools/p1_bld_gapill.py + tools/realistic_common.py.
Run:
  "D:/Blender/blender.exe" --background --python D:/Code/RedAlert/ra2_assets/tools/p1_real_a3.py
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
# GAWEAT — Allied Weather Controller (3x3)
# ============================================================================
def build_gaweat():
    rc.reset_scene()
    M = A.mats(1900)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    BLUE, BLUED, CY, KHAKI, HAZ = M["BLUE"], M["BLUE_D"], M["CYAN"], M["KHAKI"], M["HAZ"]

    A.rocky_oct_pad("pad", 6.60, 0.26, CD, seed=901, segs=20, jitter=0.09)
    base = rc.lathe("base", [
        (0.0, 0.0), (5.45, 0.0), (5.62, 0.12), (5.62, 0.32),
        (5.42, 0.44), (5.05, 0.48), (4.85, 0.62), (4.40, 0.66), (0.0, 0.66),
    ], C, segments=48)
    rc.weathering_noise(base, amount=0.008, seed=910)
    rc.add_torus("base_red_ring", (0, 0, 0.30), 5.58, 0.075, RD,
                 major_segments=48, minor_segments=8)
    rc.add_cyl("deck_khaki", (0, 0, 0.68), 4.30, 0.06, KHAKI, vertices=40, bevel=0.01)
    A.ring_bolts("base_bolts", (0, 0), 5.22, 0.45, 40, SD, 0.04)

    # central pedestal with four red triangular projector fins
    rc.lathe("core_pedestal", [
        (0.0, 0.70), (1.95, 0.70), (2.08, 0.88), (1.78, 1.10),
        (1.32, 1.55), (1.12, 2.20), (1.05, 4.60), (1.18, 5.10),
        (1.12, 5.50), (0.0, 5.50),
    ], GUN, segments=36)
    for i in range(4):
        a = i * PI / 2.0
        ca, sa = math.cos(a), math.sin(a)
        tx, ty = -sa, ca
        rings = [
            [(ca * 1.10, sa * 1.10, 1.10), (ca * 3.50, sa * 3.50, 1.10),
             (ca * 3.50 + tx * 0.08, sa * 3.50 + ty * 0.08, 1.20), (ca * 1.10, sa * 1.10, 1.20)],
            [(ca * 1.10, sa * 1.10, 1.10), (ca * 2.40, sa * 2.40, 3.55),
             (ca * 2.40 + tx * 0.10, sa * 2.40 + ty * 0.10, 3.60), (ca * 1.10, sa * 1.10, 3.55)],
        ]
        A.loft("core_red_fin_%d" % i, rings, RD, cap=True, smooth=False)
        rc.add_box("core_fin_cap_%d" % i, (ca * 2.45, sa * 2.45, 3.58),
                   (0.35, 0.35, 0.10), RDL, bevel=0.015, rot=(0, 0, a))
    # glowing weather core at base
    rc.add_cone("core_glow", (0, 0, 1.85), 1.10, 0.25, 1.60, RD, vertices=8)
    rc.add_cyl("core_glow_ring", (0, 0, 1.18), 1.22, 0.14, HAZ, vertices=24, bevel=0.01)
    A.ring_bolts("core_bolts", (0, 0), 1.90, 0.90, 24, SL, 0.034)

    # great dark-blue weather sphere with white polar cap + meridian bands
    ORB_Z = 8.45
    ORB_R = 2.15
    orb = rc.add_sphere("weather_orb", (0, 0, ORB_Z), ORB_R, BLUED,
                        segments=40, rings=22)
    rc.weathering_noise(orb, amount=0.006, seed=911)
    # white polar cap as lathe shell above the sphere
    cap_prof = []
    for k in range(9):
        phi = r(52.0 * k / 8.0)
        cap_prof.append((max(0.0, math.sin(phi) * ORB_R * 1.015),
                         ORB_Z + math.cos(phi) * ORB_R * 1.015))
    cap_prof.append((ORB_R * math.sin(r(52)) * 0.985, ORB_Z + math.cos(r(52)) * ORB_R * 0.985))
    cap_prof.append((0.0, ORB_Z + ORB_R * 0.985))
    rc.lathe("orb_polar_cap", cap_prof, IVL, segments=40)
    # white meridian bands along the sphere
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        pts = []
        for k in range(15):
            t = -1.15 + 2.30 * k / 14
            phi = r(52) + t
            pts.append((math.cos(a) * math.sin(phi) * ORB_R * 1.018,
                        math.sin(a) * math.sin(phi) * ORB_R * 1.018,
                        ORB_Z + math.cos(phi) * ORB_R * 1.018))
        rc.pipe("orb_band_%d" % i, pts, 0.095, IVL, bevel_res=3)
    # white equatorial belt + cyan emitter ring
    rc.add_torus("orb_equator", (0, 0, ORB_Z), ORB_R * 1.015, 0.085, IVL,
                 major_segments=40, minor_segments=8)
    rc.add_torus("orb_emitter", (0, 0, ORB_Z - 0.42), ORB_R * 0.98, 0.055, CY,
                 major_segments=40, minor_segments=8)
    # white vertical spine rising from pedestal up the front of the orb
    rc.add_box("orb_front_spine", (ORB_R * 0.98, 0.0, 6.70), (0.36, 0.46, 3.30),
               IVL, bevel=0.05)
    rc.add_box("orb_front_stripe", (ORB_R * 1.13, 0.0, 6.70), (0.08, 0.20, 3.10),
               IV, bevel=0.015)
    A.bolt_batch("spine_bolts", [(ORB_R * 1.15, sy * 0.16, 5.60 + k * 0.45)
                                 for sy in (-1, 1) for k in range(6)], 0.028, 0.018, SD)

    # four surrounding arched coil-generator pods
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        px, py = ca * 3.85, sa * 3.85
        tag = "gen_%d" % i
        rc.lathe(tag + "_foot", [
            (0.0, 0.68), (1.32, 0.68), (1.40, 0.80), (1.38, 0.98),
            (1.20, 1.10), (0.98, 1.28), (0.0, 1.28),
        ], IVL, segments=32, loc=(px, py, 0))
        rc.add_torus(tag + "_red_ring", (px, py, 0.90), 1.37, 0.06, RD,
                     major_segments=32, minor_segments=8)
        A.ring_bolts(tag + "_foot_bolts", (px, py), 1.22, 1.10, 16, SD, 0.032)
        rc.lathe(tag + "_column", [
            (0.0, 1.25), (0.82, 1.25), (0.76, 2.60), (0.84, 2.80), (0.0, 2.80),
        ], GUN, segments=28, loc=(px, py, 0))
        # dark sphere inside white arched coil shell
        rc.add_sphere(tag + "_sphere", (px, py, 3.40), 0.86, BLUED, segments=24, rings=14)
        rc.add_torus(tag + "_sphere_band", (px, py, 3.40), 0.87, 0.055, IVL,
                     major_segments=24, minor_segments=8)
        # curved white arch over sphere (pipe sweep)
        arch_pts = [(px + math.cos(a) * math.cos(t) * 1.18,
                     py + math.sin(a) * math.cos(t) * 1.18,
                     2.85 + math.sin(t) * 1.55) for t in [PI * k / 12 for k in range(13)]]
        rc.pipe(tag + "_arch", arch_pts, 0.16, IVL, bevel_res=4)
        rc.pipe(tag + "_arch_stripe", [(x, y, z + 0.12) for x, y, z in arch_pts],
                0.045, RD, bevel_res=2)
        for k in (2, 4, 6, 8, 10):
            q = arch_pts[k]
            A.bolt_batch("%s_arch_bolt_%d" % (tag, k), [(q[0], q[1], q[2] + 0.19)], 0.032, 0.02, SD)
        A.vent_louver(tag + "_vent", (px + ca * 0.82, py + sa * 0.82, 1.95),
                      (0.10, 0.55, 0.45), SD, slats=5, rot=(0, 0, a))
        rc.pipe(tag + "_conduit", [
            (px - ca * 0.70, py - sa * 0.70, 1.45),
            (ca * 2.85, sa * 2.85, 1.35),
            (ca * 2.10, sa * 2.10, 1.15),
        ], 0.065, SL)

    rc.ladder("core_ladder", (-1.18, 0.0, 0.70), 4.50, 0.44, SD, rungs=13)
    A.hazard_strip("front_hazard", (5.10, -1.40, 0.48), (5.10, 1.40, 0.48), 0.24, segments=10)

    rc.finish_asset("gaweat", out_root=OUT_ROOT)


# ============================================================================
# GAYARD — Allied Shipyard (4x4)
# ============================================================================
def build_gayard():
    rc.reset_scene()
    M = A.mats(2000)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    BLUE, BLUED, CY, HAZ, ORG = M["BLUE"], M["BLUE_D"], M["CYAN"], M["HAZ"], M["ORANGE"]

    # drydock square concrete platform with recessed water channel
    A.rocky_oct_pad("pad_rock", 9.60, 0.20, CD, seed=1001, segs=20, jitter=0.05)
    A.chamfer_pad("dock_slab", 16.0, 15.4, 0.50, C, bevel=0.14, loc=(0, 0, 0.04), seed=1002)
    rc.add_box("dock_water", (1.60, 0.0, 0.53), (8.80, 11.40, 0.04), M["GLASS"], bevel=0.005)
    for sy in (-1, 1):
        rc.add_box("dock_kerb_%s" % ("P" if sy > 0 else "N"),
                   (1.60, sy * 5.85, 0.66), (9.20, 0.42, 0.26), IVD, bevel=0.03)
        A.hazard_strip("kerb_hazard_%s" % ("P" if sy > 0 else "N"),
                       (-2.80, sy * 5.85, 0.80), (6.00, sy * 5.85, 0.80), 0.24, segments=26)
    A.hazard_strip("front_hazard", (7.75, -6.80, 0.55), (7.75, 6.80, 0.55), 0.30, segments=34)

    # four red-capped drydock pylons
    pylon_pos = [(-3.40, -3.90), (2.90, -3.90), (-3.40, 3.90), (2.90, 3.90)]
    for i, (px, py) in enumerate(pylon_pos):
        tag = "pylon_%d" % i
        rc.lathe(tag + "_base", [
            (0.0, 0.52), (1.36, 0.52), (1.46, 0.64), (1.44, 0.86),
            (1.28, 1.00), (1.08, 1.22), (0.0, 1.22),
        ], IVL, segments=32, loc=(px, py, 0))
        rc.add_torus(tag + "_red_ring", (px, py, 0.76), 1.43, 0.06, RD,
                     major_segments=32, minor_segments=8)
        A.ring_bolts(tag + "_bolts", (px, py), 1.30, 1.00, 16, SD, 0.032)
        rc.lathe(tag + "_shaft", [
            (0.0, 1.18), (0.96, 1.18), (0.92, 3.10), (1.02, 3.25),
            (1.00, 3.52), (0.86, 3.62), (0.0, 3.62),
        ], GUN, segments=28, loc=(px, py, 0))
        rc.add_cyl(tag + "_red_cap", (px, py, 3.62), 1.08, 0.22, RD, vertices=28, bevel=0.02)
        rc.lathe(tag + "_dome", [
            (0.0, 3.72), (0.86, 3.72), (0.82, 3.90), (0.66, 4.08),
            (0.38, 4.20), (0.0, 4.24),
        ], BLUE if i % 2 == 0 else IVL, segments=28, loc=(px, py, 0))
        rc.add_torus(tag + "_dome_ring", (px, py, 3.75), 0.90, 0.045, SL,
                     major_segments=28, minor_segments=8)
        for k in range(8):
            aa = k * 2 * PI / 8
            rc.add_box("%s_rib_%d" % (tag, k),
                       (px + math.cos(aa) * 0.96, py + math.sin(aa) * 0.96, 2.15),
                       (0.06, 0.10, 1.80), SD, bevel=0.008, rot=(0, 0, aa))
        A.vent_louver(tag + "_vent", (px + 0.96, py, 1.80), (0.10, 0.50, 0.42), SD, slats=4)

    # massive rear curved gantry arch (swept along YZ arc)
    gx, gy = -4.80, 0.0
    rc.lathe("gantry_tower", [
        (0.0, 0.52), (1.85, 0.52), (1.95, 0.70), (1.82, 0.95),
        (1.45, 1.40), (1.40, 5.40), (1.58, 5.70), (1.50, 6.00), (0.0, 6.00),
    ], C, segments=32, loc=(gx, gy, 0))
    rc.add_torus("gantry_red_ring", (gx, gy, 0.78), 1.90, 0.07, RD,
                 major_segments=32, minor_segments=8)
    A.ring_bolts("gantry_bolts", (gx, gy), 1.72, 0.96, 22, SD, 0.036)
    # curved red armored crane arch rising to z=11.5
    arch_pts = []
    for k in range(17):
        t = k / 16.0
        ang = PI * (0.12 + 0.76 * t)
        arch_pts.append((gx + 0.30, math.cos(ang) * 3.20, 5.40 + math.sin(ang) * 6.10))
    rc.pipe("gantry_arch_core", arch_pts, 0.46, GUN, bevel_res=5)
    rc.pipe("gantry_arch_armor", [(x + 0.16, y, z) for x, y, z in arch_pts], 0.30, RD, bevel_res=4)
    for k in range(1, 16, 2):
        q = arch_pts[k]
        rc.add_box("gantry_arch_rib_%02d" % k, (q[0] + 0.36, q[1], q[2]),
                   (0.72, 0.16, 0.92), RDL if k % 4 == 1 else SD, bevel=0.025)
    # crown housing and blue/white dome on top
    crown = arch_pts[8]
    rc.add_box("gantry_crown", (crown[0], crown[1], crown[2] + 0.25),
               (1.40, 1.80, 1.30), GUN, bevel=0.08)
    rc.add_sphere("gantry_dome", (crown[0], crown[1], crown[2] + 0.95), 0.62,
                  IVL, segments=20, rings=12)
    rc.add_torus("gantry_dome_trim", (crown[0], crown[1], crown[2] + 0.55), 0.72, 0.05,
                 RD, major_segments=20, minor_segments=8)

    # yellow lattice boom extending +X from the crown
    boom_z = 10.60
    boom_y = 0.35
    x0, x1 = gx + 0.60, 6.60
    for sy in (-1, 1):
        for sz in (-1, 1):
            rc.rod("boom_chord_%s_%s" % ("P" if sy > 0 else "N", "U" if sz > 0 else "D"),
                   (x0, boom_y + sy * 0.28, boom_z + sz * 0.28),
                   (x1, boom_y + sy * 0.12, boom_z - 0.55 + sz * 0.12),
                   0.055, HAZ, vertices=8)
    for k in range(12):
        t0, t1 = k / 12.0, (k + 1) / 12.0
        xa, xb = x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1
        za, zb = boom_z - 0.55 * t0, boom_z - 0.55 * t1
        wa, wb = 0.28 - 0.16 * t0, 0.28 - 0.16 * t1
        for sy in (-1, 1):
            rc.rod("boom_v_%d_%s" % (k, "P" if sy > 0 else "N"),
                   (xa, boom_y + sy * wa, za - 0.22),
                   (xa, boom_y + sy * wa, za + 0.22), 0.032, HAZ, vertices=6)
            rc.rod("boom_diag_%d_%s" % (k, "P" if sy > 0 else "N"),
                   (xa, boom_y + sy * wa, za + 0.22 * (1 if k % 2 else -1)),
                   (xb, boom_y + sy * wb, zb - 0.22 * (1 if k % 2 else -1)),
                   0.028, HAZ, vertices=6)
        rc.rod("boom_cross_%d" % k, (xa, boom_y - wa, za + 0.22),
               (xa, boom_y + wa, za + 0.22), 0.028, HAZ, vertices=6)
    # hanging cable and yellow hook block
    rc.rod("hoist_cable", (x1, boom_y, boom_z - 0.55), (x1, boom_y, 6.20), 0.03, BLK, vertices=8)
    rc.add_box("hook_block", (x1, boom_y, 6.05), (0.42, 0.36, 0.55), HAZ, bevel=0.03)
    rc.add_torus("hoist_hook", (x1, boom_y, 5.55), 0.22, 0.055, RD,
                 rot=(0, r(90), 0), major_segments=18, minor_segments=8)
    rc.rod("hoist_hook_tip", (x1, boom_y, 5.55), (x1 + 0.24, boom_y, 5.22), 0.045, RD, vertices=8)

    # control cabin, bollards and ladders
    A.panel_box("yard_cabin", (-6.90, -4.20, 1.45), (1.60, 1.70, 1.75), IV, SD, bolts=4)
    A.vent_louver("cabin_vent", (-6.07, -4.20, 1.45), (0.08, 1.10, 0.85), SD, slats=6)
    rc.add_sphere("cabin_beacon", (-6.90, -4.20, 2.42), 0.12, ORG, segments=10, rings=6)
    for px, py in ((6.80, -5.20), (6.80, 5.20), (-6.80, 5.20)):
        rc.add_cyl("bollard_%d_%d" % (int(px), int(py)), (px, py, 0.88),
                   0.18, 0.55, RD, vertices=12, bevel=0.02)
        rc.add_torus("bollard_cap_%d_%d" % (int(px), int(py)), (px, py, 1.15),
                     0.20, 0.04, SL, major_segments=12, minor_segments=6)
    rc.ladder("gantry_ladder", (gx - 1.55, 0.0, 0.55), 5.10, 0.46, SD, rungs=14)

    rc.finish_asset("gayard", out_root=OUT_ROOT)


# ============================================================================
# GTGCAN — Allied Grand Cannon (2x2)
# ============================================================================
def build_gtgc():
    rc.reset_scene()
    M = A.mats(2100)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    BLUE, BLUED, CY, HAZ = M["BLUE"], M["BLUE_D"], M["CYAN"], M["HAZ"]

    A.rocky_oct_pad("pad", 4.10, 0.20, CD, seed=1101, segs=16, jitter=0.10)
    # cross-shaped armored white concrete base wings
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        tx, ty = -sa, ca
        rings = []
        for rad, hw, z1 in ((0.90, 0.85, 0.55), (1.95, 0.78, 0.40), (3.25, 0.42, 0.18)):
            cx, cy = ca * rad, sa * rad
            rings.append([
                (cx - tx * hw, cy - ty * hw, 0.0),
                (cx + tx * hw, cy + ty * hw, 0.0),
                (cx + tx * hw * 0.82, cy + ty * hw * 0.82, z1),
                (cx - tx * hw * 0.82, cy - ty * hw * 0.82, z1),
            ])
        A.loft("base_wing_%d" % i, rings, IVL if i % 2 == 0 else IV, cap=True, smooth=False)
        rc.add_box("wing_plate_%d" % i, (ca * 2.25, sa * 2.25, 0.42),
                   (1.30, 0.92, 0.06), SD, bevel=0.01, rot=(0, 0, a))
        A.bolt_batch("wing_bolts_%d" % i, [
            (ca * 2.25 + tx * sx * 0.32, sa * 2.25 + ty * sx * 0.32, 0.46)
            for sx in (-1, 1)
        ], 0.032, 0.02, SL)
        rc.add_box("wing_trim_%d" % i, (ca * 3.00, sa * 3.00, 0.22),
                   (0.14, 0.66, 0.08), RD if i % 2 == 0 else SD, bevel=0.01, rot=(0, 0, a))

    # blue circular turret platform with red trim
    rc.lathe("turret_deck", [
        (0.0, 0.0), (2.62, 0.0), (2.76, 0.12), (2.76, 0.28),
        (2.60, 0.40), (2.30, 0.44), (2.10, 0.55), (0.0, 0.55),
    ], BLUE, segments=40)
    rc.add_torus("deck_red_ring", (0, 0, 0.22), 2.73, 0.065, RD,
                 major_segments=40, minor_segments=8)
    A.ring_bolts("deck_bolts", (0, 0), 2.48, 0.41, 28, SD, 0.035)
    rc.add_cyl("turret_ring", (0, 0, 0.72), 1.88, 0.34, GUN, vertices=36, bevel=0.02)
    A.ring_bolts("turret_ring_bolts", (0, 0), 1.80, 0.90, 24, SL, 0.028)

    # sloped armored gun house (lofted wedge with blue panels and red stripe)
    rings = []
    for x, hw, z0, z1 in ((-1.55, 1.25, 0.90, 2.40), (-0.30, 1.48, 0.90, 2.70),
                          (0.95, 1.32, 0.90, 2.30), (1.65, 0.92, 0.90, 1.75)):
        rings.append([
            (x, -hw, z0), (x, hw, z0),
            (x, hw * 0.80, z1), (x, -hw * 0.80, z1),
        ])
    A.loft("gun_house", rings, BLUED, cap=True, smooth=False)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_box("house_plate_%s" % tag, (0.05, sy * 1.42, 1.75),
                   (2.10, 0.10, 1.05), BLUE, bevel=0.025)
        rc.add_box("house_red_stripe_%s" % tag, (0.05, sy * 1.49, 1.30),
                   (2.00, 0.06, 0.14), RD, bevel=0.01)
        A.bolt_batch("house_bolts_%s" % tag, [
            (-0.80 + k * 0.65, sy * 1.50, 2.18) for k in range(4)
        ], 0.032, 0.02, SL)
        A.vent_louver("house_vent_%s" % tag, (-1.25, sy * 1.35, 1.65),
                      (0.48, 0.08, 0.55), SD, slats=5)
    # rear access hatch and sighting optics
    A.panel_box("rear_hatch", (-1.62, 0.0, 1.55), (0.12, 1.10, 1.05), IVD, SD, bolts=4)
    rc.add_box("optic_housing", (0.85, 0.62, 2.30), (0.52, 0.34, 0.32), BLK, bevel=0.02)
    rc.add_sphere("optic_lens", (1.12, 0.62, 2.30), 0.11, CY, segments=12, rings=7)

    # long stepped heavy cannon barrel along +X
    barrel = rc.lathe("main_barrel", [
        (0.0, 1.40), (0.42, 1.40), (0.46, 1.65), (0.38, 1.85),
        (0.34, 2.45), (0.36, 2.65), (0.30, 2.85), (0.28, 4.65),
        (0.34, 4.80), (0.34, 5.10), (0.26, 5.22), (0.22, 5.22),
        (0.22, 3.60), (0.0, 3.60),
    ], GUN, segments=28, rot=(0, r(90), 0), loc=(0, 0, 1.85))
    rc.weathering_noise(barrel, amount=0.004, seed=1110)
    rc.add_cyl("barrel_red_band", (2.95, 0, 1.85), 0.325, 0.34, RD,
               axis="X", vertices=28, bevel=0.01)
    rc.add_cyl("barrel_blue_band", (3.95, 0, 1.85), 0.295, 0.22, BLUE,
               axis="X", vertices=28, bevel=0.01)
    rc.add_torus("muzzle_ring", (5.13, 0, 1.85), 0.32, 0.055, SD,
                 rot=(0, r(90), 0), major_segments=28, minor_segments=8)
    rc.add_cyl("muzzle_bore", (5.14, 0, 1.85), 0.21, 0.30, BLK,
               axis="X", vertices=24, bevel=0.005)
    for sy in (-1, 1):
        rc.add_cyl("recoil_cyl_%s" % ("P" if sy > 0 else "N"),
                   (2.20, sy * 0.44, 1.85), 0.11, 2.00, SL,
                   axis="X", vertices=16, bevel=0.012)
        rc.pipe("hydraulic_%s" % ("P" if sy > 0 else "N"), [
            (1.40, sy * 0.65, 1.25), (2.10, sy * 0.62, 1.45),
            (2.90, sy * 0.48, 1.70),
        ], 0.045, SD)
    A.hazard_strip("front_hazard", (2.35, -2.20, 0.46), (2.35, 2.20, 0.46), 0.22, segments=12)
    A.vent_louver("rear_vent", (-2.15, 0.0, 1.10), (0.12, 0.85, 0.42), SD, slats=5)

    # note: per-asset id is gtgcan
    rc.finish_asset("gtgcan", out_root=OUT_ROOT)


# ============================================================================
# NASAM — Allied Patriot Missile (1x1)
# ============================================================================
def build_nasam():
    rc.reset_scene()
    M = A.mats(2200)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    BLUE, BLUED, CY, HAZ = M["BLUE"], M["BLUE_D"], M["CYAN"], M["HAZ"]

    A.rocky_oct_pad("pad", 2.05, 0.16, CD, seed=1201, segs=14, jitter=0.08)
    rc.lathe("base", [
        (0.0, 0.0), (1.76, 0.0), (1.88, 0.10), (1.88, 0.26),
        (1.76, 0.36), (1.52, 0.40), (1.38, 0.50), (0.0, 0.50),
    ], IVL, segments=32)
    rc.add_torus("base_red_ring", (0, 0, 0.24), 1.85, 0.075, RD,
                 major_segments=32, minor_segments=8)
    A.ring_bolts("base_bolts", (0, 0), 1.66, 0.37, 24, SD, 0.032)
    # four small angular anchor lugs
    for i in range(4):
        a = i * PI / 2.0
        rc.add_box("anchor_%d" % i, (math.cos(a) * 1.78, math.sin(a) * 1.78, 0.26),
                   (0.55, 0.48, 0.28), IVD, bevel=0.04, rot=(0, 0, a))
        A.bolt_batch("anchor_bolts_%d" % i, [
            (math.cos(a) * 1.78 + math.cos(a) * 0.14,
             math.sin(a) * 1.78 + math.sin(a) * 0.14, 0.41)
        ], 0.038, 0.022, SD)

    # rotating turret pedestal
    rc.lathe("turret_base", [
        (0.0, 0.48), (1.18, 0.48), (1.24, 0.62), (1.12, 0.82),
        (0.96, 0.96), (0.94, 1.22), (0.0, 1.22),
    ], GUN, segments=28)
    A.ring_bolts("turret_bolts", (0, 0), 1.12, 0.83, 20, SL, 0.028)
    rc.add_cyl("turret_trunnion", (0.0, 0.0, 1.35), 0.32, 1.55,
               SD, axis="Y", vertices=20, bevel=0.02)

    # angled 4-cell launcher box (tilted 42 deg toward +X)
    tilt = r(42)
    origin = Vector((-0.15, 0.0, 1.38))
    ax = Vector((math.cos(tilt), 0.0, math.sin(tilt)))
    up = Vector((-math.sin(tilt), 0.0, math.cos(tilt)))
    side = Vector((0.0, 1.0, 0.0))
    rings = []
    for d, hw, hh in ((-0.80, 0.82, 0.60), (0.80, 0.88, 0.66), (1.55, 0.82, 0.60)):
        c = origin + ax * d
        rings.append([
            tuple(c - side * hw - up * hh), tuple(c + side * hw - up * hh),
            tuple(c + side * hw + up * hh), tuple(c - side * hw + up * hh),
        ])
    A.loft("launcher_box", rings, BLUED, cap=True, smooth=False)
    # red armor stripe across box and white edge ribs
    c_str = origin + ax * 0.35 + up * 0.68
    rc.add_box("launcher_red_stripe", tuple(c_str), (0.36, 1.76, 0.10),
               RD, bevel=0.015, rot=(0, -tilt, 0))
    for sy in (-1, 1):
        c_rib = origin + ax * 0.38 + side * (sy * 0.88)
        rc.add_box("launcher_rib_%s" % ("P" if sy > 0 else "N"),
                   tuple(c_rib), (2.10, 0.10, 1.34), BLUE, bevel=0.025,
                   rot=(0, -tilt, 0))
        A.bolt_batch("launcher_bolts_%s" % ("P" if sy > 0 else "N"), [
            tuple(c_rib + ax * dx + up * dz + side * (sy * 0.07))
            for dx in (-0.60, 0.0, 0.60) for dz in (-0.42, 0.42)
        ], 0.028, 0.018, SL)
    # four missile tubes and visible white/blue missile noses
    for sy in (-1, 1):
        for sz in (-1, 1):
            c = origin + ax * 1.15 + side * (sy * 0.42) + up * (sz * 0.30)
            rc.add_cyl("tube_%s_%s" % ("P" if sy > 0 else "N", "U" if sz > 0 else "D"),
                       tuple(c), 0.24, 0.90, SD, rot=(0, r(90) - tilt, 0),
                       vertices=18, bevel=0.012)
            rc.add_torus("tube_rim_%s_%s" % ("P" if sy > 0 else "N", "U" if sz > 0 else "D"),
                         tuple(c + ax * 0.46), 0.24, 0.035, SL,
                         rot=(0, r(90) - tilt, 0), major_segments=18, minor_segments=6)
            rc.add_cone("missile_nose_%s_%s" % ("P" if sy > 0 else "N", "U" if sz > 0 else "D"),
                        tuple(c + ax * 0.56), 0.19, 0.02, 0.42, IVL,
                        rot=(0, r(90) - tilt, 0), vertices=16)
            rc.add_cyl("missile_band_%s_%s" % ("P" if sy > 0 else "N", "U" if sz > 0 else "D"),
                       tuple(c + ax * 0.36), 0.20, 0.08, RD,
                       rot=(0, r(90) - tilt, 0), vertices=16, bevel=0.005)
    # rear blast plate, elevating hydraulic rams, sensor pod
    c_back = origin - ax * 0.85
    rc.add_box("launcher_back", tuple(c_back), (0.16, 1.72, 1.26),
               SD, bevel=0.025, rot=(0, -tilt, 0))
    for sy in (-1, 1):
        rc.rod("elev_ram_%s" % ("P" if sy > 0 else "N"),
               (-0.55, sy * 0.62, 0.85),
               tuple(origin + ax * 0.25 + side * (sy * 0.62) - up * 0.60),
               0.07, SL, vertices=10)
    A.panel_box("radar_pod", (-1.05, 0.65, 0.95), (0.58, 0.48, 0.62), IV, SD, bolts=2)
    rc.add_sphere("radar_optic", (-0.74, 0.65, 1.00), 0.11, CY, segments=10, rings=6)
    A.vent_louver("base_vent", (0.0, -1.15, 0.85), (0.45, 0.10, 0.35), SD, slats=4)
    A.hazard_strip("front_hazard", (1.65, -0.70, 0.40), (1.65, 0.70, 0.40), 0.16, segments=6)

    # extra riveting, gear teeth and missile fin detail (realistic armament finish)
    A.ring_bolts("base_perimeter_rivets", (0, 0), 1.80, 0.16, 48, SD, 0.026)
    A.ring_bolts("turret_gear_bolts", (0, 0), 1.02, 1.18, 28, SL, 0.024)
    for k in range(24):
        a = k * 2 * PI / 24
        rc.add_box("turret_gear_%02d" % k, (math.cos(a) * 1.06, math.sin(a) * 1.06, 0.78),
                   (0.10, 0.12, 0.16), SD, bevel=0.008, rot=(0, 0, a))
    # bolted seam rows on launcher side plates
    for sy in (-1, 1):
        c_rib = origin + ax * 0.38 + side * (sy * 0.94)
        A.bolt_batch("launcher_rivets_%s" % ("P" if sy > 0 else "N"), [
            tuple(c_rib + ax * dx + up * dz + side * (sy * 0.04))
            for dx in (-0.80, -0.40, 0.0, 0.40, 0.80) for dz in (-0.46, -0.18, 0.18, 0.46)
        ], 0.022, 0.015, SL)
    # four small stabilizer fins on each missile nose
    for sy in (-1, 1):
        for sz in (-1, 1):
            c = origin + ax * 1.52 + side * (sy * 0.42) + up * (sz * 0.30)
            for k in range(4):
                fa = k * PI / 2.0
                off = side * math.cos(fa) * 0.17 + up * math.sin(fa) * 0.17
                rc.add_box("fin_%s_%s_%d" % ("P" if sy > 0 else "N", "U" if sz > 0 else "D", k),
                           tuple(c + off), (0.20, 0.03, 0.12), RD, bevel=0.005,
                           rot=(0, -tilt, fa))
    # rear power Unit and cable conduit
    rc.add_box("power_unit", (-1.05, -0.70, 0.86), (0.55, 0.62, 0.55), IVD, bevel=0.03)
    A.bolt_batch("power_bolts", [
        (-0.75, -0.70 + sy * 0.22, 0.86 + sz * 0.20) for sy in (-1, 1) for sz in (-1, 1)
    ], 0.024, 0.016, SD)
    rc.pipe("turret_cable", [
        (-0.85, -0.70, 1.10), (-0.65, -0.85, 1.35),
        tuple(origin - ax * 0.70 + side * (-0.62)),
    ], 0.038, BLK, bevel_res=2)
    for i in range(4):
        a = i * PI / 2.0
        rc.pipe("anchor_pipe_%d" % i, [
            (math.cos(a) * 1.55, math.sin(a) * 1.55, 0.38),
            (math.cos(a) * 1.78, math.sin(a) * 1.78, 0.55),
        ], 0.04, SL, bevel_res=2)

    rc.finish_asset("nasam", out_root=OUT_ROOT)


BUILDERS = {
    "gaweat": build_gaweat,
    "gayard": build_gayard,
    "gtgcan": build_gtgc,
    "nasam": build_nasam,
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
