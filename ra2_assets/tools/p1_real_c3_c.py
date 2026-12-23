"""P1 realistic batch C: YAGNTC, YAGRND, YAPOWR (Blender 5.3)."""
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


def _chamfer_square_ring(cx, cy, half, chamfer, z, sides=8):
    pts = []
    for i in range(sides):
        a = i * 2.0 * math.pi / sides + R(22.5)
        # scale radius so chamfered octagon has flat sides at ~half extent
        rad = half / math.cos(R(22.5))
        pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad, z))
    return pts


def build_yagntc():
    rc.reset_scene()
    M = L.make_mats(7)
    # 3x3 foundation: weathered concrete plinth with perimeter posts
    top = L.base_slab("gntc", 11.0, 11.0, 0.48, M, trim="RED")

    # stepped gold/bronze ziggurat pyramid, lofted octagonal rings
    rings = []
    for k in range(9):
        t = k / 8.0
        half = 4.25 * (1.0 - t) + 0.85 * t
        z = 0.56 + t * 5.70
        rings.append(_chamfer_square_ring(0.0, 0.0, half, 0.25, z))
    pyr = rc.loft("ziggurat", rings, M["GOLD"], smooth=False)
    rc.weathering_noise(pyr, amount=0.018, seed=717)
    for k in range(1, 8):
        t = k / 8.0
        half = 4.25 * (1.0 - t) + 0.85 * t
        z = 0.56 + t * 5.70
        rc.add_cyl("ziggurat_band_%d" % k, (0, 0, z), half / math.cos(R(22.5)) + 0.04,
                   0.10, M["BRONZE"] if k % 2 else M["STEEL_D"],
                   vertices=8, bevel=0.015, rot=(0, 0, R(22.5)))
    # gold diagonal corner ribs along pyramid slopes
    for i in range(8):
        a = i * math.pi / 4.0 + R(22.5)
        p0 = (math.cos(a) * 4.65, math.sin(a) * 4.65, 0.60)
        p1 = (math.cos(a) * 0.95, math.sin(a) * 0.95, 6.20)
        rc.rod("zig_rib_%d" % i, p0, p1, 0.10, M["BRONZE"], vertices=8)
    rc.rivet_ring("zig_base_bolt", (0, 0), 4.45, 0.60, 32, M["STEEL_D"], size=0.045)

    # central vertical dark spine with grille slats and red strip (front +X)
    rc.add_box("spine_channel", (3.30, 0.0, 2.70), (0.95, 1.35, 4.30),
               M["STEEL_D"], bevel=0.05, rot=(0, -R(28), 0))
    rc.add_box("spine_red", (3.72, 0.0, 2.70), (0.14, 0.48, 4.10),
               M["RED"], bevel=0.02, rot=(0, -R(28), 0))
    for k in range(9):
        z = 0.95 + k * 0.44
        rc.add_box("spine_slat_%02d" % k, (3.62 - k * 0.20, 0.0, z),
                   (0.22, 1.10, 0.07), M["STEEL_L"], bevel=0.01)
    for sy in (-1, 1):
        rc.add_box("spine_fin_%s" % sy, (3.10, sy * 0.80, 2.60),
                   (0.28, 0.20, 3.80), M["RED_D"], bevel=0.03, rot=(0, -R(28), 0))

    # crimson horizontal collar band around the mid pyramid
    rc.add_cyl("red_band", (0, 0, 4.30), 2.75, 0.36,
               M["RED"], vertices=8, bevel=0.03, rot=(0, 0, R(22.5)))
    for sy in (-1, 1):
        rc.add_box("red_band_wing_%s" % sy, (1.30, sy * 2.65, 4.30),
                   (2.00, 0.65, 0.38), M["RED"], bevel=0.04, rot=(0, 0, sy * R(22)))
        rc.add_sphere("red_band_cap_%s" % sy, (1.30, sy * 2.90, 4.30),
                      0.32, M["RED_L"], segments=12, rings=7)

    # tall black spire crown with forked diamond fins
    rc.add_cyl("crown_base", (0, 0, 6.30), 0.82, 0.42,
               M["STEEL_D"], vertices=8, bevel=0.03, rot=(0, 0, R(22.5)))
    L.spire("gntc_spire", (0, 0, 6.45), 6.20, M, "BLACK", "RED", 4)
    for sy in (-1, 1):
        # diamond wing fin: lofted thin profile
        fin_rings = []
        for k, (z, w, d) in enumerate([(8.10, 0.10, 0.10), (8.90, 0.22, 0.65),
                                       (9.70, 0.16, 0.90), (10.50, 0.10, 0.35),
                                       (11.10, 0.04, 0.06)]):
            fin_rings.append([(0.0, sy * (0.20 + d * 0.25), z),
                              (w, sy * (0.20 + d), z),
                              (0.0, sy * (0.20 + d * 1.4), z),
                              (-w, sy * (0.20 + d), z)])
        rc.loft("gntc_wing_%s" % sy, fin_rings, M["STEEL_D"], smooth=False)
        rc.add_box("gntc_wing_red_%s" % sy, (0.0, sy * 0.95, 8.95),
                   (0.09, 0.55, 0.12), M["RED"], bevel=0.01)
    rc.add_torus("spire_red_ring", (0, 0, 9.35), 0.42, 0.075,
                 M["RED"], major_segments=20, minor_segments=6)
    rc.add_sphere("spire_orb", (0, 0, 9.55), 0.22, M["RED_L"], segments=12, rings=7)

    # perimeter fence: thin vertical posts with gold tips and red ground nodes
    for k in range(28):
        a = k * 2.0 * math.pi / 28.0
        rad = 5.05
        px, py = math.cos(a) * rad, math.sin(a) * rad
        h = 1.15 + 0.25 * ((k % 3) == 0)
        rc.add_cyl("fence_post_%02d" % k, (px, py, 0.55 + h * 0.5),
                   0.055, h, M["STEEL_D"], vertices=8, bevel=0.008)
        rc.add_cyl("fence_tip_%02d" % k, (px, py, 0.55 + h + 0.04),
                   0.075, 0.10, M["GOLD"], vertices=8, bevel=0.01)
        if k % 2 == 0:
            a2 = (k + 1) * 2.0 * math.pi / 28.0
            rc.rod("fence_link_%02d" % k, (px, py, 1.22),
                   (math.cos(a2) * rad, math.sin(a2) * rad, 1.22),
                   0.025, M["BRASS"], vertices=6)
        if k % 4 == 0:
            rc.add_sphere("fence_node_%02d" % k, (px * 0.90, py * 0.90, 0.62),
                          0.16, M["RED"], segments=10, rings=6)
    # service pipes, vents and ladder
    for sy in (-1, 1):
        L.pipe_run("gntc_pipe_%s" % sy, [
            (-3.60, sy * 3.20, 0.65), (-3.60, sy * 3.20, 1.85),
            (-2.80, sy * 2.60, 2.50),
        ], 0.075, M, "BRASS")
        L.louvers("gntc_vent_%s" % sy, (-2.60, sy * 3.60, 1.10),
                  (1.20, 0.26, 0.75), 4, M, "BLACK", "STEEL_D", "Y")
    rc.ladder("gntc_ladder", (3.70, 2.30, 0.60), 3.20, 0.42, M["STEEL_D"], rungs=7)
    rc.finish_asset("yagntc", out_root=OUT)


