"""Build 4 P2 infantry (PENTGEN, SLAV, SSRV, VLADIMIR) static standing models.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p2_inf_batch.py
Optional filter:
  ... p2_inf_batch.py -- pentgen slav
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
OUT_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p2_3d"))

pc.PALETTE.update({
    "SKIN_TAN": (182, 140, 92),
    "SUIT_BLACK": (32, 34, 42),
    "SUIT_CHARCOAL": (48, 50, 58),
    "SHIRT_WHITE": (222, 220, 212),
    "TIE_BLUE": (42, 54, 118),
    "PURPLE": (98, 56, 146),
    "PURPLE_DARK": (66, 36, 100),
    "HAIR_RED": (196, 36, 30),
    "JACKET_BROWN": (142, 98, 62),
    "JACKET_TAN": (170, 128, 82),
    "KHAKI_LIGHT": (182, 164, 112),
    "BOOT_BLACK": (18, 19, 22),
})
pc.ROUGHNESS.update({
    "SKIN_TAN": 0.72,
    "SUIT_BLACK": 0.70,
    "SUIT_CHARCOAL": 0.74,
    "SHIRT_WHITE": 0.68,
    "TIE_BLUE": 0.55,
    "PURPLE": 0.66,
    "PURPLE_DARK": 0.70,
    "HAIR_RED": 0.60,
    "JACKET_BROWN": 0.76,
    "JACKET_TAN": 0.72,
    "KHAKI_LIGHT": 0.80,
    "BOOT_BLACK": 0.62,
})
pc.METALLIC.update({"TIE_BLUE": 0.08})

SH_R, SH_L = pa.SH_R, pa.SH_L
box = pa.box
ball = pa.ball
rod = pa.rod


def stats(asset_id):
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    print(
        f"P2_STATS {asset_id} objects={len(meshes)} tris={tris} "
        f"size=({hi.x - lo.x:.3f},{hi.y - lo.y:.3f},{hi.z - lo.z:.3f}) "
        f"z=[{lo.z:.3f},{hi.z:.3f}]"
    )


def finish(asset_id):
    stats(asset_id)
    out_dir = pc.finish_asset(asset_id, out_root=OUT_ROOT)
    bak = os.path.join(out_dir, asset_id + ".blend1")
    if os.path.exists(bak):
        os.remove(bak)


def star_front(name, center, radius, mat, thickness=0.014, points=5):
    pc.add_star(name, center, radius, thickness, mat, points=points, rot=(0.0, 0.0, D(90.0)))


def arm_down(tag, sleeve, cuff=None, hand="SKIN", wrist=None, elbow=None, band=None, band_mat=""):
    sh = SH_R if tag == "R" else SH_L
    sy = -1.0 if tag == "R" else 1.0
    el = Vector(elbow) if elbow else Vector((0.010, sy * 0.250, 1.135))
    wr = Vector(wrist) if wrist else Vector((0.040, sy * 0.255, 0.925))
    return pa.build_arm(tag, sh, el, wr, sleeve, hand_mat=hand, cuff=cuff, band=band,
                        band_t=0.46, band_r=0.080 if band else 0.077)


def small_pistol(tag, hand, mat="GUNMETAL", grip="RUBBER"):
    hx, hy, hz = hand
    box("pistol_grip_" + tag, (hx - 0.010, hy, hz - 0.055), (0.036, 0.028, 0.075), grip, 0.008)
    box("pistol_slide_" + tag, (hx + 0.008, hy, hz - 0.125), (0.038, 0.030, 0.140), mat, 0.006)
    box("pistol_muzzle_" + tag, (hx + 0.010, hy, hz - 0.200), (0.026, 0.026, 0.030), grip, 0.005)


# ----------------------------------------------------------------------------
# PENTGEN - Soviet general: olive tunic, red collar tabs/epaulettes, peaked cap
# ----------------------------------------------------------------------------
def asset_pentgen():
    pc.reset_scene()
    shirt, pants = "OLIVE", "OLIVE_DARK"
    pa.build_legs(pants, boot="BLACK", sole="BLACK", cuff="BLACK", knee=pants)
    pa.build_torso(shirt, pants, shoulder_mat="OLIVE_DARK", chest_w=0.425)
    pa.build_belt("BLACK", "GOLD", z=1.072)

    box("tunic_placket", (0.132, 0.0, 1.300), (0.022, 0.042, 0.310), "OLIVE_DARK", 0.006)
    for z in (1.420, 1.340, 1.260, 1.180):
        ball("tunic_button", (0.146, 0.0, z), 0.015, "GOLD", segments=8, rings=4)
    for sy in (-1, 1):
        box("chest_pocket", (0.134, sy * 0.098, 1.305), (0.026, 0.110, 0.105), "OLIVE_DARK", 0.012)
        box("chest_pocket_flap", (0.148, sy * 0.098, 1.352), (0.022, 0.116, 0.030), "OLIVE", 0.008)
    box("tunic_hem", (0.0, 0.0, 1.010), (0.268, 0.362, 0.085), "OLIVE", 0.030)

    for sy in (-1, 1):
        box("collar_tab", (0.088, sy * 0.075, 1.452), (0.060, 0.060, 0.052), "CRIMSON", 0.010,
            rot=(0.0, 0.0, D(sy * 16.0)))
        box("collar_tab_pip", (0.120, sy * 0.072, 1.452), (0.012, 0.022, 0.022), "GOLD", 0.004)
        box("epaulette", (0.0, sy * 0.218, 1.472), (0.160, 0.092, 0.030), "CRIMSON", 0.012)
        box("epaulette_bar", (0.0, sy * 0.218, 1.490), (0.105, 0.052, 0.016), "GOLD", 0.005)
        box("epaulette_star_big", (0.0, sy * 0.218, 1.501), (0.034, 0.034, 0.010), "GOLD", 0.003)
        for dx in (-0.052, 0.052):
            box("epaulette_star", (dx, sy * 0.218, 1.501), (0.022, 0.022, 0.010), "GOLD", 0.003)

    box("holster", (0.010, -0.200, 0.920), (0.075, 0.058, 0.160), "BLACK", 0.018, rot=(0.0, D(6.0), 0.0))
    box("holster_grip", (0.018, -0.200, 1.010), (0.040, 0.040, 0.070), "WOOD", 0.010)

    pa.build_head("SKIN", chinstrap=None)
    ball("hair_back", (-0.052, 0.0, 1.692), 0.098, "WOOD", scale=(0.74, 1.02, 0.98), segments=14, rings=7)
    for sy in (-1, 1):
        box("sideburn", (0.035, sy * 0.094, 1.672), (0.045, 0.016, 0.070), "WOOD", 0.004)

    pc.add_cyl("cap_band", (-0.006, 0.0, 1.768), 0.134, 0.078, "CRIMSON", vertices=24, bevel=0.008)
    pc.add_cyl("cap_crown", (-0.012, 0.0, 1.826), 0.158, 0.072, "OLIVE", vertices=24, bevel=0.016)
    pc.add_cyl("cap_top", (-0.012, 0.0, 1.862), 0.174, 0.030, "OLIVE", vertices=24, bevel=0.012)
    box("cap_visor", (0.146, 0.0, 1.744), (0.140, 0.232, 0.026), "BLACK", 0.012, rot=(0.0, D(11.0), 0.0))
    box("cap_visor_trim", (0.208, 0.0, 1.733), (0.026, 0.228, 0.020), "GOLD", 0.006, rot=(0.0, D(11.0), 0.0))
    pc.add_torus("cap_cord", (-0.006, 0.0, 1.792), 0.136, 0.012, "GOLD", rot=(0.0, D(4.0), 0.0),
                 major_segments=24, minor_segments=6)
    star_front("cap_badge", (0.140, 0.0, 1.810), 0.036, "GOLD", thickness=0.018)
    box("cap_badge_back", (0.126, 0.0, 1.810), (0.026, 0.070, 0.070), "CRIMSON", 0.010)

    arm_down("R", shirt, cuff="OLIVE_DARK")
    arm_down("L", shirt, cuff="OLIVE_DARK")
    finish("pentgen")


# ----------------------------------------------------------------------------
# SLAV - Yuri slave worker: bare tan torso, purple trousers, shovel
# ----------------------------------------------------------------------------
def asset_slav():
    pc.reset_scene()
    pants, skin = "PURPLE", "SKIN_TAN"
    pa.build_legs(pants, boot="BLACK", sole="RUBBER", cuff="BOOT_BLACK", knee="PURPLE_DARK")
    pa.build_torso(skin, pants, shoulder_mat=skin, chest_w=0.410)

    for sy in (-1, 1):
        ball("pec", (0.128, sy * 0.090, 1.355), 0.070, skin, scale=(0.55, 1.05, 0.85), segments=12, rings=6)
        box("rib", (0.118, sy * 0.085, 1.230), (0.022, 0.105, 0.135), "SKIN", 0.010)
    box("abs", (0.116, 0.0, 1.190), (0.028, 0.115, 0.165), skin, 0.014)
    box("sternum", (0.132, 0.0, 1.300), (0.016, 0.026, 0.190), "SKIN", 0.006)

    pa.build_belt("WOOD", "STEEL_DARK", z=1.062)
    box("loincloth", (0.126, 0.115, 0.965), (0.030, 0.105, 0.165), "PURPLE_DARK", 0.012, rot=(D(8.0), 0.0, 0.0))
    box("rag_hip", (-0.010, -0.190, 0.930), (0.150, 0.045, 0.170), "PURPLE_DARK", 0.014, rot=(D(-8.0), 0.0, 0.0))

    pa.build_head(skin, chinstrap=None)
    ball("hair_top", (0.010, 0.0, 1.732), 0.104, "BOOT_BLACK", scale=(1.04, 1.00, 0.62), segments=16, rings=8)
    ball("hair_back", (-0.050, 0.0, 1.682), 0.094, "BOOT_BLACK", scale=(0.72, 0.98, 0.95), segments=14, rings=7)
    for sy in (-1, 1):
        box("hair_side", (0.030, sy * 0.092, 1.700), (0.070, 0.024, 0.085), "BOOT_BLACK", 0.008)
    box("beard", (0.090, 0.0, 1.578), (0.050, 0.120, 0.050), "BOOT_BLACK", 0.014)

    arm_down("L", skin, cuff="BOOT_BLACK", hand="SKIN_TAN")
    wr_r = Vector((0.088, -0.312, 0.965))
    pa.build_arm("R", SH_R, (0.018, -0.268, 1.135), wr_r, skin, hand_mat="SKIN_TAN", cuff="BOOT_BLACK")
    pc.add_torus("wrist_shackle_R", wr_r + Vector((0.0, 0.0, 0.040)), 0.050, 0.014, "STEEL_DARK",
                 major_segments=14, minor_segments=6)

    rod("shovel_shaft", (0.100, -0.312, 0.215), (0.062, -0.322, 1.440), 0.020, "WOOD", vertices=10)
    rod("shovel_grip", (0.062, -0.390, 1.405), (0.062, -0.282, 1.405), 0.017, "WOOD", vertices=10)
    for dy in (-0.370, -0.300):
        rod("shovel_collar", (0.062, dy, 1.405), (0.062, dy, 1.445), 0.024, "WOOD", vertices=10)
    box("shovel_blade", (0.104, -0.311, 0.134), (0.200, 0.030, 0.250), "STEEL", 0.012, rot=(0.0, D(-4.0), 0.0))
    box("shovel_blade_tip", (0.112, -0.311, 0.034), (0.150, 0.026, 0.050), "STEEL_DARK", 0.008)
    box("shovel_blade_rib", (0.100, -0.295, 0.150), (0.032, 0.016, 0.210), "STEEL_DARK", 0.004)
    finish("slav")


# ----------------------------------------------------------------------------
# SSRV - Secret Service: black suit, white shirt, blue tie, sunglasses, pistol
# ----------------------------------------------------------------------------
def asset_ssrv():
    pc.reset_scene()
    suit, pants = "SUIT_BLACK", "SUIT_CHARCOAL"
    pa.build_legs(pants, boot="BLACK", sole="BLACK", cuff=pants, knee=pants)
    pa.build_torso(suit, pants, shoulder_mat=suit, chest_w=0.410)
    pa.build_belt("BLACK", "STEEL_LIGHT", z=1.072)

    box("shirt_front", (0.132, 0.0, 1.362), (0.020, 0.112, 0.175), "SHIRT_WHITE", 0.008)
    for sy in (-1, 1):
        box("shirt_collar", (0.124, sy * 0.052, 1.445), (0.050, 0.062, 0.036), "SHIRT_WHITE", 0.010,
            rot=(0.0, D(-16.0), D(sy * 14.0)))
        box("lapel", (0.140, sy * 0.086, 1.360), (0.028, 0.080, 0.205), suit, 0.012,
            rot=(D(sy * 14.0), 0.0, 0.0))
        box("lapel_notch", (0.148, sy * 0.118, 1.410), (0.022, 0.050, 0.060), "SUIT_CHARCOAL", 0.008,
            rot=(D(sy * 14.0), 0.0, 0.0))
        box("jacket_pocket_flap", (0.134, sy * 0.125, 1.145), (0.024, 0.110, 0.034), "SUIT_CHARCOAL", 0.008)
    box("tie_knot", (0.148, 0.0, 1.425), (0.024, 0.048, 0.046), "TIE_BLUE", 0.008)
    box("tie_blade", (0.146, 0.0, 1.330), (0.020, 0.052, 0.175), "TIE_BLUE", 0.007)
    box("tie_tip", (0.146, 0.0, 1.240), (0.020, 0.034, 0.040), "TIE_BLUE", 0.006)
    for z in (1.230, 1.160):
        ball("jacket_button", (0.148, 0.0, z), 0.013, "SUIT_CHARCOAL", segments=8, rings=4)
    box("pocket_square", (0.142, -0.112, 1.392), (0.016, 0.056, 0.028), "SHIRT_WHITE", 0.006)

    pa.build_head("SKIN", chinstrap=None)
    ball("hair_top", (0.012, 0.0, 1.734), 0.105, "BLACK", scale=(1.02, 1.00, 0.64), segments=16, rings=8)
    ball("hair_back", (-0.046, 0.0, 1.686), 0.096, "BLACK", scale=(0.76, 0.98, 0.98), segments=14, rings=7)
    for sy in (-1, 1):
        box("sideburn", (0.036, sy * 0.094, 1.678), (0.040, 0.016, 0.080), "BLACK", 0.004)

    box("sunglasses_frame", (0.122, 0.0, 1.674), (0.028, 0.162, 0.050), "BLACK", 0.010)
    for sy in (-1, 1):
        box("lens", (0.138, sy * 0.046, 1.674), (0.012, 0.062, 0.032), "GLASS", 0.005)
    box("glasses_bridge", (0.139, 0.0, 1.684), (0.010, 0.024, 0.012), "STEEL_DARK", 0.003)
    ball("earpiece", (0.034, 0.101, 1.650), 0.021, "BLACK", scale=(0.60, 0.55, 1.05), segments=10, rings=5)
    rod("earpiece_wire", (0.030, 0.103, 1.628), (0.000, 0.105, 1.470), 0.005, "BLACK", vertices=6)

    arm_down("R", suit, cuff="SHIRT_WHITE", wrist=(0.048, -0.252, 0.945))
    hand = arm_down("L", suit, cuff="SHIRT_WHITE")
    small_pistol("R", (0.050, -0.255, 0.905), mat="GUNMETAL", grip="RUBBER")
    finish("ssrv")


# ----------------------------------------------------------------------------
# VLADIMIR - civilian: red hair, brown plaid jacket, khaki trousers, tall boots
# ----------------------------------------------------------------------------
def asset_vladimir():
    pc.reset_scene()
    jacket, pants = "JACKET_BROWN", "KHAKI_LIGHT"
    pa.build_legs(pants, boot="BOOT_BLACK", sole="BLACK", cuff="BOOT_BLACK", knee=pants)
    for tag, sy, fx in (("L", 1.0, 0.055), ("R", -1.0, -0.045)):
        box("boot_shaft_" + tag, (fx, sy * 0.118, 0.278), (0.158, 0.158, 0.235), "BOOT_BLACK", 0.032)
        box("boot_shaft_top_" + tag, (fx, sy * 0.118, 0.385), (0.172, 0.170, 0.042), "BOOT_BLACK", 0.018)

    pa.build_torso(jacket, pants, shoulder_mat="JACKET_TAN", chest_w=0.425)
    pa.build_belt("WOOD", "STEEL_DARK", z=1.070)

    box("jacket_front", (0.132, 0.0, 1.295), (0.024, 0.040, 0.290), "JACKET_TAN", 0.008)
    for z in (1.405, 1.330, 1.255, 1.185):
        ball("jacket_button", (0.148, 0.0, z), 0.014, "WOOD", segments=8, rings=4)
    for sy in (-1, 1):
        box("lapel", (0.136, sy * 0.078, 1.380), (0.030, 0.080, 0.165), "JACKET_TAN", 0.012,
            rot=(D(sy * 16.0), 0.0, 0.0))
        box("collar", (0.092, sy * 0.085, 1.448), (0.070, 0.072, 0.052), "CRIMSON", 0.012,
            rot=(0.0, 0.0, D(sy * 14.0)))
        box("shoulder_patch", (0.0, sy * 0.232, 1.452), (0.125, 0.092, 0.042), "CRIMSON", 0.014)
        box("shoulder_check", (0.0, sy * 0.232, 1.478), (0.062, 0.050, 0.016), "BLACK", 0.006)
        box("plaid_patch_a", (0.128, sy * 0.108, 1.345), (0.030, 0.095, 0.075), "CRIMSON_DARK", 0.012)
        box("plaid_patch_b", (0.128, sy * 0.100, 1.235), (0.030, 0.110, 0.075), "BLACK", 0.012)
        box("jacket_pocket", (0.132, sy * 0.130, 1.160), (0.026, 0.095, 0.060), "JACKET_TAN", 0.010)
    box("plaid_chest", (0.130, 0.040, 1.390), (0.028, 0.060, 0.060), "JACKET_TAN", 0.010)
    box("tunic_hem", (0.0, 0.0, 1.012), (0.264, 0.372, 0.085), jacket, 0.030)

    pa.build_head("SKIN", chinstrap=None)
    ball("hair_top", (0.010, 0.0, 1.736), 0.108, "HAIR_RED", scale=(1.06, 1.02, 0.68), segments=16, rings=8)
    ball("hair_back", (-0.048, 0.0, 1.686), 0.098, "HAIR_RED", scale=(0.76, 1.00, 1.00), segments=14, rings=7)
    ball("hair_tuft", (0.092, 0.0, 1.782), 0.050, "HAIR_RED", scale=(1.15, 1.30, 0.60), segments=12, rings=6)
    for sy in (-1, 1):
        box("sideburn", (0.040, sy * 0.094, 1.678), (0.040, 0.018, 0.075), "HAIR_RED", 0.005)
        box("brow_red", (0.117, sy * 0.038, 1.693), (0.014, 0.038, 0.012), "HAIR_RED", 0.0)

    hand = arm_down("R", jacket, cuff="JACKET_TAN", wrist=(0.048, -0.252, 0.945))
    arm_down("L", jacket, cuff="JACKET_TAN")
    small_pistol("R", (0.050, -0.255, 0.905), mat="STEEL_DARK", grip="WOOD")
    finish("vladimir")


ASSETS = [
    ("pentgen", asset_pentgen),
    ("slav", asset_slav),
    ("ssrv", asset_ssrv),
    ("vladimir", asset_vladimir),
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
    print("ALL_P2_INF_BATCH_DONE")


if __name__ == "__main__":
    main()
