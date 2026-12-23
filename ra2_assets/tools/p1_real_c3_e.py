"""P1 realistic batch E: YATECH, YAWEAP, YAYARD (Blender 5.3)."""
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


def build_yatech():
    rc.reset_scene()
    M = L.make_mats(13)
    # 3x2 foundation: elongated gothic battle lab
    top = L.base_slab("tech", 11.4, 8.6, 0.50, M, trim="GOLD")

    # tall ribbed central tower, lofted octagonal rings
    rings = []
    for k in range(7):
        t = k / 6.0
        rad = 2.85 * (1 - t) + 1.35 * t + 0.18 * math.sin(t * math.pi)
        z = 0.58 + t * 8.60
        pts = [(math.cos(i * math.pi / 4.0 + R(22.5)) * rad,
                math.sin(i * math.pi / 4.0 + R(22.5)) * rad, z)
               for i in range(8)]
        rings.append(pts)
    tower = rc.loft("tech_tower", rings, M["DARK"], smooth=False)
    rc.weathering_noise(tower, amount=0.015, seed=1313)
    for k in range(8):
        t = k / 7.0
        rad = 2.85 * (1 - t) + 1.35 * t + 0.18 * math.sin(t * math.pi)
        z = 1.10 + t * 7.90
        rc.add_cyl("tech_band_%d" % k, (0, 0, z), rad + 0.05, 0.12,
                   M["BRONZE"] if k % 2 else M["STEEL_D"],
                   vertices=8, bevel=0.02, rot=(0, 0, R(22.5)))
    # vertical gold ribs and arched front louver windows
    for i in range(8):
        a = i * math.pi / 4.0 + R(22.5)
        L.pipe_run("tech_rib_%d" % i, [
            (math.cos(a) * 2.85, math.sin(a) * 2.85, 0.65),
            (math.cos(a) * 2.65, math.sin(a) * 2.65, 3.80),
            (math.cos(a) * 1.95, math.sin(a) * 1.95, 6.80),
            (math.cos(a) * 1.40, math.sin(a) * 1.40, 9.10),
        ], 0.085, M, "GOLD", True)
    for k in range(5):
        z = 1.80 + k * 1.45
        L.louvers("tech_window_%d" % k, (2.65 - k * 0.26, 0.0, z),
                  (0.26, 1.10, 0.85), 4, M, "BLACK", "BRONZE", "X")
        rc.add_box("tech_window_arch_%d" % k, (2.68 - k * 0.26, 0.0, z + 0.52),
                   (0.28, 1.30, 0.10), M["GOLD"], bevel=0.02)

    # four sloped buttress legs with red curved horn fins
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = "bt_%s%s" % (sx, sy)
            L.armored_leg(tag, (sx * 4.20, sy * 3.20, 0.60),
                          (sx * 2.15, sy * 1.65, 6.20),
                          0.72, 0.72, M, "BRONZE", "GOLD", 3)
            L.pipe_run(tag + "_horn", [
                (sx * 4.50, sy * 3.40, 0.65), (sx * 4.30, sy * 3.40, 1.55),
                (sx * 3.95, sy * 3.10, 2.15), (sx * 3.65, sy * 2.75, 2.25),
            ], 0.12, M, "RED", True, 5)
            rc.add_box(tag + "_foot", (sx * 4.20, sy * 3.20, 0.78),
                       (1.10, 1.10, 0.40), M["STEEL_D"], bevel=0.04)
    # glowing red crown dome on top
    rc.add_cyl("tech_crown_rim", (0, 0, 9.28), 1.48, 0.28,
               M["STEEL_D"], vertices=24, bevel=0.03)
    rc.add_cyl("tech_crown_red", (0, 0, 9.62), 1.22, 0.42,
               M["RED"], vertices=24, bevel=0.05)
    rc.add_torus("tech_crown_ring", (0, 0, 9.85), 1.16, 0.06,
                 M["GOLD"], major_segments=24, minor_segments=6)
    rc.add_sphere("tech_crown_cap", (0, 0, 9.94), 0.95,
                  M["RED_L"], segments=24, rings=10, scale=(1, 1, 0.42))
    # twin tall rear spires and one slender center needle
    for sy in (-1, 1):
        L.spire("tech_spire_%s" % sy, (-3.20, sy * 2.10, 0.70),
                9.60, M, "STEEL_D", "GOLD", 3)
        L.pipe_run("tech_spire_pipe_%s" % sy, [
            (-3.20, sy * 2.10, 0.75), (-3.20, sy * 2.10, 5.20),
            (-2.60, sy * 1.80, 7.20),
        ], 0.055, M, "BRASS", False)
    L.spire("tech_needle", (-2.20, 0.0, 8.50), 3.80,
            M, "BLACK", "GOLD", 3)
    for sy in (-1, 1):
        L.louvers("tech_side_vent_%s" % sy, (0.0, sy * 3.75, 1.85),
                  (2.20, 0.28, 1.10), 5, M, "BLACK", "STEEL_D", "Y")
    rc.ladder("tech_ladder", (3.30, 2.60, 0.60), 4.20, 0.44,
              M["STEEL_D"], rungs=9)
    rc.finish_asset("yatech", out_root=OUT)


