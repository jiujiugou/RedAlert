"""P1 realistic batch B: YACNST, YADEPT, YAGGUN (Blender 5.3)."""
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


def build_yacnst():
    rc.reset_scene()
    M = L.make_mats(4)
    # 4x4 foundation: massive gothic-industrial construction yard
    top = L.base_slab("cnst", 15.0, 15.0, 0.58, M, trim="GOLD")

    # central barrel-vaulted assembly hall (opening faces +X)
    L.arch_vault("hall", -5.20, 4.60, 0.0, 3.45, 0.65, 3.10, 3.05,
                 M, "IVORY", segs=18, n_ribs=9, rib_mat="BRONZE", rib_r=0.10)
    # dark recessed hangar gate with arched lintel and rolling shutter slats
    gate_rings = []
    for x in (4.42, 4.62):
        pts = [(x, -2.95, 0.70)]
        for i in range(19):
            a = math.pi - i * math.pi / 18.0
            pts.append((x, math.cos(a) * 2.95, 3.10 + math.sin(a) * 2.62))
        pts.append((x, 2.95, 0.70))
        gate_rings.append(pts)
    rc.loft("gate_recess", gate_rings, M["BLACK"], smooth=False)
    for k in range(11):
        z = 0.95 + k * 0.42
        w = 5.70 if z < 3.10 else 5.70 * math.sqrt(max(0.0, 1.0 - ((z - 3.10) / 2.62) ** 2))
        if w > 0.5:
            rc.add_box("gate_slat_%02d" % k, (4.66, 0.0, z),
                       (0.08, w, 0.10), M["STEEL_D"], bevel=0.01)
    # purple arch moulding over the gate
    arch_pts = [(4.74, math.cos(math.pi - i * math.pi / 18.0) * 3.52,
                 3.10 + math.sin(math.pi - i * math.pi / 18.0) * 3.12)
                for i in range(19)]
    rc.pipe("gate_arch_trim", arch_pts, 0.13, M["PURPLE"], bevel_res=4)
    for s in (-1, 1):
        rc.add_box("gate_jamb_%s" % s, (4.74, s * 3.52, 1.90),
                   (0.42, 0.42, 2.60), M["BRONZE"], bevel=0.04)
        rc.add_box("gate_jamb_red_%s" % s, (4.96, s * 3.52, 1.90),
                   (0.10, 0.28, 2.40), M["RED"], bevel=0.02)
        L.bolt_row("gate_bolt_%s" % s, (4.80, s * 3.52, 0.95),
                   (4.80, s * 3.52, 2.90), 6, M, 0.04)

    # gold horned crown over the entrance with twin black spires
    for s in (-1, 1):
        L.pipe_run("crown_horn_%s" % s, [
            (4.65, s * 3.40, 4.30), (4.70, s * 2.50, 6.40),
            (4.60, s * 1.25, 7.85), (4.50, s * 0.45, 8.30),
        ], 0.19, M, "GOLD", True, 5)
        L.spire("crown_spire_%s" % s, (4.55, s * 1.55, 7.45),
                3.30, M, "STEEL_D", "GOLD", 3)
    rc.add_sphere("crown_orb", (4.55, 0.0, 8.20), 0.36,
                  M["GOLD"], segments=16, rings=8)
    rc.add_torus("crown_orb_ring", (4.55, 0.0, 8.20), 0.48, 0.055,
                 M["PURPLE"], rot=(0, R(20), 0), major_segments=20, minor_segments=6)

    # flanking tall towers with purple banners and spires
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        L.tapered_prism("tower_%s" % tag, -1.40, sy * 5.25, 0.65, 7.60,
                        1.55, 0.95, 6, M, "BRONZE", rot=R(30), rings=5)
        rc.add_box("tower_banner_%s" % tag, (-1.40, sy * 6.35, 5.15),
                   (1.05, 0.14, 3.20), M["PURPLE"], bevel=0.02)
        rc.add_box("tower_banner_stripe_%s" % tag, (-1.40, sy * 6.44, 5.15),
                   (0.16, 0.06, 2.90), M["GOLD"], bevel=0.01)
        for k in range(4):
            z = 1.40 + k * 1.50
            rc.add_torus("tower_band_%s_%d" % (tag, k), (-1.40, sy * 5.25, z),
                         1.48 - k * 0.13, 0.065, M["STEEL_D"],
                         major_segments=18, minor_segments=6)
        L.spire("tower_spire_%s" % tag, (-1.40, sy * 5.25, 7.50),
                3.60, M, "BLACK", "GOLD", 3)
        # side sloped buttress walls with purple vents
        L.armored_leg("buttress_%s" % tag, (3.10, sy * 5.60, 0.70),
                      (2.60, sy * 4.60, 5.40), 0.95, 1.15, M, "CONC_L", "GOLD", 3)
        L.louvers("side_vent_%s" % tag, (-4.20, sy * 4.40, 2.10),
                  (1.60, 0.36, 1.30), 5, M, "BLACK", "BRONZE", "Y")
        rc.add_box("side_violet_%s" % tag, (-4.20, sy * 4.62, 3.20),
                   (1.75, 0.22, 0.55), M["PURPLE"], bevel=0.03)

    # rear gantry towers with tall black needles
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        L.tapered_prism("rear_pylon_%s" % tag, -5.65, sy * 2.10, 0.65, 6.30,
                        1.05, 0.55, 4, M, "STEEL_D", rot=R(45), rings=5)
        L.spire("rear_needle_%s" % tag, (-5.65, sy * 2.10, 6.20),
                4.80, M, "BLACK", "GOLD", 3)
    rc.add_box("rear_bridge", (-5.65, 0.0, 5.55), (0.65, 4.20, 0.55),
               M["BRONZE"], bevel=0.04)
    L.pipe_run("rear_pipe", [(-5.65, -1.50, 5.80), (-5.65, 1.50, 5.80),
                             (-4.80, 2.60, 4.60)], 0.11, M, "GOLD")

    # front apron ramp with purple inlaid emblem
    L.sloped_ramp("cnst_ramp", 7.25, 9.10, 4.40, 0.68, 0.10, M,
                  "CONC_L", "STEEL_D", 5)
    rc.add_box("apron_pad", (6.05, 0.0, 0.73), (2.40, 3.10, 0.10),
               M["CONC_L"], bevel=0.03)
    rc.add_cyl("emblem_disc", (6.05, 0.0, 0.80), 1.15, 0.06,
               M["PURPLE_D"], vertices=24, bevel=0.01)
    rc.add_torus("emblem_ring", (6.05, 0.0, 0.84), 0.95, 0.075,
                 M["PURPLE"], major_segments=28, minor_segments=6)
    rc.add_box("emblem_bar", (6.05, 0.0, 0.86), (1.40, 0.22, 0.04),
               M["PURPLE"], bevel=0.01, rot=(0, 0, R(35)))
    rc.add_box("emblem_bar2", (6.05, 0.0, 0.86), (1.40, 0.22, 0.04),
               M["PURPLE"], bevel=0.01, rot=(0, 0, R(-35)))
    for sy in (-1, 1):
        rc.add_box("apron_bollard_%s" % sy, (6.50, sy * 5.40, 1.05),
                   (0.55, 0.55, 0.90), M["STEEL_D"], bevel=0.04)
        rc.add_cyl("apron_bollard_cap_%s" % sy, (6.50, sy * 5.40, 1.55),
                   0.26, 0.14, M["GOLD"], vertices=12, bevel=0.02)
        L.louvers("front_vent_%s" % sy, (4.10, sy * 5.65, 1.55),
                  (1.55, 0.30, 1.05), 4, M, "BLACK", "BRONZE", "Y")
    rc.ladder("cnst_ladder", (3.30, 4.10, 0.70), 4.20, 0.48,
              M["STEEL_D"], rungs=8)
    rc.finish_asset("yacnst", out_root=OUT)


