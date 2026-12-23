"""P1 building pilot: AMRADR, ATESLA, GACNST, GAPILE (Blender 5.3, background-safe)."""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
r = math.radians


def report(asset_id):
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    verts = sum(len(o.data.vertices) for o in objs)
    print("TRIS %s objects=%d tris=%d verts=%d" % (asset_id, len(objs), tris, verts))


def rod(name, p0, p1, radius, mat, vertices=10):
    a = Vector(p0)
    b = Vector(p1)
    d = b - a
    ob = pc.add_cyl(name, (a + b) * 0.5, radius, d.length, mat, vertices=vertices)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


def ring_x(name, loc, radius, mat, minor=0.09, maj_seg=20):
    return pc.add_torus(name, loc, radius, minor, mat, rot=(0, r(90), 0), major_segments=maj_seg, minor_segments=8)


def valve_wheel(name, loc, radius, mat):
    pc.add_torus(name, loc, radius, 0.05, mat, major_segments=16, minor_segments=6)


# =====================================================================
# AMRADR  Allied Airforce Command Headquarters (radar tower + air pad)
# =====================================================================
def build_amradr():
    pc.reset_scene()
    TX, TY = -4.8, 0.4
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    BLUE = "ALLIED_BLUE"
    BLUE_L = "ALLIED_BLUE_LIGHT"
    BLUE_D = "ALLIED_BLUE_DARK"

    # ---- base platform
    pc.add_box("base_slab", (1.2, 0, 0.14), (17.6, 12.6, 0.28), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("base_top", (1.2, 0, 0.30), (17.2, 12.2, 0.08), "CONCRETE", bevel=0.03)
    pc.add_box("base_edge_f", (9.95, 0, 0.30), (0.10, 12.3, 0.10), "HAZARD")

    # ---- tower octagonal stepped tiers
    def octa(name, z0, z1, rad, mat, bevel=0.05):
        pc.add_cyl(name, (TX, TY, (z0 + z1) * 0.5), rad, z1 - z0, mat, vertices=8, bevel=bevel, rot=(0, 0, r(22.5)))

    octa("tw_plinth", 0.34, 0.70, 3.25, "CONCRETE_LIGHT", 0.07)
    octa("tw_tier1", 0.70, 1.95, 2.65, WHITE2, 0.05)
    octa("tw_tier1_base", 0.70, 1.05, 2.75, "CONCRETE", 0.03)
    octa("tw_tier1_blue", 1.45, 1.72, 2.72, BLUE, 0.02)
    octa("tw_tier2", 1.95, 3.10, 2.15, WHITE, 0.05)
    octa("tw_tier2_blue", 2.52, 2.74, 2.21, BLUE, 0.02)
    octa("tw_shaft", 3.10, 6.70, 1.55, WHITE2, 0.04)

    # vertical blue-dark ribs + steel bands on the shaft
    for i in range(8):
        a = i * math.pi / 4.0 + r(22.5)
        px, py = TX + math.cos(a) * 1.50, TY + math.sin(a) * 1.50
        pc.add_box("tw_shaft_rib_%d" % i, (px, py, 4.85), (0.16, 0.62, 2.9), BLUE_D, rot=(0, 0, a + math.pi / 2))
    for z in (3.35, 6.42):
        pc.add_cyl("tw_shaft_band_%d" % int(z * 10), (TX, TY, z), 1.62, 0.20, "STEEL", vertices=16)

    # collar + conical neck + top platform
    octa("tw_collar", 6.70, 7.45, 2.05, WHITE, 0.05)
    octa("tw_collar_blue", 6.82, 7.04, 2.12, BLUE, 0.02)
    octa("tw_neck", 7.45, 9.05, 1.62, BLUE_D, 0.03)
    pc.add_cone("tw_neck_cone", (TX, TY, 8.25), 1.62, 0.95, 1.6, WHITE, vertices=12)
    octa("tw_top", 8.95, 9.32, 1.95, "STEEL_DARK", 0.04)
    valve_wheel("tw_top_ring", (TX, TY, 9.30), 1.86, BLUE_L)

    # lower buttress pods around the tower
    for i, a in enumerate((r(155), r(205), r(255), r(310))):
        px, py = TX + math.cos(a) * 2.15, TY + math.sin(a) * 2.15
        pc.add_cyl("tw_pod_%d" % i, (px, py, 1.55), 0.70, 1.75, WHITE, vertices=14, bevel=0.04)
        pc.add_cyl("tw_pod_band_%d" % i, (px, py, 1.95), 0.74, 0.24, BLUE, vertices=14)
        pc.add_cyl("tw_pod_cap_%d" % i, (px, py, 2.50), 0.52, 0.22, "STEEL", vertices=14)
        pc.add_sphere("tw_pod_dome_%d" % i, (px, py, 2.66), 0.42, WHITE, segments=12, rings=6, scale=(1, 1, 0.6))

    # two side antenna pods higher up
    for i, (ox, oy) in enumerate(((-1.65, 1.65), (-1.95, -1.45))):
        px, py = TX + ox, TY + oy
        pc.add_cyl("tw_side_%d" % i, (px, py, 1.85), 0.62, 2.35, WHITE, vertices=14, bevel=0.04)
        pc.add_cyl("tw_side_band_%d" % i, (px, py, 2.35), 0.66, 0.26, BLUE, vertices=14)
        pc.add_cyl("tw_side_blue_%d" % i, (px, py, 2.82), 0.58, 0.24, BLUE_D, vertices=14)
        for k, (dx, dy) in enumerate(((0.22, 0.10), (-0.22, 0.14), (0.02, -0.24))):
            pc.add_cyl("tw_ant_%d_%d" % (i, k), (px + dx, py + dy, 4.55 + 0.3 * k), 0.045, 3.3 + 0.4 * k, "STEEL_LIGHT", vertices=8)
            pc.add_sphere("tw_ant_tip_%d_%d" % (i, k), (px + dx, py + dy, 6.2 + 0.45 * k), 0.07, BLUE_L, segments=8, rings=5)

    # ---- radar dish assembly
    DZ = 12.1
    tilt = r(55.0)
    rot = (0, tilt, 0)
    d = Vector((math.sin(tilt), 0.0, math.cos(tilt)))
    u = Vector((0.0, 1.0, 0.0))
    v = Vector((math.cos(tilt), 0.0, -math.sin(tilt)))
    c = Vector((TX + 0.2, TY, DZ))
    pc.add_box("radar_yoke", (TX, TY, 9.85), (1.2, 1.3, 1.1), "STEEL", bevel=0.05)
    pc.add_cyl("radar_pivot", (TX, TY, 10.55), 0.42, 0.9, "STEEL_DARK", vertices=14)
    pc.add_sphere("radar_dish", c, 3.35, WHITE, segments=28, rings=12, scale=(1, 1, 0.30), rot=rot)
    pc.add_torus("radar_rim", c + d * 0.02, 3.33, 0.13, "STEEL_DARK", rot=rot, major_segments=24, minor_segments=8)
    pc.add_torus("radar_band", c + d * 0.20, 2.20, 0.07, BLUE, rot=rot, major_segments=20, minor_segments=6)
    pc.add_cyl("radar_hub", c + d * 0.78, 0.66, 0.20, BLUE, vertices=16, rot=rot)
    pc.add_cyl("radar_hub_cap", c + d * 0.92, 0.36, 0.16, "STEEL_LIGHT", vertices=12, rot=rot)
    feed = c + d * 3.0
    rod("radar_boom", c - d * 0.1, feed, 0.12, "STEEL_DARK", vertices=10)
    pc.add_sphere("radar_feed", feed, 0.34, "STEEL_LIGHT", segments=12, rings=8)
    pc.add_cyl("radar_feed_tip", feed + d * 0.28, 0.14, 0.35, "STEEL_DARK", vertices=10, rot=rot)
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        rim = c + d * 0.14 + (u * math.cos(a) + v * math.sin(a)) * 3.10
        rod("radar_strut_%d" % i, rim, feed, 0.055, "STEEL_DARK", vertices=8)
    for i in range(4):
        a = i * math.pi / 2.0
        side = (u * math.cos(a) + v * math.sin(a))
        rod("radar_spoke_%d" % i, c + d * 0.80, c + d * 0.18 + side * 3.05, 0.085, "STEEL_DARK", vertices=8)
    pc.add_cyl("radar_mast", (TX - 1.15, TY + 0.9, 10.7), 0.055, 2.6, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("radar_mast_beacon", (TX - 1.15, TY + 0.9, 12.05), 0.11, "CRIMSON", segments=10, rings=6)

    # ---- air pad / landing field (4 marked squares, yellow X)
    PX, PY = 3.65, 0.0
    PS = 11.2
    pc.add_box("pad_slab", (PX, PY, 0.20), (PS, PS, 0.40), "CONCRETE_DARK", bevel=0.07)
    pc.add_box("pad_deck", (PX, PY, 0.41), (PS - 0.5, PS - 0.5, 0.06), "CONCRETE", bevel=0.02)
    # border strips
    for i, (ox, oy, sx, sy) in enumerate((
        (0, PS / 2 - 0.42, PS - 0.6, 0.18), (0, -PS / 2 + 0.42, PS - 0.6, 0.18),
        (PS / 2 - 0.42, 0, 0.18, PS - 0.6), (-PS / 2 + 0.42, 0, 0.18, PS - 0.6))):
        pc.add_box("pad_border_%d" % i, (PX + ox, PY + oy, 0.46), (sx, sy, 0.05), "STEEL_LIGHT")
    cell = 2.72
    for iy in (-1, 1):
        for ix in (-1, 1):
            cx, cy = PX + ix * cell, PY + iy * cell
            tag = "%s%s" % ("P" if ix > 0 else "N", "P" if iy > 0 else "N")
            pc.add_box("pad_cell_" + tag, (cx, cy, 0.465), (4.55, 4.55, 0.05), "CONCRETE_LIGHT")
            for k, (ox, oy, sx, sy) in enumerate(((0, 2.18, 4.55, 0.30), (0, -2.18, 4.55, 0.30),
                                                   (2.18, 0, 0.30, 4.55), (-2.18, 0, 0.30, 4.55))):
                pc.add_box("pad_cell_frame_%s_%d" % (tag, k), (cx + ox, cy + oy, 0.48), (sx, sy, 0.07), BLUE)
            pc.add_box("pad_cell_in_" + tag, (cx, cy, 0.475), (3.5, 3.5, 0.04), BLUE_D)
            pc.add_box("pad_cell_in2_" + tag, (cx, cy, 0.49), (2.7, 2.7, 0.035), "CONCRETE_LIGHT")
            for k, a in enumerate((0, 90)):
                pc.add_box("pad_cell_bar_%s_%d" % (tag, k), (cx, cy, 0.505), (3.9, 0.34, 0.04), "HAZARD", rot=(0, 0, r(a)))
            pc.add_cyl("pad_cell_hub_" + tag, (cx, cy, 0.52), 0.62, 0.06, BLUE, vertices=16)
            pc.add_cyl("pad_cell_hub2_" + tag, (cx, cy, 0.55), 0.36, 0.05, "HAZARD", vertices=12)
    # yellow X strips across the whole pad
    pc.add_box("pad_x_a", (PX, PY, 0.50), (PS - 1.4, 0.34, 0.05), "HAZARD", rot=(0, 0, r(45)))
    pc.add_box("pad_x_b", (PX, PY, 0.50), (PS - 1.4, 0.34, 0.05), "HAZARD", rot=(0, 0, r(-45)))
    pc.add_box("pad_center", (PX, PY, 0.53), (0.85, 0.85, 0.06), "STEEL_LIGHT", rot=(0, 0, r(45)))
    # corner posts with lights
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        px, py = PX + sx * (PS / 2 - 0.30), PY + sy * (PS / 2 - 0.30)
        pc.add_box("pad_post_%d" % i, (px, py, 0.72), (0.30, 0.30, 0.68), "STEEL_DARK", bevel=0.03)
        pc.add_sphere("pad_post_lamp_%d" % i, (px, py, 1.12), 0.13, "CYAN_LIGHT", segments=10, rings=6)
    # connector walkway from tower to pad
    pc.add_box("walkway", (0.15, 0.0, 0.52), (2.4, 2.0, 0.28), "CONCRETE_LIGHT", bevel=0.04)
    pc.add_box("walkway_step", (1.15, 0.0, 0.48), (0.6, 2.2, 0.20), "STEEL", bevel=0.02)

    pc.finish_asset("amradr", out_root=OUT_ROOT)
    report("amradr")


# =====================================================================
# ATESLA  Allied Prism Cannon tower
# =====================================================================
def build_atesla():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    RED = "CRIMSON"
    RED_L = "CRIMSON_LIGHT"
    RED_D = "CRIMSON_DARK"

    # ---- base
    pc.add_cyl("base_ring", (0, 0, 0.14), 1.95, 0.28, "CONCRETE_DARK", vertices=24, bevel=0.05)
    pc.add_cyl("base_plinth", (0, 0, 0.40), 1.72, 0.32, "CONCRETE_LIGHT", vertices=24, bevel=0.05)
    pc.add_cone("base_skirt", (0, 0, 1.02), 1.66, 1.22, 1.0, WHITE2, vertices=24)
    pc.add_cyl("base_collar", (0, 0, 1.62), 1.28, 0.26, "STEEL_LIGHT", vertices=20, bevel=0.03)
    pc.add_cyl("base_collar_red", (0, 0, 1.78), 1.12, 0.12, RED, vertices=20)

    # red armour plates around the skirt
    for i in range(8):
        a = i * math.pi / 4.0
        px, py = math.cos(a) * 1.34, math.sin(a) * 1.34
        pc.add_box("base_plate_%d" % i, (px, py, 1.02), (1.0, 0.20, 1.05), RED if i % 2 == 0 else RED_D,
                   bevel=0.03, rot=(-r(17), 0, a - math.pi / 2))
        pc.add_box("base_plate_stud_%d" % i, (px * 1.06, py * 1.06, 1.36), (0.34, 0.16, 0.20), "STEEL_LIGHT",
                   rot=(-r(17), 0, a - math.pi / 2))
    # front emblem frame (+X)
    pc.add_box("emblem_frame", (1.42, 0, 0.98), (0.26, 1.25, 1.15), RED, bevel=0.04, rot=(0, r(17), 0))
    pc.add_box("emblem_inner", (1.50, 0, 0.98), (0.20, 0.78, 0.72), RED_D, rot=(0, r(17), 0))
    pc.add_box("emblem_core", (1.55, 0, 1.00), (0.14, 0.40, 0.44), "STEEL_DARK", rot=(0, r(17), 0))
    pc.add_box("emblem_glow", (1.60, 0, 0.98), (0.07, 0.18, 0.24), "CYAN_LIGHT", rot=(0, r(17), 0))
    pc.add_box("emblem_cap", (1.38, 0, 1.62), (0.34, 1.42, 0.16), "STEEL_LIGHT", bevel=0.02)

    # ---- slim core column + silver rods
    pc.add_cyl("core_lower", (0, 0, 1.86), 0.46, 0.26, "STEEL_DARK", vertices=16)
    pc.add_cyl("core", (0, 0, 3.72), 0.30, 3.86, "STEEL_DARK", vertices=16)
    pc.add_cyl("core_sleeve", (0, 0, 3.05), 0.38, 0.50, RED, vertices=16)
    for i in range(6):
        a = i * math.pi / 3.0 + r(30)
        px, py = math.cos(a) * 0.66, math.sin(a) * 0.66
        pc.add_cyl("rod_%d" % i, (px, py, 3.68), 0.095, 3.55, WHITE, vertices=10)
        pc.add_cyl("rod_foot_%d" % i, (px, py, 1.98), 0.17, 0.22, "STEEL", vertices=10)
        pc.add_sphere("rod_top_%d" % i, (px, py, 5.46), 0.12, WHITE, segments=10, rings=6)
    for z in (2.15, 5.35):
        pc.add_cyl("rod_collar_%d" % int(z * 10), (0, 0, z), 0.86, 0.16, "STEEL", vertices=16)
    pc.add_cyl("rod_collar_red", (0, 0, 2.15), 0.90, 0.08, RED, vertices=16)

    # ---- upper ring / collar
    pc.add_cyl("mid_ring", (0, 0, 5.62), 1.00, 0.24, "STEEL_LIGHT", vertices=20, bevel=0.03)
    pc.add_cyl("mid_cone", (0, 0, 5.92), 0.96, 0.55, WHITE, vertices=20)
    pc.add_cyl("mid_ring_red", (0, 0, 6.28), 0.82, 0.26, RED, vertices=18, bevel=0.02)
    pc.add_cyl("mid_ring_white", (0, 0, 6.56), 0.70, 0.30, WHITE2, vertices=18)
    valve_wheel("mid_gold_ring", (0, 0, 6.34), 0.84, "GOLD")

    # ---- prism crown: dark core, silver prongs, red accents
    pc.add_cone("crown_neck", (0, 0, 7.05), 0.70, 0.52, 0.80, "STEEL_DARK", vertices=16)
    pc.add_cyl("crown_band", (0, 0, 7.35), 0.66, 0.22, RED, vertices=16)
    pc.add_cyl("crown_core", (0, 0, 8.15), 0.36, 1.45, "STEEL_DARK", vertices=14)
    pc.add_cone("crown_core_tip", (0, 0, 9.05), 0.32, 0.10, 0.45, "STEEL_LIGHT", vertices=14)
    pc.add_sphere("crown_prism", (0, 0, 9.05), 0.20, "CYAN_LIGHT", segments=12, rings=8)
    for ring_i, (n, rad, z0, z1, lean, rr) in enumerate(((8, 0.55, 7.30, 9.55, 1.42, 0.135), (8, 0.34, 7.55, 9.15, 1.18, 0.11))):
        for i in range(n):
            a = i * 2 * math.pi / n + (r(22.5) if ring_i == 0 else 0)
            b0 = Vector((math.cos(a) * rad, math.sin(a) * rad, z0))
            b1 = Vector((math.cos(a) * rad * lean, math.sin(a) * rad * lean, z1))
            rod("prong_%d_%d" % (ring_i, i), b0, b1, rr, WHITE, vertices=8)
            pc.add_sphere("prong_tip_%d_%d" % (ring_i, i), b1, rr * 1.35, WHITE, segments=10, rings=6)
            pc.add_box("prong_foot_%d_%d" % (ring_i, i), (b0.x, b0.y, z0 - 0.06), (rr * 3.2, rr * 3.2, 0.22), RED,
                       rot=(0, 0, a))
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        rod("crown_brace_%d" % i, (math.cos(a) * 0.58, math.sin(a) * 0.58, 7.62),
            (math.cos(a) * 0.44, math.sin(a) * 0.44, 8.70), 0.07, "STEEL", vertices=8)

    # four small fins on the lower collar
    for i in range(4):
        a = i * math.pi / 2.0
        pc.add_box("fin_%d" % i, (math.cos(a) * 1.0, math.sin(a) * 1.0, 5.66), (0.16, 0.56, 0.74), RED,
                   bevel=0.02, rot=(0, 0, a))

    pc.finish_asset("atesla", out_root=OUT_ROOT)
    report("atesla")


# =====================================================================
# GACNST  Allied Construction Yard
# =====================================================================
def build_gacnst():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    BLUE = "ALLIED_BLUE"
    BLUE_L = "ALLIED_BLUE_LIGHT"
    BLUE_D = "ALLIED_BLUE_DARK"
    STEEL = "STEEL"

    # ---- platform
    pc.add_box("yard_slab", (0.0, 0.0, 0.16), (21.0, 18.6, 0.32), "CONCRETE_DARK", bevel=0.10)
    pc.add_box("yard_deck", (0.0, 0.0, 0.35), (20.5, 18.1, 0.08), "CONCRETE", bevel=0.04)
    pc.add_box("yard_step", (10.65, 0.0, 0.14), (0.5, 5.2, 0.28), "CONCRETE_LIGHT", bevel=0.04)

    # ---- main hall: three parallel vaults, ridge along X
    HX = -1.2
    HL = 9.4
    HY = (-3.85, 0.0, 3.85)
    R = 1.98
    Z0 = 0.40
    SPR = 3.02
    pc.add_box("hall_walls", (HX, 0.0, (Z0 + SPR) * 0.5), (HL - 0.3, 7.7 + 2 * R - 0.15, SPR - Z0), WHITE2, bevel=0.05)
    pc.add_box("hall_plinth", (HX, 0.0, Z0 + 0.22), (HL - 0.05, 7.7 + 2 * R + 0.10, 0.44), "CONCRETE", bevel=0.04)
    pc.add_box("hall_skirt", (HX, 0.0, Z0 + 0.85), (HL - 0.1, 7.7 + 2 * R + 0.02, 0.36), "STEEL_DARK", bevel=0.03)
    for i, yc in enumerate(HY):
        tag = "V%d" % i
        pc.add_cyl(tag + "_vault", (HX, yc, SPR), R, HL, WHITE, axis="X", vertices=20)
        pc.add_cyl(tag + "_vault_mid", (HX, yc, SPR), R + 0.03, 1.15, WHITE2, axis="X", vertices=20)
        pc.add_cyl(tag + "_band_f", (2.30, yc, SPR), R + 0.055, 0.42, BLUE, axis="X", vertices=20)
        pc.add_cyl(tag + "_band_m", (HX - 1.6, yc, SPR), R + 0.055, 0.34, BLUE, axis="X", vertices=20)
        pc.add_cyl(tag + "_band_r", (-5.05, yc, SPR), R + 0.055, 0.34, BLUE, axis="X", vertices=20)
        # gable face trim
        pc.add_cyl(tag + "_gable", (3.46, yc, SPR), R + 0.02, 0.22, WHITE2, axis="X", vertices=20)
        pc.add_cyl(tag + "_gable_bad", (3.56, yc, SPR), R - 0.42, 0.10, "STEEL_DARK", axis="X", vertices=20)
        pc.add_cyl(tag + "_vent", (3.70, yc, SPR + 0.55), 0.42, 0.16, "STEEL_LIGHT", axis="X", vertices=14)
        pc.add_cyl(tag + "_vent_core", (3.78, yc, SPR + 0.55), 0.24, 0.06, "BLACK", axis="X", vertices=12)
        # blue side stripe on the outer vaults
        if i != 1:
            sy = -1 if i == 0 else 1
            pc.add_box(tag + "_side_stripe", (1.4, yc + sy * (R - 0.06), Z0 + 1.55), (5.6, 0.14, 0.42), BLUE, bevel=0.02)
            for k in range(3):
                pc.add_box(tag + "_nib_%d" % k, (-3.4 + 1.8 * k, yc + sy * (R + 0.02), Z0 + 0.72), (0.7, 0.18, 0.7),
                           BLUE_D, bevel=0.02)
    # blue roof spine along the middle vault
    pc.add_box("roof_spine", (HX, 0.0, SPR + R + 0.02), (HL - 1.2, 0.54, 0.14), BLUE, bevel=0.02)

    # ---- front facade & door
    FX = 3.52
    pc.add_box("front_lintel", (FX, 0.0, 2.72), (0.34, 7.6, 0.78), WHITE2, bevel=0.04)
    pc.add_box("front_lintel_band", (FX + 0.14, 0.0, 2.98), (0.14, 7.5, 0.22), BLUE)
    pc.add_box("front_pier_l", (FX, -2.85, 1.72), (0.42, 1.95, 2.64), WHITE, bevel=0.04)
    pc.add_box("front_pier_r", (FX, 2.85, 1.72), (0.42, 1.95, 2.64), WHITE, bevel=0.04)
    for sy in (-1, 1):
        pc.add_box("pier_stripe_%s" % ("P" if sy > 0 else "N"), (FX + 0.20, sy * 2.85, 1.75), (0.10, 1.20, 0.34), BLUE)
        pc.add_box("pier_blue_%s" % ("P" if sy > 0 else "N"), (FX + 0.20, sy * 3.55, 1.35), (0.10, 0.42, 1.45), BLUE_D)
    pc.add_box("door_frame", (FX + 0.05, 0.0, 1.62), (0.30, 4.42, 2.62), "STEEL_DARK", bevel=0.04)
    pc.add_box("door_recess", (FX + 0.18, 0.0, 1.55), (0.14, 3.95, 2.42), "BLACK")
    for k in range(8):
        pc.add_box("door_slat_%d" % k, (FX + 0.27, 0.0, 0.48 + 0.30 * k), (0.08, 3.85, 0.15), "STEEL_LIGHT")
    for k in range(3):
        pc.add_box("door_rib_%d" % k, (FX + 0.30, -1.30 + 1.30 * k, 1.55), (0.06, 0.10, 2.42), "STEEL_DARK")
    pc.add_box("door_hazard", (FX + 0.30, 0.0, 0.32), (0.07, 3.95, 0.14), "HAZARD")
    pc.add_box("door_lamp", (FX + 0.16, 0.0, 3.06), (0.16, 1.5, 0.16), "CYAN_LIGHT")
    # shield emblem above the door
    pc.add_cyl("emblem_back", (FX + 0.20, 0.0, 3.62), 0.62, 0.22, "STEEL_DARK", axis="X", vertices=20)
    pc.add_cyl("emblem_disc", (FX + 0.30, 0.0, 3.62), 0.52, 0.10, WHITE, axis="X", vertices=20)
    pc.add_cone("emblem_wing_a", (FX + 0.38, -0.26, 3.60), 0.30, 0.04, 0.08, BLUE_D, vertices=4, rot=(r(90), 0, r(40)))
    pc.add_cone("emblem_wing_b", (FX + 0.38, 0.26, 3.60), 0.30, 0.04, 0.08, BLUE_D, vertices=4, rot=(r(90), 0, r(-40)))
    pc.add_cone("emblem_beak", (FX + 0.40, 0.0, 3.58), 0.16, 0.03, 0.10, "STEEL_DARK", vertices=4, rot=(0, r(90), 0))
    pc.add_box("emblem_chevron", (FX + 0.40, 0.0, 3.86), (0.06, 0.56, 0.12), BLUE)

    # ---- two rear tank pylons with tall blue fins
    for i, (tx, ty) in enumerate(((-5.35, -3.35), (-5.35, -0.75))):
        tag = "PYL%d" % i
        pc.add_cyl(tag + "_base", (tx, ty, 1.10), 1.22, 1.45, WHITE2, vertices=18, bevel=0.05)
        pc.add_cyl(tag + "_band", (tx, ty, 1.62), 1.26, 0.24, BLUE, vertices=18)
        pc.add_cyl(tag + "_top", (tx, ty, 2.02), 1.06, 0.40, "STEEL_DARK", vertices=18)
        pc.add_sphere(tag + "_dome", (tx, ty, 2.20), 0.92, "GUNMETAL", segments=16, rings=8, scale=(1, 1, 0.72))
        pc.add_sphere(tag + "_cap", (tx, ty, 2.80), 0.22, BLUE_L, segments=10, rings=6)
        # fin: broad curved flag-like pylon leaning back
        pc.add_box(tag + "_fin", (tx - 0.55, ty, 5.85), (0.42, 0.92, 5.1), BLUE, bevel=0.06, rot=(0, r(-9), 0))
        pc.add_box(tag + "_fin_edge", (tx - 0.78, ty, 5.90), (0.20, 1.0, 5.25), BLUE_L, bevel=0.05, rot=(0, r(-9), 0))
        pc.add_box(tag + "_fin_cap", (tx - 0.10, ty, 8.50), (0.62, 0.70, 0.55), BLUE_D, bevel=0.06, rot=(0, r(-9), 0))
        pc.add_box(tag + "_fin_stem", (tx - 0.05, ty, 3.28), (0.30, 0.46, 1.25), "STEEL", rot=(0, r(-9), 0))
    # small crane-mast pole behind fins
    rod("rear_mast_a", (-5.2, -2.1, 3.3), (-6.0, -2.1, 8.9), 0.09, "STEEL_LIGHT", vertices=8)
    rod("rear_mast_b", (-5.2, -2.1, 3.3), (-4.4, -2.1, 8.9), 0.09, "STEEL_LIGHT", vertices=8)
    rod("rear_mast_c", (-6.0, -2.1, 8.9), (-4.4, -2.1, 8.9), 0.09, "STEEL_LIGHT", vertices=8)
    rod("rear_mast_d", (-6.0, -2.1, 6.3), (-4.4, -2.1, 6.3), 0.07, "STEEL_LIGHT", vertices=8)
    pc.add_box("rear_mast_box", (-5.2, -2.1, 8.75), (0.5, 0.4, 0.5), "STEEL_DARK", bevel=0.04)

    # ---- front work pad with hazard outline
    PX, PY = 7.0, 0.5
    pc.add_box("work_pad", (PX, PY, 0.41), (4.6, 6.4, 0.10), "CONCRETE_DARK", bevel=0.04)
    pc.add_box("work_pad_in", (PX, PY, 0.46), (4.1, 5.9, 0.04), "CONCRETE", bevel=0.02)
    for k, (ox, oy, sx, sy) in enumerate(((0, 3.02, 4.7, 0.16), (0, -3.02, 4.7, 0.16),
                                           (2.26, 0, 0.16, 6.2), (-2.26, 0, 0.16, 6.2))):
        pc.add_box("work_pad_haz_%d" % k, (PX + ox, PY + oy, 0.48), (sx, sy, 0.05), "HAZARD")
    for ix in (-1, 1):
        for iy in (-1, 1):
            pc.add_cyl("work_pad_bollard_%d_%d" % (ix, iy), (PX + ix * 2.62, PY + iy * 3.35, 0.75), 0.14, 0.72,
                       "STEEL_DARK", vertices=12)
            pc.add_cyl("work_pad_bollard_tip_%d_%d" % (ix, iy), (PX + ix * 2.62, PY + iy * 3.35, 1.15), 0.15, 0.12,
                       "HAZARD", vertices=12)

    # ---- construction crane (front-left) with claw over the work pad
    CX, CY = 4.6, -5.9
    pc.add_cyl("crane_foot", (CX, CY, 0.62), 1.55, 0.46, "CONCRETE_LIGHT", vertices=20, bevel=0.05)
    pc.add_cyl("crane_ped", (CX, CY, 1.26), 1.22, 0.92, BLUE_D, vertices=20, bevel=0.05)
    pc.add_cyl("crane_ped_ring", (CX, CY, 1.72), 1.28, 0.20, BLUE, vertices=20)
    for i in range(8):
        a = i * math.pi / 4.0
        pc.add_box("crane_ped_bolt_%d" % i, (CX + math.cos(a) * 1.05, CY + math.sin(a) * 1.05, 0.92),
                   (0.26, 0.26, 0.22), "STEEL_DARK", rot=(0, 0, a))
    pc.add_cyl("crane_basewhite", (CX, CY, 2.16), 0.92, 0.90, WHITE, vertices=20, bevel=0.04)
    pc.add_cyl("crane_col", (CX, CY, 2.98), 0.66, 0.80, "HAZARD", vertices=18)
    pc.add_cyl("crane_col_dark", (CX, CY, 3.45), 0.70, 0.20, "STEEL_DARK", vertices=18)
    pc.add_cyl("crane_head", (CX, CY, 3.92), 0.96, 0.78, BLUE, vertices=20, bevel=0.05)
    pc.add_cyl("crane_head_white", (CX, CY, 4.38), 0.72, 0.18, WHITE, vertices=18)
    pc.add_cyl("crane_head_cap", (CX, CY, 4.54), 0.42, 0.18, "STEEL_LIGHT", vertices=14)
    pc.add_sphere("crane_beacon", (CX - 0.55, CY, 4.42), 0.12, "ORANGE", segments=10, rings=6)

    P0 = Vector((CX + 0.2, CY + 0.2, 4.10))
    P1 = Vector((PX + 0.35, PY - 0.2, 5.05))
    dv = P1 - P0
    L = dv.length
    ang = math.atan2(dv.y, dv.x)
    tilt = math.atan2(dv.z, math.hypot(dv.x, dv.y))
    mid = (P0 + P1) * 0.5
    perp = Vector((-math.sin(ang), math.cos(ang), 0.0))
    for i, off in enumerate((-0.30, 0.30)):
        pc.add_box("boom_beam_%d" % i, mid + perp * off, (L, 0.18, 0.30), "HAZARD", bevel=0.03, rot=(0, -tilt, ang))
    pc.add_box("boom_top", mid + Vector((0, 0, 0.26)), (L, 0.24, 0.14), "HAZARD", rot=(0, -tilt, ang))
    for k in range(1, 7):
        t = k / 7.0
        q = P0.lerp(P1, t)
        pc.add_box("boom_rung_%d" % k, q, (0.14, 0.68, 0.14), "ORANGE", rot=(0, -tilt, ang))
    rod("boom_stay", (CX, CY, 4.62), P0.lerp(P1, 0.62) + Vector((0, 0, 0.22)), 0.07, "STEEL_DARK", vertices=8)
    # claw
    claw_top = P1 + Vector((0, 0, -0.10))
    claw_hub = Vector((P1.x, P1.y, P1.z - 2.25))
    rod("crane_cable", claw_top, claw_hub + Vector((0, 0, 0.2)), 0.055, "STEEL_DARK", vertices=8)
    pc.add_box("claw_head", claw_hub, (0.42, 0.42, 0.40), "ORANGE", bevel=0.04)
    pc.add_cyl("claw_neck", claw_hub + Vector((0, 0, 0.32)), 0.16, 0.30, "HAZARD", vertices=10)
    for i in range(4):
        a = i * math.pi / 2.0 + r(45)
        dx, dy = math.cos(a), math.sin(a)
        p_top = claw_hub + Vector((dx * 0.16, dy * 0.16, 0.10))
        p_mid = claw_hub + Vector((dx * 0.52, dy * 0.52, -0.42))
        p_tip = claw_hub + Vector((dx * 0.30, dy * 0.30, -0.86))
        rod("claw_arm_%d_a" % i, p_top, p_mid, 0.085, "ORANGE", vertices=8)
        rod("claw_arm_%d_b" % i, p_mid, p_tip, 0.075, "HAZARD", vertices=8)
    pc.add_box("claw_block", claw_hub + Vector((0, 0, -0.62)), (0.44, 0.44, 0.30), "CONCRETE", bevel=0.04)

    # ---- misc yard props: small tanks, crates, pipe
    for i, (tx, ty) in enumerate(((8.6, -6.4), (9.5, -5.6))):
        pc.add_cyl("tank_%d" % i, (tx, ty, 1.05), 0.55, 1.45, WHITE, vertices=16, bevel=0.04)
        pc.add_sphere("tank_dome_%d" % i, (tx, ty, 1.80), 0.55, WHITE, segments=14, rings=7, scale=(1, 1, 0.55))
        pc.add_cyl("tank_band_%d" % i, (tx, ty, 1.20), 0.58, 0.22, BLUE, vertices=16)
    pc.add_box("crate_a", (8.4, 6.6, 0.82), (1.05, 0.95, 0.90), "IVORY_DARK", bevel=0.04)
    pc.add_box("crate_b", (9.0, 5.5, 0.72), (0.85, 0.85, 0.70), "STEEL", bevel=0.04)
    pc.add_box("crate_c", (8.3, 5.4, 1.22), (0.70, 0.70, 0.45), "HAZARD", bevel=0.03, rot=(0, 0, r(18)))
    pc.add_box("crate_d", (-8.9, 6.8, 0.82), (1.1, 1.0, 0.9), "IVORY_DARK", bevel=0.04)
    pc.add_box("crate_e", (-8.9, 7.95, 0.70), (0.9, 0.8, 0.66), "STEEL_DARK", bevel=0.04)
    rod("pipe_a", (-8.4, -7.4, 0.85), (-6.4, -7.4, 0.85), 0.18, STEEL, vertices=10)
    pc.add_sphere("pipe_elbow", (-6.4, -7.4, 0.85), 0.22, "STEEL_DARK", segments=12, rings=6)
    rod("pipe_b", (-6.4, -7.4, 0.85), (-6.4, -5.6, 0.85), 0.18, STEEL, vertices=10)
    for i, x in enumerate((-8.1, -7.0)):
        pc.add_box("pipe_sup_%d" % i, (x, -7.4, 0.62), (0.22, 0.72, 0.46), "CONCRETE", bevel=0.03)

    pc.finish_asset("gacnst", out_root=OUT_ROOT)
    report("gacnst")


# =====================================================================
# GAPILE  Allied Barracks
# =====================================================================
def build_gapile():
    pc.reset_scene()
    WHITE = "IVORY_LIGHT"
    WHITE2 = "IVORY"
    RED = "CRIMSON"
    RED_L = "CRIMSON_LIGHT"
    RED_D = "CRIMSON_DARK"
    BLUE = "ALLIED_BLUE"

    # ---- ground pad
    pc.add_box("pad", (0.0, 0.0, 0.16), (14.6, 11.2, 0.32), "CONCRETE_DARK", bevel=0.10)
    pc.add_box("pad_top", (0.0, 0.0, 0.34), (14.1, 10.7, 0.08), "CONCRETE", bevel=0.04)
    pc.add_box("pad_apron", (5.7, 0.0, 0.385), (2.5, 8.2, 0.03), "CONCRETE_LIGHT")

    # ---- two quonset huts, ridge along X, staggered
    HUTS = ((-1.3, 2.55, 4.45, 2.15), (-1.3, -2.55, 4.45, 2.15))
    Z0 = 0.40
    for hi, (hx, hy, hlen, R) in enumerate(HUTS):
        tag = "H%d" % hi
        SPR = Z0 + 1.75
        pc.add_box(tag + "_wall", (hx, hy, (Z0 + SPR) * 0.5), (hlen - 0.2, R * 2 - 0.12, SPR - Z0), "CONCRETE_LIGHT", bevel=0.04)
        pc.add_box(tag + "_skirt", (hx, hy, Z0 + 0.34), (hlen + 0.10, R * 2 + 0.16, 0.68), "IVORY_DARK", bevel=0.04)
        pc.add_box(tag + "_skirt_low", (hx, hy, Z0 + 0.10), (hlen + 0.16, R * 2 + 0.24, 0.22), "CONCRETE_DARK", bevel=0.03)
        pc.add_cyl(tag + "_roof", (hx, hy, SPR), R, hlen, WHITE, axis="X", vertices=22)
        # red hoops / panels over the vault
        for k, bx in enumerate((-hlen / 2 + 0.42, -0.75, hlen / 2 - 0.42)):
            pc.add_cyl(tag + "_hoop_%d" % k, (hx + bx, hy, SPR), R + 0.045, 0.36, RED, axis="X", vertices=22)
        pc.add_cyl(tag + "_ridge", (hx, hy, SPR), R + 0.04, 0.30, RED, axis="X", vertices=22)
        # front gable
        FX = hx + hlen / 2.0
        pc.add_cyl(tag + "_gable", (FX + 0.05, hy, SPR), R + 0.03, 0.26, WHITE2, axis="X", vertices=22)
        ring_x(tag + "_gable_red", (FX + 0.20, hy, SPR), R + 0.02, RED, minor=0.14)
        pc.add_cyl(tag + "_gable_in", (FX + 0.17, hy, SPR), R - 0.30, 0.10, "STEEL_DARK", axis="X", vertices=22)
        # arched door
        pc.add_cyl(tag + "_arch", (FX + 0.30, hy, SPR - 0.55), 1.18, 0.22, RED_D, axis="X", vertices=18)
        pc.add_cyl(tag + "_door_top", (FX + 0.42, hy, SPR - 0.55), 1.00, 0.16, "CONCRETE_DARK", axis="X", vertices=18)
        pc.add_box(tag + "_door_low", (FX + 0.42, hy, Z0 + 0.66), (0.16, 2.0, 1.32), "CONCRETE_DARK", bevel=0.03)
        pc.add_box(tag + "_door_seam", (FX + 0.51, hy, Z0 + 0.76), (0.06, 0.10, 2.05), "BLACK")
        pc.add_box(tag + "_door_haz", (FX + 0.52, hy, Z0 + 0.12), (0.06, 2.4, 0.16), "HAZARD")
        for sy in (-1, 1):
            pc.add_box(tag + "_door_post_%s" % ("P" if sy > 0 else "N"), (FX + 0.30, hy + sy * 1.28, 1.42),
                       (0.30, 0.30, 2.15), WHITE2, bevel=0.04)
            pc.add_cyl(tag + "_door_lamp_%s" % ("P" if sy > 0 else "N"), (FX + 0.46, hy + sy * 1.28, 2.66), 0.14, 0.18,
                       "CYAN_LIGHT", axis="X", vertices=10)
        # side windows (cyan) along the outer wall
        for sy in (-1, 1):
            if (hi == 0 and sy < 0) or (hi == 1 and sy > 0):
                continue
            for k, wx in enumerate((-2.3, -0.4, 1.5)):
                pc.add_box(tag + "_win_frame_%s_%d" % ("P" if sy > 0 else "N", k), (hx + wx, hy + sy * (R + 0.02), 1.55),
                           (1.15, 0.16, 0.62), "STEEL_DARK", bevel=0.03)
                pc.add_box(tag + "_win_glass_%s_%d" % ("P" if sy > 0 else "N", k), (hx + wx, hy + sy * (R + 0.10), 1.55),
                           (0.95, 0.08, 0.44), "CYAN")
                pc.add_box(tag + "_win_red_%s_%d" % ("P" if sy > 0 else "N", k), (hx + wx, hy + sy * (R + 0.09), 1.94),
                           (1.25, 0.10, 0.16), RED)
        # yellow hazard chevrons on pad in front of each hut
        for k in range(3):
            pc.add_box(tag + "_haz_%d" % k, (FX + 1.20 + 0.36 * k, hy, 0.415), (0.20, 1.35, 0.04), "HAZARD")

    # ---- rear-left corner: junction box between huts
    pc.add_box("junction", (-3.2, 0.0, 1.15), (2.3, 1.9, 1.5), "CONCRETE_LIGHT", bevel=0.05)
    pc.add_box("junction_cap", (-3.2, 0.0, 1.96), (2.45, 2.05, 0.20), "STEEL_DARK", bevel=0.04)
    pc.add_box("junction_door", (-3.2, 0.98, 1.12), (1.0, 0.12, 0.95), "CONCRETE_DARK", bevel=0.03)
    pc.add_box("junction_pipe", (-3.2, 0.0, 2.30), (0.36, 0.36, 0.55), "STEEL", bevel=0.03)

    # ---- guard tower / watch post behind the huts
    GX, GY = -4.75, 0.10
    pc.add_cyl("tw_base", (GX, GY, 0.58), 1.38, 0.48, "CONCRETE_LIGHT", vertices=20, bevel=0.05)
    pc.add_box("tw_base_house", (GX, GY, 1.30), (2.1, 2.1, 1.0), WHITE2, bevel=0.05)
    pc.add_box("tw_base_red", (GX, GY, 1.78), (2.16, 2.16, 0.16), RED)
    pc.add_box("tw_base_door", (GX + 1.07, GY, 1.25), (0.10, 0.78, 0.86), "CONCRETE_DARK", bevel=0.02)
    pc.add_cyl("tw_shaft", (GX, GY, 3.15), 0.62, 2.65, "IVORY_DARK", vertices=16)
    pc.add_cyl("tw_shaft_band", (GX, GY, 2.55), 0.68, 0.22, "STEEL_DARK", vertices=16)
    pc.add_cyl("tw_balcony", (GX, GY, 4.58), 1.34, 0.28, RED_D, vertices=20, bevel=0.04)
    pc.add_cyl("tw_balcony_top", (GX, GY, 4.74), 1.40, 0.10, "STEEL_LIGHT", vertices=20)
    for i in range(8):
        a = i * math.pi / 4.0
        pc.add_box("tw_rail_post_%d" % i, (GX + math.cos(a) * 1.30, GY + math.sin(a) * 1.30, 5.02), (0.08, 0.08, 0.56), "STEEL")
    valve_wheel("tw_rail_top", (GX, GY, 5.30), 1.30, "STEEL_LIGHT")
    pc.add_cyl("tw_cabin", (GX, GY, 5.35), 1.02, 1.05, WHITE, vertices=20, bevel=0.04)
    pc.add_cyl("tw_cabin_band", (GX, GY, 5.12), 1.07, 0.24, RED, vertices=20)
    for i in range(4):
        a = i * math.pi / 2.0
        pc.add_box("tw_slit_%d" % i, (GX + math.cos(a) * 0.98, GY + math.sin(a) * 0.98, 5.52), (0.14, 0.62, 0.32),
                   "BLACK", rot=(0, 0, a))
    pc.add_cyl("tw_cap", (GX, GY, 5.94), 1.12, 0.18, "STEEL_LIGHT", vertices=20, bevel=0.03)
    pc.add_sphere("tw_dome", (GX, GY, 5.98), 1.12, WHITE2, segments=22, rings=8, scale=(1, 1, 0.74))
    pc.add_cyl("tw_dome_base", (GX, GY, 6.02), 1.16, 0.20, RED, vertices=20)
    pc.add_cyl("tw_dome_rib", (GX, GY, 6.30), 0.86, 0.14, WHITE, vertices=20)
    pc.add_sphere("tw_dome_top", (GX, GY, 6.62), 0.54, WHITE, segments=16, rings=8, scale=(1, 1, 0.62))
    pc.add_cyl("tw_dome_knob", (GX, GY, 6.90), 0.16, 0.22, "STEEL_DARK", vertices=12)

    # ---- flagpole with blue flag
    FL = (GX, GY)
    pc.add_cyl("flag_pole_low", (FL[0], FL[1], 7.35), 0.09, 1.0, "STEEL", vertices=10)
    pc.add_cyl("flag_pole", (FL[0], FL[1], 9.75), 0.05, 4.2, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("flag_finial", (FL[0], FL[1], 11.90), 0.10, "GOLD", segments=10, rings=6)
    pc.add_box("flag_a", (FL[0] - 0.02, FL[1] + 0.78, 11.20), (0.05, 1.50, 0.56), BLUE)
    pc.add_box("flag_b", (FL[0] - 0.02, FL[1] + 1.10, 11.48), (0.06, 0.80, 0.26), "ALLIED_BLUE_LIGHT")
    pc.add_box("flag_c", (FL[0] - 0.02, FL[1] + 1.36, 10.98), (0.06, 0.30, 0.24), "CYAN_LIGHT")

    # ---- supplies / sandbags / crates around the pad
    for i, (sx, sy) in enumerate(((5.9, 4.35), (6.6, 4.35), (5.9, -4.35), (6.6, -4.35))):
        pc.add_box("crate_%d" % i, (sx, sy, 0.82), (0.62, 0.62, 0.72), "OLIVE" if i % 2 == 0 else "KHAKI", bevel=0.04,
                   rot=(0, 0, r(12 * i)))
    for i, (sx, sy) in enumerate(((4.9, 4.4), (4.9, -4.4))):
        pc.add_cyl("barrel_%d" % i, (sx, sy, 0.86), 0.34, 0.88, "OLIVE_DARK", vertices=14)
        pc.add_cyl("barrel_ring_%d" % i, (sx, sy, 1.05), 0.36, 0.10, "STEEL_DARK", vertices=14)
    pc.add_box("crate_stack", (7.1, 3.85, 1.15), (0.7, 0.7, 0.55), "STEEL_DARK", bevel=0.04, rot=(0, 0, r(28)))

    pc.finish_asset("gapile", out_root=OUT_ROOT)
    report("gapile")


if __name__ == "__main__":
    build_amradr()
    build_atesla()
    build_gacnst()
    build_gapile()
