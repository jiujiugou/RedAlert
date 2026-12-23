"""P1 realistic Soviet/Yuri buildings batch B2-A: NAFLAK, NAHAND, NAINDP, NAIRON, NALASR.

Run: "D:/Blender/blender.exe" --background --python ra2_assets/tools/p1_real_b2_a.py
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


# ---------------------------------------------------------------- NAFLAK
def build_naflak():
    rc.reset_scene()
    P = lb.make_palette(1100)

    # central octagonal heavy pedestal
    rc.lathe("base_pedestal", [
        (0.0, 0.02), (1.12, 0.02), (1.22, 0.10), (1.22, 0.28),
        (1.12, 0.36), (1.02, 0.40), (1.02, 0.62), (0.96, 0.70), (0.0, 0.70),
    ], P["STEEL_D"], segments=32)
    rc.add_cyl("base_red_collar", (0, 0, 0.44), 1.07, 0.22, P["RED"],
               vertices=32, bevel=0.015)
    rc.add_torus("base_snow_ring", (0, 0, 0.70), 0.97, 0.045, P["SNOW"],
                 major_segments=32, minor_segments=8)
    rc.rivet_ring("base_bolts", (0, 0), 1.10, 0.33, 24, P["STEEL_L"], size=0.032)
    rc.add_cyl("turntable", (0, 0, 0.78), 0.90, 0.18, P["GUN"],
               vertices=32, bevel=0.02)
    rc.rivet_ring("turntable_bolts", (0, 0), 0.82, 0.88, 20, P["STEEL_L"], size=0.028)

    # four cruciform splayed outrigger legs with hydraulic jacks
    for i in range(4):
        a = i * math.pi / 2.0
        ca, sa = math.cos(a), math.sin(a)
        tag = "leg_%d" % i
        # tapered loft arm
        rings = []
        for t, w, h, z in [(0.72, 0.40, 0.28, 0.58), (1.20, 0.34, 0.24, 0.44),
                           (1.80, 0.28, 0.20, 0.26), (2.15, 0.26, 0.18, 0.20)]:
            px, py = ca * t, sa * t
            pts = []
            for u, v in [(-w, -h), (w, -h), (w, h), (-w, h)]:
                pts.append((px - sa * u, py + ca * u, z + v))
            rings.append(pts)
        arm = lb.loft(tag + "_arm", rings, P["STEEL"], smooth=False)
        rc.weathering_noise(arm, amount=0.006, seed=210 + i)
        lb.slab(tag + "_top_plate", (ca * 1.48, sa * 1.48, 0.52),
                (0.96, 0.50, 0.08), P["RED"], bevel=0.015, rot=(0, 0, a))
        lb.slab(tag + "_snow", (ca * 1.48, sa * 1.48, 0.57),
                (0.88, 0.42, 0.04), P["SNOW"], bevel=0.01, rot=(0, 0, a))
        # foot pad and levelling jack
        fx, fy = ca * 2.16, sa * 2.16
        lb.slab(tag + "_foot", (fx, fy, 0.11), (0.62, 0.78, 0.22),
                P["CONC_D"], bevel=0.03, rot=(0, 0, a))
        lb.slab(tag + "_foot_red", (fx, fy, 0.24), (0.48, 0.62, 0.06),
                P["RED"], bevel=0.012, rot=(0, 0, a))
        lb.slab(tag + "_foot_haz", (fx, fy, 0.28), (0.40, 0.54, 0.03),
                P["HAZ"], bevel=0.006, rot=(0, 0, a))
        lb.bolt_grid(tag + "_foot_bolt", fx, fy, 0.29, 2, 2, 0.28, 0.34,
                     P["STEEL_L"], size=0.028)
        rc.rod(tag + "_jack", (ca * 1.55, sa * 1.55, 0.50), (fx, fy, 0.28),
               0.075, P["STEEL_L"], vertices=10, bevel_cap=True)
        rc.rod(tag + "_jack_cyl", (ca * 1.20, sa * 1.20, 0.56),
               (ca * 1.60, sa * 1.60, 0.48), 0.115, P["RED_D"], vertices=12, bevel_cap=True)
        rc.rod(tag + "_brace", (ca * 0.95, sa * 0.95, 0.84),
               (ca * 1.85, sa * 1.85, 0.32), 0.042, P["BLACK"], vertices=8)
        lb.rivet_line(tag + "_rivet", (ca * 1.05, sa * 1.05, 0.66),
                      (ca * 2.0, sa * 2.0, 0.30), 6, P["STEEL_L"], size=0.026)

    # rotating gun carriage: faceted armoured shield
    rc.add_cyl("turret_ring", (0, 0, 0.92), 0.78, 0.14, P["STEEL_D"],
               vertices=24, bevel=0.015)
    rc.lathe("turret_hub", [
        (0.0, 0.98), (0.74, 0.98), (0.78, 1.06), (0.70, 1.52),
        (0.62, 1.62), (0.0, 1.62),
    ], P["GUN"], segments=24)
    # sloped red armoured gun shield
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        lb.slab("shield_side_" + tag, (0.02, sy * 0.62, 1.42),
                (1.30, 0.14, 0.84), P["RED"], bevel=0.03,
                rot=(sy * r(12), 0, 0))
        lb.slab("shield_cheek_" + tag, (0.52, sy * 0.54, 1.42),
                (0.18, 0.32, 0.72), P["RED_D"], bevel=0.025, rot=(0, 0, sy * r(18)))
        lb.slab("shield_trim_" + tag, (0.02, sy * 0.70, 1.80),
                (1.24, 0.16, 0.10), P["RED_L"], bevel=0.015, rot=(sy * r(12), 0, 0))
        lb.bolt_grid("shield_bolt_" + tag, 0.0, sy * 0.70, 1.46, 4, 1, 0.28, 0.1,
                     P["STEEL_L"])
    # rear tall twin vertical red fin guards
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        lb.slab("fin_" + tag, (-0.58, sy * 0.42, 1.78),
                (0.16, 0.20, 0.96), P["RED"], bevel=0.025, rot=(0, r(-14), 0))
        lb.slab("fin_cap_" + tag, (-0.66, sy * 0.42, 2.28),
                (0.20, 0.24, 0.09), P["SNOW"], bevel=0.015, rot=(0, r(-14), 0))
        lb.slab("ammo_box_" + tag, (-0.84, sy * 0.42, 1.26),
                (0.36, 0.40, 0.34), P["STEEL_D"], bevel=0.02)
        lb.slab("ammo_lid_" + tag, (-0.84, sy * 0.42, 1.45),
                (0.38, 0.42, 0.05), P["STEEL_L"], bevel=0.01)
        rc.pipe("feed_chute_" + tag, [
            (-0.86, sy * 0.42, 1.44), (-0.72, sy * 0.42, 1.58),
            (-0.42, sy * 0.36, 1.58), (-0.20, sy * 0.32, 1.60),
        ], 0.055, P["STEEL_D"], bevel_res=3)

    # twin elevated heavy flak barrels with recoil jackets and muzzle brakes
    elev = r(26)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rot = (0, r(90) - elev, 0)
        bx, bz = 0.10, 1.56
        # lathe barrel along local Z then rotate to +X elevated
        prof = [(0.0, 0.0), (0.20, 0.0), (0.20, 0.22), (0.17, 0.28),
                (0.16, 0.88), (0.14, 0.92), (0.13, 1.75), (0.115, 1.80),
                (0.115, 2.20), (0.15, 2.24), (0.15, 2.38), (0.125, 2.42), (0.0, 2.42)]
        barrel = rc.lathe("flak_barrel_" + tag, prof, P["GUN"], segments=20,
                          loc=(0, 0, 0), rot=rot)
        barrel.location = (bx, sy * 0.34, bz)
        # recoil jacket near breech
        jacket = rc.add_cyl("recoil_jacket_" + tag, (0, 0, 0), 0.21, 0.58,
                            P["STEEL"], vertices=20, bevel=0.015)
        jacket.rotation_euler = rot
        jacket.location = (bx + math.cos(elev) * 0.45, sy * 0.34,
                           bz + math.sin(elev) * 0.45)
        # muzzle brake collar
        brake = rc.add_cyl("muzzle_brake_" + tag, (0, 0, 0), 0.16, 0.22,
                           P["STEEL_D"], vertices=16, bevel=0.012)
        brake.rotation_euler = rot
        brake.location = (bx + math.cos(elev) * 2.22, sy * 0.34,
                          bz + math.sin(elev) * 2.22)
        # trunnion and elevation cylinder
        rc.add_cyl("trunnion_" + tag, (0.06, sy * 0.48, 1.52), 0.13, 0.22,
                   P["STEEL_L"], axis="Y", vertices=16, bevel=0.012)
        rc.rod("elev_ram_" + tag, (-0.30, sy * 0.34, 1.18),
               (0.38, sy * 0.34, 1.60), 0.055, P["STEEL_L"], vertices=10)
        rc.rod("elev_cyl_" + tag, (-0.30, sy * 0.34, 1.18),
               (0.02, sy * 0.34, 1.38), 0.082, P["RED_D"], vertices=10)
    # central optical rangefinder / sight
    lb.slab("sight_box", (0.18, 0.0, 1.78), (0.48, 0.36, 0.26),
            P["STEEL_D"], bevel=0.02)
    rc.add_cyl("sight_lens", (0.44, 0.0, 1.78), 0.10, 0.06, P["CYAN"],
               axis="X", vertices=14, bevel=0.006)
    lb.louvers("cooling_vent", (-0.10, 0.0, 1.16), (0.16, 0.62, 0.26), P, slats=4)
    rc.ladder("maintenance_ladder", (-1.14, 0.0, 0.12), 0.80, 0.40, P["STEEL_D"], rungs=4)
    lb.floodlight("sentry_lamp", (0.78, -0.72, 1.10), None, P, scale=0.55)

    rc.finish_asset("naflak", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NAHAND
def build_nahand():
    rc.reset_scene()
    P = lb.make_palette(1200)
    lb.chamfer_pad("bunker_pad", 3.85, 3.85, 0.55, P)

    # battered truncated pyramid bunker shell
    rings = []
    for z, h in [(0.50, 3.35), (1.20, 3.18), (2.40, 2.94), (3.35, 2.70)]:
        rings.append([(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)])
    shell = lb.loft("bunker_shell", rings, P["CONC_D"], smooth=False)
    rc.weathering_noise(shell, amount=0.012, seed=311)
    # horizontal snow ledges / courses
    for k, z in enumerate([1.20, 2.40, 3.35]):
        h = 3.18 - 0.24 * k
        for sy in (-1, 1):
            lb.slab("course_x_%d_%s" % (k, sy), (0, sy * h, z),
                    (2 * h, 0.16, 0.09), P["CONC_L"] if k < 2 else P["SNOW"], bevel=0.02)
            lb.slab("course_y_%d_%s" % (k, sy), (sy * h, 0, z),
                    (0.16, 2 * h, 0.09), P["CONC_L"] if k < 2 else P["SNOW"], bevel=0.02)
    # corner diagonal buttresses with red emblems and snow caps
    for i in range(4):
        sx = 1 if i in (0, 3) else -1
        sy = 1 if i in (0, 1) else -1
        a = math.atan2(sy, sx)
        tag = "butt_%d" % i
        brings = []
        for z, d, w in [(0.50, 3.55, 0.62), (2.00, 3.22, 0.52), (3.38, 2.85, 0.44)]:
            cx, cy = sx * d, sy * d
            pts = []
            for u, v in [(-w, -w), (w, -w), (w, w), (-w, w)]:
                pts.append((cx - sy * u / math.sqrt(2), cy + sx * u / math.sqrt(2), z + v * 0.0))
            # simple horizontal square ring at that elevation
            pts = [(cx + u, cy + v, z) for u, v in [(-w, -w), (w, -w), (w, w), (-w, w)]]
            brings.append(pts)
        lb.loft(tag + "_mass", brings, P["CONC"], smooth=False)
        lb.slab(tag + "_snow", (sx * 2.85, sy * 2.85, 3.46),
                (0.90, 0.90, 0.12), P["SNOW"], bevel=0.03, rot=(0, 0, a))
        lb.slab(tag + "_red", (sx * 2.85, sy * 2.85, 3.38),
                (0.96, 0.96, 0.08), P["RED"], bevel=0.02, rot=(0, 0, a))
        # facade plaque with hammer&sickle
        if i in (0, 3):
            lb.hammer_sickle(tag + "_emblem", (sx * 3.02, sy * 2.35, 1.92),
                             0.46, P, normal="+X")
        else:
            lb.hammer_sickle(tag + "_emblem", (sx * 2.35, sy * 3.02, 1.92),
                             0.46, P, normal="+Y")

    # parapet rim with red corner guards
    for sy in (-1, 1):
        lb.slab("parapet_x_%s" % sy, (0, sy * 2.72, 3.46),
                (5.50, 0.34, 0.24), P["RED"], bevel=0.025)
        lb.slab("parapet_snow_x_%s" % sy, (0, sy * 2.72, 3.60),
                (5.38, 0.30, 0.07), P["SNOW"], bevel=0.018)
        lb.slab("parapet_y_%s" % sy, (sy * 2.72, 0, 3.46),
                (0.34, 5.50, 0.24), P["RED"], bevel=0.025)
        lb.slab("parapet_snow_y_%s" % sy, (sy * 2.72, 0, 3.60),
                (0.30, 5.38, 0.07), P["SNOW"], bevel=0.018)

    # front entrance portal (+X) with steps and blast door
    lb.slab("entry_frame", (3.06, 0.0, 1.32), (0.34, 1.70, 2.20),
            P["STEEL_D"], bevel=0.04)
    lb.slab("entry_red", (3.22, 0.0, 1.34), (0.14, 1.52, 2.06),
            P["RED_D"], bevel=0.02)
    lb.slab("entry_door", (3.30, 0.0, 1.26), (0.08, 1.22, 1.90),
            P["GUN"], bevel=0.015)
    for k in range(3):
        lb.slab("step_%d" % k, (3.35 + k * 0.24, 0.0, 0.14 + k * 0.12),
                (0.30, 1.90 - k * 0.10, 0.15), P["CONC_L"], bevel=0.02)
    lb.hammer_sickle("entry_emblem", (3.36, 0.0, 1.72), 0.36, P, normal="+X")
    for sy in (-1, 1):
        lb.floodlight("entry_lamp_%s" % sy, (3.22, sy * 1.10, 2.24), None, P, scale=0.60)
        lb.louvers("bunker_vent_%s" % sy, (0.0, sy * 3.08, 1.50),
                   (0.90, 0.14, 0.46), P, slats=6)

    # monument pedestal + Soviet soldier statue
    rc.lathe("statue_pedestal", [
        (0.0, 3.48), (1.20, 3.48), (1.24, 3.62), (1.02, 3.72),
        (0.92, 4.06), (0.98, 4.16), (0.0, 4.16),
    ], P["CONC_L"], segments=24)
    rc.add_torus("pedestal_red", (0, 0, 4.12), 0.96, 0.06, P["RED"],
                 major_segments=24, minor_segments=8)
    rc.rivet_ring("pedestal_bolts", (0, 0), 1.06, 3.66, 16, P["STEEL_D"], size=0.03)

    # stylized realistic soldier figure: boots, legs, greatcoat torso, arms, head
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        lb.slab("boot_" + tag, (0.10, sy * 0.24, 4.30), (0.52, 0.26, 0.28),
                P["STEEL_D"], bevel=0.05)
        lb.loft("leg_" + tag, [
            [(0.02 + u, sy * 0.24 + v, 4.42) for u, v in [(-0.16, -0.14), (0.16, -0.14), (0.16, 0.14), (-0.16, 0.14)]],
            [(0.00 + u, sy * 0.22 + v, 5.10) for u, v in [(-0.19, -0.16), (0.19, -0.16), (0.19, 0.16), (-0.19, 0.16)]],
        ], P["STEEL"], smooth=False)
    # greatcoat / torso: octagonal loft with flared hem
    torso_rings = []
    for z, rx, ry in [(4.96, 0.48, 0.56), (5.30, 0.44, 0.52), (5.90, 0.38, 0.44),
                      (6.32, 0.42, 0.48), (6.52, 0.28, 0.36)]:
        torso_rings.append([(math.cos(i * math.pi / 4) * rx,
                             math.sin(i * math.pi / 4) * ry, z) for i in range(8)])
    lb.loft("statue_torso", torso_rings, P["STEEL_L"], smooth=False)
    lb.slab("statue_belt", (0, 0, 5.56), (0.90, 0.84, 0.12), P["STEEL_D"], bevel=0.02)
    lb.slab("statue_buckle", (0.44, 0, 5.56), (0.06, 0.18, 0.14), P["BRASS"], bevel=0.01)
    # shoulder epaulettes and arms
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        lb.slab("shoulder_" + tag, (0, sy * 0.46, 6.38), (0.46, 0.24, 0.18),
                P["STEEL_D"], bevel=0.04, rot=(0, 0, sy * r(12)))
    # right arm raised holding flagstaff
    rc.rod("arm_upper", (0.04, 0.52, 6.34), (0.42, 0.76, 6.90), 0.15, P["STEEL_L"], vertices=12)
    rc.rod("arm_fore", (0.42, 0.76, 6.90), (0.70, 0.78, 7.28), 0.13, P["STEEL_L"], vertices=12)
    rc.add_sphere("hand_upper", (0.72, 0.78, 7.32), 0.13, P["STEEL"], segments=12, rings=7)
    # left arm hanging forward
    rc.rod("arm_l_upper", (0.04, -0.52, 6.34), (0.22, -0.64, 5.86), 0.15, P["STEEL_L"], vertices=12)
    rc.rod("arm_l_fore", (0.22, -0.64, 5.86), (0.44, -0.52, 5.52), 0.13, P["STEEL_L"], vertices=12)
    rc.add_sphere("hand_l", (0.46, -0.50, 5.48), 0.12, P["STEEL"], segments=12, rings=7)
    # head + helmet + neck
    rc.add_cyl("neck", (0, 0, 6.58), 0.15, 0.18, P["STEEL"], vertices=12, bevel=0.01)
    rc.add_sphere("head", (0.04, 0, 6.86), 0.25, P["STEEL_L"], segments=18, rings=11,
                  scale=(0.95, 0.88, 1.18))
    rc.lathe("helmet", [
        (0.0, 7.02), (0.27, 7.02), (0.29, 7.08), (0.25, 7.18), (0.12, 7.25), (0.0, 7.27),
    ], P["STEEL_D"], segments=20)
    # flagpole / staff with crimson star finial
    rc.rod("flagstaff", (0.72, 0.78, 6.60), (0.72, 0.78, 9.15), 0.045, P["BRASS"], vertices=10)
    rc.add_cone("staff_tip", (0.72, 0.78, 9.30), 0.09, 0.005, 0.30, P["BRASS"], vertices=10)
    lb.red_star("staff_star", (0.72, 0.78, 8.95), 0.22, P, normal="+X")
    # side pipes and access ladder
    for sy in (-1, 1):
        rc.pipe("bunker_pipe_%s" % sy, [
            (sy * 2.10, -3.06, 0.70), (sy * 2.10, -3.06, 2.60),
            (sy * 1.60, -2.86, 3.10), (sy * 1.60, -2.86, 3.40),
        ], 0.055, P["STEEL_D"], bevel_res=3)
    rc.ladder("bunker_ladder", (-3.46, 0.0, 0.55), 2.75, 0.52, P["STEEL_D"], rungs=10)

    rc.finish_asset("nahand", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NAINDP
def build_naindp():
    rc.reset_scene()
    P = lb.make_palette(1300)
    lb.chamfer_pad("indp_pad", 6.40, 6.40, 0.55, P)

    # central industrial hall with pitched roof
    lb.slab("main_hall", (-0.60, 0.0, 3.10), (5.40, 5.60, 5.20),
            P["CONC_D"], bevel=0.08, wear=0.010, seed=401)
    lb.slab("hall_band", (-0.60, 0.0, 5.50), (5.60, 5.80, 0.22),
            P["STEEL_D"], bevel=0.03)
    for sy in (-1, 1):
        lb.slab("hall_roof_%s" % sy, (-0.60, sy * 1.42, 6.20),
                (5.60, 3.10, 0.20), P["SNOW"], bevel=0.04, rot=(sy * r(22), 0, 0))
    # central red armoured machinery block
    lb.slab("red_core", (1.85, -0.30, 2.55), (2.60, 2.80, 4.00),
            P["RED"], bevel=0.07, wear=0.006, seed=402)
    lb.slab("red_core_cap", (1.85, -0.30, 4.60), (2.74, 2.94, 0.18),
            P["RED_L"], bevel=0.03)
    lb.slab("red_core_snow", (1.85, -0.30, 4.72), (2.60, 2.80, 0.06),
            P["SNOW"], bevel=0.02)
    lb.louvers("red_core_vent", (3.18, -0.30, 3.30), (0.16, 1.80, 0.88), P, slats=7)

    # four corner gothic-industrial towers with red bands and pointed spires
    for i in range(4):
        sx = 1 if i in (0, 3) else -1
        sy = 1 if i in (0, 1) else -1
        cx, cy = sx * 4.35, sy * 4.35
        tag = "ctow_%d" % i
        prof = []
        nseg = 8
        for z, rad in [(0.50, 1.42), (0.80, 1.38), (2.20, 1.24), (4.60, 1.08),
                       (6.40, 0.98), (6.72, 1.10), (7.10, 1.10), (7.30, 0.96)]:
            prof.append((rad, z))
        tower = rc.lathe(tag + "_body", prof, P["CONC"], segments=nseg,
                         loc=(cx, cy, 0.0), smooth=False)
        rc.weathering_noise(tower, amount=0.012, seed=430 + i)
        for z, rad, mat in [(5.10, 1.20, P["RED"]), (6.25, 1.08, P["RED"]),
                            (7.16, 1.12, P["RED_L"])]:
            rc.add_cyl(tag + "_band_%d" % int(z * 10), (cx, cy, z), rad, 0.32,
                       mat, vertices=8, bevel=0.02, rot=(0, 0, r(22.5)))
        rc.add_cone(tag + "_spire", (cx, cy, 8.45), 0.92, 0.03, 2.30,
                    P["STEEL_D"], vertices=8, rot=(0, 0, r(22.5)))
        rc.add_cyl(tag + "_spire_collar", (cx, cy, 7.40), 0.98, 0.14,
                   P["SNOW"], vertices=8, bevel=0.015, rot=(0, 0, r(22.5)))
        lb.rivet_line(tag + "_rib", (cx + sx * 1.10, cy, 1.0),
                      (cx + sx * 0.86, cy, 6.2), 7, P["STEEL_L"], size=0.032)
        lb.louvers(tag + "_vent", (cx + sx * 1.20, cy, 3.10),
                   (0.14, 0.90, 0.60), P, slats=5)
        lb.floodlight(tag + "_lamp", (cx + sx * 1.18, cy, 5.80), None, P, scale=0.55)

    # two tall rear smokestacks with red collars and snow caps
    for sy in (-1, 1):
        cx, cy = -2.20, sy * 1.85
        tag = "stack_%s" % sy
        prof = [(0.0, 0.0), (1.06, 0.0), (1.02, 0.55), (0.92, 3.60),
                (0.80, 7.60), (0.80, 9.80), (0.92, 9.95), (0.92, 10.22),
                (0.72, 10.22), (0.68, 9.80), (0.0, 9.80)]
        rc.lathe(tag + "_shaft", prof, P["RUST"], segments=28, loc=(cx, cy, 0.55))
        rc.add_cyl(tag + "_red_collar", (cx, cy, 9.40), 0.89, 0.82,
                   P["RED"], vertices=28, bevel=0.02)
        rc.add_torus(tag + "_snow", (cx, cy, 10.25), 0.84, 0.055, P["SNOW"],
                     major_segments=28, minor_segments=8)
        rc.add_cyl(tag + "_dark_mouth", (cx, cy, 9.92), 0.70, 0.10, P["BLACK"],
                   vertices=24, bevel=0.0)
        rc.rivet_ring(tag + "_bolts", (cx, cy), 0.88, 9.02, 16, P["STEEL_L"], size=0.030)
        rc.ladder(tag + "_ladder", (cx - 1.02, cy, 0.60), 8.40, 0.42,
                  P["STEEL_D"], rungs=18)

    # front battery of three vertical pressure tanks
    for k, ty in enumerate([-2.15, 0.0, 2.15]):
        tx = 3.80
        tag = "tank_%d" % k
        prof = [(0.0, 0.0), (0.92, 0.0), (0.96, 0.16), (0.90, 0.30),
                (0.88, 2.00), (0.94, 2.10), (0.94, 2.28), (0.78, 2.36),
                (0.55, 2.62), (0.0, 2.70)]
        rc.lathe(tag + "_vessel", prof, P["STEEL"], segments=28, loc=(tx, ty, 0.55))
        rc.add_cyl(tag + "_cap", (tx, ty, 2.86), 0.72, 0.28, P["BLACK"],
                   vertices=24, bevel=0.03)
        rc.add_torus(tag + "_white_band", (tx, ty, 1.66), 0.90, 0.07, P["SNOW"],
                     major_segments=28, minor_segments=8)
        rc.add_torus(tag + "_red_band", (tx, ty, 1.30), 0.90, 0.05, P["RED"],
                     major_segments=28, minor_segments=8)
        rc.rivet_ring(tag + "_bolts", (tx, ty), 0.94, 2.22, 16, P["STEEL_L"], size=0.028)
        rc.pipe(tag + "_manifold", [
            (tx - 0.80, ty, 1.10), (tx - 1.15, ty, 1.10),
            (tx - 1.15, ty, 1.90), (tx - 1.70, ty, 1.90),
        ], 0.075, P["STEEL_D"], bevel_res=3)
    # front arched portal and snow-covered sloped buttresses
    lb.slab("front_arch_frame", (5.10, 0.0, 1.85), (0.50, 2.40, 2.70),
            P["CONC_L"], bevel=0.08)
    lb.slab("front_arch_dark", (5.36, 0.0, 1.70), (0.12, 1.80, 2.30),
            P["BLACK"], bevel=0.02)
    lb.slab("front_arch_snow", (5.10, 0.0, 3.24), (0.60, 2.50, 0.10),
            P["SNOW"], bevel=0.03)
    for sy in (-1, 1):
        lb.slab("ramp_buttress_%s" % sy, (4.40, sy * 3.10, 1.10),
                (2.30, 1.10, 1.40), P["CONC"], bevel=0.06, rot=(0, r(-16), 0))
        lb.slab("ramp_snow_%s" % sy, (4.40, sy * 3.10, 1.82),
                (2.20, 1.02, 0.10), P["SNOW"], bevel=0.03, rot=(0, r(-16), 0))
        lb.slab("ramp_red_%s" % sy, (5.36, sy * 3.10, 0.80),
                (0.22, 0.90, 0.30), P["RED"], bevel=0.025, rot=(0, r(-16), 0))
    rc.ladder("hall_ladder", (-3.45, 0.0, 0.55), 5.0, 0.48, P["STEEL_D"], rungs=14)

    rc.finish_asset("naindp", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NAIRON
def build_nairon():
    rc.reset_scene()
    P = lb.make_palette(1400)
    lb.chamfer_pad("iron_pad", 5.60, 5.60, 0.55, P)
    # sweeping crimson perimeter ring
    rc.add_torus("perimeter_red_ring", (0, 0, 0.62), 4.55, 0.20, P["RED"],
                 major_segments=48, minor_segments=10)
    rc.add_torus("perimeter_snow_ring", (0, 0, 0.66), 4.20, 0.055, P["SNOW"],
                 major_segments=48, minor_segments=8)
    # central stepped reactor column
    rc.lathe("reactor_pedestal", [
        (0.0, 0.55), (2.15, 0.55), (2.20, 0.72), (1.95, 0.86),
        (1.72, 1.05), (1.68, 2.05), (1.84, 2.18), (1.84, 2.42),
        (1.52, 2.55), (0.0, 2.55),
    ], P["RED"], segments=40)
    lb.ribbed_band("pedestal_collar", (0, 0), 1.72, 1.42, 0.26, 16, P,
                   rib_w=0.16, rib_t=0.09, mat=P["RED_D"])
    rc.add_torus("pedestal_snow", (0, 0, 2.54), 1.54, 0.055, P["SNOW"],
                 major_segments=40, minor_segments=8)
    rc.rivet_ring("pedestal_bolts", (0, 0), 1.90, 2.36, 24, P["STEEL_L"], size=0.032)

    # massive dark bronze / steel iron-curtain orb
    ORB_Z = 4.45
    ORB_R = 2.15
    prof = []
    for k in range(19):
        phi = r(180.0 - 180.0 * k / 18.0)
        prof.append((max(0.0, math.sin(phi) * ORB_R), ORB_Z - math.cos(phi) * ORB_R))
    orb = rc.lathe("curtain_orb", prof, P["GUN"], segments=48)
    rc.weathering_noise(orb, amount=0.010, seed=511)
    rc.add_torus("orb_equator", (0, 0, ORB_Z), ORB_R * 0.995, 0.10,
                 P["BRASS"], major_segments=48, minor_segments=10)
    rc.add_torus("orb_red_band", (0, 0, ORB_Z + 0.42), ORB_R * math.sqrt(1 - (0.42 / ORB_R) ** 2),
                 0.075, P["RED"], major_segments=48, minor_segments=8)
    rc.add_torus("orb_snow_band", (0, 0, ORB_Z - 0.48), ORB_R * math.sqrt(1 - (0.48 / ORB_R) ** 2),
                 0.055, P["SNOW"], major_segments=48, minor_segments=8)
    for i in range(8):
        a = i * math.pi / 4.0
        for k in range(3):
            phi0 = r(24 + 40 * k)
            phi1 = r(24 + 40 * (k + 1))
            p0 = (math.cos(a) * math.sin(phi0) * ORB_R * 1.01,
                  math.sin(a) * math.sin(phi0) * ORB_R * 1.01,
                  ORB_Z + math.cos(phi0) * ORB_R * 1.01)
            p1 = (math.cos(a) * math.sin(phi1) * ORB_R * 1.01,
                  math.sin(a) * math.sin(phi1) * ORB_R * 1.01,
                  ORB_Z + math.cos(phi1) * ORB_R * 1.01)
            rc.rod("orb_rib_%d_%d" % (i, k), p0, p1, 0.045, P["STEEL_D"], vertices=6)
    rc.add_cyl("orb_cap", (0, 0, ORB_Z + ORB_R + 0.08), 0.42, 0.22, P["BRASS"],
               vertices=24, bevel=0.02)
    rc.add_cone("orb_antenna", (0, 0, ORB_Z + ORB_R + 0.50), 0.07, 0.005, 0.65,
                P["STEEL_L"], vertices=10)

    # four arched conductor pylons leaning inward toward the orb
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        tag = "pylon_%d" % i
        bx, by = ca * 3.55, sa * 3.55
        # angled pylon base plinth
        lb.slab(tag + "_plinth", (bx, by, 0.90), (1.30, 0.95, 0.70),
                P["SNOW"], bevel=0.05, rot=(0, 0, a))
        lb.slab(tag + "_red_base", (bx, by, 0.62), (1.40, 1.05, 0.18),
                P["RED"], bevel=0.02, rot=(0, 0, a))
        # curved tubular arch rising and curving toward orb
        pts = []
        for k in range(13):
            t = k / 12.0
            rad = 3.55 - 1.30 * (t ** 1.5)
            z = 1.05 + 3.75 * math.sin(t * math.pi * 0.55)
            pts.append((ca * rad, sa * rad, z))
        rc.pipe(tag + "_arch", pts, 0.24, P["SNOW"], bevel_res=4)
        rc.pipe(tag + "_arch_inner", pts, 0.14, P["STEEL_L"], bevel_res=3)
        for k in (2, 5, 8, 11):
            p = Vector(pts[k])
            rc.add_torus("%s_cuff_%d" % (tag, k), tuple(p), 0.27, 0.055, P["STEEL_D"],
                         rot=(0, r(90) - r(35), a), major_segments=16, minor_segments=7)
        # red glowing emitter tip
        tip = Vector(pts[-1])
        rc.add_sphere(tag + "_emitter", tuple(tip), 0.30, P["GREEN"], segments=14, rings=8)
        rc.add_torus(tag + "_emitter_ring", tuple(tip), 0.36, 0.045, P["RED"],
                     rot=(0, r(90) - r(35), a), major_segments=18, minor_segments=7)
        # support strut & conduit
        rc.rod(tag + "_strut", (bx + ca * 0.45, by + sa * 0.45, 0.65),
               (ca * 3.20, sa * 3.20, 2.25), 0.09, P["STEEL_D"], vertices=10)
        rc.pipe(tag + "_cable", [
            (bx + ca * 0.55, by + sa * 0.55, 0.60),
            (ca * 4.15, sa * 4.15, 1.10),
            (ca * 3.95, sa * 3.95, 2.40),
            (ca * 3.55, sa * 3.55, 3.10),
        ], 0.055, P["BLACK"], bevel_res=3)

    # corner equipment boxes, louvers, warning lights
    for i in range(4):
        sx = 1 if i in (0, 3) else -1
        sy = 1 if i in (0, 1) else -1
        tag = "eq_%d" % i
        cx, cy = sx * 4.70, sy * 4.70
        lb.slab(tag + "_box", (cx, cy, 1.05), (1.05, 1.05, 0.90),
                P["CONC_D"], bevel=0.04)
        lb.slab(tag + "_snow", (cx, cy, 1.53), (1.00, 1.00, 0.07),
                P["SNOW"], bevel=0.02)
        lb.louvers(tag + "_vent", (cx + sx * 0.54, cy, 1.05),
                   (0.14, 0.70, 0.46), P, slats=5)
        rc.add_sphere(tag + "_lamp", (cx, cy, 1.66), 0.10, P["RED_L"],
                      segments=10, rings=6)

    rc.finish_asset("nairon", out_root=OUT_ROOT)


# ---------------------------------------------------------------- NALASR
def build_nalasr():
    rc.reset_scene()
    P = lb.make_palette(1500)
    # octagonal snow-covered concrete plinth
    rc.lathe("sentry_base", [
        (0.0, 0.0), (1.72, 0.0), (1.80, 0.07), (1.80, 0.22),
        (1.66, 0.30), (1.50, 0.32), (1.46, 0.44), (0.0, 0.44),
    ], P["CONC_D"], segments=8, rot=(0, 0, r(22.5)), smooth=False)
    rc.lathe("sentry_snow", [
        (0.0, 0.44), (1.48, 0.44), (1.52, 0.49), (1.36, 0.53), (0.0, 0.53),
    ], P["SNOW"], segments=8, rot=(0, 0, r(22.5)), smooth=False)
    rc.add_cyl("turret_ring", (0, 0, 0.56), 1.10, 0.16, P["STEEL_D"],
               vertices=32, bevel=0.02)
    rc.rivet_ring("base_bolts", (0, 0), 1.02, 0.65, 20, P["STEEL_L"], size=0.03)
    # eight radial armoured buttress wedges
    for i in range(8):
        a = i * math.pi / 4.0
        ca, sa = math.cos(a), math.sin(a)
        lb.slab("wedge_%d" % i, (ca * 1.52, sa * 1.52, 0.30),
                (0.68, 0.34, 0.30), P["CONC_L"], bevel=0.035, rot=(0, 0, a))
        lb.slab("wedge_snow_%d" % i, (ca * 1.52, sa * 1.52, 0.47),
                (0.62, 0.30, 0.06), P["SNOW"], bevel=0.015, rot=(0, 0, a))
        if i % 2 == 0:
            lb.slab("wedge_red_%d" % i, (ca * 1.84, sa * 1.84, 0.28),
                    (0.20, 0.30, 0.20), P["RED"], bevel=0.02, rot=(0, 0, a))
        rc.add_sphere("wedge_bolt_%d" % i, (ca * 1.52, sa * 1.52, 0.51),
                      0.032, P["STEEL_D"], segments=7, rings=4)

    # low rotating turret housing with red roof plate
    rc.lathe("turret_body", [
        (0.0, 0.64), (0.92, 0.64), (0.98, 0.74), (0.92, 1.10),
        (0.80, 1.20), (0.0, 1.20),
    ], P["STEEL"], segments=8, rot=(0, 0, r(22.5)), smooth=False)
    lb.slab("turret_red_roof", (-0.04, 0.0, 1.26), (1.36, 1.24, 0.16),
            P["RED"], bevel=0.04, rot=(0, r(-6), 0))
    lb.slab("turret_snow", (-0.18, 0.0, 1.36), (1.04, 1.12, 0.06),
            P["SNOW"], bevel=0.02, rot=(0, r(-6), 0))
    lb.slab("turret_cheek_P", (0.36, 0.58, 1.02), (0.62, 0.14, 0.44),
            P["STEEL_D"], bevel=0.02, rot=(0, 0, r(12)))
    lb.slab("turret_cheek_N", (0.36, -0.58, 1.02), (0.62, 0.14, 0.44),
            P["STEEL_D"], bevel=0.02, rot=(0, 0, r(-12)))
    lb.louvers("turret_vent", (-0.20, 0.46, 0.94), (0.12, 0.56, 0.26), P, slats=4)

    # twin rotary Vulcan cannon barrels with red shroud
    elev = r(10)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rot = (0, r(90) - elev, 0)
        by = sy * 0.28
        rc.add_cyl("gun_housing_" + tag, (0.68, by, 1.04), 0.16, 0.72,
                   P["GUN"], vertices=16, bevel=0.015, rot=rot)
        for k in range(6):
            ang = k * math.pi / 3.0
            off_y = math.cos(ang) * 0.095
            off_z = math.sin(ang) * 0.095
            rc.rod("barrel_%s_%d" % (tag, k),
                   (0.72, by + off_y, 1.04 + off_z),
                   (1.92, by + off_y, 1.04 + off_z + math.tan(elev) * 1.20),
                   0.026, P["STEEL_L"], vertices=8)
        rc.add_cyl("muzzle_ring_" + tag, (1.90, by, 1.04 + math.tan(elev) * 1.20),
                   0.145, 0.10, P["STEEL_D"], vertices=16, bevel=0.008, rot=rot)
        rc.add_cyl("red_shroud_" + tag, (0.92, by, 1.12 + math.tan(elev) * 0.24),
                   0.19, 0.42, P["RED"], vertices=16, bevel=0.015, rot=rot)
    # sensor pod and ammo drum
    lb.slab("sensor_pod", (0.34, -0.60, 1.26), (0.42, 0.22, 0.20),
            P["STEEL_D"], bevel=0.02)
    rc.add_cyl("sensor_lens", (0.56, -0.60, 1.26), 0.075, 0.05,
               P["CYAN"], axis="X", vertices=12, bevel=0.005)
    rc.add_cyl("ammo_drum", (-0.72, 0.0, 0.96), 0.36, 0.34, P["STEEL_D"],
               axis="Y", vertices=20, bevel=0.02)
    rc.add_torus("ammo_band", (-0.72, 0.0, 0.96), 0.36, 0.04, P["RED"],
                 rot=(r(90), 0, 0), major_segments=20, minor_segments=7)
    lb.floodlight("sentry_lamp", (0.45, 0.72, 1.14), None, P, scale=0.42)
    # cooling fin rings on the rotary barrels and extra ground anchors
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        by = sy * 0.28
        for k in range(7):
            t = 0.35 + k * 0.22
            rc.add_torus("barrel_fin_%s_%d" % (tag, k),
                         (0.72 + t, by, 1.04 + math.tan(elev) * t),
                         0.145, 0.018, P["STEEL_D"],
                         rot=(0, r(90) - elev, 0), major_segments=14, minor_segments=6)
        lb.slab("side_ammo_%s" % tag, (-0.45, sy * 0.86, 0.74),
                (0.58, 0.36, 0.34), P["STEEL_D"], bevel=0.025)
        lb.slab("side_ammo_lid_%s" % tag, (-0.45, sy * 0.86, 0.93),
                (0.60, 0.38, 0.05), P["SNOW"], bevel=0.012)
        lb.bolt_grid("side_ammo_bolt_%s" % tag, -0.45, sy * 1.05, 0.78,
                     3, 1, 0.18, 0.1, P["STEEL_L"], size=0.025)
        rc.pipe("side_cable_%s" % tag, [
            (-0.45, sy * 0.86, 0.94), (-0.62, sy * 0.92, 1.12),
            (-0.62, sy * 0.68, 1.26), (-0.42, sy * 0.56, 1.24),
        ], 0.032, P["BLACK"], bevel_res=3)
    # optical periscope mast with bracing
    rc.rod("optic_mast", (-0.55, 0.42, 1.20), (-0.55, 0.42, 1.92),
           0.05, P["STEEL_L"], vertices=9)
    rc.add_cyl("optic_head", (-0.55, 0.42, 1.96), 0.14, 0.28, P["STEEL_D"],
               axis="X", vertices=14, bevel=0.012)
    rc.add_cyl("optic_lens", (-0.40, 0.42, 1.96), 0.10, 0.04, P["CYAN"],
               axis="X", vertices=12, bevel=0.005)
    for k in range(16):
        a = k * math.pi / 8.0
        rc.add_sphere("perim_anchor_%02d" % k,
                      (math.cos(a) * 1.68, math.sin(a) * 1.68, 0.53),
                      0.045, P["STEEL_D"], segments=8, rings=5)
    rc.rivet_ring("turret_upper_bolts", (0, 0), 0.76, 1.06, 20, P["STEEL_L"], size=0.028)

    rc.finish_asset("nalasr", out_root=OUT_ROOT)


if __name__ == "__main__":
    builders = {"naflak": build_naflak, "nahand": build_nahand,
                "naindp": build_naindp, "nairon": build_nairon, "nalasr": build_nalasr}
    sel = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(builders)
    for key in sel:
        builders[key]()
