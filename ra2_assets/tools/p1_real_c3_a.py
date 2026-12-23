"""P1 realistic batch A: NAYARD, TESLA, YABRCK (Blender 5.3)."""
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


def build_nayard():
    rc.reset_scene()
    M = L.make_mats(1)
    # 4x4 foundation: heavy concrete offshore platform
    top = L.base_slab("yard", 14.6, 14.6, 0.62, M, trim="RED")
    # steel fender beams and anchor pylons around the platform
    for s in (-1, 1):
        for axis in ("x", "y"):
            for k in range(4):
                t = -4.5 + k * 3.0
                if axis == "x":
                    L.louvers("fender_x%s_%d" % (s, k), (t, s * 7.30, 0.60),
                              (1.40, 0.32, 0.52), 4, M, "BLACK", "STEEL_D", "X")
                else:
                    L.louvers("fender_y%s_%d" % (s, k), (s * 7.30, t, 0.60),
                              (0.32, 1.40, 0.52), 4, M, "BLACK", "STEEL_D", "Y")
    # four sloping buttress housings with red louvered vents
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = "bt_%s%s" % (sx, sy)
            px, py = sx * 4.75, sy * 4.75
            rc.add_box(tag + "_foot", (px, py, 1.15), (2.55, 2.55, 1.05),
                       M["CONC"], bevel=0.10)
            rc.add_box(tag + "_body", (px, py, 2.45), (2.20, 2.20, 1.75),
                       M["SAND"], bevel=0.12)
            rc.add_box(tag + "_cap", (px, py, 3.38), (2.36, 2.36, 0.20),
                       M["CONC_D"], bevel=0.04)
            # red louver bank on the outward faces
            for a in (0, 90):
                ang = R(a if sx > 0 else 180 + a)
                ox = px + math.cos(ang) * 1.12
                oy = py + math.sin(ang) * 1.12
                if abs(ox) > 5.0 or abs(oy) > 5.0:
                    L.louvers(tag + "_vent_%d" % a, (ox, oy, 2.55),
                              (0.30, 1.55, 0.95), 5, M, "BLACK", "HAZ",
                              "X" if abs(ox) > abs(oy) else "Y")
            rc.add_box(tag + "_top_red", (px, py, 3.55), (1.65, 1.65, 0.14),
                       M["RED"], bevel=0.04)
            L.bolt_row(tag + "_bolt", (px - 0.95, py + 1.12, 3.48),
                       (px + 0.95, py + 1.12, 3.48), 6, M, 0.045)
            # small diagonal steel strut to the centre tower
            L.armored_leg(tag + "_strut", (px * 0.72, py * 0.72, 1.35),
                          (px * 0.45, py * 0.45, 3.20), 0.32, 0.32, M,
                          "STEEL_D", "GOLD", 2)

    # central heavy industrial tower, lathed with stepped collars
    tower = rc.lathe("core_tower", [
        (0.0, 0.60), (2.30, 0.60), (2.35, 0.80), (2.05, 1.00),
        (1.92, 1.80), (1.98, 2.05), (1.88, 2.20), (1.72, 4.40),
        (1.82, 4.60), (1.82, 4.85), (1.58, 5.00), (1.45, 7.30),
        (1.62, 7.55), (1.62, 7.85), (1.35, 8.05), (0.0, 8.05),
    ], M["STEEL_D"], segments=32)
    rc.weathering_noise(tower, amount=0.010, seed=421)
    # crimson armoured panels on the tower
    for k in range(4):
        a = k * math.pi / 2.0
        px, py = math.cos(a) * 1.85, math.sin(a) * 1.85
        rc.add_box("core_red_panel_%d" % k, (px, py, 3.25), (0.24, 1.18, 3.20),
                   M["RED"], bevel=0.04, rot=(0, 0, a))
        rc.add_box("core_red_upper_%d" % k, (math.cos(a) * 1.58, math.sin(a) * 1.58, 6.15),
                   (0.20, 0.95, 1.95), M["RED_D"], bevel=0.03, rot=(0, 0, a))
        rc.add_box("core_rib_%d" % k, (math.cos(a + R(45)) * 1.90, math.sin(a + R(45)) * 1.90, 3.50),
                   (0.30, 0.28, 5.40), M["GUN"], bevel=0.03, rot=(0, 0, a + R(45)))
    rc.add_torus("core_band_mid", (0, 0, 4.72), 1.94, 0.09, M["GOLD"],
                 major_segments=32, minor_segments=8)
    rc.rivet_ring("core_rivet_low", (0, 0), 2.08, 1.05, 28, M["STEEL_L"], size=0.045)
    rc.rivet_ring("core_rivet_high", (0, 0), 1.68, 7.72, 24, M["STEEL_L"], size=0.042)

    # crane slewing ring and machinery cab
    rc.add_cyl("crane_ring", (0, 0, 8.15), 1.70, 0.30, M["GOLD"], vertices=32, bevel=0.03)
    rc.add_cyl("crane_turret", (0, 0, 9.05), 1.28, 1.55, M["STEEL_D"], vertices=24, bevel=0.05)
    rc.add_box("crane_cab", (0.20, -1.20, 9.15), (1.90, 1.10, 1.25),
               M["CONC_L"], bevel=0.06)
    rc.add_box("crane_cab_window", (0.95, -1.20, 9.35), (0.45, 0.80, 0.48),
               M["GLASS"], bevel=0.02)
    rc.add_cyl("crane_mast", (0, 0, 10.90), 0.26, 3.10, M["STEEL_D"], vertices=12, bevel=0.02)
    rc.add_cone("crane_mast_tip", (0, 0, 12.65), 0.30, 0.03, 0.55, M["GOLD"], vertices=12)

    # long tapered lattice jib + rear counterweight boom
    jib_start = Vector((0.90, 0.0, 9.95))
    jib_end = Vector((10.60, 0.0, 8.85))
    L.lattice_boom("jib", jib_start, jib_end, 1.05, 1.05, 11, M, "HAZ", 0.052)
    L.lattice_boom("back_jib", (-0.90, 0.0, 9.95), (-3.85, 0.0, 10.55),
                   1.10, 1.10, 4, M, "GOLD", 0.055)
    rc.add_box("counterweight", (-4.05, 0.0, 9.70), (1.55, 1.75, 1.35),
               M["CONC_D"], bevel=0.08)
    rc.add_box("counterweight_band", (-4.05, 0.0, 10.40), (1.60, 1.80, 0.16),
               M["HAZ"], bevel=0.02)
    # suspension cables from mast apex
    apex = (0.0, 0.0, 12.60)
    for sy in (-1, 1):
        rc.rod("stay_jib_%s" % sy, apex, (10.45, sy * 0.18, 8.92),
               0.026, M["BLACK"], vertices=6)
        rc.rod("stay_back_%s" % sy, apex, (-3.80, sy * 0.22, 10.58),
               0.026, M["BLACK"], vertices=6)
    # hanging hoist cable and red/black hook block
    rc.rod("hoist_cable", (10.55, 0.0, 8.85), (10.55, 0.0, 5.55),
           0.026, M["BLACK"], vertices=6)
    rc.add_cyl("hook_block", (10.55, 0.0, 5.30), 0.28, 0.52,
               M["RED"], vertices=16, bevel=0.03)
    rc.add_torus("hook_ring", (10.55, 0.0, 4.95), 0.18, 0.045,
                 M["STEEL_D"], rot=(R(90), 0, 0), major_segments=16, minor_segments=6)
    L.pipe_run("hook_claw", [(10.55, 0.0, 4.90), (10.55, -0.30, 4.55),
                             (10.55, -0.45, 4.30)], 0.038, M, "STEEL_D", False)
    L.pipe_run("hook_claw2", [(10.55, 0.0, 4.90), (10.55, 0.30, 4.55),
                              (10.55, 0.45, 4.30)], 0.038, M, "STEEL_D", False)

    # deck details: access ladders, conduit pipes, crates, floodlights
    rc.ladder("tower_ladder", (2.05, 0.0, 0.80), 6.60, 0.56, M["STEEL_D"], rungs=13)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        L.pipe_run("deck_pipe_%s" % tag, [
            (-3.20, sy * 3.20, 0.78), (-2.10, sy * 3.20, 0.78),
            (-2.10, sy * 2.55, 1.60), (-1.90, sy * 2.05, 2.30),
        ], 0.075, M, "BRASS")
        rc.add_box("crate_%s" % tag, (-2.90, sy * 2.20, 1.05),
                   (0.85, 0.75, 0.70), M["STEEL_D"], bevel=0.03, rot=(0, 0, R(12 * sy)))
        rc.add_box("crate_lid_%s" % tag, (-2.90, sy * 2.20, 1.42),
                   (0.90, 0.80, 0.06), M["GOLD"], bevel=0.01, rot=(0, 0, R(12 * sy)))
        rc.add_box("flood_box_%s" % tag, (2.45, sy * 3.30, 1.15),
                   (0.55, 0.55, 0.42), M["STEEL_D"], bevel=0.02)
        rc.add_sphere("flood_lamp_%s" % tag, (2.72, sy * 3.30, 1.15),
                      0.16, M["CYAN"], segments=12, rings=7)
    rc.finish_asset("nayard", out_root=OUT)


