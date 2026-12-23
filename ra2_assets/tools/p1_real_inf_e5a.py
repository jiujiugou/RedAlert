"""Realistic P1 infantry batch E5a: PTROOP, SENGINEER, SHK, SNIPE.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_real_inf_e5a.py
Optional filter: ... p1_real_inf_e5a.py -- ptroop shk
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
import p1_real_inf_lib as L

D = math.radians
V = Vector


# ----------------------------------------------------------------------------
# PTROOP - Psi-Corp Trooper: olive field uniform, red scarf/band, green pads
# ----------------------------------------------------------------------------
def build_ptroop():
    L.build_torso(skin="SKIN_PALE", shirt="OLIVE_DRAB", pants="WOOL_GREY",
                  chest_w=0.208, seed=1100)
    L.build_legs(pants="WOOL_GREY", boot="BLACK", sole="RUBBER_DARK",
                 cuff="OLIVE_DARK", knee_mat="OLIVE_DARK", seed=1110)
    L.build_head(skin="SKIN_PALE", hair="HAIR_BROWN", hair_style="short")

    pose = {
        "R": {"elbow": (0.030, -0.275, 1.140), "wrist": (0.220, -0.190, 1.080)},
        "L": {"elbow": (0.020, 0.265, 1.140), "wrist": (0.090, 0.275, 0.950)},
    }
    L.build_arms(sleeve="OLIVE_DRAB", glove="LEATHER_DARK", hand="SKIN_PALE",
                 pose=pose, seed=1120)

    # red draped scarf + helmet with olive/tan shell
    L.scarf("RED_SCARF", z=1.485, tails=True)
    L.helmet_dome("helmet_dome", material="OLIVE_FIELD", rim="STEEL_DARK",
                  z=1.755, radius=0.123, visor=True, chinstrap="LEATHER_DARK",
                  insignia="CRIMSON_BRIGHT")
    L.band("helmet_tan_band", 1.790, 0.116, 0.116, 0.026, "KHAKI_TAN", segs=26, thickness=0.006)

    # red chest band and vertical green webbing stripes
    L.sweep("chest_red_band",
            [(0.132, -0.155, 1.390), (0.150, 0.000, 1.395), (0.132, 0.155, 1.390)],
            [(0.020, 0.030), (0.022, 0.032), (0.020, 0.030)], "RED_SCARF", segs=12)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.hose("chest_web_" + tag,
               [(0.138, sy * 0.070, 1.375), (0.142, sy * 0.075, 1.270),
                (0.130, sy * 0.072, 1.145)], 0.011, "OLIVE_LIGHT")
        L.pouch("chest_pouch_" + tag, (0.122, sy * 0.115, 1.285),
                (0.052, 0.080, 0.095), "OLIVE_DARK", "OLIVE_LIGHT", "STEEL_LIGHT")
        L.shoulder_pad(side=tag, material="OLIVE_LIGHT", rim="OLIVE_DARK", size=1.02)
        L.knee_pad(side=tag, material="OLIVE_DARK", rim="LEATHER_DARK")
        L.block("thigh_red_stripe_" + tag, (0.070, sy * 0.155, 0.730),
                (0.030, 0.030, 0.190), "RED_SCARF", bevel=0.006, rot=(D(5), 0, 0))

    L.belt(z=1.065, material="RED_SCARF", buckle="STEEL_LIGHT")
    L.band("waist_sash", 1.025, 0.122, 0.173, 0.060, "RED_SCARF", segs=28, thickness=0.008)
    L.pouch("hip_pouch_r", (0.080, -0.185, 1.010), (0.070, 0.080, 0.115),
            "OLIVE_DARK", "OLIVE_FIELD")
    L.pouch("hip_pouch_l", (0.080, 0.185, 1.010), (0.070, 0.080, 0.115),
            "OLIVE_DARK", "OLIVE_FIELD")
    L.backpack(body="OLIVE_DARK", flap="OLIVE_FIELD", accent="KHAKI_TAN",
               width=0.250, height=0.280, depth=0.130, antenna=True, seed=1130)
    L.shell("chest_psi_emblem", (0.160, 0, 1.395), 0.026, "CRIMSON_BRIGHT",
            scale=(0.45, 1.0, 1.0), segments=10, rings=6)

    # Psi-Corp sidearm with glowing emitter
    g = L.pistol("rifle_psi_pistol", (0.245, -0.180, 1.070), (1, 0, 0),
                 slide="GUNMETAL", grip="RUBBER_DARK")
    g.cyl("rifle_psi_cell", 0.170, 0, 0.045, 0.016, 0.070, "CYAN_GLOW", vertices=12)
    g.box("rifle_psi_coil", 0.030, 0, -0.050, (0.040, 0.046, 0.040), "STEEL_DARK", bevel=0.006)


# ----------------------------------------------------------------------------
# SENGINEER - Soviet Engineer: red jacket, blond hair, tan trousers, red pack
# ----------------------------------------------------------------------------
def build_sengineer():
    L.build_torso(skin="SKIN_PALE", shirt="CRIMSON_BRIGHT", pants="KHAKI_TAN",
                  chest_w=0.202, seed=1200)
    L.build_legs(pants="KHAKI_TAN", boot="BLUE_ROYAL", sole="RUBBER_DARK",
                 cuff="BLUE_ROYAL", knee_mat="KHAKI_TAN", seed=1210)
    L.build_head(skin="SKIN_PALE", hair="HAIR_BLOND", hair_style="short")

    pose = {
        "R": {"elbow": (0.010, -0.265, 1.130), "wrist": (0.050, -0.280, 0.925)},
        "L": {"elbow": (0.045, 0.270, 1.140), "wrist": (0.160, 0.285, 0.990)},
    }
    L.build_arms(sleeve="CRIMSON_BRIGHT", glove="LEATHER_DARK", hand="SKIN_PALE",
                 pose=pose, seed=1220)

    # white/blue shoulder yoke + yellow trim + brass buttons
    L.collar_ring(z=1.472, rx=0.080, ry=0.092, height=0.055, material="IVORY")
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.sweep("yoke_" + tag,
                [(0.010, sy * 0.120, 1.455), (0.010, sy * 0.195, 1.445),
                 (-0.010, sy * 0.215, 1.410)],
                [(0.030, 0.040), (0.032, 0.042), (0.028, 0.038)], "IVORY_LIGHT", segs=12)
        L.block("shoulder_blue_" + tag, (0.000, sy * 0.225, 1.440),
                (0.125, 0.065, 0.032), "BLUE_ROYAL", bevel=0.010)
        L.pouch("jacket_pocket_" + tag, (0.135, sy * 0.105, 1.285),
                (0.036, 0.090, 0.095), "CRIMSON_DARK", "CRIMSON_BRIGHT", "GOLD_BRASS")
        L.hose("trouser_stripe_" + tag,
               [(0.030, sy * 0.195, 0.910), (0.035, sy * 0.195, 0.720),
                (0.045, sy * 0.190, 0.510), (0.040, sy * 0.185, 0.310)],
               0.010, "HAZARD_YELLOW")
        L.block("boot_stripe_" + tag, (0.045, sy * 0.190, 0.275),
                (0.100, 0.025, 0.022), "HAZARD_YELLOW", bevel=0.004)
        L.block("cuff_blue_" + tag, (0.155 if tag == "L" else 0.050,
                                     sy * 0.285, 1.000 if tag == "L" else 0.945),
                (0.075, 0.075, 0.042), "BLUE_ROYAL", bevel=0.008)
    L.block("jacket_placket", (0.142, 0, 1.310), (0.022, 0.045, 0.250),
            "CRIMSON_DARK", bevel=0.006)
    for z in (1.405, 1.345, 1.285, 1.225):
        L.shell("jacket_button", (0.155, 0, z), 0.011, "GOLD_BRASS", segments=8, rings=4)

    L.belt(z=1.070, material="LEATHER_DARK", buckle="GOLD_BRASS")
    L.pouch("hip_pouch_r", (0.075, -0.185, 1.020), (0.075, 0.082, 0.115),
            "LEATHER_BROWN", "LEATHER_DARK", "GOLD_BRASS")
    L.block("hip_toolbox", (-0.175, -0.160, 0.990), (0.110, 0.145, 0.105),
            "CRIMSON_DARK", bevel=0.014)
    L.block("hip_toolbox_lid", (-0.175, -0.160, 1.045), (0.116, 0.150, 0.022),
            "STEEL_LIGHT", bevel=0.006)
    L.backpack(body="CRIMSON_DARK", flap="CRIMSON_BRIGHT", accent="GOLD_BRASS",
               width=0.285, height=0.360, depth=0.155, x=-0.215, z=1.280,
               bedroll=True, seed=1230)
    L.cylinder("backpack_canister", (-0.215, 0.175, 1.245), 0.048, 0.230,
               "HAZARD_YELLOW", axis="Z", vertices=14, bevel=0.008)
    L.cylinder("backpack_canister_cap", (-0.215, 0.175, 1.365), 0.030, 0.028,
               "STEEL_DARK", axis="Z", vertices=12, bevel=0.004)
    L.wrench("wrench", (0.180, 0.290, 0.985), (0.5, 0.1, 0.85))


# ----------------------------------------------------------------------------
# SHK - Shock Trooper: silver helmet, red cuirass, tesla gauntlet, grey greaves
# ----------------------------------------------------------------------------
def build_shk():
    L.build_torso(skin="SKIN_PALE", shirt="CRIMSON_BRIGHT", pants="OLIVE_DARK",
                  chest_w=0.215, seed=1300)
    L.build_legs(pants="OLIVE_DARK", boot="SILVER", sole="RUBBER_DARK",
                 cuff="BLUE_STEEL", knee_mat="BLUE_STEEL", seed=1310)
    L.build_head(skin="SKIN_PALE", hair=None, hair_style="bald")

    pose = {
        "R": {"elbow": (0.045, -0.265, 1.190), "wrist": (0.340, -0.180, 1.260)},
        "L": {"elbow": (0.010, 0.265, 1.130), "wrist": (0.075, 0.285, 0.940)},
    }
    L.build_arms(sleeve="OLIVE_DARK", glove="CRIMSON_DARK", hand="LEATHER_DARK",
                 pose=pose, seed=1320)

    # silver helmet with red band and dark visor
    L.helmet_dome("helmet_dome", material="SILVER", rim="STEEL_DARK",
                  z=1.755, radius=0.126, visor=True, chinstrap="RUBBER_DARK",
                  insignia="CRIMSON_BRIGHT")
    L.band("helmet_red_band", 1.792, 0.123, 0.123, 0.034, "CRIMSON_BRIGHT",
           segs=28, thickness=0.008)
    L.goggles(material="STEEL_DARK", lens="CYAN_GLOW", z=1.705)

    # bulky red armoured cuirass
    L.sweep("chest_cuirass",
            [(0.010, 0, 1.225), (0.014, 0, 1.295), (0.012, 0, 1.365),
             (0.006, 0, 1.420), (-0.004, 0, 1.455)],
            [(0.140, 0.218), (0.154, 0.232), (0.158, 0.238),
             (0.145, 0.225), (0.105, 0.160)],
            "CRIMSON_BRIGHT", segs=24, wear=0.004, seed=1330)
    L.band("cuirass_rim", 1.225, 0.142, 0.220, 0.036, "BLUE_STEEL", segs=26, thickness=0.010)
    L.shell("cuirass_core", (0.162, 0, 1.335), 0.032, "CYAN_GLOW",
            scale=(0.4, 1.0, 1.0), segments=12, rings=6)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.shoulder_pad(tag, material="OLIVE_DARK", rim="BLUE_STEEL", size=1.05)
        L.knee_pad(tag, material="SILVER", rim="STEEL_DARK")
        L.sweep("shin_greave_" + tag,
                [(0.055, sy * 0.118, 0.450), (0.055, sy * 0.118, 0.320),
                 (0.045, sy * 0.118, 0.200)],
                [(0.080, 0.078), (0.078, 0.078), (0.068, 0.070)],
                "SILVER", segs=16, wear=0.003, seed=1340)
        L.block("greave_rib_" + tag, (0.125, sy * 0.118, 0.320),
                (0.022, 0.110, 0.220), "BLUE_STEEL", bevel=0.008)
        L.block("forearm_bracer_" + tag,
                (0.180 if tag == "R" else 0.048, sy * 0.275, 1.135 if tag == "R" else 1.035),
                (0.105, 0.108, 0.110), "BLUE_STEEL", bevel=0.018,
                rot=(0, D(-35 if tag == "R" else 0), 0))

    L.belt(z=1.075, material="BLUE_STEEL", buckle="STEEL_LIGHT")
    L.backpack(body="STEEL_DARK", flap="BLUE_STEEL", accent="CRIMSON_BRIGHT",
               width=0.240, height=0.260, depth=0.130, antenna=True, seed=1350)

    # Tesla coil gauntlet on right hand
    L.cylinder("hand_r_tesla_cuff", (0.330, -0.180, 1.255), 0.060, 0.085,
               "CRIMSON_DARK", axis="X", vertices=16, bevel=0.008)
    for k in range(3):
        L.cylinder("hand_r_tesla_coil_%d" % k, (0.375 + k * 0.035, -0.180, 1.260),
                   0.054 - k * 0.004, 0.016, "GOLD_BRASS", axis="X", vertices=14, bevel=0.003)
    L.shell("hand_r_tesla_orb", (0.490, -0.180, 1.265), 0.042, "CYAN_GLOW",
            segments=14, rings=8)
    L.hose("hand_r_tesla_arc",
           [(0.490, -0.180, 1.265), (0.545, -0.150, 1.290), (0.590, -0.170, 1.245)],
           0.007, "CYAN_LIGHT")


# ----------------------------------------------------------------------------
# SNIPE - British Sniper: blue beret, tan uniform, blue armband, scoped rifle
# ----------------------------------------------------------------------------
def build_snipe():
    L.build_torso(skin="SKIN_PALE", shirt="DESERT_TAN", pants="KHAKI_TAN",
                  chest_w=0.200, seed=1400)
    L.build_legs(pants="KHAKI_TAN", boot="BOOT_LEATHER", sole="RUBBER_DARK",
                 cuff="LEATHER_BROWN", knee_mat="KHAKI_TAN", seed=1410)
    L.build_head(skin="SKIN_PALE", hair="HAIR_BROWN", hair_style="short")

    pose = {
        "R": {"elbow": (0.020, -0.270, 1.140), "wrist": (0.250, -0.150, 1.095)},
        "L": {"elbow": (0.085, 0.255, 1.145), "wrist": (0.460, 0.055, 1.080)},
    }
    L.build_arms(sleeve="DESERT_TAN", glove="LEATHER_BROWN", hand="SKIN_PALE",
                 pose=pose, seed=1420)

    # blue beret, tilted with badge
    L.uv_lathe("cap_beret",
               [(0.000, 0.000), (0.095, 0.000), (0.128, 0.013),
                (0.132, 0.035), (0.100, 0.060), (0.030, 0.075), (0.000, 0.077)],
               "BLUE_ROYAL", segments=26, loc=(0.010, 0, 1.752), rot=(0, D(-8), D(8)))
    L.shell("cap_badge", (0.120, -0.032, 1.785), 0.020, "GOLD_BRASS",
            scale=(0.35, 1.0, 1.0), segments=10, rings=6)

    # yellow/tan chest sash + blue armband + webbing
    L.sweep("chest_yoke",
            [(0.135, -0.140, 1.395), (0.155, 0, 1.400), (0.135, 0.140, 1.395)],
            [(0.018, 0.032), (0.020, 0.034), (0.018, 0.032)], "SAND", segs=12)
    L.block("armband_l", (0.035, 0.275, 1.260), (0.105, 0.105, 0.070),
            "BLUE_ROYAL", bevel=0.016, rot=(0, D(-12), 0))
    L.collar_ring(z=1.470, rx=0.082, ry=0.094, height=0.050, material="KHAKI_TAN")
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.pouch("chest_pouch_" + tag, (0.128, sy * 0.105, 1.295),
                (0.048, 0.085, 0.090), "KHAKI_TAN", "DESERT_TAN", "STEEL_LIGHT")
        L.pouch("hip_pouch_" + tag, (0.075, sy * 0.185, 1.015),
                (0.070, 0.082, 0.110), "OLIVE_DRAB", "DESERT_TAN")
        L.hose("camo_stripe_" + tag,
               [(0.060, sy * 0.175, 0.860), (0.065, sy * 0.185, 0.680),
                (0.065, sy * 0.175, 0.540)], 0.010, "LEATHER_BROWN")
    L.belt(z=1.068, material="LEATHER_BROWN", buckle="GOLD_BRASS")
    L.block("hip_holster", (0.015, -0.205, 0.945), (0.075, 0.062, 0.165),
            "LEATHER_BROWN", bevel=0.014, rot=(0, D(8), 0))
    L.block("hip_holster_flap", (0.028, -0.205, 1.015), (0.080, 0.068, 0.040),
            "LEATHER_DARK", bevel=0.008)
    L.backpack(body="OLIVE_DRAB", flap="KHAKI_TAN", accent="DESERT_TAN",
               width=0.240, height=0.270, depth=0.120, bedroll=True, seed=1430)

    # Lee-Enfield style scoped sniper rifle
    g = L.rifle(origin=(-0.130, -0.220, 1.030), direction=(1.0, 0.235, 0.045),
                body="GUNMETAL", stock="WOOD", mag="STEEL_DARK", scope=True,
                length=1.22, prefix="rifle_snipe")
    g.box("rifle_snipe_cheek", 0.120, 0, 0.055, (0.170, 0.056, 0.030), "LEATHER_BROWN", bevel=0.008)
    g.cyl("rifle_snipe_silencer", 1.240, 0, 0.014, 0.022, 0.180, "STEEL_DARK", vertices=14, bevel=0.004)


BUILDERS = [
    ("ptroop", build_ptroop),
    ("sengineer", build_sengineer),
    ("shk", build_shk),
    ("snipe", build_snipe),
]


def main():
    only = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if extra:
            only = {a.lower() for a in extra}
    for aid, fn in BUILDERS:
        if only and aid not in only:
            continue
        L.finish_one(aid, fn)
    print("E5A_ALL_DONE")


if __name__ == "__main__":
    main()
