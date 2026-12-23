"""Realistic P1 Soviet/Yuri building batch A4 (NABNKR, NACLON, NACNST, NADEPT).

Style anchor: tools/p1_bld_gapill.py + tools/realistic_common.py.
Run:
  "D:/Blender/blender.exe" --background --python D:/Code/RedAlert/ra2_assets/tools/p1_real_a4.py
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
# NABNKR — Soviet Battle Bunker (2x2)
# ============================================================================
def build_nabnkr():
    rc.reset_scene()
    M = A.mats(2300)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["GUN"], M["BLACK"]
    OLIVE, KHAKI, RUST, HAZ = M["OLIVE"], M["KHAKI"], M["RUST"], M["HAZ"]

    A.rocky_oct_pad("pad", 4.60, 0.22, CD, seed=1301, segs=16, jitter=0.09)
    plinth = rc.lathe("plinth", [
        (0.0, 0.0), (3.85, 0.0), (4.02, 0.12), (4.02, 0.34),
        (3.82, 0.46), (3.55, 0.50), (3.40, 0.62), (0.0, 0.62),
    ], C, segments=8, rot=(0, 0, r(22.5)))
    rc.weathering_noise(plinth, amount=0.008, seed=1310)
    rc.add_torus("plinth_red_ring", (0, 0, 0.32), 3.98, 0.065, RD,
                 major_segments=8, minor_segments=8, rot=(0, 0, r(22.5)))
    A.ring_bolts("plinth_bolts", (0, 0), 3.70, 0.47, 24, SD, 0.036, phase=r(22.5))

    # sloped octagonal concrete bunker walls
    wall = rc.lathe("bunker_wall", [
        (0.0, 0.60), (3.42, 0.60), (3.38, 1.05), (3.20, 1.55),
        (3.02, 2.10), (2.92, 2.55), (2.86, 2.72), (0.0, 2.72),
    ], IV, segments=8, rot=(0, 0, r(22.5)))
    rc.weathering_noise(wall, amount=0.009, seed=1311)
    # dark firing-slit band + red armored belt
    rc.add_cyl("slit_band", (0, 0, 1.72), 3.16, 0.40, BLK, vertices=8, bevel=0.01,
               rot=(0, 0, r(22.5)))
    rc.add_cyl("red_belt", (0, 0, 2.42), 2.98, 0.30, RD, vertices=8, bevel=0.025,
               rot=(0, 0, r(22.5)))
    rc.add_torus("red_belt_lip", (0, 0, 2.57), 2.98, 0.045, RDL,
                 major_segments=8, minor_segments=8, rot=(0, 0, r(22.5)))
    # eight embrasures with shutters and gun barrels
    for i in range(8):
        a = i * PI / 4.0 + r(22.5)
        ca, sa = math.cos(a), math.sin(a)
        tag = "embr_%d" % i
        rc.add_box(tag + "_frame", (ca * 3.02, sa * 3.02, 1.72),
                   (0.22, 0.86, 0.44), SD, bevel=0.025, rot=(0, 0, a))
        rc.add_box(tag + "_slit", (ca * 3.15, sa * 3.15, 1.72),
                   (0.06, 0.66, 0.16), BLK, bevel=0.005, rot=(0, 0, a))
        rc.add_box(tag + "_shutter", (ca * 3.12, sa * 3.12, 1.96),
                   (0.08, 0.84, 0.10), GUN, bevel=0.01, rot=(0, 0, a))
        if i % 2 == 0:
            rc.add_cyl(tag + "_gun", (ca * 3.38, sa * 3.38, 1.72), 0.055, 0.52,
                       GUN, rot=(0, r(90), a), vertices=12, bevel=0.006)
            rc.add_cyl(tag + "_muzzle", (ca * 3.64, sa * 3.64, 1.72), 0.075, 0.08,
                       SL, rot=(0, r(90), a), vertices=12, bevel=0.008)
        A.bolt_batch(tag + "_bolts", [
            (ca * 3.15 + ca * 0.01 - sa * dy, sa * 3.15 + sa * 0.01 + ca * dy, 1.90)
            for dy in (-0.34, 0.34)
        ], 0.028, 0.018, SL)
    # vertical armor ribs on the sloped wall
    for i in range(8):
        a = i * PI / 4.0
        rc.add_box("wall_rib_%d" % i, (math.cos(a) * 3.18, math.sin(a) * 3.18, 1.60),
                   (0.22, 0.28, 1.75), IVD, bevel=0.03, rot=(0, 0, a))

    # upper octagonal armored cupola with dome and hatch
    cupola = rc.lathe("cupola", [
        (0.0, 2.70), (2.88, 2.70), (2.92, 2.90), (2.72, 3.15),
        (2.52, 3.55), (2.35, 3.78), (2.10, 3.88), (0.0, 3.88),
    ], IVL, segments=8, rot=(0, 0, r(22.5)))
    rc.weathering_noise(cupola, amount=0.007, seed=1312)
    rc.add_cyl("cupola_ring", (0, 0, 3.86), 2.14, 0.12, SD, vertices=8, bevel=0.015,
               rot=(0, 0, r(22.5)))
    A.ring_bolts("cupola_bolts", (0, 0), 2.32, 3.75, 16, SD, 0.032, phase=r(22.5))
    # faceted dome roof with central hatch
    dome_prof = []
    for k in range(8):
        phi = r(80.0 - 80.0 * k / 7.0)
        dome_prof.append((max(0.0, math.sin(phi) * 2.08), 3.88 + math.cos(phi) * 0.72))
    rc.lathe("cupola_dome", dome_prof, IVL, segments=8, rot=(0, 0, r(22.5)))
    rc.add_cyl("roof_hatch_rim", (0, 0, 4.54), 0.68, 0.12, RDD, vertices=8, bevel=0.015,
               rot=(0, 0, r(22.5)))
    rc.add_cyl("roof_hatch", (0, 0, 4.62), 0.56, 0.08, RD, vertices=8, bevel=0.02,
               rot=(0, 0, r(22.5)))
    A.ring_bolts("hatch_bolts", (0, 0), 0.48, 4.67, 8, SL, 0.028)
    rc.add_cyl("periscope", (0.55, 0.20, 4.70), 0.07, 0.55, SD, vertices=10, bevel=0.008)
    rc.add_sphere("periscope_lens", (0.55, 0.20, 4.98), 0.08, M["CYAN"], segments=10, rings=6)

    # red corner bunker blocks, vents and access ladder
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        px, py = math.cos(a) * 3.55, math.sin(a) * 3.55
        rc.add_box("red_block_%d" % i, (px, py, 0.66), (0.85, 0.85, 0.58),
                   RD, bevel=0.05, rot=(0, 0, a))
        rc.add_box("red_block_cap_%d" % i, (px, py, 0.98), (0.72, 0.72, 0.07),
                   RDL, bevel=0.012, rot=(0, 0, a))
        A.bolt_batch("red_block_bolts_%d" % i, [
            (px + dx, py + dy, 1.02) for dx in (-0.24, 0.24) for dy in (-0.24, 0.24)
        ], 0.028, 0.018, SD)
    for sy in (-1, 1):
        A.vent_louver("bunker_vent_%s" % ("P" if sy > 0 else "N"),
                      (-2.30, sy * 1.30, 3.25), (0.55, 0.65, 0.38), SD, slats=5)
    rc.ladder("bunker_ladder", (-2.95, 0.0, 0.60), 2.40, 0.44, SD, rungs=7)
    A.hazard_strip("front_hazard", (3.65, -1.20, 0.48), (3.65, 1.20, 0.48), 0.22, segments=9)

    rc.finish_asset("nabnkr", out_root=OUT_ROOT)


# ============================================================================
# NACLON — Yuri Cloning Vats (2x2)
# ============================================================================
def build_naclon():
    rc.reset_scene()
    M = A.mats(2400)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["GUN"], M["BLACK"]
    OLIVE, OLIVED, KHAKI, RUST = M["OLIVE"], M["OLIVE_D"], M["KHAKI"], M["RUST"]
    ORG, HAZ, CY, GOLD = M["ORANGE"], M["HAZ"], M["CYAN"], M["GOLD"]

    A.rocky_oct_pad("pad", 4.40, 0.22, CD, seed=1401, segs=16, jitter=0.10)
    rc.lathe("base", [
        (0.0, 0.0), (3.55, 0.0), (3.72, 0.12), (3.72, 0.32),
        (3.52, 0.44), (3.10, 0.48), (2.90, 0.62), (0.0, 0.62),
    ], C, segments=8, rot=(0, 0, r(22.5)))
    rc.add_torus("base_red_ring", (0, 0, 0.30), 3.68, 0.06, RD,
                 major_segments=8, minor_segments=8, rot=(0, 0, r(22.5)))
    A.ring_bolts("base_bolts", (0, 0), 3.42, 0.45, 24, SD, 0.034, phase=r(22.5))

    # central glowing amber cloning vat with steel cage ribs
    vat = rc.lathe("vat_tank", [
        (0.0, 0.60), (1.50, 0.60), (1.58, 0.78), (1.42, 0.98),
        (1.32, 1.40), (1.32, 5.95), (1.45, 6.15), (1.40, 6.38), (0.0, 6.38),
    ], ORG, segments=36)
    rc.add_cyl("vat_core", (0, 0, 3.70), 1.18, 4.40, GOLD, vertices=32, bevel=0.02)
    for zz in (1.30, 2.50, 3.70, 4.90, 6.05):
        rc.add_torus("vat_band_%d" % int(zz * 10), (0, 0, zz), 1.37, 0.055,
                     HAZ if zz > 5 else SD, major_segments=36, minor_segments=8)
    for i in range(12):
        a = i * 2 * PI / 12
        rc.add_box("vat_cage_%02d" % i, (math.cos(a) * 1.40, math.sin(a) * 1.40, 3.70),
                   (0.10, 0.12, 4.90), GUN, bevel=0.015, rot=(0, 0, a))
        A.bolt_batch("vat_cage_bolts_%02d" % i, [
            (math.cos(a) * 1.47, math.sin(a) * 1.47, zz) for zz in (1.60, 3.70, 5.80)
        ], 0.026, 0.018, SL)
    # white frost cap over vat
    rc.lathe("vat_cap", [
        (0.0, 6.34), (1.52, 6.34), (1.60, 6.52), (1.48, 6.78),
        (1.10, 6.96), (0.0, 7.00),
    ], IVL, segments=32)

    # four tall gothic-industrial corner pillars with white frost ledges
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        px, py = math.cos(a) * 2.55, math.sin(a) * 2.55
        tag = "pillar_%d" % i
        rc.lathe(tag + "_foot", [
            (0.0, 0.58), (0.78, 0.58), (0.86, 0.74), (0.76, 1.00),
            (0.62, 1.30), (0.0, 1.30),
        ], IVL, segments=8, loc=(px, py, 0), rot=(0, 0, a))
        rc.lathe(tag + "_shaft", [
            (0.0, 1.25), (0.56, 1.25), (0.54, 4.20), (0.48, 7.20),
            (0.58, 7.50), (0.62, 8.20), (0.50, 8.45), (0.0, 8.45),
        ], OLIVED, segments=8, loc=(px, py, 0), rot=(0, 0, a))
        for zz in (2.60, 5.00, 7.35):
            rc.add_cyl(tag + "_frost_%d" % int(zz * 10), (px, py, zz), 0.64, 0.14,
                       IVL, vertices=8, bevel=0.02, rot=(0, 0, a))
            A.ring_bolts(tag + "_bolt_%d" % int(zz * 10), (px, py), 0.55, zz + 0.08,
                         8, SD, 0.024, phase=a)
        # red diagonal bracing and conduit
        rc.rod(tag + "_brace", (px - math.cos(a) * 0.50, py - math.sin(a) * 0.50, 2.20),
               (px - math.cos(a) * 0.10, py - math.sin(a) * 0.10, 5.60), 0.075, RDD, vertices=8)
        rc.pipe(tag + "_drip_pipe", [
            (px + math.cos(a) * 0.58, py + math.sin(a) * 0.58, 7.90),
            (px + math.cos(a) * 0.72, py + math.sin(a) * 0.72, 5.40),
            (px + math.cos(a) * 0.66, py + math.sin(a) * 0.66, 2.10),
            (px + math.cos(a) * 0.76, py + math.sin(a) * 0.76, 1.00),
        ], 0.055, IVL)
    # arched cross beams joining pillar tops
    for i in range(4):
        a0 = i * PI / 2.0 + r(45)
        a1 = (i + 1) * PI / 2.0 + r(45)
        p0 = Vector((math.cos(a0) * 2.55, math.sin(a0) * 2.55, 8.10))
        p1 = Vector((math.cos(a1) * 2.55, math.sin(a1) * 2.55, 8.10))
        mid = (p0 + p1) * 0.5 + Vector((0, 0, 0.70))
        rc.pipe("arch_beam_%d" % i, [tuple(p0), tuple(mid), tuple(p1)], 0.15, GUN, bevel_res=3)
        rc.pipe("arch_frost_%d" % i, [tuple(p0 + Vector((0, 0, 0.17))),
                                      tuple(mid + Vector((0, 0, 0.17))),
                                      tuple(p1 + Vector((0, 0, 0.17)))], 0.055, IVL, bevel_res=2)

    # top dark laboratory block and red slatted exhaust hood
    rc.lathe("top_tower", [
        (0.0, 7.00), (1.38, 7.00), (1.44, 7.35), (1.28, 8.60),
        (1.18, 9.20), (1.24, 9.50), (0.0, 9.50),
    ], OLIVED, segments=12)
    rc.add_box("hood_neck", (0, 0, 9.75), (1.10, 1.10, 0.65), GUN, bevel=0.05)
    rc.add_box("hood_red", (0, 0, 10.25), (1.95, 1.95, 0.65), RD, bevel=0.06)
    rc.add_box("hood_cap", (0, 0, 10.62), (2.05, 2.05, 0.08), RDL, bevel=0.02)
    for k in range(3):
        rc.add_box("hood_slat_%d" % k, (0, -0.62 + k * 0.62, 10.61),
                   (1.60, 0.20, 0.05), BLK, bevel=0.008)
    for sx in (-1, 1):
        rc.add_box("red_bracket_%s" % ("P" if sx > 0 else "N"),
                   (sx * 2.25, 0.0, 5.90), (1.15, 1.15, 0.45), RD, bevel=0.04)
        rc.add_box("red_bracket_rim_%s" % ("P" if sx > 0 else "N"),
                   (sx * 2.25, 0.0, 6.15), (1.25, 1.25, 0.08), IVL, bevel=0.015)
        rc.add_sphere("bracket_lamp_%s" % ("P" if sx > 0 else "N"),
                      (sx * 2.75, 0.0, 6.22), 0.11, ORG, segments=10, rings=6)
    for sy in (-1, 1):
        A.vent_louver("clon_vent_%s" % ("P" if sy > 0 else "N"),
                      (-2.55, sy * 1.10, 2.00), (0.55, 0.70, 0.50), SD, slats=5)
    rc.ladder("clon_ladder", (-2.05, 0.0, 0.62), 7.20, 0.44, SD, rungs=20)
    A.hazard_strip("front_hazard", (3.35, -1.30, 0.46), (3.35, 1.30, 0.46), 0.22, segments=9)

    rc.finish_asset("naclon", out_root=OUT_ROOT)


# ============================================================================
# NACNST — Soviet Construction Yard (4x4)
# ============================================================================
def build_nacnst():
    rc.reset_scene()
    M = A.mats(2500)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["GUN"], M["BLACK"]
    OLIVE, OLIVED, KHAKI, RUST, WOOD = M["OLIVE"], M["OLIVE_D"], M["KHAKI"], M["RUST"], M["WOOD"]
    HAZ, ORG, CY = M["HAZ"], M["ORANGE"], M["CYAN"]

    A.rocky_oct_pad("pad_rock", 9.80, 0.22, CD, seed=1501, segs=20, jitter=0.06)
    A.chamfer_pad("yard_slab", 15.8, 15.2, 0.48, C, bevel=0.12, loc=(0, 0, 0.05), seed=1502)
    A.hazard_strip("front_hazard", (7.55, -6.90, 0.54), (7.55, 6.90, 0.54), 0.30, segments=32)
    A.hazard_strip("side_hazard_N", (0.0, -7.25, 0.54), (7.20, -7.25, 0.54), 0.26, segments=18)
    # front yellow-black hazard construction pad
    for k in range(8):
        rc.add_box("pad_stripe_%d" % k, (3.10, -2.30 + k * 0.62, 0.55),
                   (2.45, 0.28, 0.02), HAZ if k % 2 == 0 else BLK, bevel=0.004)

    # main Soviet brick/rust construction hall (left-center)
    rc.add_box("hall_body", (-2.40, 0.40, 2.10), (8.20, 9.40, 3.10), KHAKI, bevel=0.07)
    for sy in (-1, 1):
        for k in range(5):
            rc.add_box("hall_buttress_%s_%d" % ("P" if sy > 0 else "N", k),
                       (-5.80 + k * 1.70, 0.40 + sy * 4.78, 1.95),
                       (0.36, 0.34, 2.85), RUST if k % 2 else OLIVED, bevel=0.03)
            A.vent_louver("hall_vent_%s_%d" % ("P" if sy > 0 else "N", k),
                          (-5.80 + k * 1.70, 0.40 + sy * 4.82, 2.35),
                          (0.55, 0.08, 0.55), SD, slats=5)
    # white snow-dusted sloped roof (lofted gable)
    roof = A.loft("hall_roof", [
        [(-6.70, -4.60, 3.58), (1.90, -4.60, 3.58), (1.90, 5.40, 3.58), (-6.70, 5.40, 3.58)],
        [(-6.70, -3.10, 4.45), (1.90, -3.10, 4.45), (1.90, 3.90, 4.45), (-6.70, 3.90, 4.45)],
        [(-6.70, -0.75, 5.05), (1.90, -0.75, 5.05), (1.90, 1.55, 5.05), (-6.70, 1.55, 5.05)],
    ], IVL, cap=True, smooth=False)
    rc.weathering_noise(roof, amount=0.008, seed=1510)
    rc.add_box("roof_red_eave_F", (1.92, 0.40, 3.65), (0.16, 10.10, 0.20), RD, bevel=0.02)
    rc.add_box("roof_red_eave_N", (-2.40, -4.62, 3.65), (8.80, 0.16, 0.20), RD, bevel=0.02)
    # red slatted exhaust vents on the roof
    for i, (vx, vy) in enumerate(((-5.20, -2.20), (-2.90, -2.20), (-4.80, 2.40))):
        rc.add_box("roof_vent_%d" % i, (vx, vy, 5.20), (1.25, 1.25, 0.85), RD, bevel=0.05)
        for k in range(4):
            rc.add_box("roof_vent_slat_%d_%d" % (i, k), (vx, vy - 0.42 + k * 0.28, 5.64),
                       (1.05, 0.09, 0.05), BLK, bevel=0.008)
        A.bolt_batch("roof_vent_bolt_%d" % i, [
            (vx + sx * 0.50, vy + sy * 0.50, 5.64) for sx in (-1, 1) for sy in (-1, 1)
        ], 0.030, 0.018, SD)
    # black front emblem wall with red Soviet star/sickle motif
    rc.add_box("emblem_wall", (1.98, 0.0, 1.95), (0.22, 4.00, 3.10), BLK, bevel=0.04)
    rc.add_box("emblem_frame", (2.12, 0.0, 1.95), (0.08, 3.75, 2.85), GUN, bevel=0.02)
    rc.add_box("emblem_face", (2.17, 0.0, 1.95), (0.04, 3.50, 2.60), BLK, bevel=0.01)
    rc.add_torus("emblem_ring", (2.22, 0.0, 1.95), 0.72, 0.07, RD,
                 rot=(0, r(90), 0), major_segments=24, minor_segments=8)
    rc.rod("emblem_bar1", (2.23, -0.55, 1.55), (2.23, 0.55, 2.35), 0.07, RD, vertices=8)
    rc.rod("emblem_bar2", (2.23, -0.55, 2.35), (2.23, 0.55, 1.55), 0.07, RD, vertices=8)
    rc.add_cyl("emblem_dot", (2.24, 0.0, 1.95), 0.14, 0.06, RD,
               axis="X", vertices=12, bevel=0.008)

    # central rear onion-dome tower with antenna spire
    tx, ty = -2.20, -3.40
    rc.lathe("tower_base", [
        (0.0, 4.20), (1.50, 4.20), (1.62, 4.48), (1.45, 4.85),
        (1.10, 5.30), (1.00, 6.80), (1.08, 7.20), (0.0, 7.20),
    ], OLIVED, segments=24, loc=(tx, ty, 0))
    rc.weathering_noise(rc.lathe("tower_dome", [
        (0.0, 7.15), (1.06, 7.15), (1.32, 7.65), (1.24, 8.25),
        (0.92, 8.80), (0.46, 9.25), (0.16, 9.65), (0.0, 9.80),
    ], IVL, segments=24, loc=(tx, ty, 0)), amount=0.006, seed=1511)
    rc.add_torus("dome_band", (tx, ty, 7.62), 1.28, 0.05, RD,
                 major_segments=24, minor_segments=8)
    A.ring_bolts("tower_bolts", (tx, ty), 1.36, 4.88, 18, SD, 0.030)
    rc.add_cone("tower_spire", (tx, ty, 10.35), 0.06, 0.012, 1.20, SD, vertices=10)
    rc.add_sphere("tower_tip", (tx, ty, 10.98), 0.06, ORG, segments=8, rings=5)

    # right-side heavy red articulated construction crane with claw
    cx, cy = 4.60, -1.80
    rc.lathe("crane_base", [
        (0.0, 0.50), (1.75, 0.50), (1.88, 0.66), (1.80, 0.92),
        (1.50, 1.15), (1.30, 1.55), (1.22, 2.40), (0.0, 2.40),
    ], GUN, segments=28, loc=(cx, cy, 0))
    rc.add_torus("crane_base_ring", (cx, cy, 0.76), 1.85, 0.065, RD,
                 major_segments=28, minor_segments=8)
    A.ring_bolts("crane_base_bolts", (cx, cy), 1.62, 1.00, 20, SD, 0.035)
    rc.add_box("crane_machine", (cx + 0.20, cy, 2.85), (1.90, 1.70, 1.35), OLIVED, bevel=0.08)
    A.vent_louver("crane_vent", (cx + 1.16, cy, 2.85), (0.10, 1.10, 0.85), SD, slats=6)
    # curved red crane boom (lofted rectangular section along an arc)
    boom_rings = []
    for k in range(13):
        t = k / 12.0
        ang = r(-15 + 125 * t)
        bx = cx + 0.40 + math.cos(ang) * 0.35
        by = cy + math.sin(ang) * 1.20
        bz = 3.20 + math.sin(ang * 0.85) * 4.80 + t * 0.80
        w = 0.42 * (1.0 - 0.35 * t)
        boom_rings.append([
            (bx - w, by - w, bz - 0.32), (bx + w, by - w, bz - 0.32),
            (bx + w, by + w, bz + 0.32), (bx - w, by + w, bz + 0.32),
        ])
    A.loft("crane_boom", boom_rings, RD, cap=True, smooth=False)
    for k in range(2, 12, 2):
        q = Vector(boom_rings[k][0]).lerp(Vector(boom_rings[k][2]), 0.5)
        rc.add_box("boom_collar_%d" % k, tuple(q), (0.96, 0.96, 0.22), RDL, bevel=0.02)
    tip = Vector(boom_rings[-1][0]).lerp(Vector(boom_rings[-1][2]), 0.5)
    rc.add_cyl("boom_pivot", (cx + 0.40, cy, 3.20), 0.42, 1.90, SD,
               axis="Y", vertices=18, bevel=0.02)
    A.ring_bolts("pivot_bolts", (cx + 0.40, cy + 0.98), 0.0, 0.0, 1, SD) if False else None
    A.bolt_batch("pivot_bolts", [
        (cx + 0.40 + math.cos(k * PI / 4) * 0.30, cy + 0.98, 3.20 + math.sin(k * PI / 4) * 0.30)
        for k in range(8)
    ], 0.032, 0.02, SL)
    # red pincer claw hanging from boom tip
    claw_top = tip + Vector((0, 0, -0.35))
    rc.add_cyl("claw_shaft", tuple(tip + Vector((0, 0, -1.10))), 0.16, 1.60, SD, vertices=14, bevel=0.015)
    rc.add_box("claw_head", tuple(claw_top + Vector((0, 0, -1.90))), (0.62, 0.62, 0.46), RD, bevel=0.04)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.pipe("claw_arm_%s" % tag, [
            tuple(claw_top + Vector((0, sy * 0.22, -2.05))),
            tuple(claw_top + Vector((0.20, sy * 0.62, -2.55))),
            tuple(claw_top + Vector((0.05, sy * 0.42, -3.05))),
        ], 0.13, RD, bevel_res=3)
        rc.add_cone("claw_tip_%s" % tag,
                    tuple(claw_top + Vector((0.05, sy * 0.42, -3.12))),
                    0.14, 0.02, 0.30, RDD, vertices=10)
    # small front supply crates and barrels
    for i, (bx, by) in enumerate(((-5.90, 5.60), (-4.90, 5.70))):
        rc.add_box("crate_%d" % i, (bx, by, 1.00), (0.95, 0.85, 0.85), WOOD if i == 0 else KHAKI,
                   bevel=0.03)
        A.bolt_batch("crate_bolts_%d" % i, [
            (bx + sx * 0.40, by + sy * 0.36, 1.42) for sx in (-1, 1) for sy in (-1, 1)
        ], 0.028, 0.018, SD)
    rc.ladder("hall_ladder", (2.02, -3.40, 0.55), 3.10, 0.46, SD, rungs=9)

    rc.finish_asset("nacnst", out_root=OUT_ROOT)


# ============================================================================
# NADEPT — Soviet Service Depot (4x3)
# ============================================================================
def build_nadept():
    rc.reset_scene()
    M = A.mats(2600)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    OLIVE, KHAKI, RUST, WOOD = M["OLIVE"], M["KHAKI"], M["RUST"], M["WOOD"]
    HAZ, ORG, CY = M["HAZ"], M["ORANGE"], M["CYAN"]

    A.rocky_oct_pad("pad_rock", 9.60, 0.20, CD, seed=1601, segs=20, jitter=0.06)
    # left building slab + right repair pad
    A.chamfer_pad("left_slab", 7.00, 9.20, 0.48, C, bevel=0.11, loc=(-3.60, 0, 0.05), seed=1602)
    A.chamfer_pad("repair_pad", 7.20, 9.20, 0.34, CD, bevel=0.10, loc=(3.80, 0, 0.03), seed=1603)
    rc.add_box("repair_floor", (3.80, 0, 0.22), (5.60, 7.40, 0.04), C, bevel=0.01)
    A.hazard_strip("pad_haz_N", (3.80, -4.15, 0.21), (3.80, 4.15, 0.21), 0.20, segments=0) if False else None
    for sy in (-1, 1):
        A.hazard_strip("pad_haz_X_%s" % ("P" if sy > 0 else "N"),
                       (1.10, sy * 3.85, 0.22), (6.50, sy * 3.85, 0.22), 0.24, segments=16)
        A.hazard_strip("pad_haz_Y_%s" % ("P" if sy > 0 else "N"),
                       (1.10 + 5.40 * (sy + 1) * 0.5, -3.70, 0.22),
                       (1.10 + 5.40 * (sy + 1) * 0.5, 3.70, 0.22), 0.24, segments=12)
    # recessed repair pit rails
    for sy in (-1, 1):
        rc.add_box("pit_rail_%s" % ("P" if sy > 0 else "N"),
                   (3.80, sy * 1.55, 0.30), (5.20, 0.18, 0.16), SL, bevel=0.015)

    # left service hall with rusty brick walls and snow-dusted white roof
    rc.add_box("depot_hall", (-3.60, 0, 1.95), (6.00, 7.60, 2.90), KHAKI, bevel=0.06)
    for k in range(4):
        for sy in (-1, 1):
            rc.add_box("hall_rib_%d_%s" % (k, "P" if sy > 0 else "N"),
                       (-5.80 + k * 1.50, sy * 3.88, 1.90),
                       (0.32, 0.28, 2.75), RUST if k % 2 else OLIVE, bevel=0.025)
    roof = A.loft("depot_roof", [
        [(-6.80, -4.05, 3.35), (-0.40, -4.05, 3.35), (-0.40, 4.05, 3.35), (-6.80, 4.05, 3.35)],
        [(-6.80, -2.60, 4.15), (-0.40, -2.60, 4.15), (-0.40, 2.60, 4.15), (-6.80, 2.60, 4.15)],
        [(-6.80, -0.60, 4.55), (-0.40, -0.60, 4.55), (-0.40, 0.60, 4.55), (-6.80, 0.60, 4.55)],
    ], IVL, cap=True, smooth=False)
    rc.weathering_noise(roof, amount=0.008, seed=1610)
    rc.add_box("roof_red_eave", (-0.38, 0, 3.42), (0.16, 8.30, 0.24), RD, bevel=0.02)
    # red sloped roof trim strips
    for sy in (-1, 1):
        rc.rod("roof_red_rake_%s" % ("P" if sy > 0 else "N"),
               (-6.80, sy * 4.05, 3.45), (-6.80, sy * 0.60, 4.62), 0.10, RD, vertices=8)
    # front garage door with red frame + vents
    rc.add_box("garage_frame", (-0.32, 0, 1.55), (0.24, 3.60, 2.75), RD, bevel=0.04)
    rc.add_box("garage_door", (-0.18, 0, 1.50), (0.10, 3.10, 2.35), GUN, bevel=0.02)
    for k in range(6):
        rc.add_box("garage_slat_%d" % k, (-0.12, 0, 0.55 + k * 0.38),
                   (0.04, 2.95, 0.08), SD, bevel=0.008)
    for sy in (-1, 1):
        A.vent_louver("depot_vent_%s" % ("P" if sy > 0 else "N"),
                      (-4.80, sy * 3.92, 2.45), (1.20, 0.10, 0.65), SD, slats=6)
    rc.add_box("roof_exhaust", (-5.40, 2.20, 4.55), (0.85, 0.85, 0.65), RD, bevel=0.04)
    for k in range(3):
        rc.add_box("exhaust_slat_%d" % k, (-5.40, 2.20 - 0.24 + k * 0.24, 4.90),
                   (0.68, 0.08, 0.04), BLK, bevel=0.005)

    # right tall crane tower with red cabin and long lattice boom
    tx, ty = 1.85, 2.40
    rc.lathe("crane_tower_base", [
        (0.0, 0.34), (1.45, 0.34), (1.56, 0.48), (1.50, 0.72),
        (1.25, 0.95), (1.02, 1.35), (0.0, 1.35),
    ], C, segments=8, rot=(0, 0, r(22.5)))
    rc.add_torus("crane_tower_ring", (tx, ty, 0.60), 1.52, 0.06, RD,
                 major_segments=8, minor_segments=8, rot=(0, 0, r(22.5)))
    A.ring_bolts("crane_tower_bolts", (tx, ty), 1.34, 0.95, 16, SD, 0.032, phase=r(22.5))
    tower = rc.lathe("crane_tower", [
        (0.0, 1.30), (0.98, 1.30), (0.94, 3.20), (0.88, 6.60),
        (0.96, 6.90), (0.88, 7.20), (0.0, 7.20),
    ], GUN, segments=8, rot=(0, 0, r(22.5)), loc=(tx, ty, 0))
    rc.weathering_noise(tower, amount=0.006, seed=1611)
    for i in range(8):
        a = i * PI / 4.0 + r(22.5)
        rc.add_box("tower_rib_%d" % i, (tx + math.cos(a) * 0.95, ty + math.sin(a) * 0.95, 4.10),
                   (0.08, 0.12, 5.10), SD, bevel=0.01, rot=(0, 0, a))
    for zz in (2.60, 4.60, 6.60):
        rc.add_torus("tower_band_%d" % int(zz * 10), (tx, ty, zz), 0.94, 0.045,
                     RD if zz > 6 else SL, major_segments=8, minor_segments=8,
                     rot=(0, 0, r(22.5)))
    # red operator cabin
    rc.add_box("cab", (tx, ty, 7.65), (1.55, 1.55, 1.10), RD, bevel=0.06)
    rc.add_box("cab_glass", (tx + 0.78, ty, 7.72), (0.06, 1.15, 0.62), BLK, bevel=0.01)
    rc.add_box("cab_roof", (tx, ty, 8.24), (1.70, 1.70, 0.10), RDL, bevel=0.02)
    A.vent_louver("cab_vent", (tx - 0.80, ty, 7.65), (0.08, 0.85, 0.55), SD, slats=5)
    # long steel lattice boom extending +X
    x0, x1 = tx + 0.30, 8.60
    bz0, bz1 = 8.85, 7.95
    for sy in (-1, 1):
        for sz in (-1, 1):
            rc.rod("boom_chord_%s_%s" % ("P" if sy > 0 else "N", "U" if sz > 0 else "D"),
                   (x0, ty + sy * 0.28, bz0 + sz * 0.28),
                   (x1, ty + sy * 0.12, bz1 + sz * 0.12),
                   0.05, SD, vertices=8)
    for k in range(12):
        t0, t1 = k / 12.0, (k + 1) / 12.0
        xa, xb = x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1
        za, zb = bz0 + (bz1 - bz0) * t0, bz0 + (bz1 - bz0) * t1
        wa, wb = 0.28 - 0.14 * t0, 0.28 - 0.14 * t1
        for sy in (-1, 1):
            rc.rod("boom_v_%d_%s" % (k, "P" if sy > 0 else "N"),
                   (xa, ty + sy * wa, za - 0.22), (xa, ty + sy * wa, za + 0.22),
                   0.028, SL, vertices=6)
            rc.rod("boom_diag_%d_%s" % (k, "P" if sy > 0 else "N"),
                   (xa, ty + sy * wa, za + 0.22 * (1 if k % 2 else -1)),
                   (xb, ty + sy * wb, zb - 0.22 * (1 if k % 2 else -1)),
                   0.026, SL, vertices=6)
        rc.rod("boom_cross_%d" % k, (xa, ty - wa, za + 0.22), (xa, ty + wa, za + 0.22),
               0.026, SL, vertices=6)
    rc.rod("boom_stay", (tx, ty, 8.30), (x1 - 0.30, ty, bz1 + 0.10), 0.04, RD, vertices=8)
    # hoist cable and red hook block
    rc.rod("hoist_cable", (x1, ty, bz1), (x1, ty, 3.40), 0.03, BLK, vertices=8)
    rc.add_box("hook_block", (x1, ty, 3.25), (0.42, 0.38, 0.55), RD, bevel=0.03)
    rc.add_torus("hoist_hook", (x1, ty, 2.76), 0.22, 0.055, SL,
                 rot=(0, r(90), 0), major_segments=16, minor_segments=8)
    rc.rod("hook_tip", (x1, ty, 2.76), (x1 + 0.24, ty, 2.42), 0.045, SL, vertices=8)

    # workshop props: barrels, crates, hydraulic lift
    for i, (bx, by) in enumerate(((5.60, -2.50), (5.60, -1.60), (4.80, -2.60))):
        rc.add_cyl("barrel_%d" % i, (bx, by, 0.68), 0.28, 0.92,
                   RD if i == 0 else OLIVE, vertices=16, bevel=0.02)
        rc.add_torus("barrel_band_%d" % i, (bx, by, 0.90), 0.29, 0.028, SD,
                     major_segments=16, minor_segments=6)
    rc.add_box("tool_crate", (5.70, 2.90, 0.78), (1.10, 0.90, 0.90), WOOD, bevel=0.03)
    A.bolt_batch("tool_crate_bolts", [
        (5.70 + sx * 0.45, 2.90 + sy * 0.38, 1.24) for sx in (-1, 1) for sy in (-1, 1)
    ], 0.026, 0.016, SD)
    rc.ladder("crane_ladder", (tx - 1.02, ty, 1.35), 6.00, 0.44, SD, rungs=17)
    rc.pipe("depot_pipe", [(-5.80, -3.90, 0.85), (-2.00, -3.90, 0.85),
                           (0.80, -3.90, 0.85), (1.40, -2.40, 0.95)], 0.085, SL)

    rc.finish_asset("nadept", out_root=OUT_ROOT)


BUILDERS = {
    "nabnkr": build_nabnkr,
    "naclon": build_naclon,
    "nacnst": build_nacnst,
    "nadept": build_nadept,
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