def build_tesla():
    rc.reset_scene()
    M = L.make_mats(2)
    # 1x1 foundation: octagonal armoured plinth
    L.round_base("tesla", 1.92, 0.42, M, "RED", 8)
    rc.lathe("pedestal", [
        (0.0, 0.50), (1.12, 0.50), (1.16, 0.62), (0.96, 0.76),
        (0.86, 1.10), (0.90, 1.22), (0.74, 1.32), (0.68, 1.80),
        (0.72, 1.92), (0.60, 2.05), (0.55, 3.10), (0.62, 3.25),
        (0.48, 3.38), (0.42, 4.40), (0.50, 4.55), (0.34, 4.70),
        (0.30, 5.70), (0.36, 5.85), (0.24, 6.00), (0.0, 6.00),
    ], M["STEEL_D"], segments=28)
    # copper coil windings
    for k in range(9):
        z = 1.45 + k * 0.23
        rad = 0.80 - k * 0.022
        rc.add_torus("coil_%02d" % k, (0, 0, z), rad, 0.068,
                     M["BRASS"], major_segments=28, minor_segments=8)
    for k in range(5):
        z = 4.70 + k * 0.22
        rc.add_torus("upper_coil_%02d" % k, (0, 0, z), 0.38 - k * 0.012, 0.048,
                     M["GOLD"], major_segments=24, minor_segments=8)

    # four tall crimson armoured fins around the coil
    for k in range(4):
        a = k * math.pi / 2.0 + R(45)
        px, py = math.cos(a) * 1.32, math.sin(a) * 1.32
        tag = "fin_%d" % k
        rc.add_box(tag + "_base", (px, py, 0.72), (0.62, 0.42, 0.50),
                   M["CONC_D"], bevel=0.04, rot=(0, 0, a))
        rc.add_box(tag + "_body", (px, py, 2.55), (0.42, 0.62, 3.55),
                   M["RED"], bevel=0.05, rot=(0, 0, a))
        rc.add_box(tag + "_cap", (px, py, 4.38), (0.46, 0.66, 0.22),
                   M["RED_L"], bevel=0.03, rot=(0, 0, a))
        rc.add_box(tag + "_stripe", (px * 1.02, py * 1.02, 2.55),
                   (0.08, 0.14, 3.20), M["RED_D"], bevel=0.01, rot=(0, 0, a))
        for j in range(5):
            z = 1.20 + j * 0.68
            rc.add_sphere("%s_rivet_%d" % (tag, j),
                          (px + math.cos(a) * 0.25, py + math.sin(a) * 0.25, z),
                          0.040, M["STEEL_L"], segments=8, rings=5)
        L.pipe_run(tag + "_conduit", [
            (px * 0.92, py * 0.92, 0.75), (px * 0.84, py * 0.84, 1.65),
            (px * 0.70, py * 0.70, 2.25),
        ], 0.032, M, "STEEL_D", False)

    # mid electrode ring & discharge horns
    rc.add_cyl("mid_ring", (0, 0, 3.52), 0.76, 0.16, M["STEEL_L"], vertices=24, bevel=0.02)
    rc.rivet_ring("mid_rivet", (0, 0), 0.72, 3.62, 16, M["GOLD"], size=0.035)
    for k in range(6):
        a = k * math.pi / 3.0
        L.pipe_run("horn_%d" % k, [
            (math.cos(a) * 0.55, math.sin(a) * 0.55, 3.58),
            (math.cos(a) * 0.98, math.sin(a) * 0.98, 3.86),
            (math.cos(a) * 1.08, math.sin(a) * 1.08, 4.18),
        ], 0.032, M, "STEEL_L", False)
        rc.add_sphere("horn_tip_%d" % k,
                      (math.cos(a) * 1.08, math.sin(a) * 1.08, 4.20),
                      0.065, M["CYAN"], segments=10, rings=6)

    # glowing top electrode sphere on a neck
    rc.add_cyl("top_neck", (0, 0, 6.25), 0.18, 0.60, M["STEEL_D"], vertices=16, bevel=0.02)
    rc.add_cyl("top_collar", (0, 0, 6.55), 0.44, 0.16, M["STEEL_L"], vertices=20, bevel=0.02)
    rc.lathe("top_electrode", [
        (0.0, 6.58), (0.34, 6.58), (0.54, 6.72), (0.64, 6.98),
        (0.64, 7.26), (0.54, 7.52), (0.34, 7.66), (0.0, 7.66),
    ], M["STEEL_L"], segments=28)
    rc.add_torus("electrode_glow", (0, 0, 7.12), 0.645, 0.055,
                 M["CYAN"], major_segments=28, minor_segments=8)
    rc.add_sphere("electrode_crown", (0, 0, 7.58), 0.24, M["IVORY_L"], segments=16, rings=8)

    # electric arcs spiralling around the upper column
    for k in range(3):
        pts = []
        for j in range(11):
            t = j / 10.0
            a = k * 2.0 * math.pi / 3.0 + t * 4.2
            rad = 0.72 + 0.28 * math.sin(t * math.pi)
            pts.append((math.cos(a) * rad, math.sin(a) * rad, 3.50 + t * 2.70))
        rc.pipe("arc_%d" % k, pts, 0.018, M["CYAN"], bevel_res=2)
    rc.finish_asset("tesla", out_root=OUT)


