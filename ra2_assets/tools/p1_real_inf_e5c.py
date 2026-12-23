"""Realistic P1 infantry batch E5c: YENGINEER, YURI, YURIPR.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_real_inf_e5c.py
Optional filter: ... p1_real_inf_e5c.py -- yuri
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
# YENGINEER - Yuri Engineer: purple coat with gold trim, blond hair, purple pack
# ----------------------------------------------------------------------------
def build_yengineer():
    L.build_torso(skin="SKIN_PALE", shirt="PURPLE_ROYAL", pants="KHAKI_TAN",
                  chest_w=0.202, seed=3100)
    L.build_legs(pants="KHAKI_TAN", boot="BLUE_ROYAL", sole="RUBBER_DARK",
                 cuff="BLUE_ROYAL", knee_mat="KHAKI_TAN", seed=3110)
    L.build_head(skin="SKIN_PALE", hair="HAIR_BLOND", hair_style="short")

    pose = {
        "R": {"elbow": (0.010, -0.265, 1.130), "wrist": (0.050, -0.280, 0.925)},
        "L": {"elbow": (0.045, 0.270, 1.140), "wrist": (0.160, 0.285, 0.990)},
    }
    L.build_arms(sleeve="PURPLE_ROYAL", glove="LEATHER_DARK", hand="SKIN_PALE",
                 pose=pose, seed=3120)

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
                (0.036, 0.090, 0.095), "PURPLE_DARK", "PURPLE_ROYAL", "GOLD_BRASS")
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
            "PURPLE_DARK", bevel=0.006)
    L.hose("jacket_gold_trim", [(0.155, 0, 1.435), (0.155, 0, 1.185)],
           0.007, "GOLD_BRASS")
    for z in (1.405, 1.345, 1.285, 1.225):
        L.shell("jacket_button", (0.155, 0, z), 0.011, "GOLD_BRASS", segments=8, rings=4)

    L.belt(z=1.070, material="LEATHER_DARK", buckle="GOLD_BRASS")
    L.pouch("hip_pouch_r", (0.075, -0.185, 1.020), (0.075, 0.082, 0.115),
            "PURPLE_DARK", "PURPLE_ROYAL", "GOLD_BRASS")
    L.block("hip_toolbox", (-0.175, -0.160, 0.990), (0.110, 0.145, 0.105),
            "PURPLE_DARK", bevel=0.014)
    L.block("hip_toolbox_lid", (-0.175, -0.160, 1.045), (0.116, 0.150, 0.022),
            "GOLD_BRASS", bevel=0.006)
    L.backpack(body="PURPLE_DARK", flap="PURPLE_ROYAL", accent="GOLD_BRASS",
               width=0.285, height=0.360, depth=0.155, x=-0.215, z=1.280,
               bedroll=True, seed=3130)
    L.cylinder("backpack_canister", (-0.215, 0.175, 1.245), 0.048, 0.230,
               "PURPLE_ROYAL", axis="Z", vertices=14, bevel=0.008)
    L.cylinder("backpack_canister_cap", (-0.215, 0.175, 1.365), 0.030, 0.028,
               "GOLD_BRASS", axis="Z", vertices=12, bevel=0.004)
    L.cylinder("backpack_psi_cell", (-0.215, -0.175, 1.245), 0.036, 0.180,
               "CYAN_GLOW", axis="Z", vertices=12, bevel=0.006)
    L.wrench("wrench", (0.180, 0.290, 0.985), (0.5, 0.1, 0.85))


# ----------------------------------------------------------------------------
# YURI - Yuri Clone: gold headband, red collar, silver robe, psi projector
# ----------------------------------------------------------------------------
def build_yuri():
    L.build_torso(skin="SKIN_PALE", shirt="WOOL_LIGHT", pants="WOOL_GREY",
                  chest_w=0.198, seed=3200)
    L.build_legs(pants="WOOL_GREY", boot="CHARCOAL", sole="BLACK",
                 cuff="WOOL_LIGHT", knee_mat="WOOL_GREY", seed=3210)
    L.build_head(skin="SKIN_PALE", hair=None, hair_style="bald")

    pose = {
        "R": {"elbow": (0.000, -0.265, 1.135), "wrist": (0.060, -0.280, 0.940)},
        "L": {"elbow": (0.090, 0.265, 1.190), "wrist": (0.380, 0.160, 1.310)},
    }
    L.build_arms(sleeve="WOOL_LIGHT", glove="LEATHER_DARK", hand="SKIN_PALE",
                 pose=pose, seed=3220)

    # gold forehead circlet + grey temple hair
    L.band("cap_headband", 1.735, 0.098, 0.098, 0.024, "GOLD_BRASS", segs=26, thickness=0.006)
    L.shell("cap_headband_gem", (0.100, 0, 1.738), 0.020, "CYAN_GLOW",
            scale=(0.35, 1.0, 1.0), segments=10, rings=6)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.shell("hair_temple_" + tag, (0.005, sy * 0.096, 1.715), 0.032,
                "WOOL_LIGHT", scale=(0.55, 0.45, 1.15), segments=10, rings=6)
    L.goggles(material="PURPLE_DARK", lens="CYAN_GLOW", z=1.700)

    # red collar/scarf + silver chest plates + long robe with red hem
    L.scarf("RED_SCARF", z=1.482, tails=False)
    L.sweep("chest_plate",
            [(0.010, 0, 1.245), (0.016, 0, 1.320), (0.014, 0, 1.390), (0.006, 0, 1.440)],
            [(0.134, 0.200), (0.148, 0.212), (0.146, 0.212), (0.110, 0.165)],
            "SILVER", segs=22, wear=0.003, seed=3230)
    L.band("chest_plate_trim", 1.245, 0.136, 0.202, 0.026, "WOOL_GREY", segs=24, thickness=0.008)
    L.shell("chest_psi_core", (0.160, 0, 1.345), 0.028, "CYAN_GLOW",
            scale=(0.38, 1.0, 1.0), segments=10, rings=6)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.block("chest_plate_band_" + tag, (0.155, sy * 0.105, 1.325),
                (0.022, 0.045, 0.125), "WOOL_GREY", bevel=0.008)
        L.shoulder_pad(tag, material="WOOL_LIGHT", rim="PURPLE_DARK", size=0.98)
        L.block("armband_" + tag, (0.045, sy * 0.275, 1.255),
                (0.088, 0.088, 0.055), "RED_SCARF", bevel=0.010)

    L.coat_skirt(material="WOOL_LIGHT", hem="RED_SCARF",
                 z_top=1.100, z_bot=0.640, width=0.210, flare=1.18)
    L.belt(z=1.075, material="KHAKI_TAN", buckle="GOLD_BRASS")
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.pouch("hip_pouch_" + tag, (0.070, sy * 0.185, 1.015),
                (0.065, 0.075, 0.105), "WOOL_GREY", "WOOL_LIGHT")
    L.backpack(body="WOOL_GREY", flap="WOOL_LIGHT", accent="RED_SCARF",
               width=0.230, height=0.260, depth=0.115, seed=3240)

    # psionic projector on left hand
    L.cylinder("hand_l_psi_body", (0.405, 0.150, 1.315), 0.045, 0.130,
               "PURPLE_DARK", axis="X", vertices=14, bevel=0.008)
    L.shell("hand_l_psi_orb", (0.490, 0.150, 1.315), 0.038, "CYAN_GLOW",
            segments=14, rings=8)
    L.cylinder("hand_l_psi_ring", (0.450, 0.150, 1.315), 0.052, 0.016,
               "GOLD_BRASS", axis="X", vertices=14, bevel=0.003)


# ----------------------------------------------------------------------------
# YURIPR - Yuri Prime: purple/gold psi armour, waist ring, hover platform
# ----------------------------------------------------------------------------
def build_yuripr():
    L.build_torso(skin="SKIN_TAN", shirt="LEATHER_BROWN", pants="CHARCOAL",
                  chest_w=0.210, seed=3300)
    L.build_legs(pants="CHARCOAL", boot="PURPLE_DARK", sole="BLACK",
                 cuff="PURPLE_ROYAL", knee_mat="PURPLE_DARK", seed=3310)
    L.build_head(skin="SKIN_TAN", hair="HAIR_BROWN", hair_style="short")

    pose = {
        "R": {"elbow": (0.000, -0.305, 1.210), "wrist": (0.085, -0.380, 1.115)},
        "L": {"elbow": (0.000, 0.305, 1.210), "wrist": (0.085, 0.380, 1.115)},
    }
    L.build_arms(sleeve="PURPLE_ROYAL", glove="LEATHER_DARK", hand="SKIN_TAN",
                 pose=pose, seed=3320, shoulder_y=0.225)

    # purple helmet with gold crest and dark visor
    L.helmet_dome("helmet_dome", material="PURPLE_ROYAL", rim="GOLD_BRASS",
                  z=1.755, radius=0.128, visor=True, chinstrap="LEATHER_DARK",
                  insignia="GOLD_BRASS")
    L.sweep("helmet_crest",
            [(-0.085, 0, 1.815), (0.010, 0, 1.890), (0.095, 0, 1.830)],
            [(0.014, 0.016), (0.024, 0.016), (0.012, 0.014)], "GOLD_BRASS", segs=10)
    L.goggles(material="PURPLE_DARK", lens="CYAN_GLOW", z=1.702)

    # tan tunic with purple chest cuirass and gold trim
    L.sweep("chest_cuirass",
            [(0.010, 0, 1.225), (0.016, 0, 1.300), (0.014, 0, 1.375), (0.006, 0, 1.440)],
            [(0.140, 0.220), (0.152, 0.235), (0.150, 0.232), (0.115, 0.180)],
            "PURPLE_ROYAL", segs=24, wear=0.003, seed=3330)
    L.band("cuirass_rim", 1.225, 0.142, 0.222, 0.032, "GOLD_BRASS", segs=26, thickness=0.008)
    L.shell("chest_psi_core", (0.162, 0, 1.340), 0.034, "CYAN_GLOW",
            scale=(0.40, 1.0, 1.0), segments=12, rings=6)
    L.collar_ring(z=1.475, rx=0.086, ry=0.100, height=0.072, material="PURPLE_DARK", tilt=D(6))
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.shoulder_pad(tag, material="PURPLE_ROYAL", rim="GOLD_BRASS", size=1.12)
        L.shell("hand_%s_psi_orb" % tag.lower(), (0.120, sy * 0.395, 1.100), 0.045,
                "CYAN_GLOW", segments=14, rings=8)
        L.cylinder("hand_%s_psi_ring" % tag.lower(), (0.100, sy * 0.390, 1.100),
                   0.056, 0.016, "PURPLE_DARK", axis="X", vertices=14, bevel=0.003)

    # iconic wide silver/psionic waist ring and lateral purple emitter arms
    ring_pts = []
    for i in range(25):
        a = i * 2.0 * math.pi / 24.0
        ring_pts.append((math.cos(a) * 0.255, math.sin(a) * 0.295, 1.165))
    L.hose("chest_psi_ring", ring_pts, 0.032, "SILVER", bevel_res=3)
    ring_pts2 = [(p[0], p[1], p[2] + 0.045) for p in ring_pts]
    L.hose("chest_psi_ring_trim", ring_pts2, 0.014, "PURPLE_ROYAL", bevel_res=2)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.sweep("chest_psi_wing_" + tag,
                [(0.000, sy * 0.250, 1.160), (0.000, sy * 0.350, 1.155),
                 (0.000, sy * 0.455, 1.150)],
                [(0.050, 0.040), (0.036, 0.042), (0.022, 0.050)],
                "PURPLE_ROYAL", segs=14)
        L.shell("chest_psi_wing_orb_" + tag, (0.000, sy * 0.470, 1.150), 0.036,
                "CYAN_GLOW", segments=12, rings=6)

    # tapered lower robe + belt + purple hem
    L.coat_skirt(material="CHARCOAL", hem="PURPLE_ROYAL",
                 z_top=1.100, z_bot=0.420, width=0.205, flare=0.92)
    L.belt(z=1.075, material="PURPLE_DARK", buckle="GOLD_BRASS")
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.pouch("hip_pouch_" + tag, (0.070, sy * 0.185, 1.015),
                (0.065, 0.075, 0.105), "PURPLE_DARK", "GOLD_BRASS")
    L.backpack(body="PURPLE_DARK", flap="PURPLE_ROYAL", accent="GOLD_BRASS",
               width=0.240, height=0.280, depth=0.130, seed=3340)

    # hovering psionic disc beneath the feet (parented to pelvis by name)
    L.cylinder("pelvis_hover_disc", (0.000, 0, 0.035), 0.340, 0.055,
               "BLACK", vertices=32, bevel=0.012)
    L.cylinder("pelvis_hover_ring", (0.000, 0, 0.068), 0.285, 0.022,
               "PURPLE_ROYAL", vertices=32, bevel=0.006)
    L.cylinder("pelvis_hover_glow", (0.000, 0, 0.082), 0.215, 0.012,
               "CYAN_GLOW", vertices=28, bevel=0.003)


BUILDERS = [
    ("yengineer", build_yengineer),
    ("yuri", build_yuri),
    ("yuripr", build_yuripr),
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
    print("E5C_ALL_DONE")


if __name__ == "__main__":
    main()
