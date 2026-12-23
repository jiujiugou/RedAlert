"""P1 realistic Soviet/Yuri buildings batch B2-B: NAMISL, NANRCT, NAPOWR, NAPSIS, NARADR.

Run: "D:/Blender/blender.exe" --background --python ra2_assets/tools/p1_real_b2_b.py
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realistic_common as rc
import p1_real_b2_lib as lb

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
r = math.radians


# ---------------------------------------------------------------- NAMISL
def build_namisl():
    rc.reset_scene()
    P = lb.make_palette(2100)
    lb.chamfer_pad("silo_pad", 6.10, 6.10, 0.48, P)
    lb.railing("pad_rail", [(-5.55, -5.55, 0.52), (5.55, -5.55, 0.52),
                            (5.55, 5.55, 0.52), (-5.55, 5.55, 0.52),
                            (-5.55, -5.55, 0.52)], 0.85, P, post_step=1.5)

    # octagonal silo shaft: flared skirt, tall battered body, slanted crown
    def oct_ring(rad, z):
        return [(math.cos(i * math.pi / 4 + r(22.5)) * rad,
                 math.sin(i * math.pi / 4 + r(22.5)) * rad, z) for i in range(8)]

    shaft = lb.loft("silo_shaft", [
        oct_ring(4.25, 0.48), oct_ring(3.85, 1.25), oct_ring(3.30, 2.60),
        oct_ring(3.05, 5.40), oct_ring(2.95, 7.75), oct_ring(2.30, 9.25),
    ], P["STEEL_D"], smooth=False)
    rc.weathering_noise(shaft, amount=0.012, seed=601)
    for k, (z, rad) in enumerate([(2.60, 3.30), (5.40, 3.05), (7.75, 2.95)]):
        rc.lathe("silo_band_%d" % k, [(rad * 0.97, z), (rad * 1.02, z),
                                      (rad * 1.02, z + 0.16), (rad * 0.97, z + 0.16)],
                 P["BRASS"] if k != 1 else P["STEEL"], segments=8,
                 rot=(0, 0, r(22.5)), smooth=False)
        rc.lathe("silo_snow_%d" % k, [(rad * 1.00, z + 0.16), (rad * 1.00, z + 0.22),
                                      (rad * 0.94, z + 0.25)],
                 P["SNOW"], segments=8, rot=(0, 0, r(22.5)), smooth=False)
    # eight vertical buttress ribs with bolt rows
    for i in range(8):
        a = i * math.pi / 4 + r(22.5)
        ca, sa = math.cos(a), math.sin(a)
        rc.rod("silo_rib_%d" % i, (ca * 3.95, sa * 3.95, 1.0),
               (ca * 2.95, sa * 2.95, 7.75), 0.14, P["GUN"], vertices=8)
        lb.rivet_line("silo_rivet_%d" % i, (ca * 3.60, sa * 3.60, 2.0),
                      (ca * 3.02, sa * 3.02, 7.4), 8, P["STEEL_L"], size=0.028)

    # sloped crown with four prominent red louver strips flush on the roof faces
    for k, a in enumerate([r(-90), r(-45), r(0), r(45)]):
        ca, sa = math.cos(a), math.sin(a)
        tag = "crown_%d" % k
        lb.slab(tag + "_plate", (ca * 2.42, sa * 2.42, 8.52),
                (1.55, 0.86, 0.16), P["STEEL_D"], bevel=0.03, rot=(0, r(24), a))
        lb.slab(tag + "_red", (ca * 2.50, sa * 2.50, 8.58),
                (1.34, 0.68, 0.09), P["RED"], bevel=0.015, rot=(0, r(24), a))
        for j in range(4):
            t = (j - 1.5) * 0.28
            lb.slab("%s_slat_%d" % (tag, j),
                    (ca * 2.56 - sa * t, sa * 2.56 + ca * t, 8.64),
                    (0.09, 0.52, 0.05), P["RED_D"], bevel=0.008, rot=(0, r(24), a))
    rc.add_cyl("crown_cap", (0, 0, 9.32), 0.55, 0.20, P["STEEL_D"],
               vertices=8, bevel=0.02, rot=(0, 0, r(22.5)))
    rc.add_cone("crown_antenna", (0, 0, 9.72), 0.08, 0.008, 0.65, P["BRASS"], vertices=10)

    # huge red hammer & sickle on +X face
    lb.hammer_sickle("silo_emblem", (2.92, 0.0, 4.45), 1.35, P, normal="+X")

    # front red launch hatch / blast ramp (+X)
    lb.slab("hatch_surround", (4.05, 0.0, 1.45), (1.45, 2.85, 2.10),
            P["RED_D"], bevel=0.06, rot=(0, r(-16), 0))
    lb.slab("hatch_recess", (4.62, 0.0, 1.38), (0.30, 2.05, 1.70),
            P["BLACK"], bevel=0.02, rot=(0, r(-16), 0))
    lb.slab("hatch_door", (4.70, 0.0, 1.35), (0.16, 1.78, 1.48),
            P["RED"], bevel=0.02, rot=(0, r(-16), 0))
    lb.slab("hatch_ramp", (5.25, 0.0, 0.38), (1.90, 2.40, 0.18),
            P["CONC_L"], bevel=0.03, rot=(0, r(-12), 0))
    for k in range(5):
        lb.slab("hatch_tread_%d" % k, (4.65 + k * 0.28, 0.0, 0.48 - k * 0.06),
                (0.10, 2.10, 0.03), P["HAZ"] if k % 2 == 0 else P["BLACK"],
                bevel=0.005, rot=(0, r(-12), 0))
    lb.red_star("hatch_star", (4.80, 0.0, 1.45), 0.28, P, normal="+X")
    for sy in (-1, 1):
        lb.floodlight("hatch_lamp_%s" % sy, (4.45, sy * 1.65, 2.10), None, P, scale=0.55)

    # auxiliary tanks, crates, pipes & ladders on pad
    for sy in (-1, 1):
        tag = "aux_%s" % sy
        rc.add_cyl(tag + "_tank", (-4.45, sy * 2.35, 1.20), 0.62, 1.35,
                   P["STEEL"], vertices=20, bevel=0.02)
        rc.add_torus(tag + "_band", (-4.45, sy * 2.35, 1.35), 0.63, 0.05,
                     P["RED"], major_segments=20, minor_segments=7)
        rc.add_cyl(tag + "_cap", (-4.45, sy * 2.35, 1.92), 0.50, 0.12,
                   P["SNOW"], vertices=20, bevel=0.01)
        rc.pipe(tag + "_pipe", [
            (-4.45, sy * 2.35, 1.85), (-4.45, sy * 2.35, 2.35),
            (-3.55, sy * 2.35, 2.35), (-3.20, sy * 2.35, 2.60),
        ], 0.065, P["STEEL_D"], bevel_res=3)
        lb.slab(tag + "_crate", (-3.40, sy * 4.15, 0.85),
                (0.90, 0.72, 0.65), P["CONC_L"], bevel=0.03)
        lb.slab(tag + "_crate_snow", (-3.40, sy * 4.15, 1.20),
                (0.85, 0.68, 0.06), P["SNOW"], bevel=0.015)
    rc.ladder("silo_ladder", (3.20, -2.15, 0.55), 6.80, 0.48, P["STEEL_D"], rungs=18)

    rc.finish_asset("namisl", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NANRCT
def build_nanrct():
    rc.reset_scene()
    P = lb.make_palette(2200)
    lb.chamfer_pad("nrct_pad", 7.40, 7.40, 0.50, P)

    # three hyperbolic cooling towers: tall one at rear (+Y), two shorter in front (-Y)
    lb.cooling_tower("ctower_rear", (0.0, 2.35), 9.40, 2.85, 1.75, 2.10, P, vents=20, seed=701)
    lb.cooling_tower("ctower_left", (-4.10, -2.15), 6.50, 2.35, 1.42, 1.72, P, vents=16, seed=702)
    lb.cooling_tower("ctower_right", (4.10, -2.15), 6.50, 2.35, 1.42, 1.72, P, vents=16, seed=703)

    # central reactor core vessel (front-center, clearly visible)
    CY = -2.15
    rc.lathe("reactor_vessel", [
        (0.0, 0.50), (2.10, 0.50), (2.15, 0.75), (1.95, 0.95),
        (1.90, 2.55), (2.05, 2.70), (2.05, 2.95), (1.72, 3.05), (0.0, 3.05),
    ], P["CONC"], segments=32, loc=(0.0, CY, 0.0))
    rc.add_cyl("core_red_band", (0.0, CY, 2.85), 1.92, 0.38, P["RED"],
               vertices=32, bevel=0.02)
    rc.add_torus("core_red_rim", (0.0, CY, 3.06), 1.80, 0.08, P["RED_L"],
                 major_segments=32, minor_segments=8)
    rc.add_torus("core_snow_rim", (0.0, CY, 3.16), 1.70, 0.05, P["SNOW"],
                 major_segments=32, minor_segments=8)
    rc.add_cyl("core_glow", (0.0, CY, 3.30), 1.25, 0.55, P["GREEN"],
               vertices=24, bevel=0.02)
    rc.add_cyl("core_glow_cap", (0.0, CY, 3.62), 0.95, 0.16, P["CYAN"],
               vertices=24, bevel=0.02)
    rc.rivet_ring("core_bolts", (0.0, CY), 1.96, 2.45, 24, P["STEEL_L"], size=0.032)
    for i in range(8):
        a = i * math.pi / 4.0
        rc.add_box("core_fin_%d" % i, (math.cos(a) * 1.98, CY + math.sin(a) * 1.98, 1.75),
                   (0.18, 0.24, 1.70), P["STEEL_D"], bevel=0.02, rot=(0, 0, a))
        rc.add_box("core_red_tab_%d" % i,
                   (math.cos(a) * 2.05, CY + math.sin(a) * 2.05, 0.80),
                   (0.22, 0.30, 0.32), P["RED"], bevel=0.02, rot=(0, 0, a))

    # heavy U-shaped coolant arches between core and towers
    for i, (tx, ty) in enumerate([(0.0, 2.35), (-4.10, -2.15), (4.10, -2.15)]):
        for side in (-1, 1):
            p0 = (side * 0.95, CY, 2.45)
            p1 = (tx + side * 0.85, ty, 4.30)
            lb.arch_pipe("coolant_arch_%d_%s" % (i, side), p0, p1, 1.85, 0.16,
                         P, segs=14, mat=P["STEEL_L"])
    # three smaller U-loops over the glowing core
    for i, a in enumerate([0.0, r(120), r(240)]):
        ca, sa = math.cos(a), math.sin(a)
        p0 = (ca * 1.25, CY + sa * 1.25, 2.75)
        p1 = (-ca * 1.25, CY - sa * 1.25, 2.75)
        pts = []
        for k in range(13):
            t = k / 12.0
            p = Vector(p0).lerp(Vector(p1), t)
            p.z += 2.20 * math.sin(math.pi * t)
            pts.append(tuple(p))
        rc.pipe("core_loop_%d" % i, pts, 0.12, P["SNOW"], bevel_res=4)
        rc.pipe("core_loop_inner_%d" % i, pts, 0.07, P["STEEL_L"], bevel_res=3)
    # red vertical vent rods and service ladders
    for i, (tx, ty) in enumerate([(-4.10, -2.15), (4.10, -2.15)]):
        rc.rod("red_rod_%d" % i, (tx * 0.58, -4.55, 3.40),
               (tx * 0.58, -4.55, 5.10), 0.06, P["RED"], vertices=8)
        rc.add_sphere("red_tip_%d" % i, (tx * 0.58, -4.55, 5.15),
                      0.11, P["ORANGE"], segments=10, rings=6)
    rc.ladder("core_ladder", (0.0, -4.35, 0.55), 2.45, 0.46, P["STEEL_D"], rungs=8)
    for sy in (-1, 1):
        lb.louvers("nrct_vent_%s" % sy, (sy * 6.10, 0.80, 0.95),
                   (0.16, 1.10, 0.55), P, slats=5)

    rc.finish_asset("nanrct", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NAPOWR
def build_napowr():
    rc.reset_scene()
    P = lb.make_palette(2300)
    lb.chamfer_pad("powr_pad", 5.85, 4.15, 0.48, P)

    # two tall tapered brick/concrete towers with red caps & snow tops
    for sy in (-1, 1):
        tx, ty = -1.75, sy * 2.85
        tag = "ptow_%s" % sy
        rings = []
        for z, h in [(0.48, 1.05), (1.40, 0.98), (3.80, 0.86), (5.70, 0.80), (6.05, 0.86)]:
            rings.append([(tx + u, ty + v, z) for u, v in
                          [(-h, -h), (h, -h), (h, h), (-h, h)]])
        tower = lb.loft(tag + "_body", rings, P["RUST"], smooth=False)
        rc.weathering_noise(tower, amount=0.012, seed=721 + (1 if sy > 0 else 0))
        lb.slab(tag + "_red_cap", (tx, ty, 6.22), (1.84, 1.84, 0.40),
                P["RED"], bevel=0.03)
        lb.slab(tag + "_snow", (tx, ty, 6.46), (1.74, 1.74, 0.08),
                P["SNOW"], bevel=0.025)
        for sx in (-1, 1):
            lb.slab("%s_rib_%s" % (tag, sx), (tx + sx * 0.92, ty, 3.30),
                    (0.16, 1.65, 5.40), P["CONC_D"], bevel=0.02)
            lb.rivet_line("%s_bolt_%s" % (tag, sx),
                          (tx + sx * 1.01, ty - 0.55, 1.0),
                          (tx + sx * 1.01, ty - 0.55, 5.7), 8, P["STEEL_L"], size=0.026)
        lb.louvers(tag + "_vent", (tx + 1.02, ty, 2.20), (0.12, 0.95, 0.60), P, slats=6)
        rc.pipe(tag + "_pipe", [
            (tx + 1.05, ty - sy * 0.65, 0.75), (tx + 1.05, ty - sy * 0.65, 4.70),
            (tx + 0.55, ty - sy * 0.65, 5.20), (tx + 0.20, ty - sy * 0.65, 5.20),
        ], 0.075, P["STEEL_D"], bevel_res=3)
        rc.ladder(tag + "_ladder", (tx - 1.12, ty, 0.55), 5.35, 0.44,
                  P["STEEL_D"], rungs=13)

    # central Tesla coil stack and big ivory dome
    rc.lathe("coil_base", [
        (0.0, 0.48), (2.30, 0.48), (2.35, 0.68), (2.10, 0.82),
        (1.50, 0.95), (1.35, 1.15), (0.0, 1.15),
    ], P["STEEL_D"], segments=32)
    rc.add_cyl("coil_column", (0.55, 0, 1.85), 0.85, 1.45, P["BLACK"],
               vertices=24, bevel=0.02)
    for k in range(5):
        z = 1.32 + k * 0.30
        rc.add_torus("coil_ring_%d" % k, (0.55, 0, z), 0.96 - k * 0.03, 0.075,
                     P["CYAN"] if k % 2 == 0 else P["STEEL_L"],
                     major_segments=28, minor_segments=8)
    rim = rc.add_cyl("coil_platform", (0.55, 0, 2.62), 1.42, 0.16, P["STEEL_L"],
                     vertices=28, bevel=0.02)
    rc.rivet_ring("coil_bolts", (0.55, 0), 1.30, 2.71, 20, P["STEEL_D"], size=0.028)
    # big spherical dome
    DZ = 4.10
    DR = 2.10
    prof = [(max(0.0, math.sin(r(180 - 180 * k / 18)) * DR),
             DZ - math.cos(r(180 - 180 * k / 18)) * DR) for k in range(19)]
    dome = rc.lathe("tesla_dome", prof, P["SNOW"], segments=40, loc=(0.55, 0, 0))
    rc.weathering_noise(dome, amount=0.008, seed=750)
    rc.add_torus("dome_equator", (0.55, 0, DZ), DR * 0.995, 0.055, P["STEEL_D"],
                 major_segments=40, minor_segments=8)
    for i in range(8):
        a = i * math.pi / 4.0
        rc.rod("dome_seam_%d" % i,
               (0.55 + math.cos(a) * DR * 0.98, math.sin(a) * DR * 0.98, DZ),
               (0.55 + math.cos(a) * DR * 0.55, math.sin(a) * DR * 0.55, DZ + DR * 0.82),
               0.024, P["IVORY_D"], vertices=6)
    rc.add_cyl("dome_cap", (0.55, 0, DZ + DR + 0.05), 0.36, 0.16, P["STEEL_D"],
               vertices=16, bevel=0.015)
    rc.add_cone("dome_antenna", (0.55, 0, DZ + DR + 0.45), 0.07, 0.005, 0.70,
                P["BRASS"], vertices=10)

    # front sloped red louver wings
    for sy in (-1, 1):
        tag = "wing_%s" % sy
        lb.slab(tag + "_base", (3.05, sy * 2.25, 0.88), (1.65, 1.55, 0.72),
                P["CONC_L"], bevel=0.05, rot=(0, r(-18), 0))
        lb.slab(tag + "_red", (2.85, sy * 2.25, 1.72), (1.35, 1.35, 0.72),
                P["RED"], bevel=0.04, rot=(0, r(-28), 0))
        lb.slab(tag + "_snow", (2.60, sy * 2.25, 2.12), (1.20, 1.22, 0.08),
                P["SNOW"], bevel=0.02, rot=(0, r(-28), 0))
        lb.louvers(tag + "_vent", (3.52, sy * 2.25, 1.45),
                   (0.14, 1.00, 0.50), P, slats=6, rot=(0, r(-28), 0))
        lb.slab(tag + "_haz", (3.80, sy * 2.25, 0.58), (0.22, 1.25, 0.14),
                P["HAZ"], bevel=0.015)
    lb.louvers("front_vent", (3.85, 0.0, 1.35), (0.16, 1.40, 0.70), P, slats=7)
    for sy in (-1, 1):
        rc.pipe("ground_conduit_%s" % sy, [
            (1.40, sy * 3.60, 0.65), (2.40, sy * 3.60, 0.65),
            (2.40, sy * 2.80, 1.10), (2.10, sy * 2.80, 1.60),
        ], 0.08, P["STEEL_D"], bevel_res=3)
    lb.floodlight("powr_lamp", (3.70, 0.0, 2.20), None, P, scale=0.55)

    rc.finish_asset("napowr", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NAPSIS
def build_napsis():
    rc.reset_scene()
    P = lb.make_palette(2400)
    lb.chamfer_pad("psis_pad", 4.30, 4.30, 0.48, P)

    # two tall dark sensor towers with red caps
    for sy in (-1, 1):
        tx, ty = -1.20, sy * 2.45
        tag = "ptow_%s" % sy
        rings = []
        for z, hx, hy in [(0.48, 0.72, 0.72), (1.60, 0.66, 0.66),
                          (4.40, 0.56, 0.56), (5.10, 0.62, 0.62)]:
            rings.append([(tx + u, ty + v, z) for u, v in
                          [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]])
        tower = lb.loft(tag + "_body", rings, P["CONC_D"], smooth=False)
        rc.weathering_noise(tower, amount=0.010, seed=771 + (1 if sy > 0 else 0))
        lb.slab(tag + "_red_cap", (tx, ty, 5.24), (1.36, 1.36, 0.28),
                P["RED"], bevel=0.025)
        lb.slab(tag + "_snow", (tx, ty, 5.42), (1.28, 1.28, 0.06),
                P["SNOW"], bevel=0.015)
        for k in range(3):
            z = 1.40 + k * 1.15
            lb.slab("%s_band_%d" % (tag, k), (tx, ty, z), (1.40, 1.40, 0.10),
                    P["STEEL_D"], bevel=0.015)
        for sx in (-1, 1):
            rc.rod("%s_rib_%s" % (tag, sx), (tx + sx * 0.68, ty, 0.75),
                   (tx + sx * 0.56, ty, 4.95), 0.055, P["STEEL_L"], vertices=8)
        lb.louvers(tag + "_vent", (tx + 0.72, ty, 2.80), (0.12, 0.72, 0.48),
                   P, slats=5)
        rc.pipe(tag + "_pipe", [
            (tx - 0.72, ty - sy * 0.42, 0.70), (tx - 0.92, ty - sy * 0.42, 3.20),
            (tx - 0.72, ty - sy * 0.42, 4.60), (tx - 0.30, ty - sy * 0.42, 4.60),
        ], 0.075, P["STEEL"], bevel_res=3)
        rc.ladder(tag + "_ladder", (tx - 0.82, ty, 0.55), 4.40, 0.40,
                  P["STEEL_D"], rungs=11)

    # central cream-white psychic dome with panel seams
    DZ = 3.15
    DR = 1.68
    rc.lathe("dome_base", [
        (0.0, 0.48), (1.78, 0.48), (1.82, 0.68), (1.60, 0.86),
        (1.42, 1.25), (0.0, 1.25),
    ], P["STEEL_D"], segments=28, loc=(0.55, 0, 0))
    prof = [(max(0.0, math.sin(r(180 - 180 * k / 16)) * DR),
             DZ - math.cos(r(180 - 180 * k / 16)) * DR * 0.94) for k in range(17)]
    dome = rc.lathe("psyche_dome", prof, P["IVORY"], segments=36, loc=(0.55, 0, 0))
    rc.weathering_noise(dome, amount=0.008, seed=780)
    rc.add_torus("dome_band", (0.55, 0, DZ), DR * 0.98, 0.05, P["STEEL_D"],
                 major_segments=36, minor_segments=8)
    for i in range(8):
        a = i * math.pi / 4.0
        for k in range(3):
            p0 = (0.55 + math.cos(a) * math.sin(r(30 + 30 * k)) * DR * 1.01,
                  math.sin(a) * math.sin(r(30 + 30 * k)) * DR * 1.01,
                  DZ + math.cos(r(30 + 30 * k)) * DR * 0.94 * 1.01)
            p1 = (0.55 + math.cos(a) * math.sin(r(30 + 30 * (k + 1))) * DR * 1.01,
                  math.sin(a) * math.sin(r(30 + 30 * (k + 1))) * DR * 1.01,
                  DZ + math.cos(r(30 + 30 * (k + 1))) * DR * 0.94 * 1.01)
            rc.rod("dome_seam_%d_%d" % (i, k), p0, p1, 0.022, P["IVORY_D"], vertices=6)
    rc.add_cyl("dome_crest", (0.55, 0, DZ + DR * 0.94 + 0.08), 0.30, 0.16,
               P["STEEL_D"], vertices=16, bevel=0.015)
    rc.add_sphere("dome_crest_orb", (0.55, 0, DZ + DR * 0.94 + 0.28),
                  0.13, P["CYAN"], segments=12, rings=7)

    # front blue glowing psychic emitter dish
    EX, EY, EZ = 2.55, 0.0, 1.42
    rc.add_cyl("emitter_pedestal", (EX - 0.35, EY, 0.95), 0.88, 0.78,
               P["STEEL_D"], vertices=24, bevel=0.02)
    tilt = r(24)
    rot = (0, r(90) - tilt, 0)
    rc.add_cyl("emitter_dish", (EX, EY, EZ), 1.18, 0.16, P["GUN"],
               vertices=32, bevel=0.03, rot=rot)
    rc.add_torus("emitter_outer", (EX + 0.05, EY, EZ + 0.05), 1.14, 0.07,
                 P["CYAN"], rot=rot, major_segments=32, minor_segments=8)
    rc.add_torus("emitter_mid", (EX + 0.10, EY, EZ + 0.10), 0.74, 0.055,
                 P["CYAN_LIGHT"] if "CYAN_LIGHT" in P else P["GREEN"],
                 rot=rot, major_segments=28, minor_segments=8)
    rc.add_sphere("emitter_core", (EX + 0.16, EY, EZ + 0.16), 0.34, P["CYAN"],
                  segments=16, rings=9)
    for i in range(8):
        a = i * math.pi / 4.0
        rc.rod("emitter_spoke_%d" % i,
               (EX + 0.03, EY + math.cos(a) * 0.30, EZ + math.sin(a) * 0.30),
               (EX + 0.03, EY + math.cos(a) * 1.10, EZ + math.sin(a) * 1.10),
               0.024, P["STEEL_L"], vertices=6)
    # sloped red vent wings around emitter
    for sy in (-1, 1):
        tag = "wing_%s" % sy
        lb.slab(tag + "_base", (2.45, sy * 2.25, 0.90), (1.60, 1.30, 0.72),
                P["CONC_L"], bevel=0.04, rot=(0, r(-18), 0))
        lb.slab(tag + "_red", (2.35, sy * 2.25, 1.60), (1.25, 1.15, 0.56),
                P["RED"], bevel=0.03, rot=(0, r(-28), 0))
        lb.slab(tag + "_snow", (2.15, sy * 2.25, 1.92), (1.15, 1.08, 0.06),
                P["SNOW"], bevel=0.015, rot=(0, r(-28), 0))
        lb.louvers(tag + "_vent", (2.95, sy * 2.25, 1.38),
                   (0.12, 0.85, 0.42), P, slats=5, rot=(0, r(-28), 0))
        lb.slab(tag + "_haz", (3.10, sy * 2.25, 0.62), (0.22, 0.95, 0.10),
                P["HAZ"], bevel=0.01)
    lb.floodlight("psis_lamp", (3.30, 0.0, 0.95), None, P, scale=0.48)

    rc.finish_asset("napsis", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NARADR
def build_naradr():
    rc.reset_scene()
    P = lb.make_palette(2500)
    lb.chamfer_pad("radar_pad", 4.05, 4.05, 0.45, P)

    # central cylindrical radar drum
    rc.lathe("radar_drum", [
        (0.0, 0.45), (2.10, 0.45), (2.15, 0.62), (2.02, 0.78),
        (1.98, 1.92), (2.10, 2.05), (2.10, 2.25), (1.85, 2.35), (0.0, 2.35),
    ], P["STEEL_D"], segments=36)
    rc.add_cyl("drum_red_band", (0, 0, 2.05), 2.10, 0.26, P["RED"],
               vertices=36, bevel=0.015)
    rc.add_torus("drum_snow", (0, 0, 2.35), 1.90, 0.055, P["SNOW"],
                 major_segments=36, minor_segments=8)
    lb.ribbed_band("drum_ribs", (0, 0), 2.00, 1.28, 1.10, 16, P,
                   rib_w=0.16, rib_t=0.08, mat=P["GUN"])
    rc.rivet_ring("drum_bolts", (0, 0), 2.06, 2.22, 24, P["STEEL_L"], size=0.030)

    # four sloped red armoured buttress fins with vents
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        tag = "fin_%d" % i
        lb.slab(tag + "_mass", (ca * 2.50, sa * 2.50, 0.95),
                (1.35, 0.90, 1.15), P["RED"], bevel=0.04, rot=(0, r(-22), a))
        lb.slab(tag + "_snow", (ca * 2.35, sa * 2.35, 1.52),
                (1.20, 0.82, 0.07), P["SNOW"], bevel=0.02, rot=(0, r(-22), a))
        lb.louvers(tag + "_vent", (ca * 3.05, sa * 3.05, 0.72),
                   (0.12, 0.66, 0.42), P, slats=5, rot=(0, 0, a))
        lb.bolt_grid(tag + "_bolt", ca * 2.50, sa * 2.50, 1.56, 2, 2, 0.36, 0.24,
                     P["STEEL_L"])
        lb.slab(tag + "_haz", (ca * 3.32, sa * 3.32, 0.56), (0.20, 0.80, 0.10),
                P["HAZ"], bevel=0.01, rot=(0, 0, a))

    # rotating turntable & lattice mast
    rc.add_cyl("mast_base", (0, 0, 2.50), 1.35, 0.32, P["STEEL_D"],
               vertices=28, bevel=0.02)
    rc.add_cyl("mast_column", (0, 0, 4.45), 0.32, 3.70, P["GUN"],
               vertices=16, bevel=0.02)
    for k in range(3):
        z = 3.25 + k * 1.25
        rc.add_cyl("mast_collar_%d" % k, (0, 0, z), 0.45, 0.14, P["STEEL_L"],
                   vertices=16, bevel=0.012)
    # four-leg truss around the mast
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        rc.rod("truss_leg_%d" % i, (ca * 1.05, sa * 1.05, 2.62),
               (ca * 0.42, sa * 0.42, 6.15), 0.055, P["STEEL_D"], vertices=8)
        for k in range(4):
            z0 = 2.80 + k * 0.82
            z1 = z0 + 0.82
            ra = 1.05 + (0.42 - 1.05) * ((z0 - 2.62) / 3.53)
            rb = 1.05 + (0.42 - 1.05) * ((z1 - 2.62) / 3.53)
            a2 = a + math.pi / 2.0
            rc.rod("truss_diag_%d_%d" % (i, k), (ca * ra, sa * ra, z0),
                   (math.cos(a2) * rb, math.sin(a2) * rb, z1), 0.024,
                   P["STEEL_L"], vertices=6)
    # main parabolic dish
    lb.parabolic_dish("main_dish", (0.35, 0.0, 7.05), 2.35, 0.72,
                      P["SNOW"], P, tilt=r(18), yaw=r(0), ribs=12)
    rc.add_cyl("dish_neck", (0, 0, 6.25), 0.34, 0.30, P["STEEL_D"],
               vertices=16, bevel=0.015)
    # smaller secondary dish
    lb.parabolic_dish("sub_dish", (1.55, -0.75, 4.65), 0.85, 0.28,
                      P["IVORY"], P, tilt=r(-6), yaw=r(-20), ribs=8)
    rc.rod("sub_dish_arm", (0.20, -0.30, 4.15), (1.25, -0.68, 4.55),
           0.075, P["STEEL_D"], vertices=8)
    # warning beacon, ladder, guy wires
    rc.add_cyl("beacon_post", (0, 0, 6.45), 0.05, 0.45, P["STEEL_D"], vertices=8)
    rc.add_sphere("beacon", (0, 0, 6.72), 0.12, P["ORANGE"], segments=10, rings=6)
    rc.ladder("radar_ladder", (-2.05, 0.0, 0.50), 1.85, 0.42, P["STEEL_D"], rungs=6)
    for i, a in enumerate([0.0, r(90), r(180), r(270)]):
        rc.rod("guy_%d" % i, (math.cos(a) * 3.20, math.sin(a) * 3.20, 0.52),
               (math.cos(a) * 0.40, math.sin(a) * 0.40, 5.60), 0.016,
               P["STEEL_L"], vertices=5)

    rc.finish_asset("naradr", out_root=OUT_ROOT)


if __name__ == "__main__":
    builders = {"namisl": build_namisl, "nanrct": build_nanrct,
                "napowr": build_napowr, "napsis": build_napsis, "naradr": build_naradr}
    sel = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(builders)
    for key in sel:
        builders[key]()
