"""P1 realistic batch D: YAPPET, YAPSYT, YAREFN (Blender 5.3)."""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realistic_common as rc
import p1_real_c3_lib as L

R = L.R
OUT = L.OUT_ROOT


def build_yappet():
    rc.reset_scene()
    M = L.make_mats(10)
    # 3x3 foundation: heavy armoured octagonal-ish plinth
    top = L.base_slab("pup", 11.0, 11.0, 0.50, M, trim="RED")

    # four sweeping bronze diagonal buttress legs with gold spines
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = "leg_%s%s" % (sx, sy)
            p0 = (sx * 4.30, sy * 4.30, 0.62)
            p1 = (sx * 2.05, sy * 2.05, 6.35)
            L.armored_leg(tag, p0, p1, 0.95, 0.95, M, "BRONZE", "RED", 4)
            L.pipe_run(tag + "_spine", [
                (sx * 4.65, sy * 4.10, 0.72), (sx * 3.60, sy * 3.40, 2.80),
                (sx * 2.45, sy * 2.40, 5.45), (sx * 1.90, sy * 1.90, 6.70),
            ], 0.09, M, "GOLD", True)
            rc.add_box(tag + "_foot", (sx * 4.30, sy * 4.30, 0.80),
                       (1.35, 1.35, 0.42), M["STEEL_D"], bevel=0.05)
            rc.add_box(tag + "_foot_red", (sx * 4.75, sy * 4.75, 0.98),
                       (0.45, 0.45, 0.20), M["RED"], bevel=0.03)
            L.bolt_row(tag + "_bolt", (sx * 4.30 - 0.45, sy * 4.30 + 0.55, 0.80),
                       (sx * 4.30 + 0.45, sy * 4.30 + 0.55, 0.80), 4, M, 0.04)

    # giant organic-armoured gold/tan brain dome, lathed
    dome = rc.lathe("pup_dome", [
        (0.0, 0.58), (2.85, 0.58), (3.05, 0.88), (3.20, 1.55),
        (3.30, 2.55), (3.18, 3.55), (3.22, 4.10), (3.00, 4.65),
        (2.75, 5.35), (2.50, 6.05), (2.10, 6.65), (1.55, 7.10),
        (1.05, 7.35), (0.0, 7.40),
    ], M["SAND"], segments=40)
    rc.weathering_noise(dome, amount=0.018, seed=1010)
    # crimson waist band
    rc.add_torus("pup_red_band", (0, 0, 4.35), 3.12, 0.18,
                 M["RED"], major_segments=40, minor_segments=8)
    rc.add_torus("pup_band_trim", (0, 0, 4.58), 3.05, 0.055,
                 M["GOLD"], major_segments=40, minor_segments=6)
    # vertical bronze ribs dividing dome into armoured lobes
    for i in range(12):
        a = i * math.pi / 6.0
        pts = []
        for k, (rad, z) in enumerate([(3.10, 0.95), (3.28, 2.10), (3.20, 3.55),
                                      (3.04, 4.55), (2.68, 5.55), (2.05, 6.65)]):
            pts.append((math.cos(a) * rad, math.sin(a) * rad, z))
        L.pipe_run("pup_rib_%02d" % i, pts, 0.062, M, "BRONZE", False, 3)
        for k in (1, 3, 4):
            rc.add_sphere("pup_rib_bolt_%d_%d" % (i, k), pts[k], 0.085,
                          M["GOLD"], segments=8, rings=5)
    # front armoured visor slit
    rc.add_box("pup_visor", (2.90, 0.0, 2.60), (0.55, 1.90, 0.55),
               M["BLACK"], bevel=0.05)
    rc.add_box("pup_visor_glow", (3.15, 0.0, 2.60), (0.10, 1.40, 0.22),
               M["RED"], bevel=0.02)
    rc.add_box("pup_visor_brow", (3.05, 0.0, 2.98), (0.45, 2.10, 0.16),
               M["GOLD"], bevel=0.03)

    # dark upper control head with red eye and curved horns
    rc.lathe("pup_head", [
        (0.0, 7.20), (1.30, 7.20), (1.35, 7.45), (1.18, 7.65),
        (1.02, 8.60), (1.12, 8.85), (1.12, 9.05), (0.70, 9.20),
        (0.0, 9.20),
    ], M["STEEL_D"], segments=28)
    rc.add_cyl("pup_eye_ring", (0.92, 0.0, 8.30), 0.42, 0.22,
               M["RED"], axis="X", vertices=20, bevel=0.02)
    rc.add_cyl("pup_eye", (1.05, 0.0, 8.30), 0.28, 0.08,
               M["RED_L"], axis="X", vertices=20, bevel=0.01)
    for sy in (-1, 1):
        L.pipe_run("pup_horn_%s" % sy, [
            (0.0, sy * 0.95, 8.90), (0.0, sy * 1.55, 9.55),
            (0.0, sy * 1.70, 10.25), (0.0, sy * 1.25, 10.65),
        ], 0.11, M, "BLACK", True, 5)
        rc.add_cone("pup_horn_tip_%s" % sy, (0.0, sy * 1.22, 10.90),
                    0.14, 0.01, 0.55, M["GOLD"], vertices=10)
        L.louvers("pup_vent_%s" % sy, (2.40, sy * 2.60, 1.65),
                  (0.90, 0.26, 0.75), 4, M, "BLACK", "STEEL_D", "Y")
        L.pipe_run("pup_pipe_%s" % sy, [
            (-2.60, sy * 2.60, 0.75), (-2.60, sy * 2.60, 1.80),
            (-2.20, sy * 2.20, 2.60),
        ], 0.075, M, "BRASS")
    L.spire("pup_antenna", (0, 0, 9.15), 2.40, M, "STEEL_D", "GOLD", 3)
    rc.ladder("pup_ladder", (3.10, 2.30, 0.70), 4.20, 0.44,
              M["STEEL_D"], rungs=8)
    rc.finish_asset("yappet", out_root=OUT)


