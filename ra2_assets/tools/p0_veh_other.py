"""P0 vehicles: a_ore_truck, s_heavy_tank, s_ore_truck.

Run:  & "D:\\Blender\\blender.exe" --background --python "D:\\Code\\RedAlert\\ra2_assets\\tools\\p0_veh_other.py"
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc  # noqa: E402

box = pc.add_box
cyl = pc.add_cyl
sph = pc.add_sphere


def rivet(name, loc, axis="Y", r=0.04, h=0.05, mat="STEEL_LIGHT"):
    return cyl(name, loc, r, h, mat, axis=axis, vertices=8)


def rivet_row(prefix, x0, x1, n, y, z, axis="Y", r=0.04, h=0.05, mat="STEEL_LIGHT"):
    for i in range(n):
        t = i / max(n - 1, 1)
        rivet(f"{prefix}_{i}", (x0 + (x1 - x0) * t, y, z), axis=axis, r=r, h=h, mat=mat)


def add_truck_wheel(prefix, x, y, z, r, w, side, lugs=10, bolts=6):
    cyl(prefix + "_tire", (x, y, z), r - 0.03, w, "RUBBER", axis="Y", vertices=20, bevel=0.05)
    cyl(prefix + "_rim", (x, y, z), r * 0.60, w + 0.03, "STEEL_LIGHT", axis="Y", vertices=16, bevel=0.02)
    cyl(prefix + "_rim_dish", (x, y, z), r * 0.44, w + 0.06, "GUNMETAL", axis="Y", vertices=16)
    yo = y + side * (w * 0.5 + 0.05)
    cyl(prefix + "_hub", (x, yo, z), r * 0.21, 0.10, "STEEL_DARK", axis="Y", vertices=12, bevel=0.02)
    cyl(prefix + "_hubcap", (x, yo + side * 0.055, z), r * 0.10, 0.06, "STEEL_LIGHT", axis="Y", vertices=10)
    for i in range(bolts):
        a = math.radians(i * 360.0 / bolts + 15.0)
        cyl(f"{prefix}_bolt_{i}", (x + math.cos(a) * r * 0.36, yo - side * 0.02, z + math.sin(a) * r * 0.36),
            r * 0.055, 0.08, "STEEL_DARK", axis="Y", vertices=8)
    R = r - 0.04
    for i in range(lugs):
        a = math.radians(i * 360.0 / lugs + 9.0)
        box(f"{prefix}_lug_{i}", (x + R * math.cos(a), y, z + R * math.sin(a)), (0.20, w * 1.03, 0.085),
            "RUBBER", bevel=0.015, rot=(0.0, math.radians(90.0) - a, 0.0))


def add_truck_wheels(prefix, z, r, w, front_x, rear_xs, y=1.20):
    for side, tag in ((1, "L"), (-1, "R")):
        add_truck_wheel(f"wheel_front_{tag}", front_x, side * y, z, r, w, side)
        for k, rx in enumerate(rear_xs):
            add_truck_wheel(f"wheel_rear{k}_{tag}", rx, side * y, z, r, w, side)


def add_chassis(prefix, z_top, rail_y=0.62, axles=(), axle_z=0.64):
    box(prefix + "_rail_L", (-0.05, rail_y, z_top), (7.0, 0.20, 0.30), "STEEL_DARK", 0.03)
    box(prefix + "_rail_R", (-0.05, -rail_y, z_top), (7.0, 0.20, 0.30), "STEEL_DARK", 0.03)
    for i, x in enumerate((-3.25, -1.85, -0.35, 0.9, 2.2)):
        box(f"{prefix}_cross_{i}", (x, 0, z_top - 0.04), (0.18, 1.50, 0.20), "STEEL_DARK", 0.02)
    for i, x in enumerate(axles):
        cyl(f"axle_{i}", (x, 0, axle_z), 0.12, 2.36, "STEEL_DARK", axis="Y", vertices=12)
        if x < 0:
            sph(f"differential_{i}", (x, 0, axle_z + 0.04), 0.27, "GUNMETAL", segments=12, rings=6)
    cyl(prefix + "_driveshaft", (-0.1, 0, axle_z + 0.06), 0.07, 5.0, "GUNMETAL", axis="X", vertices=10)


def add_ore_pile(prefix, x0, x1, half_w, z_floor, top_h, seed=1, rows=3, n=9,
                 mats=("GOLD", "HAZARD", "ORANGE", "RUST", "STEEL_DARK", "GOLD", "HAZARD")):
    rnd = random.Random(seed)
    k = 0
    for i in range(n):
        tx = (i + 0.5) / n
        x = x0 + (x1 - x0) * tx
        prof = 0.42 + 0.58 * math.sin(math.pi * tx)
        for j in range(rows):
            ty = (j + 0.5) / rows - 0.5
            y = ty * 2.0 * half_w * 0.70 + rnd.uniform(-0.05, 0.05)
            r = rnd.uniform(0.30, 0.44) * (0.82 + 0.2 * prof)
            fy = 1.0 - 0.55 * (2.0 * ty) ** 2
            zc = z_floor + top_h * prof * fy - r * 0.85
            zc = max(zc, z_floor + r * 0.75)
            mat = mats[(i * 3 + j * 5 + rnd.randint(0, 6)) % len(mats)]
            sph(f"{prefix}_{k}", (x, y, zc), r, mat, segments=10, rings=6,
                scale=(rnd.uniform(0.95, 1.2), rnd.uniform(0.95, 1.2), rnd.uniform(0.62, 0.8)),
                rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0.0, 3.14)))
            k += 1
    for i in range(8):
        x = rnd.uniform(x0 + 0.3, x1 - 0.3)
        tx = (x - x0) / (x1 - x0)
        prof = 0.42 + 0.58 * math.sin(math.pi * tx)
        y = rnd.uniform(-half_w * 0.55, half_w * 0.55)
        r = rnd.uniform(0.14, 0.22)
        fy = 1.0 - 0.55 * (y / half_w) ** 2
        zc = z_floor + top_h * prof * fy * 0.93 + rnd.uniform(0.0, 0.10)
        mat = mats[rnd.randint(0, len(mats) - 1)]
        sph(f"{prefix}_chunk_{i}", (x, y, zc), r, mat, segments=8, rings=5,
            scale=(1.1, 1.05, 0.75),
            rot=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0.0, 3.14)))


# ---------------------------------------------------------------------------
# 1. ALLIED ORE TRUCK
# ---------------------------------------------------------------------------
def build_a_ore_truck():
    R, W = 0.62, 0.54
    add_truck_wheels("a", R, R, W, 2.35, (-1.30, -2.42))
    add_chassis("body_frame", 0.92, axles=(2.35, -1.30, -2.42), axle_z=R)

    # fenders
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_fender_front_{tag}", (2.35, side * 1.26, 1.36), (1.52, 0.58, 0.09), "ALLIED_BLUE_DARK", 0.03)
        box(f"body_fender_rear_{tag}", (-1.86, side * 1.26, 1.36), (2.48, 0.58, 0.09), "ALLIED_BLUE_DARK", 0.03)
        box(f"body_fender_tip_rear_{tag}", (-3.10, side * 1.24, 1.12), (0.07, 0.56, 0.42), "RUBBER", 0.02,
            rot=(0.0, math.radians(-10.0), 0.0))
        box(f"body_fender_tip_front_{tag}", (3.08, side * 1.24, 1.17), (0.07, 0.54, 0.34), "RUBBER", 0.02,
            rot=(0.0, math.radians(12.0), 0.0))
        # steps under doors
        box(f"body_step_{tag}", (1.52, side * 1.08, 0.92), (0.52, 0.22, 0.07), "STEEL_DARK", 0.02)
        box(f"body_step_hanger_a_{tag}", (1.32, side * 1.08, 1.08), (0.05, 0.05, 0.30), "STEEL_DARK", 0.0)
        box(f"body_step_hanger_b_{tag}", (1.72, side * 1.08, 1.08), (0.05, 0.05, 0.30), "STEEL_DARK", 0.0)

    # mid frame / tanks / boxes
    box("body_mid_box", (-0.1, 0, 1.16), (4.35, 1.20, 0.40), "GUNMETAL", 0.05)
    cyl("body_fuel_tank", (0.52, 1.06, 0.90), 0.27, 1.05, "STEEL_LIGHT", axis="X", vertices=16, bevel=0.03)
    cyl("body_fuel_strap_a", (0.16, 1.06, 0.90), 0.285, 0.07, "STEEL_DARK", axis="X", vertices=16)
    cyl("body_fuel_strap_b", (0.88, 1.06, 0.90), 0.285, 0.07, "STEEL_DARK", axis="X", vertices=16)
    cyl("body_fuel_cap", (0.52, 1.06, 1.19), 0.07, 0.08, "STEEL_DARK", axis="Z", vertices=10)
    box("body_tool_box", (0.52, -1.06, 0.92), (1.0, 0.46, 0.50), "ALLIED_BLUE_DARK", 0.04)
    box("body_tool_lid", (0.52, -1.06, 1.19), (1.02, 0.48, 0.05), "ALLIED_BLUE_LIGHT", 0.02)
    box("body_tool_latch", (0.52, -1.30, 1.06), (0.12, 0.05, 0.14), "STEEL_LIGHT", 0.01)
    box("body_battery_box", (1.30, -1.02, 0.98), (0.42, 0.40, 0.36), "STEEL_DARK", 0.03)

    # cab
    box("body_cab_lower", (2.15, 0, 1.64), (1.50, 1.96, 0.90), "ALLIED_BLUE", 0.08)
    box("body_cab_upper", (2.05, 0, 2.34), (1.28, 1.84, 0.56), "ALLIED_BLUE", 0.10)
    box("body_cab_stripe", (2.17, 1.0, 1.42), (1.26, 0.04, 0.16), "ALLIED_BLUE_LIGHT", 0.01)
    box("body_cab_stripe_r", (2.17, -1.0, 1.42), (1.26, 0.04, 0.16), "ALLIED_BLUE_LIGHT", 0.01)
    for side, tag in ((1, "L"), (-1, "R")):
        # side window + frame
        box(f"body_door_frame_{tag}", (2.03, side * 0.912, 2.36), (0.80, 0.045, 0.50), "ALLIED_BLUE_DARK", 0.01)
        box(f"body_side_glass_{tag}", (2.03, side * 0.925, 2.36), (0.70, 0.05, 0.41), "GLASS", 0.0)
        box(f"body_door_seam_a_{tag}", (1.62, side * 0.985, 1.66), (0.05, 0.04, 0.88), "ALLIED_BLUE_DARK", 0.0)
        box(f"body_door_seam_b_{tag}", (2.46, side * 0.985, 1.66), (0.05, 0.04, 0.88), "ALLIED_BLUE_DARK", 0.0)
        box(f"body_door_handle_{tag}", (2.36, side * 1.005, 1.90), (0.16, 0.05, 0.05), "STEEL_LIGHT", 0.01)
        pc.add_star(f"body_cab_star_{tag}", (1.83, side * 1.005, 1.72), 0.20, 0.05, "IVORY_LIGHT")
        # mirrors
        box(f"body_mirror_arm_{tag}", (2.58, side * 1.06, 2.42), (0.05, 0.28, 0.05), "STEEL_DARK", 0.0)
        box(f"body_mirror_{tag}", (2.62, side * 1.19, 2.38), (0.06, 0.15, 0.30), "STEEL_DARK", 0.02)
        box(f"body_mirror_glass_{tag}", (2.655, side * 1.19, 2.38), (0.02, 0.11, 0.24), "GLASS", 0.0)
    # windshield
    box("body_ws_frame", (2.70, 0, 2.35), (0.08, 1.76, 0.54), "ALLIED_BLUE_DARK", 0.03)
    box("body_ws_glass_l", (2.735, 0.42, 2.36), (0.06, 0.74, 0.42), "GLASS", 0.02, rot=(0.0, math.radians(-8.0), 0.0))
    box("body_ws_glass_r", (2.735, -0.42, 2.36), (0.06, 0.74, 0.42), "GLASS", 0.02, rot=(0.0, math.radians(-8.0), 0.0))
    box("body_ws_divider", (2.75, 0, 2.36), (0.08, 0.10, 0.50), "ALLIED_BLUE_DARK", 0.02)
    box("body_cab_visor", (2.63, 0, 2.68), (0.36, 1.92, 0.08), "ALLIED_BLUE_DARK", 0.03)
    box("body_cab_roof", (2.05, 0, 2.65), (1.40, 1.98, 0.10), "ALLIED_BLUE_DARK", 0.04)
    cyl("body_beacon_base", (2.22, 0.0, 2.73), 0.10, 0.07, "STEEL_DARK", axis="Z", vertices=12)
    cyl("body_beacon", (2.22, 0.0, 2.81), 0.075, 0.12, "ORANGE", axis="Z", vertices=12)
    cyl("body_antenna", (1.55, 0.86, 3.02), 0.022, 0.80, "STEEL_DARK", axis="Z", vertices=6)
    box("body_cab_vent", (1.75, 0, 2.715), (0.42, 0.66, 0.06), "STEEL_DARK", 0.02)
    for i in range(3):
        box(f"body_cab_vent_slat_{i}", (1.75, -0.2 + i * 0.2, 2.75), (0.36, 0.07, 0.03), "STEEL_LIGHT", 0.0)

    # hood / nose
    box("body_hood", (3.18, 0, 1.56), (0.62, 1.70, 0.72), "ALLIED_BLUE", 0.08)
    box("body_hood_vent", (3.12, 0, 1.935), (0.36, 1.10, 0.05), "STEEL_DARK", 0.01)
    for i in range(4):
        box(f"body_hood_vent_slat_{i}", (3.12, -0.42 + i * 0.28, 1.965), (0.30, 0.10, 0.03), "STEEL_LIGHT", 0.0)
    for side, tag in ((1, "L"), (-1, "R")):
        for i in range(3):
            box(f"body_hood_louver_{tag}_{i}", (3.18, side * 0.862, 1.44 + i * 0.11), (0.34, 0.03, 0.05), "GUNMETAL", 0.0)
    box("body_grille_frame", (3.51, 0, 1.52), (0.09, 1.30, 0.60), "ALLIED_BLUE_DARK", 0.03)
    box("body_grille_black", (3.552, 0, 1.52), (0.05, 1.10, 0.44), "BLACK", 0.0)
    for i in range(5):
        box(f"body_grille_slat_{i}", (3.585, 0, 1.36 + i * 0.08), (0.045, 1.06, 0.045), "STEEL_LIGHT", 0.0)
    box("body_bumper", (3.56, 0, 0.98), (0.20, 2.30, 0.30), "STEEL_DARK", 0.05)
    for i in range(4):
        box(f"body_bumper_stripe_{i}", (3.675, -0.90 + i * 0.60, 0.98), (0.03, 0.26, 0.22), "HAZARD", 0.0)
    for side, tag in ((1, "L"), (-1, "R")):
        cyl(f"body_headlight_housing_{tag}", (3.53, side * 0.68, 1.62), 0.13, 0.13, "STEEL_DARK", axis="X", vertices=14)
        cyl(f"body_headlight_lens_{tag}", (3.60, side * 0.68, 1.62), 0.10, 0.06, "IVORY_LIGHT", axis="X", vertices=14)
        box(f"body_tow_hook_{tag}", (3.60, side * 0.45, 0.84), (0.14, 0.10, 0.16), "STEEL_DARK", 0.02)
        box(f"body_indicator_{tag}", (3.53, side * 0.84, 1.46), (0.05, 0.10, 0.07), "ORANGE", 0.0)
    cyl("body_exhaust_stack", (1.25, 0.86, 2.28), 0.085, 1.70, "STEEL_DARK", axis="Z", vertices=12)
    cyl("body_exhaust_shield", (1.25, 0.86, 2.30), 0.115, 0.85, "GUNMETAL", axis="Z", vertices=12, bevel=0.02)
    cyl("body_exhaust_tip", (1.20, 0.86, 3.20), 0.10, 0.26, "RUST", axis="Z", vertices=12, rot=(0.0, math.radians(-28.0), 0.0))

    # front shovel / dozer blade
    box("body_blade_back", (3.76, 0, 0.56), (0.10, 2.50, 0.74), "STEEL_DARK", 0.03, rot=(0.0, math.radians(10.0), 0.0))
    box("body_blade_bottom", (3.92, 0, 0.21), (0.56, 2.50, 0.09), "STEEL_DARK", 0.02, rot=(0.0, math.radians(18.0), 0.0))
    box("body_blade_edge", (4.08, 0, 0.16), (0.11, 2.52, 0.13), "HAZARD", 0.02, rot=(0.0, math.radians(18.0), 0.0))
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_blade_side_{tag}", (3.87, side * 1.23, 0.48), (0.68, 0.09, 0.68), "STEEL_DARK", 0.03, rot=(0.0, math.radians(10.0), 0.0))
        box(f"body_blade_rib_{tag}", (3.79, side * 0.55, 0.57), (0.08, 0.10, 0.68), "STEEL", 0.02, rot=(0.0, math.radians(10.0), 0.0))
        box(f"body_push_arm_{tag}", (3.32, side * 0.72, 0.75), (0.80, 0.13, 0.15), "STEEL_DARK", 0.03, rot=(0.0, math.radians(19.0), 0.0))
        cyl(f"body_hydraulic_body_{tag}", (3.24, side * 0.72, 1.00), 0.065, 0.52, "STEEL_LIGHT", axis="Z", vertices=10, rot=(0.0, math.radians(110.0), 0.0))
        cyl(f"body_hydraulic_rod_{tag}", (3.52, side * 0.72, 0.90), 0.036, 0.34, "STEEL_LIGHT", axis="Z", vertices=8, rot=(0.0, math.radians(110.0), 0.0))
        box(f"body_push_mount_{tag}", (2.97, side * 0.72, 0.86), (0.20, 0.24, 0.28), "STEEL_DARK", 0.03)

    # ore bed
    box("body_bed_floor", (-1.33, 0, 1.42), (4.55, 2.60, 0.16), "STEEL_DARK", 0.04)
    for i, x in enumerate((-3.0, -1.35, 0.3)):
        box(f"body_bed_subframe_{i}", (x, 0, 1.24), (0.22, 2.30, 0.22), "STEEL_DARK", 0.02)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_bed_sill_{tag}", (-1.33, side * 1.27, 1.40), (4.60, 0.13, 0.22), "STEEL_DARK", 0.03)
        box(f"body_bed_wall_{tag}", (-1.33, side * 1.26, 2.08), (4.55, 0.11, 1.24), "ALLIED_BLUE_DARK", 0.03,
            rot=(-side * math.radians(9.0), 0.0, 0.0))
        box(f"body_bed_panel_{tag}", (-1.33, side * 1.315, 2.05), (3.85, 0.05, 0.62), "ALLIED_BLUE", 0.02,
            rot=(-side * math.radians(9.0), 0.0, 0.0))
        box(f"body_bed_stripe_{tag}", (-1.33, side * 1.365, 2.17), (3.70, 0.035, 0.16), "ALLIED_BLUE_LIGHT", 0.0,
            rot=(-side * math.radians(9.0), 0.0, 0.0))
        for i, x in enumerate((-3.45, -2.36, -1.27, -0.18, 0.86)):
            box(f"body_bed_rib_{tag}_{i}", (x, side * 1.335, 2.08), (0.15, 0.13, 1.27), "STEEL_DARK", 0.02,
                rot=(-side * math.radians(9.0), 0.0, 0.0))
        box(f"body_bed_rail_{tag}", (-1.33, side * 1.405, 2.70), (4.64, 0.18, 0.11), "STEEL", 0.03)
        pc.add_star(f"body_bed_star_{tag}", (-1.90, side * 1.36, 2.04), 0.27, 0.05, "IVORY_LIGHT",
                    rot=(-side * math.radians(9.0), 0.0, 0.0))
        for i in range(4):
            x = -3.05 + i * 1.15
            rivet(f"body_bed_rail_rivet_{tag}_{i}", (x, side * 1.44, 2.70), axis="Y", r=0.04, h=0.06)
    box("body_bed_headboard", (0.93, 0, 2.12), (0.15, 2.50, 1.40), "ALLIED_BLUE", 0.05)
    box("body_bed_head_rail", (0.93, 0, 2.84), (0.22, 2.56, 0.10), "STEEL_DARK", 0.03)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_bed_head_rib_{tag}", (0.84, side * 0.85, 2.14), (0.10, 0.12, 1.26), "ALLIED_BLUE_DARK", 0.02)
    box("body_bed_tailgate", (-3.63, 0, 2.08), (0.14, 2.52, 1.24), "ALLIED_BLUE_DARK", 0.05)
    box("body_bed_tail_panel", (-3.71, 0, 2.08), (0.05, 1.70, 0.66), "ALLIED_BLUE", 0.02)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_tail_latch_{tag}", (-3.735, side * 0.95, 2.30), (0.07, 0.10, 0.55), "STEEL_LIGHT", 0.02)
        cyl(f"body_tail_hinge_{tag}", (-3.66, side * 0.80, 1.49), 0.075, 0.22, "STEEL_DARK", axis="Y", vertices=10)
        box(f"body_tail_light_{tag}", (-3.73, side * 1.08, 1.34), (0.05, 0.16, 0.10), "ORANGE", 0.0)
    pc.add_star("body_bed_tail_star", (-3.75, 0, 2.10), 0.26, 0.05, "IVORY_LIGHT", rot=(0.0, 0.0, math.radians(90.0)))
    box("body_rear_underrun", (-3.66, 0, 0.82), (0.16, 2.30, 0.18), "STEEL_DARK", 0.04)
    for i in range(3):
        box(f"body_rear_stripe_{i}", (-3.75, -0.7 + i * 0.7, 0.82), (0.03, 0.28, 0.13), "HAZARD", 0.0)

    add_ore_pile("body_ore", -3.40, 0.72, 1.14, 1.49, 1.88, seed=11)


# ---------------------------------------------------------------------------
# 2. SOVIET HEAVY TANK (twin gun, Rhino-like)
# ---------------------------------------------------------------------------
def add_tank_track(prefix, tag, yc, width=0.60, half_len=2.65, arc_r=0.46, zc=0.52):
    zb, zt = zc - arc_r, zc + arc_r
    n = 12
    for i in range(n):
        x = -half_len + (i + 0.5) * (2.0 * half_len / n)
        box(f"track_{tag}_bottom_{i}", (x, yc, zb), (0.41, width, 0.12), "STEEL_DARK", 0.02)
        box(f"track_{tag}_top_{i}", (x, yc, zt), (0.41, width, 0.12), "STEEL_DARK", 0.02)
        if i % 2 == 0:
            box(f"track_{tag}_grouser_b_{i}", (x, yc, zb - 0.045), (0.10, width * 0.92, 0.04), "STEEL", 0.0)
    for e, sx in (("front", 1), ("rear", -1)):
        for i, deg in enumerate((-72.0, -36.0, 0.0, 36.0, 72.0)):
            a = math.radians(deg)
            x = sx * (half_len + arc_r * math.cos(a))
            z = zc + arc_r * math.sin(a)
            rot = a + math.radians(90.0) if sx > 0 else math.radians(180.0) + a - math.radians(90.0)
            if sx > 0:
                rot = a + math.radians(90.0)
            else:
                rot = a - math.radians(90.0)
            box(f"track_{tag}_{e}_arc_{i}", (x, yc, z), (0.32, width, 0.12), "STEEL_DARK", 0.02, rot=(0.0, rot, 0.0))


def build_s_heavy_tank():
    # ---- tracks & running gear ----
    for side, tag in ((1, "L"), (-1, "R")):
        yc = side * 1.10
        add_tank_track("t", tag, yc)
        for i, x in enumerate((-2.15, -1.29, -0.43, 0.43, 1.29, 2.15)):
            cyl(f"wheel_road_{tag}_{i}", (x, side * 1.06, 0.48), 0.35, 0.46, "STEEL_DARK", axis="Y", vertices=16, bevel=0.03)
            cyl(f"wheel_road_rim_{tag}_{i}", (x, side * 1.09, 0.48), 0.22, 0.48, "GUNMETAL", axis="Y", vertices=14)
            cyl(f"wheel_road_hub_{tag}_{i}", (x, side * 1.16, 0.48), 0.145, 0.40, "STEEL_LIGHT", axis="Y", vertices=12)
            for k in range(4):
                a = math.radians(k * 90.0 + 45.0)
                cyl(f"wheel_road_bolt_{tag}_{i}_{k}", (x + 0.26 * math.cos(a), side * 1.335, 0.48 + 0.26 * math.sin(a)),
                    0.038, 0.05, "STEEL_LIGHT", axis="Y", vertices=8)
        cyl(f"wheel_idler_{tag}", (-2.65, side * 1.06, 0.52), 0.40, 0.50, "STEEL_DARK", axis="Y", vertices=16, bevel=0.03)
        cyl(f"wheel_idler_hub_{tag}", (-2.65, side * 1.20, 0.52), 0.16, 0.30, "STEEL_LIGHT", axis="Y", vertices=12)
        cyl(f"wheel_sprocket_{tag}", (2.65, side * 1.06, 0.52), 0.40, 0.50, "STEEL_DARK", axis="Y", vertices=16, bevel=0.03)
        cyl(f"wheel_sprocket_hub_{tag}", (2.65, side * 1.20, 0.52), 0.16, 0.30, "STEEL_LIGHT", axis="Y", vertices=12)
        cyl(f"wheel_sprocket_cap_{tag}", (2.65, side * 1.37, 0.52), 0.08, 0.10, "CRIMSON_LIGHT", axis="Y", vertices=10)
        cyl(f"wheel_idler_cap_{tag}", (-2.65, side * 1.37, 0.52), 0.08, 0.10, "CRIMSON_LIGHT", axis="Y", vertices=10)

    # ---- hull ----
    box("body_lower_hull", (0.0, 0, 0.76), (5.70, 1.72, 0.60), "STEEL_DARK", 0.08)
    box("body_upper_hull", (-0.06, 0, 1.19), (5.85, 2.16, 0.56), "STEEL", 0.12)
    box("body_glacis", (2.62, 0, 1.22), (1.05, 2.16, 0.17), "STEEL", 0.05, rot=(0.0, math.radians(38.0), 0.0))
    box("body_lower_glacis", (2.80, 0, 0.80), (0.50, 1.74, 0.42), "STEEL_DARK", 0.06, rot=(0.0, math.radians(35.0), 0.0))
    for side, tag in ((1, "L"), (-1, "R")):
        for i, (x, z) in enumerate(((2.46, 1.385), (2.74, 1.165))):
            box(f"body_spare_link_{tag}_{i}", (x, side * 0.66, z), (0.30, 0.50, 0.09), "STEEL_DARK", 0.02,
                rot=(0.0, math.radians(38.0), 0.0))
            box(f"body_spare_link_rib_{tag}_{i}", (x, side * 0.66, z + 0.045), (0.08, 0.42, 0.05), "STEEL", 0.0,
                rot=(0.0, math.radians(38.0), 0.0))
        # fenders, mud flaps, skirts
        box(f"body_fender_{tag}", (0.0, side * 1.19, 1.045), (6.15, 0.64, 0.09), "STEEL_DARK", 0.03)
        box(f"body_mudflap_front_{tag}", (3.08, side * 1.19, 0.86), (0.07, 0.62, 0.36), "STEEL_DARK", 0.02, rot=(0.0, math.radians(-12.0), 0.0))
        box(f"body_mudflap_rear_{tag}", (-3.08, side * 1.19, 0.86), (0.07, 0.62, 0.36), "STEEL_DARK", 0.02, rot=(0.0, math.radians(12.0), 0.0))
        box(f"body_side_skirt_{tag}", (-0.15, side * 1.44, 0.86), (3.90, 0.08, 0.44), "STEEL", 0.03)
        box(f"body_skirt_stripe_{tag}", (-0.15, side * 1.487, 0.90), (2.60, 0.04, 0.20), "CRIMSON", 0.01)
        for i in range(8):
            rivet(f"body_skirt_rivet_{tag}_{i}", (-1.80 + i * 0.47, side * 1.487, 1.01), r=0.04, h=0.05)
        rivet_row(f"body_hull_rivet_{tag}", -2.80, 2.60, 13, side * 1.0, 1.485, axis="Z", r=0.04, h=0.05, mat="STEEL_LIGHT")
        # stowage boxes on front fenders
        box(f"body_stow_{tag}", (1.65, side * 1.22, 1.21), (1.15, 0.46, 0.26), "OLIVE_DARK", 0.04)
        box(f"body_stow_lid_{tag}", (1.65, side * 1.22, 1.35), (1.17, 0.48, 0.05), "OLIVE", 0.02)
        for i, x in enumerate((1.30, 2.00)):
            box(f"body_stow_strap_{tag}_{i}", (x, side * 1.22, 1.29), (0.06, 0.49, 0.24), "STEEL_DARK", 0.0)
        # rear fuel drums (crimson)
        for k, x in enumerate((-2.52, -1.66)):
            box(f"body_drum_cradle_{tag}_{k}", (x, side * 1.22, 1.115), (0.62, 0.50, 0.07), "STEEL_DARK", 0.02)
            cyl(f"body_drum_{tag}_{k}", (x, side * 1.22, 1.29), 0.19, 0.80, "CRIMSON", axis="X", vertices=16, bevel=0.03)
            for j, dx in enumerate((-0.22, 0.22)):
                cyl(f"body_drum_band_{tag}_{k}_{j}", (x + dx, side * 1.22, 1.29), 0.20, 0.07, "STEEL_DARK", axis="X", vertices=16)
            cyl(f"body_drum_cap_{tag}_{k}", (x + 0.41, side * 1.22, 1.29), 0.075, 0.05, "STEEL_LIGHT", axis="X", vertices=10)
            cyl(f"body_drum_bung_{tag}_{k}", (x, side * 1.30, 1.47), 0.05, 0.06, "STEEL_DARK", axis="Y", vertices=8)
        # headlights
        cyl(f"body_headlight_{tag}", (2.80, side * 1.20, 1.23), 0.11, 0.16, "STEEL_DARK", axis="X", vertices=12)
        cyl(f"body_headlight_lens_{tag}", (2.885, side * 1.20, 1.23), 0.085, 0.05, "IVORY_LIGHT", axis="X", vertices=12)
        box(f"body_marker_{tag}", (2.90, side * 1.34, 1.19), (0.05, 0.10, 0.07), "ORANGE", 0.0)
        # tow hooks
        box(f"body_tow_hook_{tag}", (-3.05, side * 0.84, 0.98), (0.16, 0.14, 0.20), "STEEL_DARK", 0.03)

    # engine deck & rear
    box("body_engine_deck", (-1.85, 0, 1.50), (2.10, 1.75, 0.09), "STEEL_DARK", 0.03)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_grille_frame_{tag}", (-1.85, side * 0.42, 1.565), (0.88, 0.64, 0.05), "STEEL", 0.02)
        box(f"body_grille_black_{tag}", (-1.85, side * 0.42, 1.585), (0.78, 0.54, 0.03), "BLACK", 0.0)
        for i in range(5):
            box(f"body_grille_slat_{tag}_{i}", (-1.85, side * 0.42 - 0.22 + i * 0.11, 1.61), (0.80, 0.055, 0.04), "STEEL_LIGHT", 0.0)
    box("body_rear_plate", (-3.00, 0, 1.14), (0.16, 2.06, 0.52), "STEEL_DARK", 0.04)
    for side, tag in ((1, "L"), (-1, "R")):
        cyl(f"body_exhaust_pipe_{tag}", (-3.08, side * 0.58, 1.30), 0.10, 0.52, "STEEL_DARK", axis="X", vertices=12)
        cyl(f"body_exhaust_tip_{tag}", (-3.33, side * 0.58, 1.30), 0.115, 0.12, "RUST", axis="X", vertices=12)
        box(f"body_exhaust_shield_{tag}", (-3.02, side * 0.58, 1.43), (0.55, 0.36, 0.06), "STEEL", 0.02)
        box(f"body_tail_light_{tag}", (-3.09, side * 0.88, 1.10), (0.05, 0.13, 0.09), "ORANGE", 0.0)
    pc.add_star("body_rear_star", (-3.09, 0, 1.16), 0.20, 0.05, "CRIMSON_LIGHT", rot=(0.0, 0.0, math.radians(90.0)))
    # driver hatch
    cyl("body_driver_hatch", (1.75, 0.44, 1.50), 0.27, 0.08, "STEEL_LIGHT", axis="Z", vertices=16, bevel=0.02)
    box("body_driver_hinge", (1.50, 0.44, 1.52), (0.10, 0.26, 0.06), "STEEL_DARK", 0.02)
    box("body_driver_periscope", (1.98, 0.44, 1.53), (0.18, 0.24, 0.09), "BLACK", 0.02)
    for i, x in enumerate((0.98, 1.22)):
        box(f"body_hull_seam_{i}", (x, 0, 1.475), (0.04, 1.9, 0.02), "STEEL_DARK", 0.0)

    # ---- turret ----
    cyl("turret_ring", (-0.25, 0, 1.51), 0.92, 0.14, "STEEL_DARK", axis="Z", vertices=20)
    box("turret_main", (-0.28, 0, 1.82), (1.85, 1.72, 0.62), "STEEL", 0.22)
    box("turret_roof", (-0.30, 0, 2.155), (1.42, 1.34, 0.07), "STEEL_LIGHT", 0.03)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"turret_cheek_{tag}", (-0.25, side * 0.90, 1.82), (1.50, 0.10, 0.54), "STEEL_DARK", 0.03,
            rot=(-side * math.radians(8.0), 0.0, 0.0))
        pc.add_star(f"turret_star_{tag}", (-0.30, side * 0.975, 1.84), 0.25, 0.05, "CRIMSON_LIGHT",
                    rot=(-side * math.radians(8.0), 0.0, 0.0))
        rivet_row(f"turret_rivet_{tag}", -0.88, 0.42, 5, side * 0.975, 2.03, r=0.035, h=0.05)
        # smoke grenade launchers
        for i in range(3):
            x, z = 0.36 + i * 0.11, 1.93 + i * 0.065
            cyl(f"turret_smoke_{tag}_{i}", (x, side * 1.00, z), 0.062, 0.34, "GUNMETAL", axis="Z", vertices=10,
                rot=(0.0, math.radians(55.0), side * math.radians(25.0)))
        box(f"turret_smoke_base_{tag}", (0.45, side * 0.95, 1.93), (0.42, 0.10, 0.18), "STEEL_DARK", 0.02)
    box("turret_mantlet", (0.50, 0, 1.84), (0.62, 1.42, 0.52), "STEEL_DARK", 0.10)
    box("turret_mantlet_top", (0.50, 0, 2.105), (0.50, 1.20, 0.08), "STEEL", 0.03)
    # twin guns
    for side, tag in ((1, "L"), (-1, "R")):
        y = side * 0.29
        cyl(f"turret_gun_sleeve_{tag}", (0.92, y, 1.84), 0.145, 0.78, "STEEL_DARK", axis="X", vertices=16, bevel=0.02)
        cyl(f"turret_gun_collar_{tag}", (1.35, y, 1.84), 0.135, 0.14, "STEEL_DARK", axis="X", vertices=16, bevel=0.02)
        cyl(f"turret_gun_barrel_{tag}", (2.12, y, 1.84), 0.085, 2.50, "STEEL", axis="X", vertices=16)
        cyl(f"turret_gun_evac_{tag}", (2.05, y, 1.84), 0.125, 0.55, "STEEL_DARK", axis="X", vertices=16, bevel=0.02)
        for j, dx in enumerate((1.80, 2.30)):
            cyl(f"turret_gun_evac_ring_{tag}_{j}", (dx, y, 1.84), 0.142, 0.06, "STEEL_DARK", axis="X", vertices=16)
        for j, dx in enumerate((3.10, 3.22, 3.34, 3.46, 3.57)):
            cyl(f"turret_gun_brake_{tag}_{j}", (dx, y, 1.84), 0.152, 0.055 if j < 4 else 0.11, "STEEL_DARK", axis="X", vertices=16)
        cyl(f"turret_gun_bore_{tag}", (3.625, y, 1.84), 0.066, 0.04, "BLACK", axis="X", vertices=12)
    # cupola + hatches
    cyl("turret_cupola_base", (-0.10, 0.40, 2.22), 0.38, 0.09, "STEEL_DARK", axis="Z", vertices=18)
    cyl("turret_cupola", (-0.10, 0.40, 2.28), 0.33, 0.18, "STEEL_LIGHT", axis="Z", vertices=16, bevel=0.02)
    cyl("turret_cupola_hatch", (-0.10, 0.40, 2.385), 0.275, 0.07, "STEEL", axis="Z", vertices=16, bevel=0.02)
    box("turret_cupola_hinge", (-0.40, 0.40, 2.385), (0.14, 0.30, 0.07), "STEEL_DARK", 0.02)
    box("turret_cupola_block_a", (0.19, 0.40, 2.30), (0.07, 0.18, 0.08), "BLACK", 0.01)
    box("turret_cupola_block_b", (-0.10, 0.69, 2.30), (0.18, 0.07, 0.08), "BLACK", 0.01)
    box("turret_cupola_block_c", (-0.39, 0.40, 2.30), (0.07, 0.18, 0.08), "BLACK", 0.01)
    cyl("turret_loader_hatch", (-0.64, -0.36, 2.20), 0.25, 0.07, "STEEL_LIGHT", axis="Z", vertices=16, bevel=0.02)
    box("turret_loader_hinge", (-0.90, -0.36, 2.21), (0.10, 0.24, 0.06), "STEEL_DARK", 0.02)
    box("turret_loader_handle", (-0.60, -0.36, 2.25), (0.20, 0.05, 0.04), "STEEL_DARK", 0.01)
    # roof fittings
    sph("turret_vent", (-0.42, 0.06, 2.22), 0.12, "STEEL_LIGHT", segments=12, rings=6, scale=(1.0, 1.0, 0.7))
    box("turret_periscope", (0.22, -0.34, 2.225), (0.18, 0.30, 0.10), "BLACK", 0.02)
    box("turret_periscope_guard", (0.22, -0.34, 2.19), (0.24, 0.36, 0.04), "STEEL_DARK", 0.01)
    cyl("turret_antenna_base", (-0.92, -0.62, 2.20), 0.07, 0.16, "STEEL_DARK", axis="Z", vertices=10)
    cyl("turret_antenna", (-0.92, -0.62, 2.82), 0.022, 1.10, "STEEL_DARK", axis="Z", vertices=6)
    # AA MG
    cyl("turret_mg_post", (-0.08, 0.72, 2.42), 0.045, 0.34, "STEEL_DARK", axis="Z", vertices=10)
    box("turret_mg_body", (0.10, 0.72, 2.60), (0.42, 0.09, 0.13), "GUNMETAL", 0.02)
    cyl("turret_mg_barrel", (0.68, 0.72, 2.61), 0.030, 0.76, "STEEL_DARK", axis="X", vertices=10)
    cyl("turret_mg_barrel_tip", (1.09, 0.72, 2.61), 0.042, 0.12, "STEEL_DARK", axis="X", vertices=10)
    box("turret_mg_ammo", (0.02, 0.90, 2.54), (0.24, 0.14, 0.20), "OLIVE_DARK", 0.02)
    # bustle + rack + tarp
    box("turret_bustle", (-1.35, 0, 1.82), (0.55, 1.32, 0.52), "STEEL_DARK", 0.10)
    box("turret_bustle_plate", (-1.63, 0, 1.82), (0.05, 1.0, 0.34), "STEEL", 0.02)
    box("turret_rack_top", (-1.74, 0, 1.98), (0.07, 1.34, 0.06), "STEEL_DARK", 0.0)
    box("turret_rack_bottom", (-1.74, 0, 1.62), (0.07, 1.34, 0.06), "STEEL_DARK", 0.0)
    for i, y in enumerate((-0.62, 0.0, 0.62)):
        box(f"turret_rack_post_{i}", (-1.74, y, 1.80), (0.07, 0.07, 0.40), "STEEL_DARK", 0.0)
    cyl("turret_tarp", (-1.66, 0, 1.82), 0.13, 1.06, "OLIVE", axis="Y", vertices=14)
    for i, y in enumerate((-0.34, 0.34)):
        cyl(f"turret_tarp_strap_{i}", (-1.66, y, 1.82), 0.14, 0.06, "STEEL_DARK", axis="Y", vertices=14)
    cyl("turret_hatch_spare", (-1.67, 0.42, 2.11), 0.16, 0.05, "STEEL_DARK", axis="Z", vertices=12)


# ---------------------------------------------------------------------------
# 3. SOVIET ORE TRUCK
# ---------------------------------------------------------------------------
def build_s_ore_truck():
    R, W = 0.64, 0.54
    add_truck_wheels("s", R, R, W, 2.35, (-1.30, -2.42))
    add_chassis("body_frame", 0.94, axles=(2.35, -1.30, -2.42), axle_z=R)

    for side, tag in ((1, "L"), (-1, "R")):
        # fenders (steel, crimson strip)
        box(f"body_fender_front_{tag}", (2.35, side * 1.26, 1.375), (1.52, 0.58, 0.09), "STEEL_DARK", 0.03)
        box(f"body_fender_front_strip_{tag}", (2.35, side * 1.37, 1.43), (1.20, 0.22, 0.035), "CRIMSON", 0.0)
        box(f"body_fender_rear_{tag}", (-1.86, side * 1.26, 1.375), (2.48, 0.58, 0.09), "STEEL_DARK", 0.03)
        box(f"body_fender_rear_strip_{tag}", (-1.86, side * 1.37, 1.43), (2.10, 0.22, 0.035), "CRIMSON", 0.0)
        box(f"body_mudflap_rear_{tag}", (-3.11, side * 1.24, 1.10), (0.07, 0.56, 0.46), "RUBBER", 0.02, rot=(0.0, math.radians(-10.0), 0.0))
        box(f"body_mudflap_front_{tag}", (3.09, side * 1.24, 1.16), (0.07, 0.54, 0.36), "RUBBER", 0.02, rot=(0.0, math.radians(12.0), 0.0))
        # steps
        box(f"body_step_{tag}", (1.52, side * 1.08, 0.92), (0.52, 0.22, 0.07), "STEEL_DARK", 0.02)
        box(f"body_step_hanger_a_{tag}", (1.32, side * 1.08, 1.08), (0.05, 0.05, 0.30), "STEEL_DARK", 0.0)
        box(f"body_step_hanger_b_{tag}", (1.72, side * 1.08, 1.08), (0.05, 0.05, 0.30), "STEEL_DARK", 0.0)

    # mid frame / tanks
    box("body_mid_box", (-0.1, 0, 1.18), (4.35, 1.20, 0.40), "GUNMETAL", 0.05)
    cyl("body_fuel_tank", (0.52, 1.08, 0.92), 0.27, 1.05, "STEEL_LIGHT", axis="X", vertices=16, bevel=0.03)
    cyl("body_fuel_strap_a", (0.16, 1.08, 0.92), 0.285, 0.07, "CRIMSON_DARK", axis="X", vertices=16)
    cyl("body_fuel_strap_b", (0.88, 1.08, 0.92), 0.285, 0.07, "CRIMSON_DARK", axis="X", vertices=16)
    box("body_tool_box", (0.52, -1.08, 0.94), (1.0, 0.46, 0.52), "STEEL_DARK", 0.04)
    box("body_tool_lid", (0.52, -1.08, 1.22), (1.02, 0.48, 0.05), "CRIMSON", 0.02)
    box("body_tool_latch", (0.52, -1.32, 1.08), (0.12, 0.05, 0.14), "STEEL_LIGHT", 0.01)
    cyl("body_air_tank", (1.25, -1.04, 1.02), 0.16, 0.70, "STEEL", axis="X", vertices=14, bevel=0.02)

    # armored cab
    box("body_cab_lower", (2.10, 0, 1.64), (1.30, 1.96, 0.90), "GUNMETAL", 0.07)
    box("body_cab_upper", (2.06, 0, 2.38), (1.36, 1.88, 0.68), "GUNMETAL", 0.10)
    box("body_cab_roof", (2.04, 0, 2.76), (1.46, 2.00, 0.10), "CRIMSON", 0.04)
    box("body_cab_brow", (2.76, 0, 2.66), (0.16, 1.90, 0.12), "CRIMSON_DARK", 0.03)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_cab_waist_{tag}", (2.10, side * 1.0, 1.42), (1.26, 0.04, 0.20), "CRIMSON", 0.01)
        box(f"body_cab_belt_{tag}", (2.10, side * 0.995, 2.02), (1.28, 0.04, 0.07), "STEEL_DARK", 0.01)
        box(f"body_door_frame_{tag}", (2.03, side * 0.932, 2.38), (0.80, 0.045, 0.50), "STEEL_DARK", 0.01)
        box(f"body_side_glass_{tag}", (2.03, side * 0.945, 2.38), (0.68, 0.05, 0.40), "GLASS", 0.0)
        box(f"body_door_seam_a_{tag}", (1.62, side * 0.985, 1.66), (0.05, 0.04, 0.86), "STEEL_DARK", 0.0)
        box(f"body_door_seam_b_{tag}", (2.46, side * 0.985, 1.66), (0.05, 0.04, 0.86), "STEEL_DARK", 0.0)
        box(f"body_door_handle_{tag}", (2.36, side * 1.005, 1.90), (0.16, 0.05, 0.05), "STEEL_LIGHT", 0.01)
        pc.add_star(f"body_cab_star_{tag}", (1.86, side * 1.005, 1.72), 0.21, 0.05, "CRIMSON_LIGHT")
        for i in range(3):
            rivet(f"body_cab_rivet_{tag}_{i}", (1.58 + i * 0.50, side * 1.0, 2.02), r=0.035, h=0.05)
        # mirrors
        box(f"body_mirror_arm_{tag}", (2.58, side * 1.06, 2.44), (0.05, 0.28, 0.05), "STEEL_DARK", 0.0)
        box(f"body_mirror_{tag}", (2.62, side * 1.19, 2.40), (0.06, 0.15, 0.30), "STEEL_DARK", 0.02)
        box(f"body_mirror_glass_{tag}", (2.655, side * 1.19, 2.40), (0.02, 0.11, 0.24), "GLASS", 0.0)
    # windshield
    box("body_ws_frame", (2.75, 0, 2.38), (0.08, 1.80, 0.54), "STEEL_DARK", 0.03)
    box("body_ws_glass_l", (2.785, 0.42, 2.39), (0.06, 0.72, 0.42), "GLASS", 0.02, rot=(0.0, math.radians(-6.0), 0.0))
    box("body_ws_glass_r", (2.785, -0.42, 2.39), (0.06, 0.72, 0.42), "GLASS", 0.02, rot=(0.0, math.radians(-6.0), 0.0))
    box("body_ws_divider", (2.80, 0, 2.39), (0.08, 0.11, 0.50), "CRIMSON_DARK", 0.02)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_ws_shutter_{tag}", (2.80, side * 0.42, 2.615), (0.07, 0.72, 0.07), "CRIMSON", 0.0)
    # roof rack + searchlight + tarp
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_roof_rail_{tag}", (2.02, side * 0.86, 2.86), (1.24, 0.06, 0.06), "STEEL_DARK", 0.01)
        for i, x in enumerate((1.46, 2.02, 2.58)):
            box(f"body_roof_post_{tag}_{i}", (x, side * 0.86, 2.81), (0.05, 0.05, 0.14), "STEEL_DARK", 0.0)
    for i, x in enumerate((1.46, 2.02, 2.58)):
        box(f"body_roof_cross_{i}", (x, 0, 2.86), (0.05, 1.76, 0.05), "STEEL_DARK", 0.0)
    cyl("body_roof_tarp", (1.76, 0, 2.98), 0.14, 1.16, "OLIVE_DARK", axis="Y", vertices=14)
    for i, y in enumerate((-0.36, 0.36)):
        cyl(f"body_roof_tarp_strap_{i}", (1.76, y, 2.98), 0.15, 0.06, "STEEL_DARK", axis="Y", vertices=14)
    cyl("body_beacon_base", (2.46, -0.42, 2.87), 0.09, 0.10, "STEEL_DARK", axis="Z", vertices=12)
    cyl("body_beacon", (2.46, -0.42, 2.97), 0.07, 0.12, "ORANGE", axis="Z", vertices=12)
    cyl("body_searchlight_post", (2.42, 0.55, 2.88), 0.045, 0.16, "STEEL_DARK", axis="Z", vertices=10)
    cyl("body_searchlight", (2.48, 0.55, 2.98), 0.14, 0.18, "STEEL_DARK", axis="X", vertices=14, bevel=0.02)
    cyl("body_searchlight_lens", (2.58, 0.55, 2.98), 0.11, 0.05, "IVORY_LIGHT", axis="X", vertices=14)
    # vertical grille on cab front
    box("body_grille_frame", (2.775, 0, 1.62), (0.08, 1.24, 0.66), "STEEL_DARK", 0.03)
    box("body_grille_black", (2.805, 0, 1.62), (0.05, 1.02, 0.50), "BLACK", 0.0)
    for i in range(5):
        box(f"body_grille_slat_{i}", (2.835, -0.40 + i * 0.20, 1.62), (0.05, 0.055, 0.52), "STEEL_LIGHT", 0.0)
    for side, tag in ((1, "L"), (-1, "R")):
        cyl(f"body_headlight_{tag}", (2.80, side * 0.72, 1.96), 0.14, 0.14, "STEEL_DARK", axis="X", vertices=14)
        cyl(f"body_headlight_lens_{tag}", (2.885, side * 0.72, 1.96), 0.105, 0.05, "IVORY_LIGHT", axis="X", vertices=14)
        box(f"body_headlight_guard_top_{tag}", (2.87, side * 0.72, 2.115), (0.06, 0.26, 0.035), "STEEL_DARK", 0.0)
        box(f"body_headlight_guard_mid_{tag}", (2.89, side * 0.72, 1.96), (0.04, 0.26, 0.035), "STEEL_DARK", 0.0)
        box(f"body_indicator_{tag}", (3.04, side * 0.86, 1.86), (0.04, 0.10, 0.07), "ORANGE", 0.0)
    # crimson heavy bumper
    box("body_bumper", (2.80, 0, 1.02), (0.24, 2.30, 0.34), "STEEL_DARK", 0.06)
    box("body_bumper_plate", (2.935, 0, 1.02), (0.05, 1.30, 0.22), "CRIMSON", 0.01)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_bumper_end_{tag}", (2.80, side * 1.16, 1.02), (0.28, 0.10, 0.36), "CRIMSON_DARK", 0.02)
        box(f"body_tow_hook_{tag}", (2.95, side * 0.42, 0.86), (0.18, 0.12, 0.16), "STEEL_DARK", 0.03)
    # twin exhaust stacks behind cab
    for side, tag in ((1, "L"), (-1, "R")):
        cyl(f"body_exhaust_{tag}", (1.30, side * 0.86, 2.38), 0.085, 1.95, "STEEL_DARK", axis="Z", vertices=12)
        cyl(f"body_exhaust_shield_{tag}", (1.30, side * 0.86, 2.55), 0.12, 0.95, "GUNMETAL", axis="Z", vertices=12, bevel=0.02)
        cyl(f"body_exhaust_tip_{tag}", (1.23, side * 0.86, 3.38), 0.105, 0.28, "RUST", axis="Z", vertices=12, rot=(0.0, math.radians(-30.0), 0.0))
        box(f"body_exhaust_bracket_{tag}", (1.30, side * 0.86, 1.72), (0.20, 0.24, 0.10), "STEEL_DARK", 0.02)

    # ---- front grinder drum ----
    gx, gz = 3.48, 0.52
    cyl("body_grinder_drum", (gx, 0, gz), 0.40, 2.30, "STEEL_DARK", axis="Y", vertices=20, bevel=0.04)
    cyl("body_grinder_axle", (gx, 0, gz), 0.10, 2.86, "STEEL_LIGHT", axis="Y", vertices=12)
    for i in range(12):
        a = math.radians(i * 30.0 + 15.0)
        rot = (0.0, math.radians(90.0) - a, 0.0)
        box(f"body_grinder_paddle_{i}", (gx + 0.43 * math.cos(a), 0, gz + 0.43 * math.sin(a)), (0.16, 2.32, 0.13),
            "STEEL", 0.02, rot=rot)
        for j, y in enumerate((-0.62, 0.62)):
            box(f"body_grinder_tooth_{i}_{j}", (gx + 0.40 * math.cos(a), y, gz + 0.40 * math.sin(a)), (0.14, 0.36, 0.22),
                "STEEL_LIGHT", 0.025, rot=rot)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_grinder_fork_{tag}", (3.22, side * 1.20, 0.64), (0.50, 0.11, 0.58), "STEEL_DARK", 0.04)
        cyl(f"body_grinder_boss_{tag}", (gx, side * 1.22, gz), 0.17, 0.16, "STEEL_LIGHT", axis="Y", vertices=14, bevel=0.02)
        cyl(f"body_grinder_cap_{tag}", (gx, side * 1.33, gz), 0.09, 0.10, "CRIMSON_LIGHT", axis="Y", vertices=12)
        cyl(f"body_grinder_motor_{tag}", (gx, side * 1.47, gz), 0.15, 0.24, "CRIMSON_DARK", axis="Y", vertices=14, bevel=0.02)
        box(f"body_grinder_arm_{tag}", (2.96, side * 0.90, 0.74), (0.52, 0.14, 0.20), "STEEL_DARK", 0.03)
    box("body_grinder_brace", (3.18, 0, 1.08), (0.12, 2.56, 0.12), "STEEL_DARK", 0.03)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_grinder_guard_{tag}", (3.18, side * 0.46, 1.10), (0.10, 0.10, 0.22), "STEEL_DARK", 0.0)

    # ---- ore bed ----
    box("body_bed_floor", (-1.36, 0, 1.42), (4.55, 2.62, 0.16), "STEEL_DARK", 0.04)
    for i, x in enumerate((-3.05, -1.4, 0.25)):
        box(f"body_bed_subframe_{i}", (x, 0, 1.24), (0.22, 2.34, 0.22), "STEEL_DARK", 0.02)
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_bed_sill_{tag}", (-1.36, side * 1.30, 1.42), (4.60, 0.14, 0.24), "STEEL_DARK", 0.03)
        box(f"body_bed_wall_{tag}", (-1.36, side * 1.28, 2.10), (4.55, 0.12, 1.34), "CRIMSON", 0.03,
            rot=(-side * math.radians(4.0), 0.0, 0.0))
        box(f"body_bed_band_low_{tag}", (-1.36, side * 1.325, 1.74), (4.58, 0.06, 0.15), "STEEL_DARK", 0.02,
            rot=(-side * math.radians(4.0), 0.0, 0.0))
        box(f"body_bed_band_high_{tag}", (-1.36, side * 1.365, 2.52), (4.58, 0.06, 0.15), "STEEL_DARK", 0.02,
            rot=(-side * math.radians(4.0), 0.0, 0.0))
        for i, x in enumerate((-3.48, -2.40, -1.32, -0.24, 0.80)):
            box(f"body_bed_rib_{tag}_{i}", (x, side * 1.36, 2.10), (0.14, 0.12, 1.36), "STEEL_DARK", 0.02,
                rot=(-side * math.radians(4.0), 0.0, 0.0))
        box(f"body_bed_rail_{tag}", (-1.36, side * 1.35, 2.82), (4.64, 0.19, 0.11), "STEEL", 0.03)
        box(f"body_bed_panel_{tag}", (-1.36, side * 1.325, 2.13), (3.20, 0.05, 0.52), "CRIMSON_LIGHT", 0.02,
            rot=(-side * math.radians(4.0), 0.0, 0.0))
        cyl(f"body_bed_emblem_disc_{tag}", (-1.70, side * 1.365, 2.13), 0.34, 0.05, "GOLD", axis="Y", vertices=18,
            rot=(-side * math.radians(4.0), 0.0, 0.0))
        pc.add_star(f"body_bed_star_{tag}", (-1.70, side * 1.40, 2.13), 0.27, 0.05, "CRIMSON_DARK",
                    rot=(-side * math.radians(4.0), 0.0, 0.0))
        for i in range(5):
            rivet(f"body_bed_rail_rivet_{tag}_{i}", (-3.2 + i * 0.92, side * 1.455, 2.82), r=0.045, h=0.07)
    box("body_bed_headboard", (0.92, 0, 2.22), (0.16, 2.60, 1.56), "CRIMSON_DARK", 0.05)
    box("body_bed_head_edge", (0.92, 0, 3.02), (0.26, 2.68, 0.10), "STEEL_DARK", 0.03)
    for i, y in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
        box(f"body_bed_screen_bar_{i}", (0.92, y, 3.22), (0.06, 0.07, 0.36), "STEEL_DARK", 0.0)
    box("body_bed_screen_top", (0.92, 0, 3.41), (0.07, 2.24, 0.07), "STEEL_DARK", 0.01)
    box("body_bed_screen_mid", (0.92, 0, 3.22), (0.05, 2.24, 0.05), "STEEL_DARK", 0.0)
    box("body_bed_tailgate", (-3.66, 0, 2.10), (0.15, 2.66, 1.36), "CRIMSON_DARK", 0.05)
    box("body_bed_tail_panel", (-3.745, 0, 2.10), (0.05, 1.86, 0.74), "CRIMSON", 0.02)
    cyl("body_bed_tail_emblem", (-3.775, 0, 2.10), 0.36, 0.05, "GOLD", axis="X", vertices=18)
    pc.add_star("body_bed_tail_star", (-3.805, 0, 2.10), 0.28, 0.05, "CRIMSON_DARK", rot=(0.0, 0.0, math.radians(90.0)))
    for side, tag in ((1, "L"), (-1, "R")):
        box(f"body_tail_latch_{tag}", (-3.755, side * 1.0, 2.56), (0.07, 0.10, 0.50), "STEEL_LIGHT", 0.02)
        for j in range(2):
            cyl(f"body_tail_hinge_{tag}_{j}", (-3.68, side * (0.62 + j * 0.62), 1.48), 0.08, 0.20, "STEEL_DARK", axis="Y", vertices=10)
        box(f"body_tail_light_{tag}", (-3.77, side * 1.16, 1.36), (0.05, 0.16, 0.10), "ORANGE", 0.0)
        box(f"body_rear_fender_stay_{tag}", (-3.05, side * 1.24, 1.42), (0.10, 0.10, 0.60), "STEEL_DARK", 0.02)
    box("body_rear_bumper", (-3.74, 0, 0.86), (0.18, 2.36, 0.22), "STEEL_DARK", 0.04)
    for i in range(4):
        box(f"body_rear_bumper_stripe_{i}", (-3.84, -0.9 + i * 0.6, 0.86), (0.03, 0.26, 0.16), "HAZARD", 0.0)

    add_ore_pile("body_ore", -3.42, 0.70, 1.15, 1.49, 1.92, seed=29,
                 mats=("RUST", "GOLD", "STEEL_DARK", "HAZARD", "ORANGE", "STEEL", "GOLD"))


def main():
    builders = (
        ("a_ore_truck", build_a_ore_truck),
        ("s_heavy_tank", build_s_heavy_tank),
        ("s_ore_truck", build_s_ore_truck),
    )
    for asset_id, fn in builders:
        pc.reset_scene()
        fn()
        pc.finish_asset(asset_id)
    print("ALL_VEHICLES_DONE")


if __name__ == "__main__":
    main()