def build_yadept():
    rc.reset_scene()
    M = L.make_mats(5)
    # 3x3 foundation: circular reinforced service pad
    top = L.round_base("dept", 5.35, 0.56, M, "RED", 48)
    # recessed repair pit with heavy concentric steel grating
    rc.add_cyl("pit_rim", (0, 0, 0.68), 3.85, 0.12, M["STEEL_D"],
               vertices=48, bevel=0.02)
    rc.add_cyl("pit_floor", (0, 0, 0.63), 3.55, 0.06, M["BLACK"],
               vertices=48, bevel=0.01)
    L.grate_disc("pit_grate", (0, 0), 3.55, 0.75, M, rings=6, spokes=16)
    for k in range(4):
        a = k * math.pi / 2.0
        rc.add_box("rim_clamp_%d" % k, (math.cos(a) * 4.85, math.sin(a) * 4.85, 0.78),
                   (0.90, 0.65, 0.34), M["RED"], bevel=0.04, rot=(0, 0, a))
        rc.add_box("rim_clamp_cap_%d" % k, (math.cos(a) * 4.85, math.sin(a) * 4.85, 0.97),
                   (0.72, 0.50, 0.06), M["GOLD"], bevel=0.01, rot=(0, 0, a))
        L.bolt_row("rim_bolt_%d" % k,
                   (math.cos(a) * 4.85 - 0.25, math.sin(a) * 4.85 + 0.25, 0.99),
                   (math.cos(a) * 4.85 + 0.25, math.sin(a) * 4.85 + 0.25, 0.99),
                   3, M, 0.035)

    # rear service housing with twin hooded yellow-orange gantry arms
    rc.add_box("rear_housing", (-3.45, 0.0, 1.75), (2.60, 6.30, 2.30),
               M["IVORY"], bevel=0.12)
    rc.add_box("rear_housing_top", (-3.45, 0.0, 3.00), (2.80, 6.50, 0.24),
               M["STEEL_D"], bevel=0.04)
    rc.add_box("rear_housing_red", (-2.12, 0.0, 1.75), (0.16, 4.30, 0.85),
               M["RED"], bevel=0.02)
    L.louvers("housing_vent", (-2.10, 0.0, 2.45), (0.22, 1.60, 0.75),
              5, M, "BLACK", "STEEL_D", "X")

    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        py = sy * 2.05
        # curved hooded boom: lofted rectangular hood profile along X
        rings = []
        for k in range(7):
            t = k / 6.0
            x = -2.70 + t * 4.85
            z = 2.65 + 1.55 * math.sin(t * math.pi * 0.62)
            hw = 0.62 - 0.12 * t
            hh = 0.52 - 0.14 * t
            rings.append([
                (x, py - hw, z - hh), (x, py + hw, z - hh),
                (x, py + hw, z + hh * 0.45), (x, py + hw * 0.72, z + hh),
                (x, py - hw * 0.72, z + hh), (x, py - hw, z + hh * 0.45),
            ])
        boom = rc.loft("boom_%s" % tag, rings, M["OCHRE"], smooth=False)
        rc.weathering_noise(boom, amount=0.008, seed=550 + sy)
        # dark under-rail and riveted side seams
        rc.rod("boom_rail_%s" % tag, (-2.60, py, 2.02), (2.05, py, 3.75),
               0.075, M["STEEL_D"], vertices=8)
        for k in range(7):
            t = k / 6.0
            x = -2.40 + t * 4.40
            z = 2.65 + 1.55 * math.sin(t * math.pi * 0.62) - 0.42
            rc.add_box("boom_rib_%s_%d" % (tag, k), (x, py, z),
                       (0.14, 1.32 - 0.20 * t, 0.12), M["BRONZE"], bevel=0.02)
        # red nose cap and silver pivot drum
        rc.add_box("boom_nose_%s" % tag, (2.25, py, 4.10),
                   (0.36, 1.02, 0.85), M["RED"], bevel=0.05, rot=(0, -R(18), 0))
        rc.add_cyl("pivot_%s" % tag, (-2.55, py, 2.55), 0.72, 0.34,
                   M["STEEL_D"], axis="Y", vertices=24, bevel=0.03)
        rc.add_cyl("pivot_cap_%s" % tag, (-2.55, py + sy * 0.20, 2.55), 0.42, 0.12,
                   M["GOLD"], axis="Y", vertices=20, bevel=0.02)
        rc.rivet_ring("pivot_bolt_%s" % tag, (-2.55, py + sy * 0.19), 0.58, 2.55,
                      12, M["STEEL_L"], size=0.032)
        # hydraulic piston under each boom
        L.armored_leg("piston_%s" % tag, (-1.55, py, 1.10),
                      (0.35, py, 3.05), 0.20, 0.20, M, "STEEL_L", "STEEL_D", 2)
        L.pipe_run("hydraulic_%s" % tag, [
            (-2.60, py + sy * 0.72, 1.20), (-1.20, py + sy * 0.72, 1.35),
            (-0.60, py + sy * 0.72, 2.80),
        ], 0.045, M, "BRASS", False)

    # small dark control turret behind with red beacon
    rc.lathe("control_tower", [
        (0.0, 2.95), (0.95, 2.95), (0.92, 3.40), (0.74, 3.55),
        (0.68, 4.35), (0.82, 4.50), (0.82, 4.68), (0.0, 4.68),
    ], M["STEEL_D"], segments=24, loc=(-3.45, 0.0, 0.0))
    rc.add_cyl("control_glass", (-3.45, 0.0, 4.05), 0.70, 0.34,
               M["GLASS"], vertices=24, bevel=0.02)
    rc.add_cyl("beacon_stem", (-3.45, 0.0, 4.95), 0.12, 0.55,
               M["STEEL_L"], vertices=12, bevel=0.01)
    rc.add_cyl("beacon_dome", (-3.45, 0.0, 5.30), 0.24, 0.28,
               M["RED"], vertices=16, bevel=0.04)
    rc.ladder("dept_ladder", (-4.85, 0.0, 0.68), 2.40, 0.44, M["STEEL_D"], rungs=5)
    for sy in (-1, 1):
        L.pipe_run("dept_pipe_%s" % sy, [
            (-3.80, sy * 3.30, 0.80), (-2.60, sy * 3.30, 0.80),
            (-2.60, sy * 3.30, 2.10), (-2.80, sy * 2.90, 2.60),
        ], 0.065, M, "BRASS")
    rc.finish_asset("yadept", out_root=OUT)


