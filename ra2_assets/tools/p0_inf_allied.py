"""Build 5 Allied infantry (P0) static standing models.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_inf_allied.py
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

D = math.radians

SH_R = Vector((0.0, -0.208, 1.385))
SH_L = Vector((0.0, 0.208, 1.385))


def V(x, y, z):
    return Vector((x, y, z))


def pick_axis(d):
    d = Vector(d)
    return "XYZ"[max(range(3), key=lambda i: abs(d[i]))]


def seg(name, p1, p2, r1, r2, mat, vertices=14):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    rot = d.to_track_quat("Z", "Y").to_euler()
    ob = pc.add_cone(name, (p1 + p2) * 0.5, r1, r2, d.length, mat, axis="Z", vertices=vertices, rot=rot)
    for poly in ob.data.polygons:
        poly.use_smooth = abs(poly.normal.z) < 0.85
    return ob


def rod(name, p1, p2, r, mat, vertices=12, bevel=0.0):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    rot = d.to_track_quat("Z", "Y").to_euler()
    return pc.add_cyl(name, (p1 + p2) * 0.5, r, d.length, mat, axis=pick_axis(d), vertices=vertices, bevel=bevel, rot=rot)


def ball(name, loc, r, mat, scale=(1.0, 1.0, 1.0), segments=14, rings=7, rot=(0.0, 0.0, 0.0)):
    return pc.add_sphere(name, loc, r, mat, segments=segments, rings=rings, scale=scale, rot=rot)


def box(name, loc, size, mat, bevel=0.015, rot=(0.0, 0.0, 0.0)):
    return pc.add_box(name, loc, size, mat, bevel=bevel, rot=rot)


def scale_apply(ob, scale):
    ob.scale = scale
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


class Along:
    """Local frame: local +X along direction, local +Z roughly up."""

    def __init__(self, origin, direction):
        self.o = Vector(origin)
        self.d = Vector(direction).normalized()
        self.q = self.d.to_track_quat("X", "Z")
        self.rot = self.q.to_euler()
        self.axes = [self.q @ Vector((1, 0, 0)), self.q @ Vector((0, 1, 0)), self.q @ Vector((0, 0, 1))]

    def pt(self, t, y=0.0, z=0.0):
        return self.o + self.q @ Vector((t, y, z))

    def box(self, name, t, y, z, size, mat, bevel=0.01):
        return pc.add_box(name, self.pt(t, y, z), size, mat, bevel=bevel, rot=self.rot)

    def cyl(self, name, t, y, z, r, depth, mat, local_axis="X", vertices=14, bevel=0.0):
        vec = self.axes[{"X": 0, "Y": 1, "Z": 2}[local_axis]]
        rot = vec.to_track_quat("Z", "Y").to_euler()
        return pc.add_cyl(name, self.pt(t, y, z), r, depth, mat, axis=pick_axis(vec), vertices=vertices, bevel=bevel, rot=rot)

    def cone(self, name, t, y, z, r1, r2, depth, mat, vertices=14):
        vec = self.axes[0]
        rot = vec.to_track_quat("Z", "Y").to_euler()
        return pc.add_cone(name, self.pt(t, y, z), r1, r2, depth, mat, axis="X", vertices=vertices, rot=rot)

    def ball(self, name, t, y, z, r, mat, scale=(1.0, 1.0, 1.0), segments=14, rings=7):
        return pc.add_sphere(name, self.pt(t, y, z), r, mat, segments=segments, rings=rings, scale=scale, rot=self.rot)


# ----------------------------------------------------------------------------
# Shared body parts
# ----------------------------------------------------------------------------
def build_legs(pants, boot="RUBBER", sole="BLACK", cuff="RUBBER", knee=None):
    for tag, sy, fx in (("L", 1.0, 0.055), ("R", -1.0, -0.045)):
        fy = sy * 0.118
        hip = V(0.005, sy * 0.098, 0.94)
        knee_p = V(fx * 0.5, fy, 0.515)
        ankle = V(fx, fy, 0.16)
        seg("thigh_" + tag, knee_p, hip, 0.080, 0.104, pants, vertices=14)
        ball("knee_" + tag, knee_p, 0.083, knee or pants, segments=14, rings=7)
        seg("shin_" + tag, ankle, knee_p, 0.056, 0.082, pants, vertices=14)
        box("boot_sole_" + tag, (fx + 0.045, fy, 0.024), (0.30, 0.135, 0.048), sole, 0.018)
        box("boot_upper_" + tag, (fx + 0.005, fy, 0.085), (0.20, 0.125, 0.10), boot, 0.032)
        ball("boot_toe_" + tag, (fx + 0.105, fy, 0.075), 0.064, boot, scale=(1.18, 1.0, 0.84), segments=12, rings=6)
        box("boot_heel_" + tag, (fx - 0.06, fy, 0.055), (0.075, 0.128, 0.07), sole, 0.02)
        pc.add_cyl("boot_cuff_" + tag, (fx, fy, 0.168), 0.078, 0.055, cuff, vertices=14, bevel=0.012)


def build_torso(shirt, pants, shoulder_mat=None, chest_w=0.405):
    box("pelvis", (0.0, 0.0, 0.975), (0.25, 0.345, 0.21), pants, 0.05)
    box("torso_lower", (0.0, 0.0, 1.185), (0.235, 0.35, 0.22), shirt, 0.042)
    box("chest", (0.004, 0.0, 1.345), (0.265, chest_w, 0.205), shirt, 0.048)
    ball("shoulder_L", SH_L, 0.085, shoulder_mat or shirt, segments=16, rings=8)
    ball("shoulder_R", SH_R, 0.085, shoulder_mat or shirt, segments=16, rings=8)
    pc.add_cyl("collar", (0.005, 0.0, 1.452), 0.086, 0.05, shoulder_mat or shirt, vertices=14, bevel=0.012)


def build_belt(belt="WOOD", buckle="GOLD", z=1.078):
    box("belt", (0.0, 0.0, z), (0.262, 0.365, 0.065), belt, 0.014)
    box("buckle", (0.133, 0.0, z), (0.024, 0.075, 0.052), buckle, 0.006)
    box("belt_end", (0.132, 0.105, z), (0.02, 0.05, 0.045), belt, 0.006)


def build_head(skin="SKIN", helmet=None, rim=None, hat_r=0.147, hat_scale=(1.05, 1.05, 0.80), hat_z=1.737, hat_x=-0.014, chinstrap=None):
    pc.add_cyl("neck", (0.01, 0.0, 1.495), 0.056, 0.13, skin, vertices=14)
    ball("head", (0.028, 0.0, 1.655), 1.0, skin, scale=(0.10, 0.094, 0.118), segments=18, rings=10)
    ball("jaw", (0.052, 0.0, 1.598), 1.0, skin, scale=(0.066, 0.078, 0.060), segments=14, rings=7)
    ball("nose", (0.123, 0.0, 1.646), 0.018, skin, scale=(1.0, 0.9, 1.25), segments=8, rings=5)
    for sy in (-1, 1):
        box("eye", (0.118, sy * 0.038, 1.674), (0.012, 0.026, 0.012), "BLACK", 0.0)
        box("brow", (0.115, sy * 0.038, 1.691), (0.012, 0.036, 0.009), "WOOD", 0.0)
        ball("ear", (0.032, sy * 0.093, 1.652), 1.0, skin, scale=(0.020, 0.015, 0.030), segments=8, rings=5)
    if helmet:
        ball("helmet_dome", (hat_x, 0.0, hat_z), hat_r, helmet, scale=hat_scale, segments=22, rings=11)
        if rim:
            pc.add_cyl("helmet_rim", (hat_x, 0.0, hat_z - 0.036), hat_r * 1.055, 0.030, rim, vertices=24, bevel=0.008, rot=(0.0, D(7.0), 0.0))
    if chinstrap:
        box("chinstrap", (0.055, 0.0, 1.541), (0.10, 0.15, 0.014), chinstrap, 0.004)


def build_arm(tag, shoulder, elbow, wrist, sleeve, hand_mat="SKIN", band=None, band_t=0.50, cuff=None, hand_scale=(1.15, 0.95, 1.0), band_r=0.077):
    sh, el, wr = Vector(shoulder), Vector(elbow), Vector(wrist)
    seg("upperarm_" + tag, el, sh, 0.060, 0.072, sleeve, vertices=14)
    ball("elbow_" + tag, el, 0.061, sleeve, segments=14, rings=7)
    seg("forearm_" + tag, wr, el, 0.046, 0.059, sleeve, vertices=14)
    if band:
        d = (el - sh).normalized()
        p = sh.lerp(el, band_t)
        pc.add_cyl("armband_" + tag, p, band_r, 0.075, band, vertices=16, rot=d.to_track_quat("Z", "Y").to_euler())
    d = (wr - el).normalized()
    pc.add_cyl("cuff_" + tag, wr, 0.050, 0.042, cuff or sleeve, vertices=14, rot=d.to_track_quat("Z", "Y").to_euler())
    hc = wr + d * 0.042
    ball("hand_" + tag, hc, 0.050, hand_mat, scale=hand_scale, segments=14, rings=7)
    td = Vector((d.x, d.y, 0.0))
    if td.length < 0.2:
        td = Vector((0.0, 1.0, 0.0))
    td.normalize()
    ball("thumb_" + tag, hc + td * 0.04 + Vector((0, 0, 0.02)), 0.024, hand_mat, segments=8, rings=5)
    return hc


def shoulder_pad(side=-1, mat="ALLIED_BLUE"):
    sy = 1.0 if side > 0 else -1.0
    ball("shoulder_pad_" + ("L" if side > 0 else "R"), (0.0, sy * 0.252, 1.398), 0.091, mat, scale=(1.0, 0.62, 1.0), segments=16, rings=8)


def belt_pouch(name, loc, size, mat="OLIVE_DARK", flap="KHAKI", rot=(0, 0, 0)):
    box(name, loc, size, mat, 0.018, rot=rot)
    box(name + "_flap", (loc[0], loc[1], loc[2] + size[2] * 0.34), (size[0] + 0.012, size[1] + 0.012, size[2] * 0.26), flap, 0.012, rot=rot)


def pack_straps(mat, y=0.112, front_x=0.138):
    for sy in (-1, 1):
        box("pack_strap_top", (0.0, sy * y, 1.452), (0.27, 0.05, 0.024), mat, 0.008)
        box("pack_strap_front", (front_x, sy * y, 1.33), (0.016, 0.05, 0.24), mat, 0.006)
        box("pack_strap_back", (-0.18, sy * y, 1.40), (0.03, 0.05, 0.14), mat, 0.006)


def build_backpack(body="OLIVE_DARK", flap="OLIVE", accent="KHAKI"):
    box("backpack", (-0.205, 0.0, 1.27), (0.17, 0.31, 0.34), body, 0.045)
    box("backpack_flap", (-0.222, 0.0, 1.40), (0.16, 0.32, 0.10), flap, 0.03)
    for sy in (-1, 1):
        box("backpack_pocket", (-0.20, sy * 0.175, 1.21), (0.11, 0.06, 0.17), flap, 0.02)
        box("backpack_pocket_flap", (-0.20, sy * 0.18, 1.285), (0.12, 0.065, 0.05), accent, 0.014)
    # bedroll on top
    pc.add_cyl("bedroll", (-0.20, 0.0, 1.482), 0.057, 0.36, accent, axis="Y", vertices=14, bevel=0.012)
    for sy in (-1, 1):
        pc.add_cyl("bedroll_strap", (-0.20, sy * 0.10, 1.482), 0.062, 0.028, "WOOD", axis="Y", vertices=14)
    pack_straps(body)


# ----------------------------------------------------------------------------
# 1. Rifleman
# ----------------------------------------------------------------------------
def asset_rifleman():
    pc.reset_scene()
    shirt, pants = "KHAKI", "OLIVE"
    build_legs(pants, boot="RUBBER", sole="BLACK", cuff="RUBBER", knee="OLIVE")
    build_torso(shirt, pants, shoulder_mat=None)
    build_belt("WOOD", "GOLD")
    shoulder_pad(-1, "ALLIED_BLUE")
    build_head("SKIN", helmet="OLIVE_DARK", rim="OLIVE_DARK", chinstrap="WOOD")

    belt_pouch("pouch_R", (0.105, -0.155, 1.062), (0.085, 0.10, 0.115), "OLIVE_DARK", "OLIVE")
    belt_pouch("pouch_L", (0.105, 0.155, 1.062), (0.085, 0.10, 0.115), "OLIVE_DARK", "OLIVE")
    pc.add_cyl("canteen", (-0.03, 0.195, 1.03), 0.048, 0.115, "OLIVE", vertices=14, bevel=0.014)
    pc.add_cyl("canteen_cap", (-0.03, 0.195, 1.098), 0.022, 0.03, "GUNMETAL", vertices=10)

    build_backpack("OLIVE_DARK", "OLIVE", "KHAKI")

    # bandolier across chest: left shoulder -> right hip
    sx = 0.133
    box("bandolier", (sx, 0.0, 1.255), (0.030, 0.50, 0.072), "OLIVE_DARK", 0.010, rot=(D(40.0), 0, 0))
    for s in (-0.07, 0.0, 0.07, 0.14):
        by = s * math.cos(D(40.0))
        bz = 1.255 + s * math.sin(D(40.0))
        bxp = sx + 0.030 if bz > 1.29 else sx + 0.016
        pc.add_cyl("bandolier_round", (bxp, by, bz), 0.013, 0.078, "GOLD", vertices=8)
        ball("bandolier_tip", (bxp, by, bz + 0.046), 0.012, "CRIMSON_DARK", segments=8, rings=4)

    # rifle
    g = Along((-0.07, -0.27, 1.05), (0.69, 0.33, 0.25))
    g.box("rifle_butt", 0.015, 0.0, -0.025, (0.04, 0.054, 0.118), "RUBBER", 0.012)
    g.box("rifle_stock", 0.13, 0.0, -0.02, (0.22, 0.048, 0.095), "WOOD", 0.022)
    g.box("rifle_receiver", 0.30, 0.0, 0.005, (0.19, 0.05, 0.062), "GUNMETAL", 0.012)
    g.cyl("rifle_barrel", 0.56, 0.0, 0.012, 0.014, 0.34, "GUNMETAL")
    g.box("rifle_forend", 0.49, 0.0, -0.02, (0.20, 0.048, 0.054), "WOOD", 0.016)
    g.box("rifle_band", 0.585, 0.0, -0.004, (0.032, 0.054, 0.072), "GUNMETAL", 0.006)
    g.box("rifle_mag", 0.335, 0.0, -0.088, (0.055, 0.034, 0.115), "GUNMETAL", 0.010)
    g.box("rifle_trigger", 0.275, 0.0, -0.045, (0.075, 0.018, 0.016), "GUNMETAL", 0.005)
    g.box("rifle_rear_sight", 0.385, 0.0, 0.05, (0.03, 0.03, 0.024), "GUNMETAL", 0.004)
    g.box("rifle_front_sight", 0.70, 0.0, 0.04, (0.016, 0.012, 0.045), "GUNMETAL", 0.004)
    g.cyl("rifle_muzzle", 0.738, 0.0, 0.012, 0.018, 0.032, "GUNMETAL", bevel=0.004)

    build_arm("R", SH_R, (-0.045, -0.262, 1.15), (0.152, -0.166, 1.10), shirt)
    build_arm("L", SH_L, (0.14, 0.195, 1.165), (0.368, -0.02, 1.19), shirt, band="ALLIED_BLUE")

    pc.finish_asset("a_rifleman")


# ----------------------------------------------------------------------------
# 2. Grenadier
# ----------------------------------------------------------------------------
def asset_grenadier():
    pc.reset_scene()
    shirt, pants = "KHAKI", "OLIVE"
    build_legs(pants, boot="RUBBER", sole="BLACK", cuff="RUBBER", knee="OLIVE")
    build_torso(shirt, pants)
    build_belt("WOOD", "GOLD")
    shoulder_pad(-1, "ALLIED_BLUE")
    build_head("SKIN", helmet="OLIVE", rim="OLIVE_DARK", chinstrap="WOOD")

    # goggles on helmet
    for sy in (-1, 1):
        pc.add_cyl("goggle_rim", (0.136, sy * 0.048, 1.742), 0.037, 0.032, "STEEL_DARK", axis="X", vertices=16, bevel=0.005)
        pc.add_cyl("goggle_lens", (0.150, sy * 0.048, 1.742), 0.027, 0.020, "GLASS", axis="X", vertices=16)
    box("goggle_bridge", (0.139, 0.0, 1.742), (0.024, 0.042, 0.020), "STEEL_DARK", 0.005)
    pc.add_torus("goggle_strap", (-0.014, 0.0, 1.737), 0.151, 0.012, "RUBBER", major_segments=24, minor_segments=6)

    # explosive satchel on back
    box("satchel", (-0.205, 0.0, 1.235), (0.17, 0.31, 0.30), "OLIVE_DARK", 0.045)
    box("satchel_flap", (-0.222, 0.0, 1.355), (0.16, 0.32, 0.10), "KHAKI", 0.03)
    box("satchel_stripe", (-0.225, 0.0, 1.20), (0.16, 0.322, 0.04), "HAZARD", 0.008)
    for i, dy in enumerate((-0.08, 0.0, 0.08)):
        pc.add_cyl(f"dynamite_{i}", (-0.21, dy, 1.47), 0.030, 0.21, "RUST", vertices=12, bevel=0.006)
        pc.add_cyl(f"dynamite_band_{i}", (-0.21, dy, 1.47), 0.033, 0.035, "HAZARD", vertices=12)
        pc.add_cyl(f"dynamite_fuse_{i}", (-0.21, dy, 1.60), 0.007, 0.07, "BLACK", vertices=6, rot=(D(12), 0, 0))
    pack_straps("OLIVE_DARK")

    belt_pouch("pouch_R", (0.105, -0.165, 1.062), (0.085, 0.10, 0.115), "OLIVE_DARK", "OLIVE")
    belt_pouch("pouch_L", (0.07, 0.22, 1.06), (0.09, 0.085, 0.12), "OLIVE_DARK", "KHAKI", rot=(0, 0, D(-35)))
    for i, (gy, gz) in enumerate(((0.115, 1.015), (0.215, 1.01))):
        ball(f"belt_grenade_{i}", (0.125, gy, gz), 0.046, "OLIVE_DARK", scale=(1.0, 1.0, 1.1), segments=12, rings=6)
        pc.add_cyl(f"belt_grenade_top_{i}", (0.125, gy, gz + 0.062), 0.020, 0.034, "GUNMETAL", vertices=10)
        box(f"belt_grenade_lever_{i}", (0.155, gy, gz + 0.032), (0.014, 0.02, 0.085), "STEEL_LIGHT", 0.004)

    # left hand on hip
    hc_l = build_arm("L", SH_L, (-0.03, 0.275, 1.14), (0.035, 0.24, 1.055), shirt)
    # right arm cocked holding grenade
    hc_r = build_arm("R", SH_R, (0.06, -0.305, 1.19), (0.27, -0.235, 1.325), shirt, band="ALLIED_BLUE", band_t=0.48)
    gx, gy, gz = hc_r.x + 0.02, hc_r.y, hc_r.z + 0.062
    ball("grenade_body", (gx, gy, gz), 0.052, "OLIVE_DARK", scale=(1.0, 1.0, 1.15), segments=14, rings=7)
    pc.add_cyl("grenade_neck", (gx, gy, gz + 0.068), 0.023, 0.038, "GUNMETAL", vertices=10)
    pc.add_cyl("grenade_ring", (gx + 0.03, gy, gz + 0.072), 0.018, 0.008, "STEEL_LIGHT", axis="Y", vertices=10)
    box("grenade_lever", (gx + 0.036, gy, gz + 0.028), (0.014, 0.022, 0.09), "STEEL_LIGHT", 0.004)

    pc.finish_asset("a_grenadier")


# ----------------------------------------------------------------------------
# 3. Rocket soldier
# ----------------------------------------------------------------------------
def asset_rocket():
    pc.reset_scene()
    shirt, pants = "OLIVE", "KHAKI"
    build_legs(pants, boot="RUBBER", sole="BLACK", cuff="BLACK", knee="KHAKI")
    build_torso(shirt, pants)
    build_belt("WOOD", "GOLD")
    shoulder_pad(-1, "ALLIED_BLUE")
    build_head("SKIN", helmet="OLIVE_DARK", rim="OLIVE_DARK", chinstrap="WOOD")

    belt_pouch("pouch_R", (0.105, -0.155, 1.062), (0.085, 0.10, 0.115), "OLIVE_DARK", "STEEL")
    belt_pouch("pouch_L", (0.105, 0.155, 1.062), (0.085, 0.10, 0.115), "OLIVE_DARK", "STEEL")

    # small pack + spare rockets on back
    box("rocket_pack", (-0.20, 0.0, 1.28), (0.13, 0.28, 0.30), "OLIVE_DARK", 0.04)
    pack_straps("STEEL_DARK")
    for i, sy in enumerate((-1, 1)):
        r = Along((-0.27, sy * 0.10, 0.94), (0.0, sy * 0.30, 1.0))
        r.cyl(f"spare_rocket_{i}", 0.30, 0.0, 0.0, 0.048, 0.58, "OLIVE", vertices=14, bevel=0.005)
        r.cyl(f"spare_rocket_band_{i}", 0.44, 0.0, 0.0, 0.052, 0.04, "STEEL_LIGHT", vertices=14)
        r.cone(f"spare_rocket_nose_{i}", 0.665, 0.0, 0.0, 0.048, 0.014, 0.16, "CRIMSON", vertices=14)
        r.cyl(f"spare_rocket_tip_{i}", 0.75, 0.0, 0.0, 0.014, 0.03, "STEEL_LIGHT", vertices=10)
        for k in range(4):
            ang = D(45.0 + 90.0 * k)
            r.box(f"spare_rocket_fin_{i}_{k}", 0.07, math.cos(ang) * 0.062, math.sin(ang) * 0.062, (0.13, 0.022, 0.07), "OLIVE_DARK", 0.006)

    # launcher resting on right shoulder, angled slightly down-forward
    L = Along((-0.36, -0.21, 1.545), (1.22, 0.15, -0.205))
    L.cyl("launcher_tube", 0.65, 0.0, 0.0, 0.078, 1.10, "OLIVE_DARK", vertices=18, bevel=0.006)
    L.cone("launcher_rear_cone", 0.045, 0.0, 0.0, 0.072, 0.088, 0.13, "STEEL_DARK", vertices=18)
    L.cyl("launcher_rear_rim", 0.115, 0.0, 0.0, 0.088, 0.035, "STEEL_DARK", vertices=18)
    L.cyl("launcher_mid_band", 0.55, 0.0, 0.0, 0.082, 0.08, "ALLIED_BLUE", vertices=18)
    L.cyl("launcher_front_rim", 0.82, 0.0, 0.0, 0.083, 0.035, "STEEL_DARK", vertices=18)
    L.cone("launcher_bell", 1.235, 0.0, 0.0, 0.078, 0.102, 0.14, "STEEL_DARK", vertices=18)
    L.cyl("launcher_bell_rim", 1.305, 0.0, 0.0, 0.106, 0.032, "STEEL_DARK", vertices=18, bevel=0.006)
    L.cyl("launcher_band_hi", 1.14, 0.0, 0.0, 0.081, 0.05, "HAZARD", vertices=18)
    # loaded rocket nose poking out
    L.cyl("launcher_warhead_body", 1.37, 0.0, 0.0, 0.055, 0.10, "CRIMSON", vertices=16)
    L.cone("launcher_warhead_tip", 1.48, 0.0, 0.0, 0.055, 0.012, 0.12, "CRIMSON", vertices=16)
    L.cyl("launcher_warhead_band", 1.335, 0.0, 0.0, 0.058, 0.025, "STEEL_LIGHT", vertices=16)
    # grips, sight, shoulder rest
    L.box("launcher_grip", 0.50, 0.0, -0.135, (0.055, 0.048, 0.115), "GUNMETAL", 0.014)
    L.box("launcher_trigger_guard", 0.465, 0.0, -0.10, (0.085, 0.022, 0.018), "GUNMETAL", 0.005)
    L.box("launcher_foregrip", 0.80, 0.0, -0.105, (0.05, 0.05, 0.095), "GUNMETAL", 0.014)
    L.box("launcher_shoulder_rest", 0.290, 0.0, -0.088, (0.22, 0.13, 0.045), "RUBBER", 0.015)
    L.box("launcher_sight_base", 0.44, 0.0, 0.092, (0.10, 0.036, 0.03), "GUNMETAL", 0.008)
    L.box("launcher_sight", 0.44, 0.0, 0.125, (0.03, 0.03, 0.055), "STEEL_LIGHT", 0.006)
    L.box("launcher_rail", 0.56, 0.0, 0.084, (0.30, 0.028, 0.022), "STEEL_DARK", 0.006)

    build_arm("R", SH_R, (0.02, -0.30, 1.14), (0.105, -0.172, 1.325), shirt, band="ALLIED_BLUE", band_t=0.46)
    build_arm("L", SH_L, (0.175, 0.145, 1.16), (0.378, -0.062, 1.305), shirt)

    pc.finish_asset("a_rocket")


# ----------------------------------------------------------------------------
# 4. Engineer
# ----------------------------------------------------------------------------
def asset_engineer():
    pc.reset_scene()
    shirt, pants = "KHAKI", "KHAKI"
    build_legs(pants, boot="WOOD", sole="RUBBER", cuff="WOOD", knee="KHAKI")
    build_torso(shirt, pants)
    build_belt("WOOD", "GOLD")
    shoulder_pad(-1, "ALLIED_BLUE")

    # hard hat
    build_head("SKIN", chinstrap="WOOD")
    hat_x, hat_z = -0.005, 1.738
    ball("hardhat_dome", (hat_x, 0.0, hat_z), 0.143, "HAZARD", scale=(1.06, 1.04, 0.80), segments=22, rings=11)
    box("hardhat_brim", (0.108, 0.0, 1.694), (0.115, 0.26, 0.030), "HAZARD", 0.014, rot=(0.0, D(2.0), 0.0))
    box("hardhat_ridge", (hat_x, 0.0, 1.846), (0.15, 0.05, 0.030), "HAZARD", 0.014)
    pc.add_torus("hardhat_band", (hat_x, 0.0, 1.700), 0.149, 0.013, "ALLIED_BLUE", rot=(0.0, D(7.0), 0.0), major_segments=24, minor_segments=6)

    # hi-vis straps
    for sy in (-1, 1):
        box("hivis_front", (0.129, sy * 0.095, 1.31), (0.024, 0.056, 0.37), "HAZARD", 0.009)
        box("hivis_top", (0.0, sy * 0.095, 1.449), (0.27, 0.056, 0.022), "HAZARD", 0.008)
        box("hivis_back", (-0.118, sy * 0.095, 1.32), (0.024, 0.056, 0.32), "HAZARD", 0.009)
    box("hivis_waist", (0.0, 0.0, 1.118), (0.252, 0.362, 0.032), "HAZARD", 0.010)
    box("hivis_stripe_chest", (0.133, 0.0, 1.335), (0.020, 0.34, 0.05), "STEEL_LIGHT", 0.008)
    for i, sy in enumerate((-1, 1)):
        box(f"hivis_back_x_{i}", (-0.119, 0.0, 1.31), (0.022, 0.46, 0.05), "STEEL_LIGHT", 0.008, rot=(D(sy * 42.0), 0, 0))

    # tool belt pouches + tools
    belt_pouch("pouch_R", (0.10, -0.135, 1.02), (0.10, 0.12, 0.15), "WOOD", "WOOD")
    belt_pouch("pouch_L", (0.075, 0.185, 1.03), (0.09, 0.11, 0.135), "WOOD", "WOOD", rot=(0, 0, D(-30)))
    # hammer tucked in the right pouch
    pc.add_cyl("hammer_handle", (0.105, -0.205, 1.095), 0.016, 0.30, "WOOD", vertices=8)
    box("hammer_head", (0.105, -0.205, 1.25), (0.045, 0.13, 0.045), "STEEL_DARK", 0.010)
    # screwdriver in the left pouch
    pc.add_cyl("screwdriver", (0.06, 0.26, 1.11), 0.014, 0.16, "ALLIED_BLUE", vertices=8)

    # right arm straight down holding the toolbox
    build_arm("R", SH_R, (-0.005, -0.275, 1.13), (0.035, -0.303, 0.905), shirt, band="ALLIED_BLUE", band_t=0.44)
    # toolbox
    tx, ty = 0.045, -0.305
    box("toolbox_body", (tx, ty, 0.705), (0.36, 0.15, 0.19), "ALLIED_BLUE", 0.022)
    box("toolbox_lid", (tx, ty, 0.808), (0.375, 0.162, 0.045), "ALLIED_BLUE_DARK", 0.016)
    box("toolbox_band", (tx, ty, 0.705), (0.04, 0.158, 0.195), "STEEL_LIGHT", 0.008)
    for sy in (-1, 1):
        box("toolbox_latch", (tx + sy * 0.10, ty - 0.08, 0.79), (0.04, 0.016, 0.05), "STEEL_LIGHT", 0.006)
        box("toolbox_handle_post", (tx + sy * 0.06, ty, 0.845), (0.022, 0.028, 0.06), "GUNMETAL", 0.006)
    box("toolbox_handle", (tx, ty, 0.882), (0.16, 0.034, 0.030), "GUNMETAL", 0.010)
    box("toolbox_label", (tx, ty - 0.079, 0.70), (0.13, 0.012, 0.06), "HAZARD", 0.006)

    # left arm raised holding a wrench
    hc_l = build_arm("L", SH_L, (0.025, 0.28, 1.15), (0.24, 0.215, 1.17), shirt)
    w = Along((hc_l.x - 0.01, hc_l.y, hc_l.z - 0.14), (0.16, -0.06, 1.0))
    w.box("wrench_handle", 0.15, 0.0, 0.0, (0.30, 0.024, 0.040), "STEEL_LIGHT", 0.010)
    w.box("wrench_jaw_base", 0.315, 0.0, 0.0, (0.045, 0.026, 0.095), "STEEL_LIGHT", 0.010)
    w.box("wrench_jaw_a", 0.365, 0.034, 0.0, (0.075, 0.024, 0.030), "STEEL_LIGHT", 0.008)
    w.box("wrench_jaw_b", 0.365, -0.034, 0.0, (0.075, 0.024, 0.030), "STEEL_LIGHT", 0.008)
    w.box("wrench_ring_end", 0.0, 0.0, 0.0, (0.06, 0.028, 0.06), "STEEL_LIGHT", 0.018)
    w.cyl("wrench_ring_hole", 0.0, 0.0, 0.0, 0.017, 0.032, "STEEL_DARK", local_axis="Y", vertices=12)

    pc.finish_asset("a_engineer")


# ----------------------------------------------------------------------------
# 5. Medic
# ----------------------------------------------------------------------------
def cross(name, center, size, axis="X", mat="CRIMSON", thick=0.018):
    cx, cy, cz = center
    if axis == "X":
        box(name + "_v", (cx, cy, cz), (thick, size * 0.34, size), mat, 0.004)
        box(name + "_h", (cx, cy, cz), (thick, size, size * 0.34), mat, 0.004)
    elif axis == "Y":
        box(name + "_v", (cx, cy, cz), (size * 0.34, thick, size), mat, 0.004)
        box(name + "_h", (cx, cy, cz), (size, thick, size * 0.34), mat, 0.004)
    else:
        box(name + "_v", (cx, cy, cz), (size * 0.34, thick, size), mat, 0.004)
        box(name + "_h", (cx, cy, cz), (size, thick, size * 0.34), mat, 0.004)


def asset_medic():
    pc.reset_scene()
    shirt, pants = "WHITE", "WHITE"
    build_legs(pants, boot="WOOD", sole="RUBBER", cuff="IVORY", knee="WHITE")
    build_torso(shirt, pants, shoulder_mat="WHITE")
    build_belt("WOOD", "GOLD")
    shoulder_pad(-1, "ALLIED_BLUE")

    # white helmet + red crosses
    build_head("SKIN", helmet="WHITE", rim="IVORY", chinstrap="WOOD")
    cross("helmet_cross_front", (0.136, 0.0, 1.762), 0.085, axis="X", thick=0.02)
    for sy in (-1, 1):
        cross(f"helmet_cross_side_{sy}", (-0.014, sy * 0.152, 1.755), 0.075, axis="Y", thick=0.02)
    pc.add_torus("helmet_band", (-0.014, 0.0, 1.700), 0.155, 0.012, "ALLIED_BLUE", rot=(0.0, D(7.0), 0.0), major_segments=24, minor_segments=6)

    # long white coat skirt
    skirt = pc.add_cone("coat_skirt", (0.0, 0.0, 0.865), 0.255, 0.195, 0.46, "WHITE", axis="Z", vertices=24)
    scale_apply(skirt, (1.0, 1.22, 1.0))
    hem = pc.add_cone("coat_hem", (0.0, 0.0, 0.652), 0.262, 0.250, 0.05, "ALLIED_BLUE", axis="Z", vertices=24)
    scale_apply(hem, (1.0, 1.22, 1.0))
    # coat lapels / collar
    for sy in (-1, 1):
        box("lapel", (0.132, sy * 0.052, 1.385), (0.026, 0.052, 0.14), "IVORY_LIGHT", 0.010, rot=(D(sy * 16.0), 0, 0))
    cross("chest_cross", (0.136, -0.095, 1.295), 0.085, axis="X", thick=0.02)
    # coat pocket
    box("coat_pocket", (0.105, -0.135, 1.13), (0.035, 0.09, 0.085), "IVORY_LIGHT", 0.012)

    # shoulder bag strap (right shoulder -> left hip) and satchel
    box("bag_strap_front", (0.133, 0.065, 1.245), (0.028, 0.50, 0.050), "ALLIED_BLUE_DARK", 0.009, rot=(D(-42.0), 0, 0))
    box("bag_strap_top", (0.0, -0.115, 1.452), (0.27, 0.05, 0.024), "ALLIED_BLUE_DARK", 0.008)
    box("bag_strap_back", (-0.126, 0.065, 1.245), (0.028, 0.46, 0.050), "ALLIED_BLUE_DARK", 0.009, rot=(D(-42.0), 0, 0))
    sx, sy2, sz = 0.06, 0.305, 0.935
    box("med_satchel", (sx, sy2, sz), (0.27, 0.125, 0.23), "KHAKI", 0.035)
    box("med_satchel_lid", (sx, sy2, sz + 0.10), (0.28, 0.135, 0.06), "WOOD", 0.020)
    cross("satchel_cross", (sx, sy2 + 0.068, sz - 0.01), 0.115, axis="Y", thick=0.018)
    for dx in (-0.08, 0.08):
        box("satchel_buckle", (sx + dx, sy2 + 0.068, sz + 0.06), (0.028, 0.016, 0.035), "STEEL_LIGHT", 0.006)
    # rolled bandage + bottle in side pocket
    pc.add_cyl("satchel_roll", (sx - 0.07, sy2, sz + 0.155), 0.033, 0.15, "IVORY_LIGHT", axis="X", vertices=12, bevel=0.008)
    # white/blue armband on right arm
    # right arm holds a white medical case in front
    hc_r = build_arm("R", SH_R, (0.03, -0.282, 1.155), (0.235, -0.205, 1.155), "WHITE", band="ALLIED_BLUE", band_t=0.48, band_r=0.079)
    # left arm rests on satchel
    hc_l = build_arm("L", SH_L, (0.0, 0.278, 1.14), (0.105, 0.275, 1.00), "WHITE")
    # medical case hanging from right hand
    cx, cy, cz = hc_r.x + 0.025, hc_r.y - 0.015, hc_r.z - 0.155
    box("medcase_body", (cx, cy, cz), (0.245, 0.10, 0.175), "IVORY_LIGHT", 0.022)
    box("medcase_lid", (cx, cy, cz + 0.075), (0.255, 0.11, 0.035), "ALLIED_BLUE", 0.012)
    cross("medcase_cross", (cx, cy - 0.054, cz - 0.01), 0.10, axis="Y", thick=0.018)
    box("medcase_handle", (cx, cy, cz + 0.105), (0.11, 0.03, 0.028), "GUNMETAL", 0.010)
    for dx in (-0.045, 0.045):
        box("medcase_post", (cx + dx, cy, cz + 0.09), (0.02, 0.026, 0.03), "GUNMETAL", 0.006)
    for dx in (-0.06, 0.06):
        box("medcase_latch", (cx + dx, cy - 0.055, cz + 0.058), (0.028, 0.016, 0.032), "STEEL_LIGHT", 0.006)

    pc.finish_asset("a_medic")


ASSETS = [asset_rifleman, asset_grenadier, asset_rocket, asset_engineer, asset_medic]


def main():
    only = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            only = set(extra)
    for fn in ASSETS:
        aid = fn.__name__.replace("asset_", "a_")
        if only and aid not in only:
            continue
        fn()
    print("ALL_ALLIED_INF_DONE")


if __name__ == "__main__":
    main()