def build_yaweap():
    rc.reset_scene()
    M = L.make_mats(14)
    # 5x3 foundation: long armoured vehicle assembly plant
    top = L.base_slab("weap", 17.4, 11.0, 0.56, M, trim="GOLD")

    # long barrel-vaulted hangar along X with ribbed ivory roof
    L.arch_vault("weap_hall", -6.80, 4.80, 0.0, 3.65, 0.64, 2.75, 3.05,
                 M, "IVORY", segs=18, n_ribs=11, rib_mat="BRONZE", rib_r=0.10)
    # dark recessed front exit gate with red arch moulding
    gate_rings = []
    for x in (4.62, 4.82):
        pts = [(x, -3.10, 0.68)]
        for i in range(19):
            a = math.pi - i * math.pi / 18.0
            pts.append((x, math.cos(a) * 3.10, 2.75 + math.sin(a) * 2.60))
        pts.append((x, 3.10, 0.68))
        gate_rings.append(pts)
    rc.loft("weap_gate", gate_rings, M["BLACK"], smooth=False)
    for k in range(10):
        z = 0.95 + k * 0.42
        w = 6.00 if z < 2.75 else 6.00 * math.sqrt(max(0.0, 1.0 - ((z - 2.75) / 2.60) ** 2))
        if w > 0.6:
            rc.add_box("weap_gate_slat_%02d" % k, (4.86, 0.0, z),
                       (0.08, w, 0.10), M["STEEL_D"], bevel=0.01)
    arch_pts = [(4.94, math.cos(math.pi - i * math.pi / 18.0) * 3.72,
                 2.75 + math.sin(math.pi - i * math.pi / 18.0) * 3.14)
                for i in range(19)]
    rc.pipe("weap_gate_red_arch", arch_pts, 0.15, M["RED"], bevel_res=4)
    for sy in (-1, 1):
        rc.add_box("weap_jamb_%s" % sy, (4.94, sy * 3.72, 1.75),
                   (0.40, 0.42, 2.30), M["BRONZE"], bevel=0.04)
        rc.add_box("weap_jamb_red_%s" % sy, (5.16, sy * 3.72, 1.75),
                   (0.10, 0.28, 2.15), M["RED"], bevel=0.02)
        L.bolt_row("weap_jamb_bolt_%s" % sy, (5.00, sy * 3.72, 0.90),
                   (5.00, sy * 3.72, 2.70), 6, M, 0.038)

    # wide slatted exit ramp extending to the front
    L.sloped_ramp("weap_ramp", 8.40, 11.40, 5.60, 0.66, 0.08, M,
                  "CONC_L", "STEEL_D", 9)
    for sy in (-1, 1):
        rc.add_box("weap_ramp_chevron_%s" % sy, (9.70, sy * 2.90, 0.44),
                   (2.40, 0.22, 0.06), M["RED"], bevel=0.01,
                   rot=(0, R(11), sy * R(18)))
        rc.add_box("weap_apron_stripe_%s" % sy, (6.80, sy * 2.95, 0.70),
                   (2.60, 0.20, 0.04), M["RED"], bevel=0.01)

    # twin tall red-and-gold spired towers at the rear corners
    for sy in (-1, 1):
        tag = "wt_%s" % sy
        L.tapered_prism(tag + "_body", -5.65, sy * 4.20, 0.64, 6.80,
                        1.35, 0.68, 6, M, "BRONZE", rot=R(30), rings=5)
        rc.add_box(tag + "_red_fin", (-5.65, sy * 4.20, 4.60),
                   (0.32, 1.45, 3.80), M["RED"], bevel=0.04,
                   rot=(0, 0, sy * R(10)))
        rc.add_box(tag + "_gold_trim", (-5.65, sy * 4.20, 6.60),
                   (1.60, 1.60, 0.18), M["GOLD"], bevel=0.02)
        L.spire(tag + "_spire", (-5.65, sy * 4.20, 6.75),
                4.60, M, "BLACK", "GOLD", 3)
        # side buttresses with gold pipes
        for x in (-3.40, -0.40, 2.60):
            L.armored_leg("wb_%s_%d" % (sy, x), (x, sy * 4.65, 0.66),
                          (x + 0.25, sy * 3.95, 3.60),
                          0.55, 0.65, M, "BRONZE", "GOLD", 2)
            L.pipe_run("wp_%s_%d" % (sy, x), [
                (x, sy * 4.95, 0.75), (x, sy * 4.95, 2.20),
                (x + 0.25, sy * 4.25, 3.55),
            ], 0.055, M, "GOLD", False)
        L.louvers("weap_vent_%s" % sy, (-5.65, sy * 5.35, 2.10),
                  (1.50, 0.26, 1.05), 5, M, "BLACK", "STEEL_D", "Y")
    # rear overhead gantry bridge
    rc.add_box("weap_gantry", (-6.80, 0.0, 5.95), (0.75, 8.90, 0.55),
               M["STEEL_D"], bevel=0.04)
    rc.add_cyl("weap_gantry_drum", (-6.80, 0.0, 5.55), 0.42, 0.80,
               M["RED"], axis="Y", vertices=16, bevel=0.02)
    for sy in (-1, 1):
        rc.ladder("weap_ladder_%s" % sy, (3.70, sy * 4.20, 0.66),
                  3.20, 0.42, M["STEEL_D"], rungs=7)
    rc.finish_asset("yaweap", out_root=OUT)


