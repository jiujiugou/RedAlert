"""Build 4 Allied vehicles (a_ranger, a_apc, a_light_tank, a_medium_tank).

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_veh_allied.py
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import p0_common as pc

R = math.radians


def box(name, loc, size, mat, bevel=0.0, rot=(0.0, 0.0, 0.0)):
    return pc.add_box(name, loc, size, mat, bevel=bevel, rot=rot)


def cyl(name, loc, r, d, mat, axis="Z", v=16, bevel=0.0, rot=None):
    return pc.add_cyl(name, loc, r, d, mat, axis=axis, vertices=v, bevel=bevel, rot=rot)


def tube(name, p1, p2, r, mat, v=10):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    return pc.add_cyl(name, tuple((p1 + p2) * 0.5), r, d.length, mat, vertices=v, rot=d.to_track_quat("Z", "Y").to_euler())


def beam(name, cy, p1, p2, ty, tn, mat, bevel=0.0, extend=0.0):
    (x1, z1), (x2, z2) = p1, p2
    dx, dz = x2 - x1, z2 - z1
    L = math.hypot(dx, dz) + extend
    ang = math.atan2(-dz, dx)
    return pc.add_box(name, ((x1 + x2) * 0.5, cy, (z1 + z2) * 0.5), (L, ty, tn), mat, bevel=bevel, rot=(0.0, ang, 0.0))


def slope_plate(name, cy, p1, p2, t0, t1, ty, tn, out, mat, bevel=0.0, flip=False):
    dx, dz = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    nx, nz = (uz, -ux) if not flip else (-uz, ux)
    a = (p1[0] + dx * t0 + nx * out, p1[1] + dz * t0 + nz * out)
    b = (p1[0] + dx * t1 + nx * out, p1[1] + dz * t1 + nz * out)
    return beam(name, cy, a, b, ty, tn, mat, bevel=bevel)


def rivets_y(prefix, xs, y, z, r=0.035):
    for i, x in enumerate(xs):
        cyl(f"{prefix}_{i}", (x, y, z), r, 0.05, "STEEL_LIGHT", axis="Y", v=8)


def wheel_torus(prefix, x, y, r, w, side, rim_mat="KHAKI"):
    z = r
    m = w * 0.5
    pc.add_torus(f"wheel_{prefix}_tire", (x, y, z), r - m, m, "RUBBER", rot=(R(90), 0, 0), major_segments=20, minor_segments=8)
    cyl(f"wheel_{prefix}_rim", (x, y + side * (w * 0.5 - 0.07), z), (r - m) * 0.84, 0.09, rim_mat, axis="Y", v=18)
    cyl(f"wheel_{prefix}_hub", (x, y + side * (w * 0.5 - 0.03), z), r * 0.27, 0.07, "STEEL_LIGHT", axis="Y", v=12)
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        cyl(
            f"wheel_{prefix}_bolt_{k}",
            (x + math.cos(a) * (r - m) * 0.52, y + side * (w * 0.5 - 0.04), z + math.sin(a) * (r - m) * 0.52),
            0.032, 0.05, "STEEL_DARK", axis="Y", v=6,
        )


def road_wheel(prefix, x, y, z, r, w, side):
    cyl(f"wheel_{prefix}_tire", (x, y, z), r, w, "RUBBER", axis="Y", v=20)
    cyl(f"wheel_{prefix}_hub", (x, y + side * (w * 0.5 + 0.01), z), r * 0.46, 0.05, "KHAKI", axis="Y", v=16)
    cyl(f"wheel_{prefix}_cap", (x, y + side * (w * 0.5 + 0.03), z), r * 0.22, 0.05, "STEEL_LIGHT", axis="Y", v=10)


def sprocket(prefix, x, y, z, r, side, w=0.18):
    cyl(f"wheel_{prefix}_disc", (x, y, z), r, w, "GUNMETAL", axis="Y", v=20)
    cyl(f"wheel_{prefix}_hub", (x, y + side * (w * 0.5), z), r * 0.52, 0.06, "KHAKI", axis="Y", v=16)
    cyl(f"wheel_{prefix}_cap", (x, y + side * (w * 0.5 + 0.03), z), r * 0.25, 0.05, "STEEL_LIGHT", axis="Y", v=10)


def track_loop(prefix, yc, w, x_rear, x_front, z_bot, z_top, inset_f, inset_r, n_bot, n_top):
    xc = (x_rear + x_front) * 0.5
    L = x_front - x_rear
    top_x0, top_x1 = x_rear + inset_r, x_front - inset_f
    box(f"track_{prefix}_bottom", (xc, yc, z_bot * 0.5), (L, w, z_bot), "RUBBER", bevel=0.04)
    box(f"track_{prefix}_top", ((top_x0 + top_x1) * 0.5, yc, z_top - 0.07), (top_x1 - top_x0, w, 0.14), "RUBBER", bevel=0.04)
    beam(f"track_{prefix}_front", yc, (x_front - 0.02, z_bot - 0.04), (top_x1 + 0.02, z_top - 0.04), w, 0.16, "RUBBER", bevel=0.04, extend=0.04)
    beam(f"track_{prefix}_rear", yc, (x_rear + 0.02, z_bot - 0.04), (top_x0 - 0.02, z_top - 0.04), w, 0.16, "RUBBER", bevel=0.04, extend=0.04)
    side = 1 if yc > 0 else -1
    for i in range(n_bot):
        t = (i + 0.5) / n_bot
        x = x_rear + 0.14 + (L - 0.28) * t
        box(f"track_{prefix}_grouser_b_{i}", (x, yc, 0.075), (0.13, w + 0.06, 0.11), "STEEL_DARK", bevel=0.015)
    for i in range(n_top):
        t = (i + 0.5) / n_top
        x = top_x0 + 0.14 + (top_x1 - top_x0 - 0.28) * t
        box(f"track_{prefix}_grouser_t_{i}", (x, yc + side * w * 0.5, z_top - 0.05), (0.15, 0.05, 0.10), "STEEL_DARK", bevel=0.01)


def build_ranger():
    pc.reset_scene()
    for sx, sxn in ((1.38, "f"), (-1.38, "r")):
        for sgn, sy in ((1, "l"), (-1, "r")):
            wheel_torus(f"{sxn}{sy}", sx, sgn * 0.84, 0.44, 0.32, sgn, rim_mat="KHAKI")
    for i, x in enumerate((1.38, -1.38)):
        cyl(f"body_axle_{i}", (x, 0, 0.44), 0.07, 1.68, "STEEL_DARK", axis="Y", v=10)
        pc.add_sphere(f"body_diff_{i}", (x, 0.0, 0.44), 0.15, "GUNMETAL", segments=12, rings=6, scale=(1.0, 1.1, 0.9))
    box("body_frame", (0, 0, 0.52), (3.6, 0.98, 0.20), "GUNMETAL", bevel=0.03)

    box("body_tub", (-0.225, 0, 0.80), (3.45, 1.56, 0.62), "KHAKI", bevel=0.08)
    box("body_tub_rim", (-0.225, 0, 1.115), (3.47, 1.60, 0.05), "IVORY_DARK", bevel=0.02)

    for i, x in enumerate((1.38, -1.38)):
        for sgn in (1, -1):
            box(f"body_fender_{i}_{sgn}", (x, sgn * 0.92, 0.93), (1.02, 0.36, 0.10), "KHAKI", bevel=0.04)
            box(f"body_mudflap_{i}_{sgn}", (x - 0.53, sgn * 0.92, 0.79), (0.05, 0.34, 0.28), "BLACK", bevel=0.01)
    for sgn in (1, -1):
        box(f"body_running_board_{sgn}", (0, sgn * 0.90, 0.60), (1.0, 0.28, 0.07), "STEEL_DARK", bevel=0.02)

    box("body_hood", (1.16, 0, 0.98), (1.18, 1.50, 0.34), "IVORY", bevel=0.06)
    box("body_hood_stripe", (1.16, 0, 1.157), (1.05, 0.34, 0.016), "ALLIED_BLUE", bevel=0.004)
    pc.add_star("body_hood_star", (1.16, 0, 1.175), 0.20, 0.025, "WHITE", rot=(R(90), 0, R(-90)))
    for sgn in (1, -1):
        box(f"body_hood_latch_{sgn}", (1.50, sgn * 0.74, 1.04), (0.07, 0.04, 0.10), "STEEL_DARK", bevel=0.01)
        box(f"body_hood_hinge_{sgn}", (0.66, sgn * 0.60, 1.14), (0.10, 0.08, 0.03), "STEEL_DARK", bevel=0.008)

    box("body_grille_frame", (1.78, 0, 0.96), (0.10, 1.26, 0.34), "STEEL_DARK", bevel=0.02)
    box("body_grille_recess", (1.835, 0, 0.96), (0.03, 1.12, 0.26), "BLACK")
    for i in range(5):
        box(f"body_grille_slat_{i}", (1.858, -0.42 + i * 0.21, 0.96), (0.03, 0.055, 0.25), "STEEL_LIGHT", bevel=0.006)
    box("body_bumper", (2.15, 0, 0.72), (0.16, 1.86, 0.20), "STEEL_DARK", bevel=0.05)
    for sgn in (1, -1):
        box(f"body_tow_hook_{sgn}", (2.245, sgn * 0.48, 0.68), (0.06, 0.07, 0.14), "STEEL", bevel=0.015)
        cyl(f"body_headlight_housing_{sgn}", (1.90, sgn * 0.60, 1.06), 0.125, 0.16, "STEEL_DARK", axis="X", v=16)
        cyl(f"body_headlight_lens_{sgn}", (1.99, sgn * 0.60, 1.06), 0.105, 0.03, "IVORY_LIGHT", axis="X", v=16)
        box(f"body_headlight_guard_v_{sgn}", (2.005, sgn * 0.60, 1.06), (0.03, 0.03, 0.27), "STEEL_DARK", bevel=0.006)
        box(f"body_headlight_guard_h_{sgn}", (2.005, sgn * 0.60, 1.06), (0.03, 0.29, 0.03), "STEEL_DARK", bevel=0.006)

    for sgn in (1, -1):
        box(f"body_side_panel_{sgn}", (0.20, sgn * 0.795, 0.85), (0.95, 0.05, 0.42), "KHAKI", bevel=0.02)
        box(f"body_side_stripe_{sgn}", (0.15, sgn * 0.805, 1.01), (1.90, 0.05, 0.11), "ALLIED_BLUE", bevel=0.01)
        pc.add_star(f"body_side_star_{sgn}", (-0.45, sgn * 0.845, 0.86), 0.17, 0.05, "WHITE")
        box(f"body_door_handle_{sgn}", (0.50, sgn * 0.83, 0.97), (0.12, 0.04, 0.04), "STEEL_DARK", bevel=0.01)
    tube("body_shovel_shaft", (-1.12, -0.84, 1.02), (-0.22, -0.84, 1.02), 0.026, "WOOD", v=8)
    box("body_shovel_blade", (-1.02, -0.84, 1.02), (0.22, 0.04, 0.14), "STEEL_DARK", bevel=0.015)

    box("body_dashboard", (0.32, 0, 1.13), (0.22, 1.42, 0.14), "KHAKI", bevel=0.03)
    wrot = (0, R(20), 0)
    box("body_windshield_glass", (0.46, 0, 1.385), (0.028, 1.24, 0.48), "GLASS", bevel=0.008, rot=wrot)
    for sgn in (1, -1):
        box(f"body_windshield_post_{sgn}", (0.46, sgn * 0.665, 1.385), (0.07, 0.07, 0.58), "KHAKI", bevel=0.02, rot=wrot)
    box("body_windshield_top", (0.365, 0, 1.655), (0.065, 1.40, 0.065), "KHAKI", bevel=0.02, rot=wrot)
    box("body_windshield_bottom", (0.555, 0, 1.115), (0.065, 1.40, 0.065), "KHAKI", bevel=0.02, rot=wrot)
    box("body_windshield_divider", (0.46, 0, 1.385), (0.065, 0.05, 0.56), "KHAKI", bevel=0.015, rot=wrot)

    pc.add_torus("body_steering_wheel", (0.20, 0.36, 1.30), 0.15, 0.028, "BLACK", rot=(0, R(-62), 0), major_segments=16, minor_segments=6)
    tube("body_steering_column", (0.36, 0.36, 1.16), (0.22, 0.36, 1.29), 0.025, "STEEL_DARK", v=8)
    for sgn in (1, -1):
        box(f"body_seat_cushion_{sgn}", (-0.05, sgn * 0.38, 1.19), (0.46, 0.50, 0.14), "IVORY_DARK", bevel=0.04)
        box(f"body_seat_back_{sgn}", (-0.34, sgn * 0.38, 1.44), (0.13, 0.50, 0.50), "IVORY_DARK", bevel=0.035, rot=(0, R(-10), 0))
        box(f"body_seat_head_{sgn}", (-0.40, sgn * 0.38, 1.72), (0.11, 0.28, 0.14), "IVORY_DARK", bevel=0.03)
    box("body_bench_cushion", (-1.58, 0, 1.19), (0.40, 1.28, 0.14), "IVORY_DARK", bevel=0.04)
    box("body_bench_back", (-1.80, 0, 1.42), (0.12, 1.28, 0.44), "IVORY_DARK", bevel=0.035, rot=(0, R(-8), 0))

    for sgn in (1, -1):
        tube(f"body_rollbar_post_{sgn}", (-0.45, sgn * 0.70, 1.10), (-0.45, sgn * 0.70, 2.10), 0.045, "STEEL_DARK", v=12)
        pc.add_sphere(f"body_rollbar_corner_{sgn}", (-0.45, sgn * 0.70, 2.10), 0.058, "STEEL_DARK", segments=12, rings=6)
        tube(f"body_rollbar_brace_{sgn}", (-0.45, sgn * 0.70, 2.06), (-1.12, sgn * 0.70, 1.14), 0.04, "STEEL_DARK", v=10)
        box(f"body_rollbar_base_{sgn}", (-0.45, sgn * 0.70, 1.17), (0.15, 0.15, 0.07), "STEEL_DARK", bevel=0.02)
    tube("body_rollbar_top", (-0.45, -0.70, 2.10), (-0.45, 0.70, 2.10), 0.045, "STEEL_DARK", v=12)
    tube("body_rollbar_mid", (-0.785, -0.70, 1.60), (-0.785, 0.70, 1.60), 0.035, "STEEL_DARK", v=10)

    cyl("turret_mg_pintle", (-0.45, 0, 2.26), 0.05, 0.30, "STEEL_DARK", v=10)
    box("turret_mg_yoke", (-0.45, 0, 2.32), (0.18, 0.22, 0.14), "STEEL_DARK", bevel=0.03)
    box("turret_mg_receiver", (-0.05, 0, 2.47), (0.50, 0.11, 0.13), "GUNMETAL", bevel=0.02)
    box("turret_mg_shield", (0.10, 0, 2.42), (0.045, 0.62, 0.46), "KHAKI", bevel=0.012)
    box("turret_mg_shield_stripe", (0.128, 0, 2.42), (0.02, 0.54, 0.10), "ALLIED_BLUE", bevel=0.004)
    cyl("turret_mg_jacket", (0.38, 0, 2.47), 0.062, 0.40, "STEEL_DARK", axis="X", v=14)
    cyl("turret_mg_barrel", (0.76, 0, 2.47), 0.034, 0.46, "GUNMETAL", axis="X", v=12)
    cyl("turret_mg_muzzle", (0.99, 0, 2.47), 0.05, 0.10, "STEEL_DARK", axis="X", v=12)
    box("turret_mg_ammo", (-0.10, -0.17, 2.38), (0.22, 0.15, 0.19), "OLIVE", bevel=0.02)
    box("turret_mg_feed", (-0.10, -0.09, 2.43), (0.10, 0.08, 0.05), "STEEL_DARK", bevel=0.01)

    for sgn in (1, -1):
        box(f"body_gunner_leg_{sgn}", (-1.02, sgn * 0.115, 1.36), (0.17, 0.16, 0.50), "OLIVE_DARK", bevel=0.04)
        box(f"body_gunner_boot_{sgn}", (-0.96, sgn * 0.115, 1.17), (0.26, 0.16, 0.11), "BLACK", bevel=0.03)
        tube(f"body_gunner_arm_u_{sgn}", (-0.93, sgn * 0.25, 2.00), (-0.45, sgn * 0.26, 2.26), 0.055, "KHAKI", v=10)
        tube(f"body_gunner_arm_f_{sgn}", (-0.45, sgn * 0.26, 2.26), (-0.30, sgn * 0.09, 2.44), 0.048, "KHAKI", v=10)
        pc.add_sphere(f"body_gunner_hand_{sgn}", (-0.29, sgn * 0.08, 2.45), 0.058, "SKIN", segments=10, rings=6)
    box("body_gunner_torso", (-1.02, 0, 1.82), (0.28, 0.44, 0.48), "KHAKI", bevel=0.06)
    box("body_gunner_vest", (-1.02, 0, 1.84), (0.30, 0.46, 0.30), "OLIVE_DARK", bevel=0.05)
    pc.add_sphere("body_gunner_head", (-1.00, 0, 2.18), 0.125, "SKIN", segments=14, rings=8)
    pc.add_sphere("body_gunner_helmet", (-1.00, 0, 2.24), 0.15, "OLIVE_DARK", segments=14, rings=8, scale=(1.05, 1.08, 0.82))
    cyl("body_gunner_brim", (-1.00, 0, 2.20), 0.165, 0.03, "OLIVE_DARK", v=16)

    cyl("body_antenna_base", (-0.40, 0.72, 2.06), 0.035, 0.10, "STEEL_DARK", v=8)
    tube("body_antenna", (-0.40, 0.72, 2.08), (-0.62, 0.78, 2.92), 0.014, "STEEL_DARK", v=6)

    cyl("body_tarp_roll", (1.58, -0.44, 1.22), 0.075, 0.60, "OLIVE", axis="Y", v=12)
    for i, y in enumerate((-0.60, -0.28)):
        box(f"body_tarp_strap_{i}", (1.58, y, 1.21), (0.16, 0.035, 0.17), "OLIVE_DARK", bevel=0.01)
    box("body_ammo_crate", (-1.62, 0.50, 1.28), (0.34, 0.40, 0.26), "OLIVE", bevel=0.03)
    box("body_ammo_crate_strap", (-1.62, 0.50, 1.29), (0.36, 0.07, 0.28), "OLIVE_DARK", bevel=0.01)

    cyl("body_spare_tire", (-2.10, 0.42, 1.20), 0.38, 0.20, "RUBBER", axis="X", v=20)
    cyl("body_spare_rim", (-2.10, 0.42, 1.20), 0.22, 0.24, "KHAKI", axis="X", v=16)
    cyl("body_spare_hub", (-2.10, 0.42, 1.20), 0.10, 0.28, "STEEL_LIGHT", axis="X", v=12)
    box("body_spare_mount", (-2.01, 0.42, 0.97), (0.18, 0.12, 0.36), "STEEL_DARK", bevel=0.02)

    box("body_tail_stripe", (-1.975, 0, 0.95), (0.05, 1.36, 0.14), "ALLIED_BLUE", bevel=0.01)
    for sgn in (1, -1):
        box(f"body_taillight_{sgn}", (-1.985, sgn * 0.64, 0.82), (0.05, 0.12, 0.07), "CRIMSON_LIGHT", bevel=0.01)
    box("body_jerry_bracket", (-2.02, -0.52, 0.81), (0.26, 0.44, 0.06), "STEEL_DARK", bevel=0.02)
    box("body_jerry_can", (-2.04, -0.52, 1.06), (0.16, 0.34, 0.44), "OLIVE", bevel=0.03)
    cyl("body_jerry_cap", (-2.04, -0.62, 1.30), 0.04, 0.05, "STEEL_DARK", v=8)
    box("body_jerry_strap", (-2.04, -0.52, 1.28), (0.19, 0.37, 0.04), "OLIVE_DARK", bevel=0.01)

    box("body_muffler", (-1.70, -0.60, 0.56), (0.55, 0.14, 0.16), "GUNMETAL", bevel=0.03)
    cyl("body_tailpipe", (-2.13, -0.60, 0.56), 0.045, 0.16, "GUNMETAL", axis="X", v=10)
    box("body_tailpipe_tip", (-2.22, -0.60, 0.56), (0.06, 0.12, 0.12), "STEEL_DARK", bevel=0.02)


def build_apc():
    pc.reset_scene()
    for i, x in enumerate((1.85, 0.0, -1.85)):
        cyl(f"body_axle_{i}", (x, 0, 0.56), 0.09, 2.0, "STEEL_DARK", axis="Y", v=10)
        pc.add_sphere(f"body_diff_{i}", (x, 0.0, 0.56), 0.20, "GUNMETAL", segments=12, rings=6, scale=(1.0, 1.2, 0.9))
        for sgn, sy in ((1, "l"), (-1, "r")):
            wheel_torus(f"{i}{sy}", x, sgn * 1.08, 0.56, 0.40, sgn, rim_mat="KHAKI")
    box("body_lower_hull", (0, 0, 1.10), (5.4, 1.92, 1.10), "KHAKI", bevel=0.12)
    box("body_upper_hull", (-0.05, 0, 2.02), (5.3, 2.36, 1.06), "IVORY", bevel=0.16)
    box("body_nose", (2.74, 0, 1.42), (0.50, 2.10, 0.70), "KHAKI", bevel=0.12)
    gp1, gp2 = (3.02, 1.62), (2.62, 2.50)
    beam("body_glacis", 0, gp1, gp2, 2.26, 0.18, "IVORY", bevel=0.05, extend=0.05)
    for sgn in (1, -1):
        slope_plate(f"body_slit_{sgn}", sgn * 0.45, gp1, gp2, 0.36, 0.52, 0.36, 0.06, 0.112, "BLACK", bevel=0.0)
        slope_plate(f"body_slit_frame_{sgn}", sgn * 0.45, gp1, gp2, 0.33, 0.55, 0.44, 0.04, 0.104, "STEEL_DARK", bevel=0.008)

    for sgn in (1, -1):
        box(f"body_armor_front_{sgn}", (1.375, sgn * 1.205, 1.95), (1.85, 0.06, 0.70), "KHAKI", bevel=0.02)
        box(f"body_armor_rear_{sgn}", (-2.05, sgn * 1.205, 1.95), (1.10, 0.06, 0.70), "KHAKI", bevel=0.02)
        box(f"body_side_stripe_{sgn}", (-0.05, sgn * 1.195, 2.42), (5.0, 0.05, 0.13), "ALLIED_BLUE", bevel=0.01)
        pc.add_star(f"body_side_star_{sgn}", (1.35, sgn * 1.248, 1.95), 0.23, 0.05, "WHITE")
        rivets_y(f"body_rivet_f_{sgn}", (0.55, 0.88, 1.21, 1.54, 1.87, 2.20), sgn * 1.243, 2.22)
        rivets_y(f"body_rivet_r_{sgn}", (-2.50, -2.25, -2.00, -1.75), sgn * 1.243, 2.22)
        rivets_y(f"body_rivet_fb_{sgn}", (0.55, 1.20, 1.85, 2.20), sgn * 1.243, 1.68)
    for sgn in (1, -1):
        box(f"body_door_step_support_{sgn}", (-0.95, sgn * 1.22, 1.46), (0.74, 0.10, 0.10), "STEEL_DARK", bevel=0.02)
    box("body_side_door_frame", (-0.95, -1.19, 2.02), (1.09, 0.07, 1.0), "STEEL_DARK", bevel=0.025)
    box("body_side_door", (-0.95, -1.232, 2.02), (0.95, 0.06, 0.86), "KHAKI", bevel=0.025)
    box("body_side_door_blue", (-0.95, -1.268, 1.74), (0.92, 0.03, 0.26), "ALLIED_BLUE", bevel=0.008)
    box("body_side_door_slit", (-0.95, -1.27, 2.24), (0.42, 0.03, 0.11), "BLACK", bevel=0.008)
    box("body_side_door_handle", (-0.62, -1.29, 2.02), (0.05, 0.05, 0.20), "STEEL_LIGHT", bevel=0.01)
    for i, z in enumerate((1.70, 2.02, 2.34)):
        box(f"body_side_door_hinge_{i}", (-1.38, -1.285, z), (0.08, 0.05, 0.14), "STEEL_DARK", bevel=0.01)
    box("body_side_step", (-0.95, -1.26, 1.36), (0.74, 0.26, 0.06), "STEEL_DARK", bevel=0.02)
    box("body_side_grab", (-0.30, -1.28, 2.22), (0.05, 0.05, 0.40), "STEEL_DARK", bevel=0.01)

    box("body_rear_door_frame", (-2.735, 0, 1.58), (0.09, 1.32, 1.72), "STEEL_DARK", bevel=0.03)
    box("body_rear_door", (-2.775, 0, 1.58), (0.08, 1.08, 1.50), "ALLIED_BLUE", bevel=0.03)
    box("body_rear_door_trim", (-2.82, 0, 1.06), (0.03, 1.00, 0.36), "ALLIED_BLUE_DARK", bevel=0.01)
    box("body_rear_door_slit", (-2.825, 0, 2.10), (0.03, 0.55, 0.12), "BLACK")
    box("body_rear_door_handle", (-2.83, 0.38, 1.50), (0.05, 0.06, 0.22), "STEEL_LIGHT", bevel=0.01)
    for i, z in enumerate((0.95, 1.55, 2.15)):
        box(f"body_rear_door_hinge_{i}", (-2.82, -0.56, z), (0.06, 0.08, 0.18), "STEEL_DARK", bevel=0.01)
    pc.add_star("body_rear_star", (-2.835, 0, 1.60), 0.20, 0.04, "WHITE", rot=(0, 0, R(90)))
    box("body_rear_bumper", (-2.82, 0, 0.63), (0.14, 2.24, 0.18), "STEEL_DARK", bevel=0.04)
    for sgn in (1, -1):
        box(f"body_rear_taillight_{sgn}", (-2.745, sgn * 0.86, 0.86), (0.05, 0.14, 0.09), "CRIMSON_LIGHT", bevel=0.01)

    box("body_front_bumper", (2.98, 0, 1.04), (0.14, 2.34, 0.22), "STEEL_DARK", bevel=0.04)
    for sgn in (1, -1):
        box(f"body_tow_hook_{sgn}", (3.06, sgn * 0.72, 1.02), (0.10, 0.08, 0.16), "STEEL", bevel=0.02)
    box("body_nose_grille", (2.995, 0, 1.38), (0.04, 1.00, 0.36), "BLACK")
    for i in range(5):
        box(f"body_nose_slat_{i}", (3.02, 0, 1.24 + i * 0.07), (0.03, 0.96, 0.04), "STEEL_LIGHT", bevel=0.008)
    for sgn in (1, -1):
        box(f"body_light_bracket_{sgn}", (2.45, sgn * 0.94, 2.65), (0.14, 0.16, 0.14), "STEEL_DARK", bevel=0.02)
        cyl(f"body_headlight_housing_{sgn}", (2.52, sgn * 0.94, 2.74), 0.12, 0.14, "STEEL_DARK", axis="X", v=16)
        cyl(f"body_headlight_lens_{sgn}", (2.60, sgn * 0.94, 2.74), 0.10, 0.03, "IVORY_LIGHT", axis="X", v=16)
        box(f"body_headlight_guard_v_{sgn}", (2.63, sgn * 0.94, 2.74), (0.035, 0.29, 0.035), "STEEL_DARK", bevel=0.008)
        box(f"body_headlight_guard_h_{sgn}", (2.63, sgn * 0.94, 2.74), (0.035, 0.035, 0.29), "STEEL_DARK", bevel=0.008)

    for sgn in (1, -1):
        cyl(f"body_roof_hatch_base_{sgn}", (2.05, sgn * 0.62, 2.59), 0.30, 0.10, "STEEL_DARK", v=18, bevel=0.02)
        cyl(f"body_roof_hatch_lid_{sgn}", (2.05, sgn * 0.62, 2.655), 0.24, 0.05, "KHAKI", v=18, bevel=0.015)
        box(f"body_roof_hatch_handle_{sgn}", (2.05, sgn * 0.62, 2.69), (0.14, 0.05, 0.04), "STEEL_LIGHT", bevel=0.01)
    for i, y in enumerate((-0.45, 0.0, 0.45)):
        box(f"body_periscope_frame_{i}", (2.34, y, 2.60), (0.16, 0.34, 0.12), "STEEL_DARK", bevel=0.02)
        box(f"body_periscope_glass_{i}", (2.425, y, 2.61), (0.04, 0.26, 0.07), "GLASS", bevel=0.006)
    pc.add_star("body_roof_star", (1.48, 0, 2.565), 0.30, 0.03, "WHITE", rot=(R(90), 0, 0))

    box("body_engine_grille_frame", (-2.0, 0, 2.57), (0.95, 1.60, 0.06), "STEEL_DARK", bevel=0.02)
    box("body_engine_grille_black", (-2.0, 0, 2.605), (0.83, 1.46, 0.04), "BLACK")
    for i in range(6):
        box(f"body_engine_slat_{i}", (-2.0, -0.55 + i * 0.22, 2.635), (0.83, 0.09, 0.04), "KHAKI", bevel=0.008)
    box("body_exhaust_box", (-2.46, -0.90, 2.60), (0.50, 0.26, 0.10), "GUNMETAL", bevel=0.02)
    box("body_exhaust_hole", (-2.48, -0.90, 2.655), (0.36, 0.16, 0.03), "BLACK")
    box("body_exhaust_box_r", (-2.46, 0.90, 2.60), (0.50, 0.26, 0.10), "GUNMETAL", bevel=0.02)

    cyl("body_tarp_roll", (-0.65, -0.93, 2.69), 0.14, 1.40, "OLIVE", axis="X", v=12)
    for i, x in enumerate((-1.15, -0.65, -0.15)):
        box(f"body_tarp_strap_{i}", (x, -0.93, 2.69), (0.07, 0.30, 0.30), "OLIVE_DARK", bevel=0.015)
    for i, x in enumerate((-0.55, -1.85)):
        box(f"body_roof_box_{i}", (x, 0.94, 2.69), (1.10, 0.30, 0.26), "KHAKI", bevel=0.03)
        box(f"body_roof_box_latch_{i}", (x, 0.94, 2.82), (0.12, 0.10, 0.04), "STEEL_DARK", bevel=0.01)
    cyl("body_antenna_base", (-2.30, 1.05, 2.59), 0.05, 0.12, "STEEL_DARK", v=10)
    tube("body_antenna", (-2.30, 1.05, 2.62), (-2.50, 1.10, 3.55), 0.018, "STEEL_DARK", v=6)

    cyl("turret_ring", (0.55, 0, 2.60), 0.56, 0.14, "STEEL_DARK", v=24, bevel=0.03)
    cyl("turret_body", (0.55, 0, 2.79), 0.44, 0.28, "IVORY", v=8, bevel=0.06, rot=(0, 0, R(22.5)))
    cyl("turret_band", (0.55, 0, 2.74), 0.458, 0.08, "ALLIED_BLUE", v=8, bevel=0.01, rot=(0, 0, R(22.5)))
    for sgn in (1, -1):
        pc.add_star(f"turret_star_{sgn}", (0.55, sgn * 0.472, 2.80), 0.13, 0.04, "WHITE")
    box("turret_shield", (0.88, 0, 2.86), (0.08, 0.86, 0.44), "IVORY", bevel=0.03, rot=(0, R(-10), 0))
    for sgn in (1, -1):
        box(f"turret_shield_wing_{sgn}", (0.72, sgn * 0.43, 2.84), (0.32, 0.07, 0.38), "IVORY", bevel=0.02, rot=(0, 0, R(-sgn * 20)))
    box("turret_mg_receiver", (0.98, 0, 2.88), (0.50, 0.12, 0.14), "GUNMETAL", bevel=0.02)
    cyl("turret_mg_jacket", (1.22, 0, 2.885), 0.065, 0.42, "STEEL_DARK", axis="X", v=14)
    cyl("turret_mg_barrel", (1.66, 0, 2.885), 0.036, 0.72, "GUNMETAL", axis="X", v=12)
    cyl("turret_mg_muzzle", (2.04, 0, 2.885), 0.055, 0.10, "STEEL_DARK", axis="X", v=12)
    box("turret_mg_ammo", (0.84, -0.21, 2.82), (0.26, 0.18, 0.20), "OLIVE", bevel=0.02)
    box("turret_mg_feed", (0.86, -0.11, 2.87), (0.12, 0.08, 0.05), "STEEL_DARK", bevel=0.01)
    cyl("turret_hatch", (0.36, 0.14, 2.95), 0.20, 0.07, "STEEL_DARK", v=16, bevel=0.02)
    box("turret_hatch_handle", (0.36, 0.14, 2.995), (0.14, 0.04, 0.04), "STEEL_LIGHT", bevel=0.01)
    box("turret_sight", (0.80, 0.28, 2.92), (0.16, 0.12, 0.10), "STEEL_DARK", bevel=0.02)

def build_light_tank():
    pc.reset_scene()
    for sgn, sy in ((1, "l"), (-1, "r")):
        track_loop(sy, sgn * 0.95, 0.36, -2.65, 2.55, 0.16, 0.80, 0.35, 0.24, 11, 8)
        for i, x in enumerate((-2.0, -1.0, 0.0, 1.0, 1.80)):
            road_wheel(f"r{sy}{i}", x, sgn * 1.045, 0.285, 0.285, 0.14, sgn)
        sprocket(f"sprocket_{sy}", 2.24, sgn * 1.04, 0.44, 0.33, sgn, w=0.16)
        sprocket(f"idler_{sy}", -2.34, sgn * 1.04, 0.42, 0.30, sgn, w=0.16)
        box(f"body_fender_{sy}", (-0.05, sgn * 1.0, 0.86), (5.34, 0.46, 0.12), "KHAKI", bevel=0.04)
        box(f"body_mudflap_{sy}", (-2.72, sgn * 1.0, 0.69), (0.05, 0.44, 0.26), "RUBBER", bevel=0.01)
        box(f"body_side_stripe_{sy}", (0.0, sgn * 0.985, 1.20), (3.70, 0.05, 0.20), "ALLIED_BLUE", bevel=0.012)
        pc.add_star(f"body_side_star_{sy}", (1.45, sgn * 1.032, 1.20), 0.19, 0.05, "WHITE")

    box("body_lower_hull", (-0.05, 0, 0.68), (4.90, 1.66, 0.72), "KHAKI", bevel=0.10)
    box("body_upper_hull", (-0.06, 0, 1.18), (4.55, 1.94, 0.46), "IVORY", bevel=0.12)
    lp1, lp2 = (2.60, 0.98), (2.10, 1.46)
    beam("body_glacis", 0, lp1, lp2, 1.80, 0.16, "IVORY", bevel=0.04, extend=0.04)
    box("body_rear_plate", (-2.37, 0, 1.16), (0.08, 1.50, 0.44), "ALLIED_BLUE", bevel=0.02)

    cyl("body_driver_hatch_base", (1.72, 0.34, 1.43), 0.22, 0.08, "STEEL_DARK", v=18, bevel=0.02)
    cyl("body_driver_hatch_lid", (1.72, 0.34, 1.485), 0.17, 0.05, "KHAKI", v=18, bevel=0.015)
    box("body_driver_hatch_handle", (1.72, 0.34, 1.52), (0.14, 0.05, 0.04), "STEEL_LIGHT", bevel=0.01)
    box("body_periscope_frame", (1.98, 0.34, 1.44), (0.12, 0.28, 0.10), "STEEL_DARK", bevel=0.02)
    box("body_periscope_glass", (2.05, 0.34, 1.45), (0.03, 0.22, 0.06), "GLASS", bevel=0.006)

    pc.add_sphere("body_bowmg_ball", (2.33, -0.42, 1.26), 0.10, "STEEL_DARK", segments=12, rings=6)
    tube("body_bowmg_barrel", (2.36, -0.42, 1.255), (2.64, -0.42, 1.21), 0.032, "GUNMETAL", v=10)
    for sgn in (1, -1):
        box(f"body_light_bracket_{sgn}", (2.27, sgn * 1.02, 0.97), (0.10, 0.12, 0.12), "STEEL_DARK", bevel=0.02)
        cyl(f"body_headlight_housing_{sgn}", (2.33, sgn * 1.02, 1.02), 0.10, 0.14, "STEEL_DARK", axis="X", v=16)
        cyl(f"body_headlight_lens_{sgn}", (2.41, sgn * 1.02, 1.02), 0.085, 0.03, "IVORY_LIGHT", axis="X", v=16)
        box(f"body_light_guard_v_{sgn}", (2.42, sgn * 1.02, 1.02), (0.03, 0.24, 0.03), "STEEL_DARK", bevel=0.008)
    box("body_bumper", (2.48, 0, 0.54), (0.14, 1.56, 0.16), "STEEL_DARK", bevel=0.03)
    box("body_bumper_mount", (2.36, 0, 0.54), (0.30, 1.0, 0.14), "STEEL_DARK", bevel=0.02)
    for sgn in (1, -1):
        box(f"body_tow_hook_{sgn}", (2.56, sgn * 0.55, 0.54), (0.08, 0.08, 0.16), "STEEL", bevel=0.02)

    box("body_engine_frame", (-1.55, 0, 1.43), (1.10, 1.30, 0.06), "STEEL_DARK", bevel=0.02)
    box("body_engine_black", (-1.55, 0, 1.465), (0.96, 1.16, 0.04), "BLACK")
    for i in range(6):
        box(f"body_engine_slat_{i}", (-1.55, -0.475 + i * 0.19, 1.50), (0.96, 0.09, 0.045), "STEEL_LIGHT", bevel=0.01)
    for sgn in (1, -1):
        tube(f"body_exhaust_{sgn}", (-2.42, sgn * 0.55, 0.95), (-2.72, sgn * 0.55, 0.95), 0.06, "GUNMETAL", v=10)
        cyl(f"body_exhaust_tip_{sgn}", (-2.76, sgn * 0.55, 0.95), 0.075, 0.10, "STEEL_DARK", axis="X", v=12)
        box(f"body_exhaust_shield_{sgn}", (-2.56, sgn * 0.55, 0.95), (0.24, 0.17, 0.17), "STEEL_DARK", bevel=0.03)

    cyl("body_tarp_roll", (-1.85, -1.02, 1.02), 0.10, 0.90, "OLIVE", axis="X", v=12)
    for i, x in enumerate((-2.15, -1.85, -1.55)):
        box(f"body_tarp_strap_{i}", (x, -1.02, 1.02), (0.07, 0.23, 0.23), "OLIVE_DARK", bevel=0.015)
    box("body_toolbox", (-0.60, -1.02, 1.03), (0.50, 0.30, 0.20), "KHAKI", bevel=0.03)
    box("body_toolbox_latch", (-0.60, -1.18, 1.06), (0.10, 0.04, 0.06), "STEEL_DARK", bevel=0.01)
    box("body_jerry_can", (-2.15, 1.03, 1.13), (0.36, 0.18, 0.42), "OLIVE", bevel=0.03)
    cyl("body_jerry_cap", (-2.27, 1.03, 1.36), 0.04, 0.05, "STEEL_DARK", v=8)
    box("body_stowage_box", (-0.85, 1.02, 1.05), (0.70, 0.32, 0.24), "KHAKI", bevel=0.03)
    box("body_stowage_latch", (-0.85, 1.185, 1.08), (0.14, 0.04, 0.06), "STEEL_DARK", bevel=0.01)

    cyl("turret_ring", (0.0, 0, 1.45), 0.58, 0.12, "STEEL_DARK", v=20, bevel=0.02)
    cyl("turret_body", (0.0, 0, 1.68), 0.62, 0.40, "IVORY", v=20, bevel=0.09)
    cyl("turret_band", (0.0, 0, 1.72), 0.632, 0.10, "ALLIED_BLUE", v=20, bevel=0.008)
    box("turret_bustle", (-0.52, 0, 1.70), (0.55, 0.86, 0.34), "IVORY", bevel=0.08)
    box("turret_bustle_rack", (-0.83, 0, 1.72), (0.10, 0.66, 0.24), "STEEL_DARK", bevel=0.03)
    cyl("turret_roof", (-0.02, 0, 1.90), 0.42, 0.08, "IVORY", v=18, bevel=0.03)
    cyl("turret_hatch", (-0.05, 0.24, 1.965), 0.24, 0.07, "STEEL_DARK", v=16, bevel=0.02)
    box("turret_hatch_handle", (-0.05, 0.24, 2.015), (0.16, 0.05, 0.045), "STEEL_LIGHT", bevel=0.01)
    box("turret_hatch_hinge", (-0.24, 0.24, 1.955), (0.10, 0.12, 0.06), "STEEL_DARK", bevel=0.015)
    cyl("turret_vent", (-0.05, -0.26, 1.955), 0.12, 0.07, "KHAKI", v=12, bevel=0.02)
    for sgn in (1, -1):
        pc.add_star(f"turret_star_{sgn}", (0.08, sgn * 0.645, 1.72), 0.16, 0.05, "WHITE")
    box("turret_mantlet", (0.62, 0, 1.68), (0.34, 0.52, 0.34), "STEEL_DARK", bevel=0.06)
    cyl("turret_gun_sleeve", (0.96, 0, 1.68), 0.115, 0.46, "STEEL_DARK", axis="X", v=16, bevel=0.02)
    cyl("turret_gun_barrel", (1.88, 0, 1.68), 0.072, 1.50, "GUNMETAL", axis="X", v=16)
    cyl("turret_gun_muzzle", (2.70, 0, 1.68), 0.10, 0.28, "STEEL_DARK", axis="X", v=16, bevel=0.02)
    cyl("turret_gun_hole", (2.845, 0, 1.68), 0.05, 0.04, "BLACK", axis="X", v=12)
    for i, x in enumerate((2.63, 2.74)):
        box(f"turret_gun_slot_{i}", (x, 0, 1.68), (0.05, 0.21, 0.055), "BLACK")
    cyl("body_antenna_base", (-0.62, 0.34, 1.88), 0.04, 0.10, "STEEL_DARK", v=10)
    tube("body_antenna", (-0.62, 0.34, 1.92), (-0.80, 0.38, 2.78), 0.016, "STEEL_DARK", v=6)

def build_medium_tank():
    pc.reset_scene()
    for sgn, sy in ((1, "l"), (-1, "r")):
        track_loop(sy, sgn * 1.06, 0.52, -3.02, 2.90, 0.18, 0.94, 0.40, 0.30, 11, 9)
        for i, x in enumerate((-2.05, -1.15, -0.25, 0.65, 1.55)):
            road_wheel(f"r{sy}{i}", x, sgn * 1.07, 0.38, 0.38, 0.20, sgn)
        sprocket(f"sprocket_{sy}", 2.32, sgn * 1.06, 0.50, 0.36, sgn, w=0.18)
        sprocket(f"idler_{sy}", -2.62, sgn * 1.06, 0.48, 0.33, sgn, w=0.18)
        box(f"body_fender_{sy}", (-0.05, sgn * 1.10, 1.01), (6.02, 0.60, 0.12), "KHAKI", bevel=0.04)
        box(f"body_mudflap_{sy}", (-3.05, sgn * 1.10, 0.84), (0.06, 0.58, 0.24), "RUBBER", bevel=0.01)
        box(f"body_side_stripe_{sy}", (-0.10, sgn * 1.045, 1.33), (4.20, 0.05, 0.20), "ALLIED_BLUE", bevel=0.012)
        pc.add_star(f"body_side_star_{sy}", (1.45, sgn * 1.095, 1.33), 0.20, 0.05, "WHITE")
        box(f"body_tow_cable_clamp_{sy}", (-1.70, sgn * 1.06, 1.13), (0.10, 0.10, 0.09), "STEEL_DARK", bevel=0.015)
        box(f"body_tow_cable_clamp2_{sy}", (1.05, sgn * 1.06, 1.13), (0.10, 0.10, 0.09), "STEEL_DARK", bevel=0.015)

    box("body_lower_hull", (-0.08, 0, 0.76), (5.50, 1.80, 0.84), "KHAKI", bevel=0.10)
    box("body_upper_hull", (-0.10, 0, 1.32), (5.20, 2.06, 0.52), "IVORY", bevel=0.14)
    mp1, mp2 = (2.86, 0.78), (2.30, 1.56)
    beam("body_glacis", 0, mp1, mp2, 1.92, 0.18, "IVORY", bevel=0.05, extend=0.04)
    box("body_nose", (2.72, 0, 0.95), (0.42, 2.0, 0.44), "KHAKI", bevel=0.08)
    beam("body_rear_plate", 0, (-2.88, 0.80), (-2.58, 1.56), 1.90, 0.16, "KHAKI", bevel=0.05, extend=0.04)
    box("body_rear_filler", (-2.82, 0, 0.95), (0.24, 1.9, 0.44), "KHAKI", bevel=0.06)
    slope_plate("body_glacis_blue", 0, mp1, mp2, 0.10, 0.24, 1.20, 0.05, 0.10, "ALLIED_BLUE", bevel=0.01)
    slope_plate("body_driver_visor", 0.36, mp1, mp2, 0.58, 0.78, 0.46, 0.07, 0.115, "STEEL_DARK", bevel=0.02)

    cyl("body_driver_hatch_base", (1.90, 0.36, 1.62), 0.26, 0.08, "STEEL_DARK", v=20, bevel=0.02)
    cyl("body_driver_hatch_lid", (1.90, 0.36, 1.675), 0.21, 0.05, "KHAKI", v=20, bevel=0.015)
    box("body_driver_hatch_handle", (1.90, 0.36, 1.725), (0.18, 0.05, 0.045), "STEEL_LIGHT", bevel=0.01)
    for i, y in enumerate((0.36, 0.0, -0.36)):
        box(f"body_periscope_frame_{i}", (2.14, y, 1.63), (0.12, 0.26, 0.10), "STEEL_DARK", bevel=0.02)
        box(f"body_periscope_glass_{i}", (2.21, y, 1.645), (0.03, 0.20, 0.06), "GLASS", bevel=0.006)

    pc.add_sphere("body_bowmg_ball", (2.56, -0.45, 1.24), 0.11, "STEEL_DARK", segments=12, rings=6)
    tube("body_bowmg_barrel", (2.60, -0.45, 1.22), (2.98, -0.45, 1.16), 0.032, "GUNMETAL", v=10)
    for sgn in (1, -1):
        box(f"body_light_bracket_{sgn}", (2.66, sgn * 1.10, 1.10), (0.12, 0.14, 0.12), "STEEL_DARK", bevel=0.02)
        cyl(f"body_headlight_housing_{sgn}", (2.72, sgn * 1.10, 1.19), 0.115, 0.15, "STEEL_DARK", axis="X", v=18)
        cyl(f"body_headlight_lens_{sgn}", (2.805, sgn * 1.10, 1.19), 0.095, 0.03, "IVORY_LIGHT", axis="X", v=18)
        box(f"body_light_guard_h_{sgn}", (2.83, sgn * 1.10, 1.19), (0.035, 0.27, 0.035), "STEEL_DARK", bevel=0.008)
        box(f"body_light_guard_v_{sgn}", (2.83, sgn * 1.10, 1.19), (0.035, 0.035, 0.27), "STEEL_DARK", bevel=0.008)
        box(f"body_front_fender_tip_{sgn}", (2.86, sgn * 1.10, 1.04), (0.34, 0.58, 0.08), "KHAKI", bevel=0.03, rot=(0, R(12), 0))
        box(f"body_tow_hook_{sgn}", (2.90, sgn * 0.60, 0.72), (0.08, 0.10, 0.16), "STEEL", bevel=0.02)

    box("body_engine_frame", (-2.0, 0, 1.60), (1.15, 1.55, 0.07), "STEEL_DARK", bevel=0.02)
    box("body_engine_black", (-2.0, 0, 1.635), (1.00, 1.40, 0.04), "BLACK")
    for i in range(7):
        box(f"body_engine_slat_{i}", (-2.0, -0.57 + i * 0.19, 1.67), (1.00, 0.10, 0.045), "STEEL_LIGHT", bevel=0.01)
    for sgn in (1, -1):
        tube(f"body_exhaust_{sgn}", (-2.66, sgn * 0.55, 1.44), (-2.96, sgn * 0.55, 1.32), 0.075, "GUNMETAL", v=12)
        tube(f"body_exhaust_tip_{sgn}", (-2.86, sgn * 0.55, 1.36), (-3.00, sgn * 0.55, 1.305), 0.095, "STEEL_DARK", v=12)
    box("body_rear_hitch", (-2.98, 0, 0.72), (0.14, 0.34, 0.16), "STEEL_DARK", bevel=0.03)

    cyl("body_tarp_roll", (-2.25, -1.14, 1.20), 0.13, 1.00, "OLIVE", axis="X", v=12)
    for i, x in enumerate((-2.60, -2.25, -1.90)):
        box(f"body_tarp_strap_{i}", (x, -1.14, 1.20), (0.07, 0.29, 0.29), "OLIVE_DARK", bevel=0.015)
    for i, x in enumerate((-2.35, -1.50)):
        box(f"body_fender_box_l_{i}", (x, 1.14, 1.20), (0.70, 0.34, 0.26), "KHAKI", bevel=0.03)
        box(f"body_fender_box_latch_{i}", (x, 1.32, 1.23), (0.14, 0.04, 0.06), "STEEL_DARK", bevel=0.01)
    box("body_fender_box_r", (1.85, -1.14, 1.18), (0.80, 0.36, 0.22), "KHAKI", bevel=0.03)
    box("body_fender_box_r_latch", (1.85, -1.33, 1.21), (0.14, 0.04, 0.06), "STEEL_DARK", bevel=0.01)
    box("body_jerry_can", (0.70, -1.15, 1.28), (0.36, 0.18, 0.42), "OLIVE", bevel=0.03)
    cyl("body_jerry_cap", (0.58, -1.15, 1.51), 0.04, 0.05, "STEEL_DARK", v=8)
    box("body_jerry_strap", (0.70, -1.15, 1.49), (0.39, 0.21, 0.04), "OLIVE_DARK", bevel=0.01)
    for sgn in (1, -1):
        tube(f"body_tow_cable_{sgn}", (-1.95, sgn * 1.08, 1.13), (1.25, sgn * 1.08, 1.13), 0.03, "STEEL_DARK", v=8)
        box(f"body_cable_eye_{sgn}", (-2.00, sgn * 1.08, 1.13), (0.12, 0.06, 0.14), "STEEL_DARK", bevel=0.02)

    cyl("turret_ring", (-0.15, 0, 1.62), 0.86, 0.14, "STEEL_DARK", v=24, bevel=0.03)
    cyl("turret_body", (-0.15, 0, 1.89), 0.92, 0.55, "IVORY", v=24, bevel=0.16)
    cyl("turret_band", (-0.15, 0, 1.92), 0.935, 0.16, "ALLIED_BLUE", v=24, bevel=0.01)
    box("turret_bustle", (-1.00, 0, 1.84), (0.70, 1.00, 0.44), "IVORY", bevel=0.13)
    box("turret_bustle_box", (-1.38, 0, 1.86), (0.24, 0.80, 0.30), "KHAKI", bevel=0.04)
    for sgn in (1, -1):
        box(f"turret_bustle_strap_{sgn}", (-1.38, sgn * 0.25, 1.86), (0.26, 0.07, 0.32), "OLIVE_DARK", bevel=0.015)
        pc.add_star(f"turret_star_{sgn}", (-0.15, sgn * 0.955, 1.92), 0.22, 0.05, "WHITE")
    cyl("turret_roof", (-0.18, 0, 2.19), 0.62, 0.08, "IVORY", v=24, bevel=0.03)
    cyl("turret_cupola", (-0.22, 0.34, 2.30), 0.30, 0.18, "IVORY", v=16, bevel=0.04)
    cyl("turret_cupola_hatch", (-0.22, 0.34, 2.41), 0.24, 0.06, "STEEL_DARK", v=18, bevel=0.02)
    box("turret_cupola_handle", (-0.22, 0.34, 2.465), (0.18, 0.05, 0.045), "STEEL_LIGHT", bevel=0.01)
    for i in range(4):
        a = i * math.pi / 2
        box(
            f"turret_cupola_slit_{i}",
            (-0.22 + math.cos(a) * 0.29, 0.34 + math.sin(a) * 0.29, 2.33),
            (0.09, 0.05, 0.06), "BLACK", bevel=0.01, rot=(0, 0, a),
        )
    cyl("turret_loader_hatch", (-0.28, -0.36, 2.25), 0.21, 0.06, "STEEL_DARK", v=18, bevel=0.02)
    box("turret_loader_handle", (-0.28, -0.36, 2.295), (0.15, 0.045, 0.045), "STEEL_LIGHT", bevel=0.01)

    box("turret_mantlet", (0.68, 0, 1.90), (0.42, 0.66, 0.46), "STEEL_DARK", bevel=0.10)
    cyl("turret_gun_sleeve", (1.06, 0, 1.90), 0.145, 0.62, "STEEL_DARK", axis="X", v=20, bevel=0.03)
    cyl("turret_gun_barrel", (2.10, 0, 1.90), 0.095, 2.10, "GUNMETAL", axis="X", v=20)
    cyl("turret_gun_evacuator", (2.25, 0, 1.90), 0.16, 0.62, "STEEL_DARK", axis="X", v=20, bevel=0.03)
    cyl("turret_gun_muzzle", (3.22, 0, 1.90), 0.135, 0.34, "STEEL_DARK", axis="X", v=20, bevel=0.03)
    cyl("turret_gun_hole", (3.395, 0, 1.90), 0.065, 0.04, "BLACK", axis="X", v=12)
    for i, x in enumerate((3.16, 3.27)):
        box(f"turret_gun_slot_{i}", (x, 0, 1.90), (0.06, 0.29, 0.07), "BLACK")
    cyl("body_antenna_base", (-0.90, 0.42, 2.10), 0.055, 0.12, "STEEL_DARK", v=10)
    tube("body_antenna", (-0.90, 0.42, 2.14), (-1.06, 0.47, 3.05), 0.016, "STEEL_DARK", v=6)


def main():
    build_ranger()
    pc.finish_asset("a_ranger")
    build_apc()
    pc.finish_asset("a_apc")
    build_light_tank()
    pc.finish_asset("a_light_tank")
    build_medium_tank()
    pc.finish_asset("a_medium_tank")


if __name__ == "__main__":
    main()