def build_yagrnd():
    rc.reset_scene()
    M = L.make_mats(8)
    # 3x3 foundation: dark armoured grinder compound
    top = L.base_slab("grnd", 11.2, 11.2, 0.52, M, trim="RED")

    # central recessed grinder chamber with radial blades and conveyor
    rc.add_cyl("grind_well", (0, 0, 0.66), 3.10, 0.16, M["BLACK"],
               vertices=32, bevel=0.02)
    rc.add_torus("grind_rim", (0, 0, 0.78), 3.12, 0.14, M["STEEL_D"],
                 major_segments=36, minor_segments=8)
    rc.add_cyl("grind_hub", (0, 0, 0.95), 0.85, 0.45, M["STEEL"],
               vertices=20, bevel=0.03)
    for k in range(12):
        a = k * math.pi / 6.0
        rc.add_box("grind_blade_%02d" % k,
                   (math.cos(a) * 1.90, math.sin(a) * 1.90, 0.92),
                   (2.10, 0.18, 0.24), M["STEEL_L"], bevel=0.02, rot=(0, 0, a))
        rc.add_box("grind_tooth_%02d" % k,
                   (math.cos(a) * 2.90, math.sin(a) * 2.90, 0.95),
                   (0.22, 0.30, 0.36), M["GOLD"], bevel=0.02, rot=(0, 0, a))
    for k in range(8):
        rc.add_box("conveyor_slat_%d" % k, (-3.90 + k * 0.42, 0.0, 0.68),
                   (0.22, 2.20, 0.08), M["STEEL_L"], bevel=0.01)
    L.grate_disc("grind_grate", (0, 0), 3.00, 1.16, M, rings=4, spokes=12)

    # four horned corner towers: bronze with gold conduits and red fins
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = "tw_%s%s" % (sx, sy)
            px, py = sx * 3.85, sy * 3.85
            L.tapered_prism(tag + "_body", px, py, 0.58, 5.60,
                            1.22, 0.58, 6, M, "BRONZE", rot=R(30), rings=5)
            rc.add_cyl(tag + "_collar", (px, py, 5.55), 0.68, 0.22,
                       M["GOLD"], vertices=12, bevel=0.02)
            L.spire(tag + "_horn", (px, py, 5.60), 1.90, M, "STEEL_D", "GOLD", 3)
            # red vertical fin facing courtyard
            rc.add_box(tag + "_red_fin",
                       (px - sx * 0.88, py - sy * 0.88, 3.00),
                       (0.22, 0.42, 3.70), M["RED"], bevel=0.03,
                       rot=(0, 0, R(45 * sx * sy)))
            # curving gold pipes climbing the tower
            for s2 in (-1, 1):
                L.pipe_run("%s_pipe_%s" % (tag, s2), [
                    (px + s2 * 0.70, py, 0.72), (px + s2 * 0.95, py, 2.20),
                    (px + s2 * 0.78, py, 3.90), (px + s2 * 0.35, py, 5.25),
                ], 0.065, M, "GOLD", True)
            # chevron red stripes at base
            for q in (-1, 1):
                rc.add_box("%s_chev_%d" % (tag, q),
                           (px + sx * 0.70, py + q * sy * 0.55, 1.05),
                           (0.20, 0.95, 0.16), M["RED"], bevel=0.02,
                           rot=(0, 0, q * sy * R(38)))
            L.louvers(tag + "_vent", (px + sx * 1.05, py, 2.20),
                      (0.26, 0.95, 0.90), 4, M, "BLACK", "STEEL_D", "X")
            L.bolt_row(tag + "_bolt", (px - 0.70, py + 1.02, 0.72),
                       (px + 0.70, py + 1.02, 0.72), 5, M, 0.040)

    # elevated gantry beams and hanging cranes
    for sy in (-1, 1):
        L.armored_leg("gantry_%s" % sy, (-3.85, sy * 3.85, 4.70),
                      (3.85, sy * 3.85, 4.70), 0.42, 0.42, M, "STEEL_D", "GOLD", 3)
        rc.add_box("gantry_rail_%s" % sy, (0, sy * 3.85, 4.98),
                   (8.20, 0.22, 0.14), M["GOLD"], bevel=0.02)
    L.armored_leg("gantry_cross", (0, -3.85, 4.75), (0, 3.85, 4.75),
                  0.42, 0.42, M, "STEEL_D", "RED", 3)
    rc.add_cyl("hoist_drum", (0, 0, 4.55), 0.42, 0.90,
               M["RED"], axis="Y", vertices=16, bevel=0.03)
    rc.rod("hoist_chain", (0, 0, 4.35), (0, 0, 1.45), 0.035, M["STEEL_D"], vertices=6)
    rc.add_cone("hoist_hook", (0, 0, 1.30), 0.26, 0.04, 0.45, M["GOLD"], vertices=10)
    for sy in (-1, 1):
        rc.ladder("grnd_ladder_%s" % sy, (0, sy * 4.35, 0.65), 3.95, 0.42,
                  M["STEEL_D"], rungs=8)
    rc.finish_asset("yagrnd", out_root=OUT)


