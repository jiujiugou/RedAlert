"""Realistic P1 infantry batch E5b: SPY, TANY, TERROR, VIRUS.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_real_inf_e5b.py
Optional filter: ... p1_real_inf_e5b.py -- spy tany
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
# SPY - Allied Spy: charcoal suit, fedora, sunglasses, extended pistol
# ----------------------------------------------------------------------------
def build_spy():
    L.build_torso(skin="SKIN_PALE", shirt="CHARCOAL", pants="CHARCOAL",
                  chest_w=0.198, seed=2100)
    L.build_legs(pants="CHARCOAL", boot="BLACK", sole="RUBBER_DARK",
                 cuff="CHARCOAL", knee_mat="CHARCOAL", seed=2110)
    L.build_head(skin="SKIN_PALE", hair="HAIR_BLACK", hair_style="short")

    pose = {
        "R": {"elbow": (0.160, -0.255, 1.235), "wrist": (0.430, -0.120, 1.280)},
        "L": {"elbow": (-0.020, 0.270, 1.130), "wrist": (0.030, 0.280, 0.920)},
    }
    L.build_arms(sleeve="CHARCOAL", glove="LEATHER_DARK", hand="SKIN_PALE",
                 pose=pose, seed=2120)

    # dark fedora with olive band
    L.cap_peaked(material="CHARCOAL", band_mat="OLIVE_DARK", crown_mat="CHARCOAL",
                 z=1.778, brim=0.125, badge=None)
    # sunglasses (head bone via "face" keyword)
    L.block("face_glasses_frame", (0.116, 0, 1.674), (0.028, 0.168, 0.048),
            "BLACK", bevel=0.008)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.block("face_lens_" + tag, (0.132, sy * 0.045, 1.674), (0.012, 0.062, 0.032),
                "GLASS_DARK", bevel=0.004)
    L.block("face_bridge", (0.132, 0, 1.682), (0.010, 0.022, 0.010), "STEEL_DARK", bevel=0.002)

    # white shirt V, grey tie, peaked lapels, brass buttons
    L.block("shirt_front", (0.140, 0, 1.375), (0.020, 0.105, 0.175), "WOOL_LIGHT", bevel=0.006)
    L.block("tie_knot", (0.152, 0, 1.430), (0.022, 0.042, 0.040), "WOOL_GREY", bevel=0.006)
    L.block("tie_blade", (0.150, 0, 1.345), (0.018, 0.048, 0.150), "WOOL_GREY", bevel=0.005)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.block("lapel_" + tag, (0.138, sy * 0.075, 1.375), (0.026, 0.072, 0.185),
                "CHARCOAL", bevel=0.010, rot=(D(sy * 12), 0, 0))
        L.block("jacket_pocket_" + tag, (0.138, sy * 0.128, 1.155),
                (0.020, 0.095, 0.030), "WOOL_GREY", bevel=0.006)
    L.shell("pocket_square", (0.150, -0.125, 1.395), 0.016, "IVORY_LIGHT",
            scale=(0.4, 1.5, 0.7), segments=8, rings=4)
    for z in (1.250, 1.180):
        L.shell("jacket_button", (0.150, 0, z), 0.010, "STEEL_DARK", segments=8, rings=4)

    L.belt(z=1.068, material="LEATHER_DARK", buckle="GOLD_BRASS")
    L.pouch("hip_pouch_r", (0.060, -0.185, 1.020), (0.065, 0.075, 0.105),
            "CHARCOAL", "LEATHER_DARK", "GOLD_BRASS")
    L.block("hip_holster", (0.020, -0.205, 0.940), (0.070, 0.058, 0.150),
            "LEATHER_DARK", bevel=0.012, rot=(0, D(8), 0))

    L.pistol("rifle_pistol_r", (0.445, -0.115, 1.275), (1, 0, 0),
             slide="STEEL_DARK", grip="LEATHER_DARK")


# ----------------------------------------------------------------------------
# TANY - Allied Commando: brown ponytail, blue vest, tan trousers, dual pistols
# ----------------------------------------------------------------------------
def build_tany():
    L.build_torso(skin="SKIN_PALE", shirt="BLUE_ROYAL", pants="OLIVE_DRAB",
                  chest_w=0.192, waist_w=0.142, seed=2200)
    L.build_legs(pants="OLIVE_DRAB", boot="NAVY", sole="RUBBER_DARK",
                 cuff="NAVY", knee_mat="OLIVE_LIGHT", seed=2210)
    L.build_head(skin="SKIN_PALE", hair="HAIR_BROWN", hair_style="ponytail")

    pose = {
        "R": {"elbow": (0.020, -0.270, 1.135), "wrist": (0.155, -0.285, 0.955)},
        "L": {"elbow": (0.020, 0.270, 1.135), "wrist": (0.155, 0.285, 0.955)},
    }
    L.build_arms(sleeve="SKIN_PALE", glove="SKIN_PALE", hand="SKIN_PALE",
                 pose=pose, seed=2220)

    # blue tactical vest with black harness straps and pouches
    L.sweep("chest_vest",
            [(0.008, 0, 1.235), (0.012, 0, 1.300), (0.012, 0, 1.365), (0.006, 0, 1.420)],
            [(0.130, 0.192), (0.142, 0.202), (0.144, 0.204), (0.126, 0.182)],
            "BLUE_ROYAL", segs=22, wear=0.003, seed=2230)
    L.band("vest_rim", 1.235, 0.132, 0.194, 0.028, "NAVY", segs=24, thickness=0.008)
    L.chest_straps("BLACK", y=0.105, front_x=0.148, back_x=-0.136, z_top=1.430, z_bot=1.080)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.pouch("vest_pouch_" + tag, (0.145, sy * 0.115, 1.295),
                (0.046, 0.072, 0.085), "NAVY", "BLUE_ROYAL", "STEEL_LIGHT")
        L.knee_pad(tag, material="OLIVE_LIGHT", rim="LEATHER_DARK")
        L.block("thigh_pocket_" + tag, (0.085, sy * 0.175, 0.760),
                (0.048, 0.075, 0.115), "OLIVE_DARK", bevel=0.010)
    L.belt(z=1.070, material="LEATHER_DARK", buckle="STEEL_LIGHT")
    L.pouch("hip_pouch_l", (0.065, 0.175, 1.005), (0.065, 0.075, 0.105),
            "OLIVE_DARK", "OLIVE_LIGHT")
    L.block("hip_holster", (0.015, -0.195, 0.940), (0.070, 0.060, 0.155),
            "LEATHER_DARK", bevel=0.012, rot=(0, D(8), 0))
    L.backpack(body="NAVY", flap="BLUE_ROYAL", accent="STEEL_LIGHT",
               width=0.215, height=0.240, depth=0.105, seed=2240)

    L.pistol("rifle_pistol_r", (0.175, -0.285, 0.945), (1, 0, -0.05),
             slide="STEEL_DARK", grip="LEATHER_DARK")
    L.pistol("hand_l_pistol", (0.175, 0.285, 0.945), (1, 0, -0.05),
             slide="STEEL_DARK", grip="LEATHER_DARK")
    L.collar_ring(z=1.468, rx=0.076, ry=0.088, height=0.036, material="NAVY")


# ----------------------------------------------------------------------------
# TERROR - Cuban Terrorist: olive vest, red shoulder pads, tan pants, explosives
# ----------------------------------------------------------------------------
def build_terror():
    L.build_torso(skin="SKIN_TAN", shirt="KHAKI_TAN", pants="KHAKI_TAN",
                  chest_w=0.205, seed=2300)
    L.build_legs(pants="KHAKI_TAN", boot="LEATHER_BROWN", sole="RUBBER_DARK",
                 cuff="LEATHER_DARK", knee_mat="KHAKI_TAN", seed=2310)
    L.build_head(skin="SKIN_TAN", hair="HAIR_BLACK", hair_style="short")

    pose = {
        "R": {"elbow": (0.055, -0.275, 1.180), "wrist": (0.230, -0.220, 1.270)},
        "L": {"elbow": (0.015, 0.265, 1.140), "wrist": (0.095, 0.275, 0.960)},
    }
    L.build_arms(sleeve="SKIN_TAN", glove="SKIN_TAN", hand="SKIN_TAN",
                 pose=pose, seed=2320)

    # black cap + lower face bandana
    L.cap_peaked(material="BLACK", band_mat="CRIMSON_DARK", crown_mat="CHARCOAL",
                 z=1.778, brim=0.085, badge=None)
    L.sweep("face_bandana",
            [(0.105, 0, 1.630), (0.085, 0, 1.585), (0.050, 0, 1.555)],
            [(0.075, 0.084), (0.068, 0.078), (0.045, 0.058)], "OLIVE_DARK", segs=16)

    # olive tactical vest, red shoulder shells, green pockets, yellow badge
    L.sweep("chest_vest",
            [(0.006, 0, 1.225), (0.012, 0, 1.300), (0.010, 0, 1.370),
             (0.004, 0, 1.425)],
            [(0.134, 0.208), (0.145, 0.218), (0.147, 0.218), (0.120, 0.188)],
            "OLIVE_DRAB", segs=22, wear=0.004, seed=2330)
    L.band("vest_rim", 1.225, 0.136, 0.210, 0.030, "LEATHER_DARK", segs=24, thickness=0.008)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.shoulder_pad(tag, material="CRIMSON_BRIGHT", rim="CRIMSON_DARK", size=0.92)
        L.pouch("vest_pouch_" + tag, (0.145, sy * 0.115, 1.300),
                (0.048, 0.078, 0.090), "OLIVE_LIGHT", "OLIVE_FIELD", "STEEL_LIGHT")
        L.pouch("hip_pouch_" + tag, (0.070, sy * 0.185, 1.015),
                (0.070, 0.082, 0.110), "OLIVE_DRAB", "KHAKI_TAN")
        L.block("armband_" + tag, (0.040, sy * 0.270, 1.235),
                (0.085, 0.085, 0.055), "OLIVE_LIGHT", bevel=0.012)
    L.shell("chest_badge", (0.158, 0, 1.390), 0.024, "HAZARD_YELLOW",
            scale=(0.35, 1.0, 1.0), segments=10, rings=6)
    L.belt(z=1.068, material="RED_SCARF", buckle="GOLD_BRASS")
    L.backpack(body="OLIVE_DARK", flap="KHAKI_TAN", accent="CRIMSON_BRIGHT",
               width=0.230, height=0.250, depth=0.115, seed=2340)

    # dynamite bundle and detonator grenade
    for k in range(3):
        L.cylinder("chest_dynamite_%d" % k, (0.165, -0.055 + k * 0.055, 1.190),
                   0.022, 0.155, "CRIMSON_BRIGHT", axis="Z", vertices=12, bevel=0.004)
    L.block("chest_dynamite_wrap", (0.165, 0, 1.190), (0.048, 0.175, 0.036),
            "LEATHER_DARK", bevel=0.006)
    L.shell("grenade_bomb_body", (0.255, -0.215, 1.295), 0.048, "OLIVE_DARK",
            segments=14, rings=8)
    L.cylinder("grenade_bomb_cap", (0.255, -0.215, 1.345), 0.022, 0.030,
               "STEEL_DARK", vertices=12)
    L.hose("grenade_bomb_fuse", [(0.255, -0.215, 1.360), (0.270, -0.195, 1.395),
                                 (0.290, -0.205, 1.420)], 0.005, "HAZARD_YELLOW")


# ----------------------------------------------------------------------------
# VIRUS - Yuri Virus Sniper: tall black hat, purple mantle, long plague rifle
# ----------------------------------------------------------------------------
def build_virus():
    L.build_torso(skin="SKIN_PALE", shirt="PURPLE_DARK", pants="OLIVE_DRAB",
                  chest_w=0.196, seed=2400)
    L.build_legs(pants="OLIVE_DRAB", boot="PURPLE_DARK", sole="BLACK",
                 cuff="PURPLE_ROYAL", knee_mat="PURPLE_DARK", seed=2410)
    L.build_head(skin="SKIN_PALE", hair="HAIR_BLACK", hair_style="short")

    pose = {
        "R": {"elbow": (0.020, -0.270, 1.145), "wrist": (0.235, -0.150, 1.170)},
        "L": {"elbow": (0.115, 0.250, 1.180), "wrist": (0.520, 0.050, 1.225)},
    }
    L.build_arms(sleeve="PURPLE_DARK", glove="LEATHER_DARK", hand="SKIN_PALE",
                 pose=pose, seed=2420)

    # tall black top hat with purple band
    L.uv_lathe("cap_tophat",
               [(0.000, 1.770), (0.102, 1.770), (0.105, 1.790),
                (0.098, 1.880), (0.104, 1.905), (0.092, 1.915), (0.000, 1.917)],
               "BLACK", segments=26)
    L.band("cap_hatband", 1.795, 0.105, 0.105, 0.036, "PURPLE_ROYAL", segs=26, thickness=0.006)
    L.shell("cap_badge", (0.108, 0, 1.798), 0.016, "SILVER",
            scale=(0.35, 1.0, 1.0), segments=8, rings=4)
    L.goggles(material="PURPLE_DARK", lens="CYAN_GLOW", z=1.705)

    # purple mantle / shoulder cape + high collar
    L.sweep("chest_mantle",
            [(0.010, 0, 1.345), (0.002, 0, 1.415), (-0.006, 0, 1.470)],
            [(0.140, 0.230), (0.130, 0.250), (0.095, 0.175)],
            "PURPLE_ROYAL", segs=24, wear=0.003, seed=2430)
    L.collar_ring(z=1.490, rx=0.088, ry=0.102, height=0.075, material="PURPLE_DARK", tilt=D(6))
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.shoulder_pad(tag, material="PURPLE_ROYAL", rim="PURPLE_DARK", size=1.05,
                       rivet_mat="GOLD_BRASS")
        L.sweep("cape_tail_" + tag,
                [(-0.100, sy * 0.165, 1.400), (-0.140, sy * 0.185, 1.240),
                 (-0.155, sy * 0.190, 1.080)],
                [(0.030, 0.075), (0.028, 0.085), (0.020, 0.075)],
                "PURPLE_DARK", segs=12)
    L.belt(z=1.068, material="PURPLE_DARK", buckle="GOLD_BRASS")
    L.pouch("hip_pouch_r", (0.075, -0.185, 1.010), (0.065, 0.078, 0.110),
            "PURPLE_DARK", "PURPLE_ROYAL")
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        L.band("boot_purple_cuff_" + tag, 0.305, 0.075, 0.078, 0.045,
               "PURPLE_ROYAL", segs=18, thickness=0.008, x_off=0.045 if sy > 0 else -0.035)

    # long virus rifle with glowing toxin vial
    g = L.rifle(origin=(-0.200, -0.200, 1.130), direction=(1.0, 0.220, 0.065),
                body="GUNMETAL", stock="PURPLE_DARK", mag="PURPLE_ROYAL",
                scope=True, length=1.30, prefix="rifle_virus")
    g.cyl("rifle_virus_vial", 0.620, 0, 0.045, 0.032, 0.220, "CYAN_GLOW", vertices=14)
    g.cyl("rifle_virus_vial_cap_a", 0.505, 0, 0.045, 0.036, 0.022, "PURPLE_ROYAL", vertices=14)
    g.cyl("rifle_virus_vial_cap_b", 0.735, 0, 0.045, 0.036, 0.022, "PURPLE_ROYAL", vertices=14)
    g.cyl("rifle_virus_silencer", 1.360, 0, 0.014, 0.024, 0.160, "PURPLE_DARK", vertices=14)


BUILDERS = [
    ("spy", build_spy),
    ("tany", build_tany),
    ("terror", build_terror),
    ("virus", build_virus),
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
    print("E5B_ALL_DONE")


if __name__ == "__main__":
    main()