def build_yapsyt():
    rc.reset_scene()
    M = L.make_mats(11)
    # 1x1 foundation: octagonal plinth
    L.round_base("psyt", 1.90, 0.40, M, "RED", 8)
    # tapered octagonal pedestal with red vertical fins
    L.tapered_prism("psyt_pedestal", 0, 0, 0.48, 3.10, 1.32, 0.92,
                    8, M, "BRONZE", rot=R(22.5), rings=5)
    for k in range(8):
        a = k * math.pi / 4.0
        rc.add_box("psyt_fin_%d" % k,
                   (math.cos(a) * 1.25, math.sin(a) * 1.25, 1.65),
                   (0.18, 0.28, 2.10), M["RED"], bevel=0.02,
                   rot=(0, -R(6), a))
    rc.add_torus("psyt_pedestal_band", (0, 0, 2.85), 0.98, 0.075,
                 M["GOLD"], major_segments=24, minor_segments=6)
    rc.rivet_ring("psyt_pedestal_bolt", (0, 0), 1.28, 0.56, 16,
                  M["STEEL_L"], size=0.038)

    # six fluted dark columns around a central mast
    rc.lathe("psyt_mast", [
        (0.0, 2.90), (0.62, 2.90), (0.58, 3.30), (0.46, 3.60),
        (0.42, 6.60), (0.52, 6.85), (0.52, 7.10), (0.0, 7.10),
    ], M["STEEL_D"], segments=20)
    for k in range(6):
        a = k * math.pi / 3.0
        px, py = math.cos(a) * 0.98, math.sin(a) * 0.98
        tag = "col_%d" % k
        rc.lathe(tag + "_shaft", [
            (0.0, 2.95), (0.24, 2.95), (0.22, 3.25), (0.17, 3.50),
            (0.17, 6.35), (0.22, 6.55), (0.22, 6.75), (0.0, 6.75),
        ], M["BLACK"], segments=14, loc=(px, py, 0.0))
        rc.add_cyl(tag + "_base", (px, py, 3.15), 0.28, 0.20,
                   M["GOLD"], vertices=14, bevel=0.02)
        rc.add_cyl(tag + "_cap", (px, py, 6.78), 0.26, 0.18,
                   M["GOLD"], vertices=14, bevel=0.02)
        for j in range(3):
            z = 3.85 + j * 0.92
            rc.add_torus("%s_ring_%d" % (tag, j), (px, py, z), 0.19, 0.035,
                         M["STEEL_L"], major_segments=14, minor_segments=6)
        rc.add_sphere(tag + "_tip", (px, py, 6.95), 0.075,
                      M["RED"], segments=8, rings=5)

    # crimson crown & mid rings
    rc.add_torus("psyt_red_ring_low", (0, 0, 4.35), 0.98, 0.105,
                 M["RED"], major_segments=28, minor_segments=8)
    rc.add_torus("psyt_red_ring_high", (0, 0, 6.25), 0.96, 0.085,
                 M["RED"], major_segments=28, minor_segments=8)
    # golden curved arcs framing the column cluster
    for k in range(2):
        a0 = k * math.pi / 2.0
        pts = []
        for j in range(13):
            t = j / 12.0
            a = a0 + (t - 0.5) * math.pi
            rad = 1.38 + 0.15 * math.sin(t * math.pi)
            pts.append((math.cos(a) * rad, math.sin(a) * rad,
                        3.10 + 2.20 * math.sin(t * math.pi)))
        L.pipe_run("psyt_arc_%d" % k, pts, 0.065, M, "GOLD", True, 4)
    # crown hub and tall barbed spire
    rc.add_cyl("psyt_crown_hub", (0, 0, 7.20), 0.62, 0.40,
               M["GOLD"], vertices=16, bevel=0.03)
    rc.add_cyl("psyt_crown_red", (0, 0, 7.48), 0.48, 0.20,
               M["RED"], vertices=16, bevel=0.02)
    L.spire("psyt_spire", (0, 0, 7.55), 3.40, M, "BLACK", "GOLD", 4)
    for sy in (-1, 1):
        rc.add_box("psyt_barb_%s" % sy, (0.0, sy * 0.30, 8.55),
                   (0.08, 0.42, 0.65), M["STEEL_D"], bevel=0.01,
                   rot=(sy * R(18), 0, 0))
    for k in range(4):
        a = k * math.pi / 2.0 + R(45)
        L.pipe_run("psyt_conduit_%d" % k, [
            (math.cos(a) * 1.30, math.sin(a) * 1.30, 0.60),
            (math.cos(a) * 1.15, math.sin(a) * 1.15, 2.30),
            (math.cos(a) * 0.80, math.sin(a) * 0.80, 3.20),
        ], 0.038, M, "BRASS", False)
    rc.finish_asset("yapsyt", out_root=OUT)