def build_yapowr():
    rc.reset_scene()
    M = L.make_mats(9)
    # 2x2 foundation: reinforced octagonal pad
    top = L.base_slab("powr", 8.2, 8.2, 0.44, M, trim="GOLD")

    # four gold bio-reactor tanks with white dome caps and crimson collars
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = "tk_%s%s" % (sx, sy)
            px, py = sx * 2.05, sy * 2.05
            rc.lathe(tag + "_body", [
                (0.0, 0.50), (1.28, 0.50), (1.34, 0.62), (1.30, 0.78),
                (1.22, 0.92), (1.18, 3.65), (1.26, 3.78), (1.26, 3.92),
                (1.12, 4.08), (0.0, 4.08),
            ], M["GOLD"], segments=32, loc=(px, py, 0.0))
            rc.weathering_noise(bpy.data.objects[tag + "_body"], amount=0.008,
                                seed=900 + sx * 7 + sy * 3)
            rc.add_cyl(tag + "_base_band", (px, py, 0.84), 1.30, 0.26,
                       M["STEEL_D"], vertices=32, bevel=0.02)
            rc.add_cyl(tag + "_red_band", (px, py, 2.10), 1.22, 0.22,
                       M["RED"], vertices=32, bevel=0.02)
            rc.add_torus(tag + "_red_ring", (px, py, 2.22), 1.24, 0.045,
                         M["RED_L"], major_segments=32, minor_segments=6)
            rc.add_torus(tag + "_top_ring", (px, py, 3.86), 1.24, 0.05,
                         M["STEEL_D"], major_segments=32, minor_segments=6)
            # white domed cap
            cap_prof = []
            for k in range(9):
                phi = R(90 - 90 * k / 8.0)
                cap_prof.append((max(0.0, math.sin(phi) * 1.13),
                                 4.02 + math.cos(phi) * 0.50))
            cap = rc.lathe(tag + "_cap", cap_prof, M["IVORY_L"],
                           segments=32, loc=(px, py, 0.0))
            rc.rivet_ring(tag + "_cap_bolt", (px, py), 1.08, 4.05, 16,
                          M["STEEL_D"], size=0.036)
            # vertical riveted straps on tank
            for k in range(6):
                a = k * math.pi / 3.0
                rc.rod("%s_strap_%d" % (tag, k),
                       (px + math.cos(a) * 1.22, py + math.sin(a) * 1.22, 0.95),
                       (px + math.cos(a) * 1.22, py + math.sin(a) * 1.22, 3.75),
                       0.040, M["BRONZE"], vertices=6)
            L.louvers(tag + "_vent", (px + sx * 0.80, py + sy * 0.80, 1.35),
                      (0.45, 0.45, 0.55), 3, M, "BLACK", "STEEL_D", "X")
            L.pipe_run(tag + "_pipe", [
                (px - sx * 0.90, py - sy * 0.90, 3.85),
                (px - sx * 1.15, py - sy * 1.15, 3.55),
                (sx * 0.70, sy * 0.70, 3.35),
            ], 0.065, M, "BRASS", True)

    # central black boiler tower with ribbed red exhaust chimney
    rc.lathe("core_boiler", [
        (0.0, 0.48), (1.05, 0.48), (1.12, 0.62), (0.98, 0.80),
        (0.90, 4.65), (1.02, 4.82), (1.02, 5.00), (0.72, 5.15),
        (0.0, 5.15),
    ], M["STEEL_D"], segments=24)
    rc.add_torus("core_band", (0, 0, 3.10), 0.94, 0.07, M["GOLD"],
                 major_segments=24, minor_segments=6)
    rc.add_cyl("chimney", (0, 0, 6.15), 0.52, 2.10,
               M["RED"], vertices=20, bevel=0.02)
    for k in range(6):
        rc.add_torus("chimney_rib_%d" % k, (0, 0, 5.30 + k * 0.34),
                     0.54, 0.035, M["RED_D"], major_segments=20, minor_segments=6)
    rc.add_cyl("chimney_cap", (0, 0, 7.28), 0.65, 0.18,
               M["IVORY_L"], vertices=20, bevel=0.03)
    rc.add_cone("chimney_tip", (0, 0, 7.55), 0.45, 0.12, 0.40,
                M["STEEL_L"], vertices=20)
    # front slatted ramp and service details
    L.sloped_ramp("powr_ramp", 3.45, 4.45, 2.40, 0.52, 0.10, M,
                  "STEEL_D", "GOLD", 5)
    rc.ladder("powr_ladder", (1.05, 0.0, 0.55), 4.20, 0.44, M["STEEL_D"], rungs=9)
    for sy in (-1, 1):
        L.pipe_run("powr_manifold_%s" % sy, [
            (1.20, sy * 2.05, 1.25), (0.85, sy * 2.05, 1.25),
            (0.85, sy * 0.75, 1.80),
        ], 0.09, M, "BRASS")
        rc.add_sphere("powr_valve_%s" % sy, (1.02, sy * 2.05, 1.38),
                      0.16, M["RED"], segments=10, rings=6)
    rc.finish_asset("yapowr", out_root=OUT)


def main():
    jobs = {"yagntc": build_yagntc, "yagrnd": build_yagrnd, "yapowr": build_yapowr}
    args = [a.lower() for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    if args:
        for a in args:
            jobs[a]()
    else:
        for fn in jobs.values():
            fn()


if __name__ == "__main__":
    main()
