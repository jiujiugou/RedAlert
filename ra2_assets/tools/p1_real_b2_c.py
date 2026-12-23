"""P1 realistic Soviet/Yuri buildings batch B2-C: NAREFN, NATBNK, NATECH, NAWALL, NAWEAP.

Run: "D:/Blender/blender.exe" --background --python ra2_assets/tools/p1_real_b2_c.py
"""
from __future__ import annotations

import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realistic_common as rc
import p1_real_b2_lib as lb

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
r = math.radians


# ---------------------------------------------------------------- NAREFN
def build_narefn():
    rc.reset_scene()
    P = lb.make_palette(3100)
    lb.chamfer_pad("ref_pad", 7.30, 5.60, 0.48, P)

    # two large ore smelter furnaces with flared shoulders and tall stacks
    for idx, (fx, fy, h) in enumerate([(-3.35, -0.45, 1.0), (1.85, -0.75, 1.18)]):
        tag = "furn_%d" % idx
        prof = [
            (0.0, 0.0), (2.45, 0.0), (2.50, 0.20), (2.28, 0.45),
            (2.02, 1.20), (1.98, 2.75), (2.12, 3.05), (2.20, 3.45),
            (1.85, 3.95), (1.30, 4.35), (0.95, 4.55),
            (0.92, 5.30 * h), (0.86, 6.20 * h), (0.96, 6.40 * h),
            (0.96, 6.62 * h), (0.76, 6.62 * h), (0.72, 6.20 * h), (0.0, 6.20 * h),
        ]
        body = rc.lathe(tag + "_body", prof, P["CONC_D"], segments=36,
                        loc=(fx, fy, 0.48))
        rc.weathering_noise(body, amount=0.012, seed=810 + idx)
        rc.add_torus(tag + "_snow_shoulder", (fx, fy, 4.32),
                     1.33, 0.07, P["SNOW"], major_segments=36, minor_segments=8)
        rc.add_torus(tag + "_snow_stack", (fx, fy, 0.48 + 6.64 * h),
                     0.88, 0.06, P["SNOW"], major_segments=28, minor_segments=8)
        rc.add_cyl(tag + "_stack_dark", (fx, fy, 0.48 + 6.48 * h), 0.74, 0.16,
                   P["BLACK"], vertices=24, bevel=0.0)
        rc.add_cyl(tag + "_stack_red", (fx, fy, 0.48 + 5.05 * h), 0.94, 0.62,
                   P["RED_D"], vertices=28, bevel=0.02)
        lb.ribbed_band(tag + "_collar", (fx, fy), 2.02, 2.35, 0.26, 16, P,
                       rib_w=0.14, rib_t=0.08, mat=P["STEEL_D"])
        # vertical steel ribs around lower cylindrical shell
        for i in range(14):
            a = i * 2.0 * math.pi / 14.0
            px = fx + math.cos(a) * 2.05
            py = fy + math.sin(a) * 2.05
            rc.rod("%s_rib_%02d" % (tag, i), (px, py, 0.72), (px, py, 3.10),
                   0.065, P["STEEL_L"] if i % 2 == 0 else P["STEEL_D"], vertices=7)
        rc.rivet_ring(tag + "_bolts", (fx, fy), 2.12, 3.40, 24, P["STEEL_L"], size=0.030)
        rc.ladder(tag + "_ladder", (fx - 2.30, fy, 0.55), 3.60, 0.44,
                  P["STEEL_D"], rungs=10)
        # red sloped intake hood
        lb.slab(tag + "_hood", (fx + 1.90, fy, 3.85), (1.20, 1.35, 0.88),
                P["RED"], bevel=0.04, rot=(0, r(-28), 0))
        lb.louvers(tag + "_hood_vent", (fx + 2.42, fy, 3.85),
                   (0.12, 0.95, 0.58), P, slats=6, rot=(0, r(-28), 0))
        lb.slab(tag + "_hood_snow", (fx + 1.72, fy, 4.30), (1.08, 1.25, 0.07),
                P["SNOW"], bevel=0.02, rot=(0, r(-28), 0))

    # central red armoured processing bridge
    lb.slab("bridge", (-0.72, -0.60, 2.55), (2.40, 2.10, 3.30),
            P["RED"], bevel=0.06, wear=0.008, seed=830)
    lb.slab("bridge_cap", (-0.72, -0.60, 4.26), (2.55, 2.25, 0.18),
            P["RED_L"], bevel=0.03)
    lb.slab("bridge_snow", (-0.72, -0.60, 4.38), (2.44, 2.14, 0.06),
            P["SNOW"], bevel=0.02)
    lb.louvers("bridge_vent_f", (-0.72, 0.50, 3.10), (1.50, 0.14, 0.85), P, slats=7)
    lb.louvers("bridge_vent_s", (0.50, -0.60, 2.90), (0.14, 1.35, 0.80), P, slats=7)
    for sy in (-1, 1):
        rc.pipe("bridge_pipe_%s" % sy, [
            (-2.0, sy * 1.20, 1.20), (-0.75, sy * 1.20, 1.20),
            (-0.75, sy * 1.20, 3.40), (0.55, sy * 1.20, 3.40),
        ], 0.09, P["STEEL_D"], bevel_res=3)

    # front ore unloading basin with golden ore pile and conveyor
    BX, BY = 3.55, -2.65
    rc.lathe("ore_basin", [
        (0.0, 0.0), (2.00, 0.0), (2.08, 0.12), (2.00, 0.28),
        (1.78, 0.34), (1.72, 0.16), (0.0, 0.16),
    ], P["CONC"], segments=32, loc=(BX, BY, 0.48))
    rc.add_torus("basin_red_rim", (BX, BY, 0.78), 1.96, 0.09, P["RED"],
                 major_segments=32, minor_segments=8)
    rc.add_torus("basin_snow_rim", (BX, BY, 0.84), 1.76, 0.05, P["SNOW"],
                 major_segments=32, minor_segments=8)
    # faceted ore chunks
    rng = random.Random(902)
    for k in range(28):
        a = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(0.0, 1.45)
        ox = BX + math.cos(a) * rad
        oy = BY + math.sin(a) * rad
        oz = 0.80 + (1.1 - rad * 0.55) * rng.uniform(0.35, 0.95)
        sz = rng.uniform(0.16, 0.36)
        rc.add_sphere("ore_%02d" % k, (ox, oy, oz), sz,
                      P["GOLD"] if k % 3 == 0 else P["HAZ"] if k % 3 == 1 else P["KHAKI"],
                      segments=7, rings=4, scale=(1.2, 0.9, 0.75),
                      rot=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)))
    # inclined conveyor chute from furnace to basin
    lb.slab("conveyor_bed", (2.85, -1.35, 1.95), (2.80, 0.85, 0.20),
            P["STEEL_D"], bevel=0.025, rot=(0, r(-34), r(18)))
    for sy in (-1, 1):
        lb.slab("conveyor_rail_%s" % sy,
                (2.85 + sy * 0.10, -1.35 + sy * 0.35, 2.04),
                (2.80, 0.10, 0.18), P["RED"], bevel=0.015,
                rot=(0, r(-34), r(18)))
    for k in range(7):
        t = k / 6.0
        lb.slab("conveyor_ore_%d" % k, (1.70 + t * 1.95, -0.30 - t * 1.45, 2.55 - t * 1.45),
                (0.24, 0.26, 0.16), P["HAZ"], bevel=0.02)
    # front unloading platform with red hazard corners
    lb.slab("unload_pad", (4.55, -3.95, 0.18), (3.90, 2.60, 0.28),
            P["CONC_L"], bevel=0.04)
    lb.slab("unload_snow", (4.55, -3.95, 0.34), (3.60, 2.35, 0.06),
            P["SNOW"], bevel=0.02)
    for sy in (-1, 1):
        lb.slab("unload_red_%s" % sy, (5.95, -3.95 + sy * 0.95, 0.40),
                (0.60, 0.55, 0.24), P["RED"], bevel=0.025)
    lb.floodlight("ref_lamp", (2.70, -2.70, 2.50), None, P, scale=0.60)

    rc.finish_asset("narefn", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NATBNK
def build_natbnk():
    rc.reset_scene()
    P = lb.make_palette(3200)
    lb.chamfer_pad("tbnk_pad", 3.95, 3.95, 0.32, P)

    # thick crimson perimeter frame
    for sy in (-1, 1):
        lb.slab("rim_x_%s" % sy, (0, sy * 3.45, 0.48), (7.30, 0.52, 0.34),
                P["RED"], bevel=0.04)
        lb.slab("rim_y_%s" % sy, (sy * 3.45, 0, 0.48), (0.52, 7.30, 0.34),
                P["RED"], bevel=0.04)
        lb.slab("rim_snow_x_%s" % sy, (0, sy * 3.45, 0.67), (7.10, 0.44, 0.06),
                P["SNOW"], bevel=0.02)
        lb.slab("rim_snow_y_%s" % sy, (sy * 3.45, 0, 0.67), (0.44, 7.10, 0.06),
                P["SNOW"], bevel=0.02)
    # sloped armoured concrete bunker shell
    rings = []
    for z, h in [(0.32, 3.35), (0.95, 3.15), (1.75, 2.85), (2.05, 2.75)]:
        rings.append([(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)])
    shell = lb.loft("tbnk_shell", rings, P["CONC_D"], smooth=False)
    rc.weathering_noise(shell, amount=0.010, seed=860)
    # snow-covered roof panels around the recessed tank bay
    for sy in (-1, 1):
        lb.slab("roof_x_%s" % sy, (0, sy * 1.95, 2.12), (5.50, 1.45, 0.14),
                P["SNOW"], bevel=0.04)
        lb.slab("roof_y_%s" % sy, (sy * 2.05, 0, 2.12), (1.35, 2.55, 0.14),
                P["SNOW"], bevel=0.04)
    # central dark recessed tank bay hatch with yellow hazard frame
    lb.slab("hatch_frame", (0, 0, 2.16), (2.90, 2.50, 0.16),
            P["HAZ"], bevel=0.025)
    lb.slab("hatch_dark", (0, 0, 2.20), (2.55, 2.15, 0.12),
            P["BLACK"], bevel=0.015)
    for k in range(6):
        t = (k - 2.5) * 0.38
        lb.slab("hatch_grate_%d" % k, (t, 0, 2.26), (0.10, 2.05, 0.05),
                P["STEEL_D"], bevel=0.005)
    # corner armoured buttresses & riveted plates
    for i in range(4):
        sx = 1 if i in (0, 3) else -1
        sy = 1 if i in (0, 1) else -1
        tag = "corner_%d" % i
        lb.slab(tag + "_butt", (sx * 2.85, sy * 2.85, 1.20),
                (0.85, 0.85, 1.55), P["CONC"], bevel=0.06, rot=(0, 0, r(45)))
        lb.slab(tag + "_snow", (sx * 2.85, sy * 2.85, 2.02),
                (0.78, 0.78, 0.10), P["SNOW"], bevel=0.025, rot=(0, 0, r(45)))
        lb.slab(tag + "_red", (sx * 2.95, sy * 2.95, 0.75),
                (0.55, 0.55, 0.30), P["RED"], bevel=0.025, rot=(0, 0, r(45)))
        lb.bolt_grid(tag + "_bolt", sx * 2.85, sy * 2.85, 2.09, 2, 2, 0.32, 0.32,
                     P["STEEL_D"], size=0.028)
    # front +X drive-in blast door and ramp
    lb.slab("door_frame", (3.05, 0, 1.15), (0.42, 2.65, 1.75),
            P["RED_D"], bevel=0.04)
    lb.slab("door_plate", (3.28, 0, 1.05), (0.14, 2.20, 1.55),
            P["GUN"], bevel=0.02)
    for k in range(4):
        lb.slab("door_rib_%d" % k, (3.37, -0.75 + k * 0.50, 1.05),
                (0.06, 0.10, 1.35), P["STEEL_L"], bevel=0.008)
    lb.slab("door_ramp", (3.65, 0, 0.22), (1.20, 2.70, 0.24),
            P["CONC_L"], bevel=0.03, rot=(0, r(-12), 0))
    lb.slab("door_snow", (3.05, 0, 2.05), (0.50, 2.70, 0.09), P["SNOW"], bevel=0.02)
    lb.red_star("door_star", (3.38, 0, 1.42), 0.26, P, normal="+X")
    # side vents, pipes and warning lamps
    for sy in (-1, 1):
        lb.louvers("tbnk_vent_%s" % sy, (0.0, sy * 3.08, 1.05),
                   (1.25, 0.14, 0.50), P, slats=6)
        rc.pipe("tbnk_pipe_%s" % sy, [
            (-2.35, sy * 3.10, 0.55), (-2.35, sy * 3.10, 1.65),
            (-1.85, sy * 3.10, 1.85), (-1.85, sy * 3.10, 2.10),
        ], 0.065, P["STEEL_D"], bevel_res=3)
        rc.add_sphere("tbnk_lamp_%s" % sy, (2.95, sy * 2.95, 2.20),
                      0.10, P["ORANGE"], segments=10, rings=6)
    rc.ladder("tbnk_ladder", (-3.32, 0, 0.35), 1.75, 0.44, P["STEEL_D"], rungs=6)
    # riveted sloped armor plates and bolted reinforcement details
    for sy in (-1, 1):
        for k, x in enumerate([-1.55, 0.0, 1.55]):
            tag = "armor_%s_%d" % (sy, k)
            lb.slab(tag + "_plate", (x, sy * 2.98, 1.12),
                    (1.18, 0.10, 0.92), P["CONC_L"], bevel=0.025,
                    rot=(sy * r(-14), 0, 0))
            lb.bolt_grid(tag + "_bolt", x, sy * 3.04, 1.12, 3, 2, 0.36, 0.42,
                         P["STEEL_D"], size=0.028)
            lb.slab(tag + "_snow", (x, sy * 2.92, 1.60),
                    (1.10, 0.14, 0.06), P["SNOW"], bevel=0.015,
                    rot=(sy * r(-14), 0, 0))
        for k, y in enumerate([-1.45, 1.45]):
            tag = "armorx_%s_%d" % (sy, k)
            lb.slab(tag + "_plate", (sy * 2.98, y, 1.12),
                    (0.10, 1.18, 0.92), P["CONC_L"], bevel=0.025,
                    rot=(0, sy * r(14), 0))
            lb.bolt_grid(tag + "_bolt", sy * 3.04, y, 1.12, 2, 3, 0.42, 0.36,
                         P["STEEL_D"], size=0.028)
    # extra conduit runs, snow drifts and roof floodlights
    for sy in (-1, 1):
        rc.pipe("tbnk_conduit_%s" % sy, [
            (1.10, sy * 3.22, 0.56), (1.10, sy * 3.22, 1.55),
            (1.65, sy * 3.10, 1.80), (1.65, sy * 2.95, 2.12),
        ], 0.055, P["STEEL"], bevel_res=3)
        lb.floodlight("tbnk_roof_lamp_%s" % sy, (2.40, sy * 2.30, 2.35), None, P, scale=0.42)
        for k in range(4):
            lb.slab("tbnk_snow_mound_%s_%d" % (sy, k),
                    (-2.1 + k * 1.4, sy * 3.55, 0.42),
                    (0.85, 0.45, 0.18), P["SNOW"], bevel=0.07)
    for k in range(10):
        a = k * math.pi / 5.0
        rc.add_sphere("rim_rivet_%d" % k, (math.cos(a) * 3.55, math.sin(a) * 3.55, 0.67),
                      0.040, P["STEEL_L"], segments=8, rings=5)

    rc.finish_asset("natbnk", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NATECH
def build_natech():
    rc.reset_scene()
    P = lb.make_palette(3300)
    lb.chamfer_pad("tech_pad", 5.95, 5.95, 0.50, P)

    # main square bastion with arched recesses & pilasters
    lb.slab("bastion", (0, 0, 2.55), (8.60, 8.60, 4.10),
            P["CONC"], bevel=0.08, wear=0.012, seed=901)
    lb.slab("bastion_cornice", (0, 0, 4.68), (9.00, 9.00, 0.26),
            P["RED"], bevel=0.04)
    lb.slab("bastion_snow", (0, 0, 4.85), (8.80, 8.80, 0.08),
            P["SNOW"], bevel=0.025)
    for sy in (-1, 1):
        for k, x in enumerate([-2.75, 0.0, 2.75]):
            tag = "arch_x_%s_%d" % (sy, k)
            lb.slab(tag + "_dark", (x, sy * 4.32, 2.30),
                    (1.55, 0.14, 2.50), P["BLACK"], bevel=0.03)
            lb.slab(tag + "_trim", (x, sy * 4.38, 3.60),
                    (1.80, 0.16, 0.18), P["RED_D"], bevel=0.02)
            lb.slab(tag + "_sill", (x, sy * 4.38, 1.02),
                    (1.80, 0.16, 0.14), P["SNOW"], bevel=0.02)
            for j in range(3):
                lb.slab("%s_bar_%d" % (tag, j), (x - 0.45 + j * 0.45,
                                                 sy * 4.40, 2.30),
                        (0.08, 0.08, 2.30), P["STEEL_L"], bevel=0.008)
        for k, y in enumerate([-2.75, 0.0, 2.75]):
            tag = "arch_y_%s_%d" % (sy, k)
            lb.slab(tag + "_dark", (sy * 4.32, y, 2.30),
                    (0.14, 1.55, 2.50), P["BLACK"], bevel=0.03)
            lb.slab(tag + "_trim", (sy * 4.38, y, 3.60),
                    (0.16, 1.80, 0.18), P["RED_D"], bevel=0.02)
            lb.slab(tag + "_sill", (sy * 4.38, y, 1.02),
                    (0.16, 1.80, 0.14), P["SNOW"], bevel=0.02)
    # corner pilasters
    for sx in (-1, 1):
        for sy in (-1, 1):
            lb.slab("pilaster_%s_%s" % (sx, sy), (sx * 4.35, sy * 4.35, 2.55),
                    (0.62, 0.62, 4.20), P["CONC_L"], bevel=0.05)
            lb.slab("pil_red_%s_%s" % (sx, sy), (sx * 4.35, sy * 4.35, 4.45),
                    (0.70, 0.70, 0.24), P["RED"], bevel=0.025)

    # four corner turrets with red caps and slender spires
    for i in range(4):
        sx = 1 if i in (0, 3) else -1
        sy = 1 if i in (0, 1) else -1
        cx, cy = sx * 4.65, sy * 4.65
        tag = "ctow_%d" % i
        prof = [(1.05, 0.50), (1.02, 1.20), (0.88, 3.60),
                (0.84, 4.90), (0.98, 5.10), (0.98, 5.35)]
        rc.lathe(tag + "_body", prof, P["CONC_D"], segments=8,
                 loc=(cx, cy, 0.0), rot=(0, 0, r(22.5)), smooth=False)
        rc.add_cyl(tag + "_red", (cx, cy, 5.42), 1.04, 0.26, P["RED"],
                   vertices=8, bevel=0.02, rot=(0, 0, r(22.5)))
        rc.add_cyl(tag + "_snow", (cx, cy, 5.60), 0.96, 0.08, P["SNOW"],
                   vertices=8, bevel=0.015, rot=(0, 0, r(22.5)))
        rc.add_cyl(tag + "_lantern", (cx, cy, 5.95), 0.36, 0.62, P["STEEL_D"],
                   vertices=8, bevel=0.015, rot=(0, 0, r(22.5)))
        rc.add_cone(tag + "_spire", (cx, cy, 6.90), 0.30, 0.01, 1.35,
                    P["STEEL_D"], vertices=8, rot=(0, 0, r(22.5)))
        rc.add_sphere(tag + "_finial", (cx, cy, 7.60), 0.09, P["BRASS"],
                      segments=10, rings=6)
        lb.louvers(tag + "_vent", (cx + sx * 0.92, cy, 3.10),
                   (0.12, 0.62, 0.42), P, slats=4)

    # central multi-tier rotunda with three bold crimson rings
    rc.lathe("rotunda_tier1", [
        (0.0, 4.85), (3.35, 4.85), (3.40, 5.05), (3.10, 5.20),
        (3.00, 6.15), (3.20, 6.30), (0.0, 6.30),
    ], P["CONC_L"], segments=32)
    rc.add_torus("ring_red_1", (0, 0, 4.95), 3.40, 0.16, P["RED"],
                 major_segments=40, minor_segments=10)
    rc.add_torus("ring_snow_1", (0, 0, 5.12), 3.20, 0.055, P["SNOW"],
                 major_segments=40, minor_segments=8)
    # arcade columns around lower rotunda tier
    for i in range(12):
        a = i * math.pi / 6.0
        px, py = math.cos(a) * 3.18, math.sin(a) * 3.18
        rc.add_cyl("arcade_col_%02d" % i, (px, py, 5.65), 0.13, 0.95,
                   P["CONC_D"], vertices=10, bevel=0.012)
        rc.add_box("arcade_cap_%02d" % i, (px, py, 6.14), (0.30, 0.30, 0.12),
                   P["STEEL_L"], bevel=0.015, rot=(0, 0, a))
    rc.lathe("rotunda_tier2", [
        (0.0, 6.28), (2.72, 6.28), (2.78, 6.45), (2.55, 6.60),
        (2.45, 7.55), (2.62, 7.70), (0.0, 7.70),
    ], P["CONC"], segments=32)
    rc.add_torus("ring_red_2", (0, 0, 6.38), 2.78, 0.15, P["RED"],
                 major_segments=36, minor_segments=10)
    rc.add_torus("ring_snow_2", (0, 0, 6.54), 2.60, 0.05, P["SNOW"],
                 major_segments=36, minor_segments=8)
    for i in range(10):
        a = i * math.pi / 5.0
        lb.slab("tier2_window_%d" % i,
                (math.cos(a) * 2.58, math.sin(a) * 2.58, 7.05),
                (0.10, 0.42, 0.72), P["BLACK"], bevel=0.015, rot=(0, 0, a))
    rc.lathe("rotunda_tier3", [
        (0.0, 7.68), (2.15, 7.68), (2.22, 7.82), (2.05, 8.05),
        (1.80, 8.15), (0.0, 8.15),
    ], P["CONC_L"], segments=28)
    rc.add_torus("ring_red_3", (0, 0, 7.80), 2.22, 0.13, P["RED"],
                 major_segments=32, minor_segments=9)
    rc.add_torus("ring_snow_3", (0, 0, 7.95), 2.10, 0.05, P["SNOW"],
                 major_segments=32, minor_segments=8)
    lb.onion_dome("lab_dome", (0, 0, 8.12), 1.62, 2.05, P, spire=0.95)

    # front entrance portal, staircase, hammer&sickle, lamps
    lb.slab("entry_frame", (4.35, 0, 1.75), (0.55, 2.80, 2.80),
            P["CONC_L"], bevel=0.06)
    lb.slab("entry_dark", (4.64, 0, 1.62), (0.14, 2.05, 2.45),
            P["BLACK"], bevel=0.02)
    lb.slab("entry_red_arch", (4.62, 0, 2.92), (0.22, 2.40, 0.22),
            P["RED"], bevel=0.025)
    lb.slab("entry_snow", (4.35, 0, 3.20), (0.62, 2.90, 0.08),
            P["SNOW"], bevel=0.02)
    for k in range(3):
        lb.slab("entry_step_%d" % k, (4.70 + k * 0.25, 0, 0.16 + k * 0.12),
                (0.32, 2.60 - k * 0.12, 0.15), P["CONC_L"], bevel=0.02)
    lb.hammer_sickle("entry_emblem", (4.72, 0, 2.15), 0.45, P, normal="+X")
    for sy in (-1, 1):
        lb.floodlight("lab_lamp_%s" % sy, (4.55, sy * 1.70, 2.70), None, P, scale=0.58)
        rc.pipe("lab_pipe_%s" % sy, [
            (-2.60, sy * 4.40, 0.65), (-2.60, sy * 4.40, 3.60),
            (-2.10, sy * 4.40, 4.00), (-2.10, sy * 4.40, 4.60),
        ], 0.07, P["STEEL_D"], bevel_res=3)
    rc.ladder("lab_ladder", (3.55, -2.20, 0.55), 4.15, 0.44, P["STEEL_D"], rungs=12)

    rc.finish_asset("natech", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NAWALL
def build_nawall():
    rc.reset_scene()
    P = lb.make_palette(3400)
    # concrete footing
    lb.slab("wall_footing", (0, 0, 0.14), (4.10, 1.40, 0.28),
            P["CONC_D"], bevel=0.04, wear=0.008, seed=941)
    lb.slab("footing_haz", (2.02, 0, 0.20), (0.12, 1.20, 0.14),
            P["HAZ"], bevel=0.015)
    # battered wall body with chamfered corners
    rings = []
    for z, hx, hy in [(0.28, 1.94, 0.62), (0.85, 1.91, 0.55),
                      (1.45, 1.87, 0.46), (1.82, 1.84, 0.40)]:
        c = 0.14
        rings.append([
            (-hx + c, -hy, z), (hx - c, -hy, z), (hx, -hy + c, z),
            (hx, hy - c, z), (hx - c, hy, z), (-hx + c, hy, z),
            (-hx, hy - c, z), (-hx, -hy + c, z),
        ])
    body = lb.loft("wall_body", rings, P["CONC_L"], smooth=False)
    rc.weathering_noise(body, amount=0.010, seed=942)
    # crimson steel coping cap and snow crust
    lb.slab("wall_coping", (0, 0, 1.90), (3.96, 0.88, 0.20),
            P["RED"], bevel=0.035)
    lb.slab("wall_coping_snow", (0, 0, 2.03), (3.86, 0.80, 0.08),
            P["SNOW"], bevel=0.025)
    # interlocking end tongues / grooves
    for sx in (-1, 1):
        lb.slab("end_joint_%s" % sx, (sx * 1.96, 0, 1.05),
                (0.16, 0.92, 1.50), P["STEEL_D"], bevel=0.02)
        for k in range(4):
            rc.add_sphere("end_bolt_%s_%d" % (sx, k),
                          (sx * 2.05, -0.30 + k * 0.20, 0.55 + (k % 2) * 0.90),
                          0.035, P["STEEL_L"], segments=8, rings=5)
    # vertical steel reinforcement ribs and bolted face plates on both sides
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        for k, x in enumerate([-1.45, -0.72, 0.0, 0.72, 1.45]):
            lb.slab("rib_%s_%d" % (tag, k), (x, sy * 0.55, 1.02),
                    (0.14, 0.12, 1.45), P["STEEL_D"], bevel=0.015,
                    rot=(sy * r(8), 0, 0))
            lb.rivet_line("rib_bolt_%s_%d" % (tag, k),
                          (x, sy * 0.60, 0.45), (x, sy * 0.51, 1.65),
                          5, P["STEEL_L"], size=0.026)
        lb.slab("face_plate_%s" % tag, (0.0, sy * 0.56, 1.02),
                (3.20, 0.08, 0.90), P["CONC"], bevel=0.02)
        lb.bolt_grid("plate_bolt_%s" % tag, 0.0, sy * 0.61, 1.02, 7, 3,
                     0.44, 0.28, P["STEEL_D"], size=0.024)
        # horizontal welded panel seams
        for j, z in enumerate([0.62, 1.42]):
            rc.rod("seam_%s_%d" % (tag, j), (-1.78, sy * 0.56, z),
                   (1.78, sy * 0.56, z), 0.018, P["STEEL_D"], vertices=6)
        lb.louvers("drain_%s" % tag, (0.0, sy * 0.62, 0.48),
                   (0.60, 0.10, 0.26), P, slats=4)
    # anti-infantry picket posts & barbed-wire coils on top
    for k, x in enumerate([-1.35, -0.45, 0.45, 1.35]):
        rc.rod("picket_%d" % k, (x, 0, 2.04), (x, 0, 2.42),
               0.028, P["STEEL_D"], vertices=8)
        rc.add_cone("picket_tip_%d" % k, (x, 0, 2.50), 0.05, 0.004, 0.16,
                    P["STEEL_L"], vertices=8)
    for k in range(3):
        x = -0.90 + k * 0.90
        rc.add_torus("wire_coil_%d" % k, (x, 0, 2.25), 0.42, 0.018,
                     P["STEEL_L"], rot=(0, r(90), 0), major_segments=20, minor_segments=6)
        rc.add_torus("wire_coil2_%d" % k, (x, 0, 2.35), 0.38, 0.016,
                     P["STEEL_D"], rot=(0, r(90), 0), major_segments=20, minor_segments=6)
    # extra bolted armor panels and barbed-wire helix
    for sy in (-1, 1):
        for k, x in enumerate([-1.10, 1.10]):
            lb.slab("extra_plate_%s_%d" % (sy, k), (x, sy * 0.58, 1.35),
                    (0.86, 0.08, 0.48), P["CONC_D"], bevel=0.02)
            lb.bolt_grid("extra_bolt_%s_%d" % (sy, k), x, sy * 0.63, 1.35,
                         3, 2, 0.28, 0.20, P["STEEL_L"], size=0.026)
    helix = []
    for k in range(49):
        t = k / 48.0
        x = -1.75 + t * 3.50
        a = t * math.pi * 8.0
        helix.append((x, math.cos(a) * 0.30, 2.22 + math.sin(a) * 0.12))
    rc.pipe("barbed_helix", helix, 0.014, P["STEEL_L"], bevel_res=2)
    for k in range(8):
        x = -1.55 + k * 0.44
        rc.rod("barb_%d" % k, (x, 0.30, 2.22), (x + 0.08, -0.30, 2.22),
               0.010, P["STEEL_D"], vertices=5)
    # snow drifts at base
    for k, x in enumerate([-1.55, 1.55]):
        lb.slab("snow_drift_%d" % k, (x, -0.72, 0.32),
                (0.75, 0.36, 0.16), P["SNOW"], bevel=0.07)
        lb.slab("snow_drift2_%d" % k, (x, 0.72, 0.32),
                (0.70, 0.34, 0.15), P["SNOW"], bevel=0.07)

    rc.finish_asset("nawall", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NAWEAP
def build_naweap():
    rc.reset_scene()
    P = lb.make_palette(3500)
    lb.chamfer_pad("weap_pad", 8.95, 5.45, 0.48, P)

    # main factory hall
    lb.slab("hall_body", (-1.10, 0.0, 3.15), (12.20, 8.80, 5.35),
            P["CONC_D"], bevel=0.10, wear=0.012, seed=961)
    lb.slab("hall_cornice", (-1.10, 0.0, 5.88), (12.50, 9.10, 0.24),
            P["STEEL_D"], bevel=0.03)
    # pitched snow-covered roof with ribs
    for sy in (-1, 1):
        lb.slab("roof_%s" % sy, (-1.10, sy * 2.25, 6.55),
                (12.40, 4.90, 0.22), P["SNOW"], bevel=0.05, rot=(sy * r(22), 0, 0))
        for k in range(7):
            x = -6.40 + k * 1.75
            rc.rod("roof_seam_%s_%d" % (sy, k),
                   (x, sy * 0.15, 7.58), (x, sy * 4.45, 5.85),
                   0.026, P["STEEL_D"], vertices=6)
    lb.slab("roof_ridge", (-1.10, 0, 7.62), (12.40, 0.36, 0.16),
            P["STEEL_L"], bevel=0.025)
    # three tall crimson louvered roof exhaust towers
    for k, x in enumerate([-4.50, -1.10, 2.30]):
        tag = "vent_tow_%d" % k
        lb.slab(tag + "_body", (x, -0.55, 7.25), (1.45, 1.35, 2.45),
                P["RED"], bevel=0.05)
        lb.slab(tag + "_cap", (x, -0.55, 8.55), (1.58, 1.48, 0.18),
                P["RED_L"], bevel=0.025)
        lb.slab(tag + "_snow", (x, -0.55, 8.68), (1.42, 1.32, 0.07),
                P["SNOW"], bevel=0.02)
        for j in range(5):
            lb.slab("%s_slat_%d" % (tag, j), (x, 0.16, 6.45 + j * 0.40),
                    (1.10, 0.08, 0.14), P["BLACK"], bevel=0.01)
        lb.slab(tag + "_band", (x, -0.55, 6.15), (1.55, 1.45, 0.16),
                P["STEEL_D"], bevel=0.02)

    # front (+X) four red armoured pillars with white accumulator tanks
    for k, y in enumerate([-3.55, -1.20, 1.20, 3.55]):
        tag = "pillar_%d" % k
        lb.slab(tag + "_pedestal", (5.55, y, 0.90), (1.35, 1.30, 0.80),
                P["RED"], bevel=0.05)
        lb.slab(tag + "_haz", (6.16, y, 0.62), (0.14, 1.15, 0.14),
                P["HAZ"], bevel=0.015)
        lb.slab(tag + "_mast", (5.30, y, 3.10), (0.55, 0.62, 3.85),
                P["RED_D"], bevel=0.035)
        lb.slab(tag + "_snow", (5.30, y, 5.08), (0.60, 0.68, 0.08),
                P["SNOW"], bevel=0.02)
        rc.lathe(tag + "_tank", [
            (0.0, 0.0), (0.40, 0.0), (0.44, 0.08), (0.42, 1.15),
            (0.34, 1.28), (0.0, 1.32),
        ], P["SNOW"], segments=20, loc=(5.48, y, 1.28))
        rc.add_torus(tag + "_tank_band", (5.48, y, 1.95), 0.43, 0.04,
                     P["STEEL_D"], major_segments=20, minor_segments=7)
        lb.louvers(tag + "_vent", (5.62, y, 3.55), (0.12, 0.44, 1.30), P, slats=8)
        lb.bolt_grid(tag + "_bolt", 5.58, y, 1.30, 2, 2, 0.32, 0.32,
                     P["STEEL_L"], size=0.026)

    # front drive-in garage door with red Soviet emblem and rails
    lb.slab("garage_frame", (5.10, 0, 2.55), (0.55, 3.00, 4.30),
            P["STEEL_D"], bevel=0.05)
    lb.slab("garage_door", (5.42, 0, 2.35), (0.18, 2.50, 3.85),
            P["BLACK"], bevel=0.02)
    for k in range(7):
        lb.slab("garage_slat_%d" % k, (5.52, 0, 0.75 + k * 0.50),
                (0.06, 2.35, 0.10), P["GUN"], bevel=0.01)
    lb.hammer_sickle("garage_emblem", (5.56, 0, 2.55), 0.62, P, normal="+X")
    lb.slab("garage_lintel", (5.20, 0, 4.72), (0.70, 3.20, 0.20),
            P["RED"], bevel=0.03)
    for sy in (-1, 1):
        lb.slab("rail_%s" % sy, (7.05, sy * 0.92, 0.56),
                (3.20, 0.14, 0.14), P["RED"], bevel=0.02)
        lb.slab("rail_base_%s" % sy, (7.05, sy * 0.92, 0.50),
                (3.20, 0.34, 0.08), P["STEEL_D"], bevel=0.015)
        for k in range(5):
            lb.slab("sleeper_%s_%d" % (sy, k), (5.85 + k * 0.60, sy * 0.92, 0.53),
                    (0.14, 0.40, 0.06), P["CONC_L"], bevel=0.01)

    # rear-left corner tower with onion dome and gold spire
    TX, TY = -6.35, 3.55
    prof = [(1.55, 0.48), (1.52, 1.40), (1.35, 4.80), (1.28, 6.90),
            (1.45, 7.10), (1.45, 7.35), (1.20, 7.50)]
    rc.lathe("weap_tower", prof, P["CONC"], segments=8,
             loc=(TX, TY, 0.0), rot=(0, 0, r(22.5)), smooth=False)
    rc.add_cyl("tower_red_band", (TX, TY, 6.95), 1.40, 0.28, P["RED"],
               vertices=8, bevel=0.02, rot=(0, 0, r(22.5)))
    rc.add_torus("tower_snow", (TX, TY, 7.42), 1.30, 0.06, P["SNOW"],
                 major_segments=8, minor_segments=7)
    lb.onion_dome("weap_dome", (TX, TY, 7.50), 1.25, 1.65, P, spire=0.95)
    lb.louvers("tower_vent", (TX + 1.35, TY, 5.50), (0.12, 0.85, 0.55), P, slats=5)
    # side pipe manifold and exhaust ducts
    for k in range(3):
        y = -2.20 + k * 1.20
        rc.pipe("side_pipe_%d" % k, [
            (-7.20, y, 0.70), (-7.20, y, 3.20),
            (-6.55, y, 3.90), (-5.80, y, 3.90),
        ], 0.12, P["STEEL_L"], bevel_res=3)
        rc.add_cyl("side_flange_%d" % k, (-7.20, y, 1.80), 0.19, 0.14,
                   P["STEEL_D"], vertices=14, bevel=0.01)
    rc.ladder("weap_ladder", (-7.25, -3.60, 0.55), 5.10, 0.48,
              P["STEEL_D"], rungs=14)
    for sy in (-1, 1):
        lb.floodlight("weap_lamp_%s" % sy, (5.75, sy * 2.40, 4.55), None, P, scale=0.60)

    rc.finish_asset("naweap", out_root=OUT_ROOT)


if __name__ == "__main__":
    builders = {"narefn": build_narefn, "natbnk": build_natbnk,
                "natech": build_natech, "nawall": build_nawall, "naweap": build_naweap}
    sel = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(builders)
    for key in sel:
        builders[key]()