def build_yayard():
    rc.reset_scene()
    M = L.make_mats(15)
    # 4x4 foundation: fortified submarine pen
    top = L.base_slab("yayd", 14.8, 14.8, 0.60, M, trim="RED")

    # two vaulted drydock bays facing +X
    for sy in (-1, 1):
        tag = "bay_%s" % sy
        yc = sy * 3.35
        L.arch_vault(tag + "_vault", -4.10, 5.10, yc, 2.20,
                     0.68, 2.00, 1.85, M, "CONC_L", segs=14,
                     n_ribs=7, rib_mat="BRONZE", rib_r=0.085)
        # dark drydock water channel and slipway
        rc.add_box(tag + "_channel", (0.50, yc, 0.74), (9.40, 3.00, 0.08),
                   M["BLACK"], bevel=0.01)
        for k in range(9):
            rc.add_box("%s_sleep_%d" % (tag, k), (-3.60 + k * 1.05, yc, 0.80),
                       (0.22, 3.10, 0.06), M["STEEL_D"], bevel=0.01)
        # red arch framing the mouth of the bay
        arch_pts = [(5.16, yc + math.cos(math.pi - i * math.pi / 14.0) * 2.26,
                     2.00 + math.sin(math.pi - i * math.pi / 14.0) * 1.92)
                    for i in range(15)]
        rc.pipe(tag + "_mouth_red", arch_pts, 0.12, M["RED"], bevel_res=4)
        for s2 in (-1, 1):
            rc.add_box("%s_pier_%s" % (tag, s2), (5.16, yc + s2 * 2.26, 1.35),
                       (0.42, 0.42, 1.40), M["BRONZE"], bevel=0.04)

    # central bulbous domed command tower with glowing red eye band
    cmdc = rc.lathe("cmd_tower", [
        (0.0, 0.66), (2.70, 0.66), (2.80, 0.90), (2.62, 1.20),
        (2.38, 2.20), (2.42, 3.60), (2.30, 4.70), (2.38, 5.10),
        (2.18, 5.55), (1.92, 6.35), (1.60, 7.10), (1.10, 7.65),
        (0.55, 7.90), (0.0, 7.95),
    ], M["IVORY"], segments=36, loc=(-1.80, 0.0, 0.0))
    rc.weathering_noise(cmdc, amount=0.014, seed=1515)
    rc.add_cyl("cmd_eye_band", (-1.80, 0.0, 5.25), 2.36, 0.42,
               M["RED"], vertices=36, bevel=0.03)
    rc.add_torus("cmd_eye_trim", (-1.80, 0.0, 5.48), 2.30, 0.065,
                 M["GOLD"], major_segments=36, minor_segments=6)
    for i in range(12):
        a = i * math.pi / 6.0
        L.pipe_run("cmd_rib_%02d" % i, [
            (-1.80 + math.cos(a) * 2.62, math.sin(a) * 2.62, 1.10),
            (-1.80 + math.cos(a) * 2.40, math.sin(a) * 2.40, 3.50),
            (-1.80 + math.cos(a) * 2.22, math.sin(a) * 2.22, 5.60),
            (-1.80 + math.cos(a) * 1.50, math.sin(a) * 1.50, 7.25),
        ], 0.075, M, "BRONZE", False, 4)
    for k in range(3):
        a = R(-45 + k * 45)
        rc.add_box("cmd_red_fin_%d" % k,
                   (-1.80 + math.cos(a) * 2.50, math.sin(a) * 2.50, 3.15),
                   (0.25, 0.50, 2.40), M["RED"], bevel=0.03, rot=(0, 0, a))
    rc.add_cyl("cmd_crown", (-1.80, 0.0, 8.05), 0.95, 0.32,
               M["STEEL_D"], vertices=20, bevel=0.03)
    L.spire("cmd_spire", (-1.80, 0.0, 8.15), 3.20, M, "STEEL_D", "GOLD", 4)
    for sy in (-1, 1):
        L.spire("cmd_subspire_%s" % sy, (-1.80, sy * 0.95, 7.45),
                2.30, M, "BLACK", "RED", 3)

    # three tall crimson pillars along the front seawall
    for k, py in enumerate((-2.95, 0.0, 2.95)):
        rc.add_box("front_pillar_%d" % k, (6.35, py, 1.65),
                   (0.72, 0.72, 2.10), M["RED"], bevel=0.05)
        rc.add_box("front_pillar_cap_%d" % k, (6.35, py, 2.78),
                   (0.82, 0.82, 0.16), M["GOLD"], bevel=0.02)
        rc.add_sphere("front_pillar_bolt_%d" % k, (6.72, py, 2.10),
                      0.075, M["STEEL_L"], segments=8, rings=5)

    # side lattice crane with hook
    rc.add_cyl("crane_pedestal", (-2.20, 5.75, 2.55), 0.72, 3.90,
               M["STEEL_D"], vertices=20, bevel=0.03)
    rc.add_cyl("crane_ring", (-2.20, 5.75, 4.55), 0.90, 0.22,
               M["GOLD"], vertices=20, bevel=0.02)
    L.lattice_boom("yd_jib", (-1.60, 5.75, 4.65), (7.80, 5.75, 4.15),
                   0.85, 0.85, 9, M, "STEEL_D", 0.042)
    rc.rod("yd_stay", (-2.20, 5.75, 6.30), (7.70, 5.75, 4.20),
           0.024, M["BLACK"], vertices=6)
    rc.rod("yd_hoist", (7.75, 5.75, 4.15), (7.75, 5.75, 2.10),
           0.022, M["BLACK"], vertices=6)
    rc.add_cyl("yd_hook_block", (7.75, 5.75, 1.90), 0.22, 0.36,
               M["RED"], vertices=12, bevel=0.02)
    rc.add_torus("yd_hook", (7.75, 5.75, 1.62), 0.16, 0.04,
                 M["STEEL_D"], rot=(R(90), 0, 0), major_segments=12, minor_segments=6)

    # perimeter fenders, pipes and ladders
    for sy in (-1, 1):
        for k in range(4):
            L.louvers("yd_fender_%s_%d" % (sy, k), (-4.50 + k * 3.00, sy * 7.32, 0.75),
                      (1.50, 0.28, 0.50), 4, M, "BLACK", "STEEL_D", "Y")
        L.pipe_run("yd_pipe_%s" % sy, [
            (-5.30, sy * 4.80, 0.75), (-5.30, sy * 4.80, 2.20),
            (-4.20, sy * 3.80, 3.20),
        ], 0.085, M, "BRASS")
        rc.ladder("yd_ladder_%s" % sy, (-4.40, sy * 2.40, 0.72),
                  3.60, 0.44, M["STEEL_D"], rungs=8)
    rc.finish_asset("yayard", out_root=OUT)


def main():
    jobs = {"yatech": build_yatech, "yaweap": build_yaweap, "yayard": build_yayard}
    args = [a.lower() for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    if args:
        for a in args:
            jobs[a]()
    else:
        for fn in jobs.values():
            fn()


if __name__ == "__main__":
    main()