def build_yarefn():
    rc.reset_scene()
    M = L.make_mats(12)
    # 2x2 foundation: rugged ore-processing platform
    top = L.base_slab("refn", 8.4, 8.4, 0.46, M, trim="GOLD")
    # bronze perimeter truss frame
    for sx in (-1, 1):
        for sy in (-1, 1):
            L.armored_leg("refn_corner_%s%s" % (sx, sy),
                          (sx * 3.75, sy * 3.75, 0.56),
                          (sx * 3.20, sy * 3.20, 2.40),
                          0.32, 0.32, M, "BRONZE", "GOLD", 2)
    for sy in (-1, 1):
        L.armored_leg("refn_side_%s" % sy,
                      (-3.40, sy * 3.40, 2.35),
                      (3.40, sy * 3.40, 2.35),
                      0.24, 0.24, M, "BRONZE", "STEEL_D", 3)

    # four tall dark steel smokestacks with crimson collars
    stack_specs = [(-1.65, -1.55, 4.85), (-1.65, 1.55, 4.45),
                   (0.25, -1.50, 5.45), (0.25, 1.50, 4.95)]
    for k, (px, py, h) in enumerate(stack_specs):
        tag = "stack_%d" % k
        rc.lathe(tag + "_body", [
            (0.0, 0.55), (0.82, 0.55), (0.86, 0.72), (0.76, 0.90),
            (0.68, 1.40), (0.64, h - 0.40), (0.76, h - 0.16),
            (0.76, h), (0.58, h), (0.58, h - 0.22), (0.0, h - 0.22),
        ], M["STEEL_D"], segments=24, loc=(px, py, 0.0))
        rc.add_cyl(tag + "_red", (px, py, 2.25 + k * 0.18), 0.72, 0.26,
                   M["RED"], vertices=24, bevel=0.02)
        rc.add_torus(tag + "_rim", (px, py, h - 0.04), 0.76, 0.055,
                     M["GOLD"], major_segments=24, minor_segments=6)
        for j in range(2):
            rc.add_torus("%s_band_%d" % (tag, j),
                         (px, py, 1.30 + j * (h - 1.80)), 0.69,
                         0.035, M["STEEL_L"], major_segments=24, minor_segments=6)
        rc.rivet_ring(tag + "_bolt", (px, py), 0.84, 0.74, 12,
                      M["STEEL_L"], size=0.032)
        L.pipe_run(tag + "_pipe", [
            (px, py + 0.72, 1.10), (px, py + 0.95, 1.10),
            (px, py + 0.95, 0.68),
        ], 0.055, M, "BRASS", False)

    # front gold sloped processing house with louvered vents
    rc.add_box("proc_house", (2.15, -0.35, 1.55), (2.20, 3.90, 2.00),
               M["GOLD"], bevel=0.10)
    rc.add_box("proc_roof", (2.15, -0.35, 2.62), (2.35, 4.05, 0.20),
               M["OCHRE"], bevel=0.04, rot=(0, R(10), 0))
    rc.add_box("proc_red", (3.26, -0.35, 1.80), (0.14, 2.10, 0.55),
               M["RED"], bevel=0.02)
    L.louvers("proc_vent", (3.26, -0.35, 1.18), (0.18, 2.60, 0.65),
              5, M, "BLACK", "STEEL_D", "X")
    L.bolt_row("proc_bolt", (3.28, -1.60, 2.35),
               (3.28, 1.00, 2.35), 6, M, 0.038)

    # side gold cylindrical storage tank
    rc.lathe("silo", [
        (0.0, 0.55), (0.78, 0.55), (0.82, 0.70), (0.76, 0.85),
        (0.74, 2.35), (0.82, 2.48), (0.82, 2.60), (0.0, 2.60),
    ], M["BRASS"], segments=24, loc=(-2.60, 2.65, 0.0))
    rc.add_cyl("silo_cap", (-2.60, 2.65, 2.72), 0.72, 0.20,
               M["IVORY_L"], vertices=24, bevel=0.04)
    rc.rivet_ring("silo_bolt", (-2.60, 2.65), 0.76, 2.54, 12,
                  M["STEEL_D"], size=0.032)
    L.pipe_run("silo_pipe", [(-2.60, 2.65, 2.60), (-2.60, 1.60, 2.60),
                             (-1.65, 1.55, 2.40)], 0.075, M, "GOLD", True)

    # front slatted entry ramp and service fittings
    L.sloped_ramp("refn_ramp", 3.55, 5.05, 2.60, 0.56, 0.08, M,
                  "STEEL_D", "HAZ", 6)
    rc.ladder("refn_ladder", (-3.30, -0.60, 0.56), 2.30, 0.42,
              M["STEEL_D"], rungs=5)
    for sy in (-1, 1):
        rc.add_box("refn_crate_%s" % sy, (-2.65, sy * 2.25, 0.92),
                   (0.80, 0.70, 0.62), M["STEEL_D"], bevel=0.03)
        rc.add_box("refn_crate_lid_%s" % sy, (-2.65, sy * 2.25, 1.25),
                   (0.84, 0.74, 0.05), M["GOLD"], bevel=0.01)
    rc.finish_asset("yarefn", out_root=OUT)


def main():
    jobs = {"yappet": build_yappet, "yapsyt": build_yapsyt, "yarefn": build_yarefn}
    args = [a.lower() for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    if args:
        for a in args:
            jobs[a]()
    else:
        for fn in jobs.values():
            fn()


if __name__ == "__main__":
    main()