def build_yabrck():
    rc.reset_scene()
    M = L.make_mats(3)
    # 2x3 foundation: angular armoured apron
    top = L.base_slab("brck", 9.2, 11.8, 0.48, M, trim="PURPLE")
    # central organic-armoured helmet dome, lathed profile
    dome = rc.lathe("helmet", [
        (0.0, 0.56), (3.15, 0.56), (3.22, 0.82), (3.00, 1.15),
        (2.92, 2.10), (3.02, 2.35), (2.85, 2.60), (2.70, 3.60),
        (2.80, 3.85), (2.55, 4.15), (2.30, 5.10), (2.36, 5.32),
        (2.02, 5.62), (1.72, 6.35), (1.50, 6.85), (1.05, 7.25),
        (0.45, 7.42), (0.0, 7.45),
    ], M["IVORY"], segments=40)
    rc.weathering_noise(dome, amount=0.014, seed=333)
    # dark recessed visor band on the front
    rc.add_box("visor_recess", (2.62, 0.0, 3.10), (0.55, 2.75, 0.80),
               M["BLACK"], bevel=0.06)
    rc.add_box("visor_lip", (2.86, 0.0, 3.58), (0.38, 2.95, 0.18),
               M["STEEL_D"], bevel=0.03)
    rc.add_box("visor_brow", (2.84, 0.0, 2.62), (0.34, 2.95, 0.16),
               M["BRONZE"], bevel=0.03)
    # horizontal armoured rib bands and vertical seams
    for k, z in enumerate((1.15, 2.35, 3.85, 5.32)):
        rad = (3.02, 2.90, 2.72, 2.30)[k]
        rc.add_torus("helmet_band_%d" % k, (0, 0, z), rad, 0.075,
                     M["BRONZE"] if k % 2 else M["STEEL_D"],
                     major_segments=40, minor_segments=8)
    for i in range(12):
        a = i * math.pi / 6.0
        for k in range(3):
            z0 = (0.90, 2.50, 4.00)[k]
            z1 = (2.25, 3.75, 5.25)[k]
            r0 = (3.02, 2.90, 2.72)[k]
            r1 = (2.90, 2.72, 2.30)[k]
            rc.rod("helmet_seam_%d_%d" % (i, k),
                   (math.cos(a) * r0, math.sin(a) * r0, z0),
                   (math.cos(a + R(4)) * r1, math.sin(a + R(4)) * r1, z1),
                   0.030, M["IVORY_D"], vertices=6)
    rc.rivet_ring("helmet_crown_bolt", (0, 0), 1.15, 7.22, 16, M["STEEL_D"], size=0.038)

    # heavy arching conduits around the dome (signature Yuri silhouette)
    for k, a0 in enumerate((R(120), R(180), R(240))):
        pts = []
        for j in range(11):
            t = j / 10.0
            a = a0 + (t - 0.5) * R(95)
            rad = 3.55 + 0.55 * math.sin(t * math.pi)
            z = 0.75 + 5.60 * math.sin(t * math.pi * 0.92)
            pts.append((math.cos(a) * rad, math.sin(a) * rad, z))
        L.pipe_run("arch_pipe_%d" % k, pts, 0.135, M, "STEEL_D", True, 5)
        for j in (2, 5, 8):
            p = pts[j]
            rc.add_sphere("arch_clamp_%d_%d" % (k, j), p, 0.175,
                          M["GOLD"], segments=10, rings=6)

    # purple side wing panels with red beacon cubes
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_box("wing_%s" % tag, (-0.60, sy * 3.65, 2.25),
                   (3.60, 0.85, 2.70), M["PURPLE_D"], bevel=0.08,
                   rot=(0, 0, sy * R(14)))
        rc.add_box("wing_trim_%s" % tag, (0.60, sy * 3.85, 2.85),
                   (1.70, 0.22, 0.55), M["PURPLE"], bevel=0.03,
                   rot=(0, 0, sy * R(14)))
        rc.add_box("beacon_post_%s" % tag, (2.75, sy * 3.60, 1.60),
                   (0.38, 0.38, 2.20), M["CONC_D"], bevel=0.04)
        rc.add_box("beacon_%s" % tag, (2.75, sy * 3.60, 2.80),
                   (0.52, 0.52, 0.52), M["RED"], bevel=0.04)
        L.louvers("wing_vent_%s" % tag, (-1.50, sy * 4.12, 1.65),
                  (1.30, 0.24, 0.95), 4, M, "BLACK", "STEEL_D", "Y")

    # two sloped front entry ramps with red/yellow hazard chevrons
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        px = 3.25
        py = sy * 3.35
        ang = sy * R(28)
        rc.add_box("ramp_%s" % tag, (px, py, 1.05), (2.60, 1.35, 0.30),
                   M["STEEL_D"], bevel=0.04, rot=(0, -R(18), ang))
        for k in range(5):
            t = k / 4.0
            rc.add_box("ramp_chev_%s_%d" % (tag, k),
                       (px - 0.95 + t * 1.90, py + sy * (t - 0.5) * 0.75, 1.22 + t * 0.55),
                       (0.22, 1.15, 0.06), M["RED"] if k % 2 == 0 else M["HAZ"],
                       bevel=0.01, rot=(0, -R(18), ang))
        L.bolt_row("ramp_bolt_%s" % tag, (px - 1.1, py - 0.55, 1.25),
                   (px + 1.1, py - 0.55, 1.25), 5, M, 0.035)

    # rear antenna mast and service fittings
    rc.add_cyl("antenna_mast", (-3.40, 0.0, 4.80), 0.055, 5.40,
               M["STEEL_D"], vertices=10, bevel=0.01)
    rc.add_box("antenna_fin", (-3.40, 0.0, 6.10), (0.10, 0.65, 1.10),
               M["STEEL_L"], bevel=0.01)
    rc.ladder("brck_ladder", (-3.10, 2.10, 0.60), 3.90, 0.46, M["STEEL_D"], rungs=8)
    L.pipe_run("brck_pipe", [(-3.20, -1.50, 0.85), (-3.20, -2.40, 1.30),
                             (-2.60, -2.40, 2.40)], 0.085, M, "BRASS")
    rc.finish_asset("yabrck", out_root=OUT)


def main():
    jobs = {"nayard": build_nayard, "tesla": build_tesla, "yabrck": build_yabrck}
    args = [a.lower() for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    if args:
        for a in args:
            jobs[a]()
    else:
        for fn in jobs.values():
            fn()


if __name__ == "__main__":
    main()
