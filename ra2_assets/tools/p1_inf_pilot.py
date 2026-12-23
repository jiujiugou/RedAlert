"""Build 4 P1 infantry (E1, E2, GGI, ENGINEER) static standing models.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_inf_pilot.py
Optional filter:
  ... p1_inf_pilot.py -- e1 ggi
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
import p0_inf_allied as pa

D = math.radians
OUT_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p1_3d"))

# Runtime-only palette extensions (p0_common.py is left untouched).
pc.PALETTE.update({
    "PAD_GREEN": (96, 150, 70),
    "VEST_BLUE": (52, 92, 160),
    "VISOR_BLUE": (46, 108, 168),
})
pc.ROUGHNESS.update({"PAD_GREEN": 0.62, "VEST_BLUE": 0.55, "VISOR_BLUE": 0.18})
pc.METALLIC.update({"VEST_BLUE": 0.15, "VISOR_BLUE": 0.3})

SH_R, SH_L = pa.SH_R, pa.SH_L
box = pa.box
ball = pa.ball
seg = pa.seg
rod = pa.rod
Along = pa.Along


def stats(asset_id):
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(len(o.data.polygons) for o in meshes)
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    print(
        f"P1_STATS {asset_id} objects={len(meshes)} tris={tris} "
        f"size=({hi.x - lo.x:.3f},{hi.y - lo.y:.3f},{hi.z - lo.z:.3f}) "
        f"z=[{lo.z:.3f},{hi.z:.3f}]"
    )


def finish(asset_id):
    stats(asset_id)
    pc.finish_asset(asset_id, out_root=OUT_ROOT)


def star_front(name, center, radius, mat, thickness=0.014, points=5):
    pc.add_star(name, center, radius, thickness, mat, points=points, rot=(0.0, 0.0, D(90.0)))


# ----------------------------------------------------------------------------
# E1 - GI: blue jacket + blue helmet, olive pants, green knee pads, M60
# ----------------------------------------------------------------------------
def asset_e1():
    pc.reset_scene()
    shirt, pants, accent = "ALLIED_BLUE", "OLIVE", "ALLIED_BLUE_DARK"
    pa.build_legs(pants, boot="BLACK", sole="BLACK", cuff="RUBBER", knee="OLIVE_DARK")
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        ball("kneepad_" + tag, (0.062, sy * 0.118, 0.515), 0.092, "PAD_GREEN",
             scale=(0.80, 0.92, 1.05), segments=14, rings=7)
        box("kneepad_strap_" + tag, (0.02, sy * 0.118, 0.50), (0.165, 0.165, 0.035), "OLIVE_DARK", 0.010)

    pa.build_torso(shirt, pants, shoulder_mat=accent, chest_w=0.425)
    pa.build_belt("RUBBER", "STEEL_LIGHT", z=1.070)
    pa.shoulder_pad(1, "ALLIED_BLUE")
    pa.shoulder_pad(-1, "ALLIED_BLUE")
    for sy in (-1, 1):
        box("shoulder_trim", (0.0, sy * 0.262, 1.472), (0.13, 0.115, 0.030), "ALLIED_BLUE_LIGHT", 0.012)

    pa.build_head("SKIN", helmet="ALLIED_BLUE", rim="ALLIED_BLUE_DARK", chinstrap="RUBBER")
    pc.add_torus("helmet_band", (-0.014, 0.0, 1.700), 0.150, 0.013, "STEEL_DARK",
                 rot=(0.0, D(7.0), 0.0), major_segments=24, minor_segments=6)
    box("helmet_flash", (0.125, 0.0, 1.792), (0.04, 0.10, 0.035), "ALLIED_BLUE_LIGHT", 0.010)
    box("helmet_strap", (0.032, 0.0, 1.598), (0.012, 0.02, 0.11), "RUBBER", 0.004)

    # chest webbing + pouches
    box("chest_plate", (0.128, 0.0, 1.335), (0.035, 0.30, 0.19), "ALLIED_BLUE_LIGHT", 0.022)
    box("chest_strap_h", (0.148, 0.0, 1.335), (0.016, 0.30, 0.045), "STEEL_DARK", 0.006)
    box("chest_pouch_c", (0.163, 0.0, 1.285), (0.045, 0.10, 0.085), "STEEL_DARK", 0.012)
    pa.belt_pouch("pouch_R", (0.105, -0.155, 1.045), (0.085, 0.10, 0.115), "STEEL_DARK", "OLIVE_DARK")
    pa.belt_pouch("pouch_L", (0.105, 0.155, 1.045), (0.085, 0.10, 0.115), "STEEL_DARK", "OLIVE_DARK")

    # small radio pack on back
    box("radio_pack", (-0.195, 0.0, 1.29), (0.15, 0.29, 0.30), accent, 0.04)
    box("radio_pack_flap", (-0.215, 0.0, 1.40), (0.14, 0.30, 0.08), "ALLIED_BLUE", 0.025)
    rod("radio_antenna", (-0.22, 0.11, 1.43), (-0.25, 0.12, 1.78), 0.011, "RUBBER", vertices=8)
    box("radio_unit", (-0.205, -0.10, 1.31), (0.10, 0.08, 0.11), "STEEL_DARK", 0.014)
    box("radio_knob", (-0.262, -0.10, 1.33), (0.016, 0.03, 0.03), "STEEL_LIGHT", 0.004)
    pa.pack_straps("STEEL_DARK")

    # M60 machine gun held across the body
    g = Along((-0.32, -0.26, 1.03), (0.92, 0.34, 0.30))
    g.box("m60_butt", 0.015, 0.0, -0.028, (0.045, 0.058, 0.125), "RUBBER", 0.014)
    g.box("m60_stock", 0.155, 0.0, -0.018, (0.235, 0.050, 0.088), "RUBBER", 0.020)
    g.box("m60_receiver", 0.360, 0.0, 0.004, (0.245, 0.062, 0.082), "GUNMETAL", 0.012)
    g.box("m60_cover", 0.360, 0.0, 0.052, (0.185, 0.052, 0.024), "STEEL_DARK", 0.006)
    g.cyl("m60_barrel", 0.690, 0.0, 0.010, 0.016, 0.40, "GUNMETAL")
    g.cyl("m60_heat_shield", 0.525, 0.0, 0.010, 0.027, 0.15, "STEEL_DARK", vertices=12, bevel=0.004)
    g.box("m60_foregrip", 0.500, 0.0, -0.038, (0.13, 0.046, 0.044), "RUBBER", 0.012)
    g.box("m60_feed", 0.405, 0.0, -0.050, (0.060, 0.060, 0.052), "STEEL_DARK", 0.008)
    g.box("m60_ammo_box", 0.365, 0.0, -0.108, (0.135, 0.088, 0.115), "GUNMETAL", 0.016)
    g.box("m60_ammo_lid", 0.365, 0.0, -0.052, (0.14, 0.092, 0.020), "STEEL_DARK", 0.006)
    g.box("m60_trigger", 0.265, 0.0, -0.050, (0.075, 0.018, 0.016), "GUNMETAL", 0.005)
    g.box("m60_rear_sight", 0.450, 0.0, 0.066, (0.030, 0.030, 0.030), "GUNMETAL", 0.004)
    g.box("m60_front_sight", 0.820, 0.0, 0.038, (0.016, 0.012, 0.052), "GUNMETAL", 0.004)
    g.cyl("m60_muzzle", 0.885, 0.0, 0.010, 0.022, 0.050, "GUNMETAL", bevel=0.005)
    rod("m60_bipod_L", g.pt(0.80, 0.020, -0.005), g.pt(0.86, 0.050, -0.155), 0.008, "GUNMETAL", vertices=8)
    rod("m60_bipod_R", g.pt(0.80, -0.020, -0.005), g.pt(0.86, -0.050, -0.155), 0.008, "GUNMETAL", vertices=8)

    pa.build_arm("R", SH_R, (-0.005, -0.315, 1.135), g.pt(0.285, 0.0, -0.058), shirt,
                 band="ALLIED_BLUE_LIGHT", band_t=0.42, band_r=0.079)
    pa.build_arm("L", SH_L, (0.095, 0.215, 1.140), g.pt(0.545, 0.020, -0.038), shirt)
    finish("e1")


# ----------------------------------------------------------------------------
# E2 - Conscript: silver helmet with red star, red jacket, khaki pants, carbine
# ----------------------------------------------------------------------------
def asset_e2():
    pc.reset_scene()
    shirt, pants, accent = "CRIMSON_LIGHT", "KHAKI", "CRIMSON_DARK"
    pa.build_legs(pants, boot="BLACK", sole="RUBBER", cuff="BLACK", knee="KHAKI")
    pa.build_torso(shirt, pants, shoulder_mat=accent, chest_w=0.415)
    pa.build_belt("RUBBER", "GUNMETAL", z=1.070)
    for sy in (-1, 1):
        box("epaulette", (0.0, sy * 0.208, 1.478), (0.16, 0.07, 0.028), accent, 0.010)

    pa.build_head("SKIN", helmet="STEEL_LIGHT", rim="STEEL", chinstrap="RUBBER")
    pc.add_torus("helmet_band", (-0.014, 0.0, 1.700), 0.151, 0.013, "CRIMSON", rot=(0.0, D(7.0), 0.0),
                 major_segments=24, minor_segments=6)
    star_front("helmet_star", (0.130, 0.0, 1.760), 0.050, "CRIMSON", thickness=0.020)
    box("helmet_strap", (0.032, 0.0, 1.598), (0.012, 0.02, 0.11), "RUBBER", 0.004)

    # jacket front seam + collar
    box("jacket_zip", (0.133, 0.0, 1.31), (0.020, 0.032, 0.30), accent, 0.006)
    for sy in (-1, 1):
        box("jacket_lapel", (0.133, sy * 0.060, 1.395), (0.024, 0.055, 0.115), accent, 0.010, rot=(D(sy * 18.0), 0, 0))
    pa.belt_pouch("pouch_R", (0.095, -0.165, 1.040), (0.085, 0.10, 0.115), "OLIVE_DARK", "WOOD")
    pa.belt_pouch("pouch_L", (0.095, 0.165, 1.040), (0.085, 0.10, 0.115), "OLIVE_DARK", "WOOD")
    # small bedroll / pack
    box("small_pack", (-0.185, 0.0, 1.28), (0.12, 0.25, 0.26), "OLIVE_DARK", 0.035)
    pc.add_cyl("bedroll", (-0.185, 0.0, 1.435), 0.050, 0.30, "WOOD", axis="Y", vertices=14, bevel=0.010)
    pa.pack_straps("RUBBER", y=0.104)

    # carbine held across the chest
    g = Along((-0.25, -0.25, 1.00), (0.88, 0.40, 0.36))
    g.box("carbine_butt", 0.015, 0.0, -0.025, (0.045, 0.054, 0.115), "RUBBER", 0.012)
    g.box("carbine_stock", 0.135, 0.0, -0.018, (0.20, 0.048, 0.090), "WOOD", 0.020)
    g.box("carbine_receiver", 0.310, 0.0, 0.004, (0.22, 0.052, 0.062), "GUNMETAL", 0.012)
    g.box("carbine_handguard", 0.490, 0.0, -0.012, (0.18, 0.048, 0.052), "WOOD", 0.016)
    g.cyl("carbine_barrel", 0.700, 0.0, 0.010, 0.014, 0.30, "STEEL_DARK")
    g.box("carbine_band", 0.575, 0.0, -0.004, (0.030, 0.054, 0.070), "GUNMETAL", 0.006)
    g.box("carbine_mag", 0.355, 0.0, -0.092, (0.050, 0.034, 0.120), "GUNMETAL", 0.010)
    g.box("carbine_trigger", 0.280, 0.0, -0.045, (0.075, 0.018, 0.016), "GUNMETAL", 0.005)
    g.box("carbine_rear_sight", 0.395, 0.0, 0.050, (0.030, 0.030, 0.024), "GUNMETAL", 0.004)
    g.box("carbine_front_sight", 0.815, 0.0, 0.040, (0.016, 0.012, 0.045), "GUNMETAL", 0.004)
    g.cyl("carbine_muzzle", 0.860, 0.0, 0.010, 0.018, 0.034, "GUNMETAL", bevel=0.004)
    # fixed bayonet under the muzzle
    g.box("carbine_bayonet", 0.860, 0.0, -0.036, (0.20, 0.014, 0.030), "STEEL_LIGHT", 0.004)

    pa.build_arm("R", SH_R, (-0.015, -0.305, 1.130), g.pt(0.285, 0.0, -0.055), shirt,
                 band="CRIMSON_DARK", band_t=0.44, band_r=0.078)
    pa.build_arm("L", SH_L, (0.065, 0.265, 1.120), g.pt(0.565, 0.0, -0.025), shirt)
    finish("e2")


# ----------------------------------------------------------------------------
# GGI - Guardian GI: bulky blue armor, dark helmet/visor, shoulder missile launcher
# ----------------------------------------------------------------------------
def asset_ggi():
    pc.reset_scene()
    shirt, pants, accent = "ALLIED_BLUE_DARK", "OLIVE_DARK", "ALLIED_BLUE"
    pa.build_legs(pants, boot="BLACK", sole="BLACK", cuff="RUBBER", knee=pants)

    # thigh / knee / shin armor
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        box("thigh_plate_" + tag, (0.078, sy * 0.120, 0.735), (0.075, 0.165, 0.245), accent, 0.030, rot=(0.0, D(8.0), 0.0))
        box("thigh_side_" + tag, (0.020, sy * 0.212, 0.760), (0.150, 0.050, 0.230), "ALLIED_BLUE_LIGHT", 0.022)
        ball("kneepad_" + tag, (0.064, sy * 0.118, 0.515), 0.095, accent, scale=(0.85, 0.95, 1.08), segments=16, rings=8)
        box("kneepad_cap_" + tag, (0.118, sy * 0.118, 0.520), (0.040, 0.095, 0.100), "STEEL_DARK", 0.020)
        box("shin_guard_" + tag, (0.078, sy * 0.118, 0.300), (0.060, 0.118, 0.250), accent, 0.026, rot=(0.0, D(6.0), 0.0))
        box("shin_trim_" + tag, (0.096, sy * 0.118, 0.200), (0.040, 0.125, 0.045), "ALLIED_BLUE_LIGHT", 0.012)
        box("boot_armor_" + tag, (0.050, sy * 0.118, 0.100), (0.185, 0.135, 0.085), "STEEL_DARK", 0.022)

    # heavy torso
    pa.build_torso(shirt, pants, shoulder_mat=accent, chest_w=0.455)
    box("ab_plate", (0.128, 0.0, 1.165), (0.050, 0.355, 0.170), accent, 0.035)
    box("chest_plate", (0.150, 0.0, 1.330), (0.075, 0.395, 0.235), accent, 0.045)
    box("chest_badge_plate", (0.190, 0.0, 1.345), (0.022, 0.165, 0.110), "ALLIED_BLUE_LIGHT", 0.014)
    box("chest_stripe", (0.198, 0.0, 1.268), (0.016, 0.300, 0.032), "STEEL_LIGHT", 0.008)
    box("back_plate", (-0.148, 0.0, 1.320), (0.075, 0.400, 0.300), accent, 0.045)
    box("back_pack", (-0.225, 0.0, 1.290), (0.135, 0.300, 0.300), shirt, 0.040)
    box("back_pack_top", (-0.225, 0.0, 1.430), (0.130, 0.260, 0.070), "ALLIED_BLUE_LIGHT", 0.024)
    for sy in (-1, 1):
        box("back_pack_tube", (-0.228, sy * 0.125, 1.310), (0.085, 0.070, 0.150), "STEEL_DARK", 0.022)
    pc.add_cyl("back_pack_exhaust", (-0.225, 0.0, 1.485), 0.036, 0.090, "GUNMETAL", vertices=12, bevel=0.008)
    for sy in (-1, 1):
        box("chest_strap", (0.0, sy * 0.155, 1.445), (0.300, 0.055, 0.030), "STEEL_DARK", 0.010)

    # oversized pauldrons
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        ball("pauldron_" + tag, (0.005, sy * 0.270, 1.405), 0.125, accent, scale=(1.18, 0.78, 1.02), segments=18, rings=9)
        box("pauldron_top_" + tag, (0.005, sy * 0.275, 1.490), (0.185, 0.135, 0.045), "ALLIED_BLUE_LIGHT", 0.018)
        box("pauldron_rim_" + tag, (0.095, sy * 0.270, 1.360), (0.060, 0.150, 0.040), "STEEL_DARK", 0.014)
        box("pauldron_side_" + tag, (0.005, sy * 0.338, 1.400), (0.140, 0.035, 0.130), "ALLIED_BLUE_LIGHT", 0.016)

    pa.build_belt("RUBBER", "STEEL_LIGHT", z=1.065)
    box("belt_plate", (0.128, 0.0, 1.062), (0.035, 0.110, 0.075), accent, 0.014)
    for sy in (-1, 1):
        pa.belt_pouch("pouch_" + ("L" if sy > 0 else "R"), (0.085, sy * 0.185, 1.030),
                      (0.095, 0.105, 0.125), "STEEL_DARK", accent)

    # dark sealed helmet with blue visor
    pa.build_head("SKIN", helmet="STEEL_DARK", rim="BLACK", chinstrap="RUBBER")
    pc.add_torus("helmet_band", (-0.014, 0.0, 1.712), 0.153, 0.016, accent, rot=(0.0, D(7.0), 0.0),
                 major_segments=24, minor_segments=6)
    box("visor_frame", (0.118, 0.0, 1.672), (0.045, 0.165, 0.062), "GUNMETAL", 0.020)
    box("visor_lens", (0.140, 0.0, 1.674), (0.020, 0.130, 0.036), "VISOR_BLUE", 0.010)
    box("face_mask", (0.088, 0.0, 1.596), (0.085, 0.125, 0.070), "STEEL_DARK", 0.024)
    for sy in (-1, 1):
        box("mask_filter", (0.128, sy * 0.040, 1.588), (0.040, 0.045, 0.045), "GUNMETAL", 0.012)
    box("helmet_crest", (0.005, 0.0, 1.838), (0.185, 0.050, 0.040), accent, 0.014)

    # shoulder missile launcher (resting on right shoulder)
    L = Along((-0.44, -0.205, 1.505), (1.20, 0.16, -0.16))
    L.cyl("launcher_tube", 0.620, 0.0, 0.0, 0.082, 1.060, "GUNMETAL", vertices=18, bevel=0.006)
    L.cyl("launcher_rear_cap", 0.055, 0.0, 0.0, 0.090, 0.115, "STEEL_DARK", vertices=18)
    L.cyl("launcher_rear_rim", 0.120, 0.0, 0.0, 0.092, 0.042, "BLACK", vertices=18)
    L.cyl("launcher_band_mid", 0.520, 0.0, 0.0, 0.087, 0.110, accent, vertices=18)
    L.cyl("launcher_band_front", 0.830, 0.0, 0.0, 0.086, 0.050, "ALLIED_BLUE_LIGHT", vertices=18)
    L.cyl("launcher_band_hazard", 1.070, 0.0, 0.0, 0.085, 0.045, "HAZARD", vertices=18)
    L.cone("launcher_bell", 1.180, 0.0, 0.0, 0.082, 0.104, 0.130, "STEEL_DARK", vertices=18)
    L.cyl("launcher_bell_rim", 1.252, 0.0, 0.0, 0.110, 0.034, "BLACK", vertices=18, bevel=0.006)
    L.cyl("launcher_warhead_body", 1.325, 0.0, 0.0, 0.058, 0.100, "HAZARD", vertices=16)
    L.cone("launcher_warhead_nose", 1.430, 0.0, 0.0, 0.058, 0.014, 0.115, "CRIMSON", vertices=16)
    L.cyl("launcher_warhead_band", 1.288, 0.0, 0.0, 0.061, 0.025, "STEEL_LIGHT", vertices=16)
    L.box("launcher_grip", 0.470, 0.0, -0.140, (0.055, 0.050, 0.120), "GUNMETAL", 0.014)
    L.box("launcher_trigger_guard", 0.430, 0.0, -0.102, (0.085, 0.022, 0.018), "GUNMETAL", 0.005)
    L.box("launcher_foregrip", 0.760, 0.0, -0.112, (0.050, 0.050, 0.100), "GUNMETAL", 0.014)
    L.box("launcher_shoulder_rest", 0.280, 0.0, -0.092, (0.220, 0.140, 0.050), "RUBBER", 0.016)
    L.box("launcher_sight_base", 0.440, 0.0, 0.092, (0.100, 0.036, 0.030), "GUNMETAL", 0.008)
    L.box("launcher_sight", 0.440, 0.0, 0.126, (0.030, 0.030, 0.056), "STEEL_LIGHT", 0.006)
    L.box("launcher_rail", 0.580, 0.0, 0.086, (0.300, 0.028, 0.022), "STEEL_DARK", 0.006)
    L.cyl("launcher_cable", 0.05, 0.0, -0.095, 0.016, 0.35, "RUBBER", local_axis="X", vertices=8)

    el_r, el_l = Vector((0.000, -0.310, 1.130)), Vector((0.160, 0.160, 1.140))
    wr_r, wr_l = L.pt(0.470, 0.0, -0.165), L.pt(0.760, 0.0, -0.150)
    hand_r = pa.build_arm("R", SH_R, el_r, wr_r, shirt, cuff="STEEL_DARK")
    hand_l = pa.build_arm("L", SH_L, el_l, wr_l, shirt, cuff="STEEL_DARK")
    for tag, el, wr in (("R", el_r, wr_r), ("L", el_l, wr_l)):
        pa.rod("bracer_" + tag, el.lerp(wr, 0.42), el.lerp(wr, 0.88), 0.066, accent, vertices=12, bevel=0.010)
        pa.rod("bracer_trim_" + tag, el.lerp(wr, 0.42), el.lerp(wr, 0.52), 0.070, "ALLIED_BLUE_LIGHT", vertices=12, bevel=0.006)
    finish("ggi")


# ----------------------------------------------------------------------------
# ENGINEER - yellow hard hat, blue vest + white sleeves, khaki pants, blue toolbox
# ----------------------------------------------------------------------------
def asset_engineer():
    pc.reset_scene()
    shirt, pants, accent = "WHITE", "KHAKI", "ALLIED_BLUE"
    pa.build_legs(pants, boot="WOOD", sole="RUBBER", cuff="WOOD", knee="KHAKI")
    pa.build_torso(shirt, pants, shoulder_mat=shirt, chest_w=0.400)
    # blue vest body over the torso
    box("vest_lower", (0.0, 0.0, 1.185), (0.255, 0.365, 0.225), "VEST_BLUE", 0.044)
    box("vest_chest", (0.004, 0.0, 1.345), (0.285, 0.415, 0.210), "VEST_BLUE", 0.050)
    box("vest_front_strip", (0.140, 0.0, 1.330), (0.022, 0.085, 0.300), "IVORY_LIGHT", 0.012)
    for sy in (-1, 1):
        box("vest_shoulder", (0.0, sy * 0.155, 1.452), (0.285, 0.105, 0.030), "VEST_BLUE", 0.012)
        box("vest_pocket", (0.140, sy * 0.118, 1.215), (0.030, 0.100, 0.095), "ALLIED_BLUE_DARK", 0.014)
        box("vest_pocket_flap", (0.150, sy * 0.118, 1.262), (0.022, 0.106, 0.026), "ALLIED_BLUE_LIGHT", 0.008)
    box("vest_zipper", (0.152, 0.0, 1.300), (0.012, 0.018, 0.27), "STEEL_DARK", 0.004)
    box("vest_back", (-0.135, 0.0, 1.310), (0.030, 0.360, 0.300), "VEST_BLUE", 0.016)
    box("vest_reflective", (-0.152, 0.0, 1.335), (0.016, 0.300, 0.045), "STEEL_LIGHT", 0.006)
    for sy in (-1, 1):
        box("vest_reflective_front", (0.152, sy * 0.105, 1.350), (0.014, 0.045, 0.160), "STEEL_LIGHT", 0.005)

    pa.build_belt("WOOD", "GOLD", z=1.070)
    pa.shoulder_pad(1, "VEST_BLUE")
    pa.shoulder_pad(-1, "VEST_BLUE")
    for sy in (-1, 1):
        box("shoulder_patch", (0.0, sy * 0.266, 1.452), (0.085, 0.060, 0.050), "HAZARD", 0.012)

    # head + yellow hard hat
    pa.build_head("SKIN", chinstrap="WOOD")
    hat_x, hat_z = -0.005, 1.738
    ball("hardhat_dome", (hat_x, 0.0, hat_z), 0.143, "HAZARD", scale=(1.06, 1.04, 0.80), segments=22, rings=11)
    box("hardhat_brim", (0.108, 0.0, 1.694), (0.115, 0.26, 0.030), "HAZARD", 0.014, rot=(0.0, D(2.0), 0.0))
    box("hardhat_brim_back", (-0.130, 0.0, 1.696), (0.060, 0.24, 0.026), "HAZARD", 0.012)
    box("hardhat_ridge", (hat_x, 0.0, 1.846), (0.15, 0.05, 0.030), "HAZARD", 0.014)
    box("hardhat_ridge_side", (hat_x, 0.0, 1.842), (0.22, 0.16, 0.020), "HAZARD", 0.010)
    pc.add_torus("hardhat_band", (hat_x, 0.0, 1.700), 0.149, 0.013, "ALLIED_BLUE", rot=(0.0, D(7.0), 0.0),
                 major_segments=24, minor_segments=6)
    box("hardhat_badge", (0.135, 0.0, 1.752), (0.030, 0.075, 0.050), "ALLIED_BLUE", 0.010)

    # tool belt
    pa.belt_pouch("pouch_R", (0.100, -0.140, 1.015), (0.100, 0.120, 0.150), "WOOD", "WOOD")
    pa.belt_pouch("pouch_L", (0.075, 0.185, 1.025), (0.090, 0.110, 0.135), "WOOD", "WOOD", rot=(0, 0, D(-30)))
    pa.rod("screwdriver", (0.060, 0.265, 1.070), (0.060, 0.290, 1.235), 0.014, "ALLIED_BLUE", vertices=8)
    pa.rod("hammer_handle", (0.100, -0.205, 1.020), (0.100, -0.205, 1.290), 0.016, "WOOD", vertices=8)
    box("hammer_head", (0.100, -0.205, 1.285), (0.050, 0.135, 0.050), "STEEL_DARK", 0.010)
    ball("handy_patch", (0.155, 0.0, 1.200), 0.035, "HAZARD", scale=(0.35, 1.0, 1.0), segments=10, rings=5)

    # right arm down carrying the blue toolbox
    wr_r = Vector((0.035, -0.303, 0.915))
    hand_r = pa.build_arm("R", SH_R, (-0.005, -0.278, 1.130), wr_r, shirt, band="VEST_BLUE", band_t=0.44, band_r=0.079)
    tx, ty = 0.045, -0.305
    box("toolbox_body", (tx, ty, 0.705), (0.36, 0.15, 0.19), "ALLIED_BLUE", 0.022)
    box("toolbox_lid", (tx, ty, 0.808), (0.375, 0.162, 0.045), "ALLIED_BLUE_DARK", 0.016)
    box("toolbox_band", (tx, ty, 0.705), (0.04, 0.158, 0.195), "STEEL_LIGHT", 0.008)
    for sx_ in (-1, 1):
        box("toolbox_latch", (tx + sx_ * 0.10, ty - 0.08, 0.79), (0.04, 0.016, 0.05), "STEEL_LIGHT", 0.006)
        box("toolbox_handle_post", (tx + sx_ * 0.06, ty, 0.845), (0.022, 0.028, 0.06), "GUNMETAL", 0.006)
    box("toolbox_handle", (tx, ty, 0.882), (0.16, 0.034, 0.030), "GUNMETAL", 0.010)
    box("toolbox_label", (tx, ty - 0.079, 0.70), (0.13, 0.012, 0.06), "HAZARD", 0.006)

    # left arm relaxed at the side, slightly forward
    hand_l = pa.build_arm("L", SH_L, (0.005, 0.278, 1.135), (0.070, 0.300, 0.925), shirt, cuff="WOOD")
    finish("engineer")


ASSETS = [
    ("e1", asset_e1),
    ("e2", asset_e2),
    ("ggi", asset_ggi),
    ("engineer", asset_engineer),
]


def main():
    only = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            only = {a.lower() for a in extra}
    for aid, fn in ASSETS:
        if only and aid not in only:
            continue
        fn()
    print("ALL_P1_INF_PILOT_DONE")


if __name__ == "__main__":
    main()