def build_yaggun():
    rc.reset_scene()
    M = L.make_mats(6)
    # 1x1 foundation: low octagonal armoured plinth
    L.round_base("gg", 1.90, 0.36, M, "GOLD", 8)
    # four splayed armoured legs with gold trim and bolted feet
    for k in range(4):
        a = k * math.pi / 2.0 + R(45)
        p0 = (math.cos(a) * 1.55, math.sin(a) * 1.55, 0.46)
        p1 = (math.cos(a) * 0.62, math.sin(a) * 0.62, 2.25)
        L.armored_leg("gg_leg_%d" % k, p0, p1, 0.58, 0.50,
                      M, "BRONZE", "RED", 3)
        rc.add_box("gg_foot_%d" % k, p0, (0.78, 0.70, 0.22),
                   M["STEEL_D"], bevel=0.03, rot=(0, 0, a))
        rc.add_box("gg_foot_gold_%d" % k,
                   (math.cos(a) * 1.65, math.sin(a) * 1.65, 0.62),
                   (0.14, 0.44, 0.12), M["GOLD"], bevel=0.01, rot=(0, 0, a))
        L.bolt_row("gg_foot_bolt_%d" % k,
                   (p0[0] - 0.20, p0[1] - 0.20, 0.60),
                   (p0[0] + 0.20, p0[1] + 0.20, 0.60), 3, M, 0.035)

    # central pedestal
    rc.lathe("gg_pedestal", [
        (0.0, 0.42), (1.02, 0.42), (1.06, 0.55), (0.88, 0.72),
        (0.72, 0.90), (0.68, 1.85), (0.82, 2.00), (0.82, 2.18),
        (0.60, 2.30), (0.0, 2.30),
    ], M["STEEL_D"], segments=28)
    rc.add_torus("gg_pedestal_band", (0, 0, 1.35), 0.75, 0.065,
                 M["GOLD"], major_segments=28, minor_segments=8)
    rc.rivet_ring("gg_pedestal_rivet", (0, 0), 0.90, 0.56, 20,
                  M["STEEL_L"], size=0.036)

    # big crimson rotary shield / drum behind the barrel cluster
    rc.add_cyl("gg_drum", (0.05, 0.0, 2.62), 0.98, 0.72,
               M["RED"], axis="X", vertices=28, bevel=0.04)
    rc.add_cyl("gg_drum_rim", (0.42, 0.0, 2.62), 1.02, 0.14,
               M["RED_D"], axis="X", vertices=28, bevel=0.02)
    rc.add_cyl("gg_drum_hub", (0.52, 0.0, 2.62), 0.52, 0.16,
               M["STEEL_D"], axis="X", vertices=20, bevel=0.02)
    for k in range(12):
        a = k * math.pi / 6.0
        rc.add_sphere("gg_drum_rivet_%02d" % k,
                      (0.48, math.cos(a) * 0.84, 2.62 + math.sin(a) * 0.84),
                      0.038, M["GOLD"], segments=8, rings=5)
    # red side cheek plates
    for sy in (-1, 1):
        rc.add_box("gg_cheek_%s" % sy, (-0.15, sy * 0.92, 2.55),
                   (1.15, 0.16, 0.95), M["RED_D"], bevel=0.04, rot=(0, R(-12), 0))
        L.louvers("gg_vent_%s" % sy, (-0.20, sy * 1.02, 2.55),
                  (0.75, 0.14, 0.55), 4, M, "BLACK", "STEEL_D", "Y")

    # six-barrel rotary gatling assembly pointing +X
    rc.add_cyl("gg_rotor_base", (0.62, 0.0, 2.62), 0.46, 0.28,
               M["BRASS"], axis="X", vertices=20, bevel=0.02)
    for k in range(6):
        a = k * math.pi / 3.0
        by = math.cos(a) * 0.35
        bz = 2.62 + math.sin(a) * 0.35
        rc.add_cyl("gg_barrel_%d" % k, (1.55, by, bz), 0.072, 1.85,
                   M["GOLD"], axis="X", vertices=12, bevel=0.008)
        rc.add_cyl("gg_collar_%d" % k, (1.05, by, bz), 0.105, 0.14,
                   M["STEEL_D"], axis="X", vertices=12, bevel=0.01)
        rc.add_cyl("gg_muzzle_%d" % k, (2.48, by, bz), 0.095, 0.12,
                   M["BRASS"], axis="X", vertices=12, bevel=0.01)
    rc.add_cyl("gg_barrel_clamp", (2.05, 0.0, 2.62), 0.46, 0.14,
               M["STEEL_D"], axis="X", vertices=20, bevel=0.02)
    rc.add_cyl("gg_barrel_clamp2", (1.25, 0.0, 2.62), 0.46, 0.12,
               M["GOLD"], axis="X", vertices=20, bevel=0.015)
    rc.add_cyl("gg_front_cap", (2.56, 0.0, 2.62), 0.20, 0.14,
               M["STEEL_D"], axis="X", vertices=12, bevel=0.02)

    # distinctive gold ribbed dome cap on top
    rc.lathe("gg_cap", [
        (0.0, 3.38), (0.56, 3.38), (0.68, 3.50), (0.64, 3.72),
        (0.50, 3.95), (0.28, 4.12), (0.0, 4.16),
    ], M["GOLD"], segments=24)
    for k in range(8):
        a = k * math.pi / 4.0
        rc.rod("gg_cap_rib_%d" % k,
               (math.cos(a) * 0.64, math.sin(a) * 0.64, 3.48),
               (math.cos(a) * 0.32, math.sin(a) * 0.32, 4.06),
               0.028, M["BRONZE"], vertices=6)
    rc.add_cyl("gg_cap_stem", (0, 0, 3.24), 0.24, 0.30,
               M["STEEL_D"], vertices=16, bevel=0.02)
    # ammo feed and service conduits
    rc.add_box("gg_ammo", (-0.95, 0.0, 2.05), (0.75, 0.95, 0.72),
               M["STEEL_D"], bevel=0.04)
    rc.add_box("gg_ammo_lid", (-0.95, 0.0, 2.44), (0.80, 1.00, 0.06),
               M["RED"], bevel=0.01)
    L.pipe_run("gg_feed", [(-0.85, 0.45, 2.30), (-0.30, 0.60, 2.65),
                           (0.15, 0.55, 2.75)], 0.052, M, "BRASS", False)
    rc.finish_asset("yaggun", out_root=OUT)


def main():
    jobs = {"yacnst": build_yacnst, "yadept": build_yadept, "yaggun": build_yaggun}
    args = [a.lower() for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    if args:
        for a in args:
            jobs[a]()
    else:
        for fn in jobs.values():
            fn()


if __name__ == "__main__":
    main()
