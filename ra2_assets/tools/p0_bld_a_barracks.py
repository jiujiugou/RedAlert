import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

pc.reset_scene()

# ---------------------------------------------------------------- materials
IVORY = "IVORY"
IVORY_L = "IVORY_LIGHT"
IVORY_D = "IVORY_DARK"
CONC = "CONCRETE"
CONC_L = "CONCRETE_LIGHT"
CONC_D = "CONCRETE_DARK"
GRIME = "GRIME"
STEEL = "STEEL"
STEEL_L = "STEEL_LIGHT"
STEEL_D = "STEEL_DARK"
GUN = "GUNMETAL"
BLACK = "BLACK"
BLUE = "ALLIED_BLUE"
BLUE_L = "ALLIED_BLUE_LIGHT"
BLUE_D = "ALLIED_BLUE_DARK"
GLASS = "GLASS"
CYAN = "CYAN"
KHAKI = "KHAKI"
WOOD = "WOOD"
GOLD = "GOLD"
WHITE = "WHITE"
CRIMSON = "CRIMSON"
RUST = "RUST"

# ---------------------------------------------------------------- foundation
pc.add_box("foundation", (-0.3, 0.0, 0.20), (11.4, 10.0, 0.40), CONC_D, bevel=0.07)
pc.add_box("foundation_top", (-0.3, 0.0, 0.42), (11.2, 9.8, 0.06), CONC, bevel=0.02)

# entrance steps at foundation front edge (x 5.4 -> 6.0)
pc.add_box("step_1", (5.50, 0.0, 0.15), (0.20, 2.9, 0.30), CONC_L, bevel=0.03)
pc.add_box("step_2", (5.70, 0.0, 0.10), (0.20, 3.0, 0.20), CONC_L, bevel=0.03)
pc.add_box("step_3", (5.90, 0.0, 0.05), (0.20, 3.1, 0.10), CONC_L, bevel=0.03)
pc.add_box("step_nosing", (5.42, 0.0, 0.30), (0.06, 2.9, 0.06), STEEL_L, bevel=0.01)

# ---------------------------------------------------------------- main hall
pc.add_box("hall", (-1.8, 0.0, 3.10), (8.0, 8.6, 5.4), IVORY, bevel=0.05)
pc.add_box("hall_plinth", (-1.8, 0.0, 0.55), (8.18, 8.78, 0.30), CONC_L, bevel=0.04)
pc.add_box("hall_cornice", (-1.8, 0.0, 5.72), (8.30, 8.90, 0.22), IVORY_L, bevel=0.04)

# front porch wing
pc.add_box("wing", (2.9, 0.0, 2.40), (1.4, 4.8, 4.0), CONC_L, bevel=0.05)
pc.add_box("wing_plinth", (2.9, 0.0, 0.55), (1.56, 4.96, 0.30), CONC, bevel=0.04)
pc.add_box("wing_cornice", (2.9, 0.0, 4.30), (1.62, 5.02, 0.20), IVORY_L, bevel=0.04)
pc.add_box("wing_roof", (2.9, 0.0, 4.50), (1.8, 5.2, 0.18), CONC, bevel=0.04)
pc.add_box("wing_fascia", (3.84, 0.0, 4.42), (0.12, 5.2, 0.30), BLUE, bevel=0.02)
pc.add_box("wing_fascia_l", (2.9, 2.56, 4.42), (1.8, 0.10, 0.30), BLUE, bevel=0.02)
pc.add_box("wing_fascia_r", (2.9, -2.56, 4.42), (1.8, 0.10, 0.30), BLUE, bevel=0.02)

# blue accent bands on main hall
pc.add_box("band_l", (-1.8, 4.34, 5.38), (8.10, 0.12, 0.42), BLUE, bevel=0.02)
pc.add_box("band_r", (-1.8, -4.34, 5.38), (8.10, 0.12, 0.42), BLUE, bevel=0.02)
pc.add_box("band_f", (2.24, 0.0, 5.38), (0.12, 8.72, 0.42), BLUE, bevel=0.02)
pc.add_box("band_b", (-5.84, 0.0, 5.38), (0.12, 8.72, 0.42), BLUE, bevel=0.02)
pc.add_box("band_f_light", (2.31, 0.0, 5.38), (0.04, 8.72, 0.12), BLUE_L, bevel=0.01)
pc.add_box("band_l_light", (-1.8, 4.41, 5.38), (8.10, 0.04, 0.12), BLUE_L, bevel=0.01)
pc.add_box("band_r_light", (-1.8, -4.41, 5.38), (8.10, 0.04, 0.12), BLUE_L, bevel=0.01)

# corner pilasters (front slivers + back)
for sx, px in ((1, 2.24), (-1, -5.84)):
    for sy in (1, -1):
        pc.add_box("pilaster_%d_%d" % (sx, sy), (px, sy * 4.36, 3.05), (0.30, 0.22, 5.1), IVORY_L, bevel=0.03)
pc.add_box("pilaster_f0", (2.26, 0.0, 5.42), (0.26, 0.55, 0.60), IVORY_L, bevel=0.04)

# ---------------------------------------------------------------- main roof
pc.add_box("roof_slab", (-1.8, 0.0, 5.92), (8.4, 9.2, 0.24), CONC, bevel=0.05)
pc.add_box("roof_trim", (-1.8, 0.0, 6.06), (8.2, 9.0, 0.08), GRIME, bevel=0.02)

# upper tier (roof house) brings total height to ~7.2m
pc.add_box("tier", (-2.8, 0.0, 6.55), (4.2, 5.4, 1.10), IVORY, bevel=0.05)
pc.add_box("tier_plinth", (-2.8, 0.0, 6.14), (4.36, 5.56, 0.20), CONC_L, bevel=0.03)
pc.add_box("tier_band", (-2.8, 0.0, 6.74), (4.28, 5.48, 0.26), BLUE, bevel=0.02)
pc.add_box("tier_cap", (-2.8, 0.0, 7.15), (4.52, 5.72, 0.14), CONC, bevel=0.04)
pc.add_box("tier_cap_trim", (-2.8, 0.0, 7.24), (4.30, 5.50, 0.06), STEEL_L, bevel=0.02)

# tier front windows
for i, wy in enumerate((-1.4, 1.4)):
    pc.add_box("tier_win_frame_%d" % i, (-0.67, wy, 6.55), (0.10, 1.10, 0.62), STEEL_D, bevel=0.02)
    pc.add_box("tier_win_glass_%d" % i, (-0.61, wy, 6.55), (0.05, 0.94, 0.46), GLASS)
    pc.add_box("tier_win_bar_%d" % i, (-0.58, wy, 6.55), (0.05, 0.06, 0.46), STEEL_D)
# tier side windows
for sy in (1, -1):
    for i, wx in enumerate((-3.6, -2.0)):
        pc.add_box("tier_win_s%d_%d" % (sy, i), (wx, sy * 2.73, 6.55), (0.9, 0.10, 0.52), STEEL_D, bevel=0.02)
        pc.add_box("tier_win_sg%d_%d" % (sy, i), (wx, sy * 2.79, 6.55), (0.76, 0.05, 0.38), GLASS)

# ---------------------------------------------------------------- windows
def side_window(tag, x, y_face, z, w, h, sgn):
    pc.add_box("winf_" + tag, (x, y_face + sgn * 0.03, z), (w, 0.10, h), STEEL_D, bevel=0.02)
    pc.add_box("wing_" + tag, (x, y_face + sgn * 0.10, z), (w - 0.18, 0.05, h - 0.18), GLASS)
    pc.add_box("sill_" + tag, (x, y_face + sgn * 0.08, z - h * 0.5 - 0.05), (w + 0.18, 0.20, 0.09), CONC_L, bevel=0.02)
    pc.add_box("wbv_" + tag, (x, y_face + sgn * 0.13, z), (0.07, 0.05, h - 0.18), STEEL_D)
    pc.add_box("wbh_" + tag, (x, y_face + sgn * 0.13, z + 0.10), (w - 0.18, 0.05, 0.07), STEEL_D)


def front_window(tag, x_face, y, z, w, h, sgn):
    pc.add_box("winf_" + tag, (x_face + sgn * 0.03, y, z), (0.10, w, h), STEEL_D, bevel=0.02)
    pc.add_box("wing_" + tag, (x_face + sgn * 0.10, y, z), (0.05, w - 0.18, h - 0.18), GLASS)
    pc.add_box("sill_" + tag, (x_face + sgn * 0.09, y, z - h * 0.5 - 0.05), (0.22, w + 0.18, 0.09), CONC_L, bevel=0.02)
    pc.add_box("wbv_" + tag, (x_face + sgn * 0.13, y, z), (0.05, 0.07, h - 0.18), STEEL_D)
    pc.add_box("wbh_" + tag, (x_face + sgn * 0.13, y, z + 0.10), (0.05, w - 0.18, 0.07), STEEL_D)


for sy, sgn in ((1, 1), (-1, -1)):
    for ci, wx in enumerate((-4.3, -2.7, -1.1, 0.5)):
        for ri, wz in enumerate((4.35, 1.95)):
            side_window("s%d_%d_%d" % (sy, ci, ri), wx, sy * 4.30, wz, 1.05, 1.25, sgn)
    # wing side window
    side_window("wingside%d" % sy, 2.9, sy * 2.40, 2.45, 0.80, 1.15, sgn)

# front sliver windows beside the wing
for sy in (1, -1):
    for ri, wz in enumerate((4.35, 1.95)):
        front_window("frontsl%d_%d" % (sy, ri), 2.20, sy * 3.40, wz, 0.95, 1.25, 1)

# back windows
for ci, wy in enumerate((-2.6, 0.0, 2.6)):
    for ri, wz in enumerate((4.35, 1.95)):
        front_window("back_%d_%d" % (ci, ri), -5.80, wy, wz, 1.05, 1.25, -1)

# ---------------------------------------------------------------- entrance
# door frame + backing
pc.add_box("door_back", (3.62, 0.0, 1.80), (0.10, 2.50, 2.80), BLUE_D, bevel=0.02)
for sy in (1, -1):
    pc.add_box("door_jamb_%d" % sy, (3.68, sy * 1.32, 1.80), (0.16, 0.20, 2.84), STEEL_D, bevel=0.03)
    pc.add_box("door_jamb_l%d" % sy, (3.72, sy * 1.26, 1.80), (0.05, 0.06, 2.60), BLUE_L)
pc.add_box("door_header", (3.68, 0.0, 3.24), (0.16, 2.84, 0.18), STEEL_D, bevel=0.03)

# two door leaves
for sy in (1, -1):
    pc.add_box("door_leaf_%d" % sy, (3.67, sy * 0.58, 1.72), (0.10, 1.06, 2.52), BLUE, bevel=0.02)
    pc.add_box("door_leaf_lo%d" % sy, (3.72, sy * 0.58, 1.10), (0.04, 0.82, 0.90), BLUE_L, bevel=0.02)
    pc.add_box("door_leaf_hi%d" % sy, (3.72, sy * 0.58, 2.55), (0.04, 0.82, 0.42), BLUE_L, bevel=0.02)
    pc.add_box("door_win_%d" % sy, (3.73, sy * 0.58, 2.05), (0.04, 0.62, 0.42), GLASS, bevel=0.01)
    pc.add_box("door_win_bar%d" % sy, (3.76, sy * 0.58, 2.05), (0.03, 0.05, 0.42), STEEL_D)
    pc.add_cyl("door_handle_%d" % sy, (3.77, sy * 0.16, 1.55), 0.035, 0.34, STEEL_L, axis="Z", vertices=8)
pc.add_box("door_seam", (3.755, 0.0, 1.72), (0.04, 0.05, 2.46), STEEL_D)
pc.add_box("door_threshold", (3.95, 0.0, 0.44), (0.70, 2.90, 0.08), STEEL_D, bevel=0.02)

# emblem above canopy
pc.add_cyl("emblem_disc", (3.67, 0.0, 3.95), 0.33, 0.10, BLUE_D, axis="X", vertices=20, bevel=0.02)
pc.add_cyl("emblem_disc2", (3.74, 0.0, 3.95), 0.26, 0.05, BLUE, axis="X", vertices=20)
pc.add_star("emblem_star", (3.79, 0.0, 3.95), 0.20, 0.05, WHITE, points=5, rot=(0.0, 0.0, math.radians(90.0)))

# canopy
pc.add_box("canopy", (3.98, 0.0, 3.38), (1.36, 3.40, 0.16), BLUE, bevel=0.03)
pc.add_box("canopy_trim", (4.68, 0.0, 3.40), (0.08, 3.50, 0.24), BLUE_L, bevel=0.02)
pc.add_box("canopy_edge", (3.98, 1.70, 3.40), (1.36, 0.08, 0.22), BLUE_L, bevel=0.02)
pc.add_box("canopy_edge_r", (3.98, -1.70, 3.40), (1.36, 0.08, 0.22), BLUE_L, bevel=0.02)
pc.add_box("canopy_under", (3.98, 0.0, 3.29), (1.16, 3.10, 0.04), CONC_D)
for sy in (1, -1):
    pc.add_cyl("canopy_post_%d" % sy, (4.52, sy * 1.58, 1.85), 0.075, 2.90, STEEL_L, vertices=12)
    pc.add_cyl("canopy_post_base%d" % sy, (4.52, sy * 1.58, 0.49), 0.14, 0.18, STEEL_D, vertices=12)
    pc.add_cyl("canopy_post_cap%d" % sy, (4.52, sy * 1.58, 3.24), 0.11, 0.10, STEEL_D, vertices=12)
    pc.add_box("canopy_lamp_%d" % sy, (4.35, sy * 1.15, 3.26), (0.50, 0.14, 0.05), CYAN)
    pc.add_box("canopy_lamp_f%d" % sy, (4.35, sy * 1.15, 3.285), (0.58, 0.22, 0.05), STEEL_D)

# wall lamps beside door
for sy in (1, -1):
    pc.add_box("wall_lamp_%d" % sy, (3.66, sy * 1.85, 2.65), (0.12, 0.20, 0.34), STEEL_D, bevel=0.02)
    pc.add_box("wall_lamp_glow%d" % sy, (3.73, sy * 1.85, 2.65), (0.05, 0.13, 0.24), CYAN)

# ---------------------------------------------------------------- roof details
# railing along roof edges
def railing_x(tag, x0, x1, y, z0=6.04, n=6):
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        pc.add_cyl("railpost_%s_%d" % (tag, i), (x, y, z0 + 0.42), 0.035, 0.84, STEEL, vertices=8)
    pc.add_box("rail_top_" + tag, ((x0 + x1) * 0.5, y, z0 + 0.84), (x1 - x0 + 0.08, 0.07, 0.07), STEEL_L, bevel=0.01)
    pc.add_box("rail_mid_" + tag, ((x0 + x1) * 0.5, y, z0 + 0.44), (x1 - x0, 0.05, 0.05), STEEL)


def railing_y(tag, x, y0, y1, z0=6.04, n=4):
    for i in range(n):
        y = y0 + (y1 - y0) * i / (n - 1)
        pc.add_cyl("railpost_%s_%d" % (tag, i), (x, y, z0 + 0.42), 0.035, 0.84, STEEL, vertices=8)
    pc.add_box("rail_top_" + tag, (x, (y0 + y1) * 0.5, z0 + 0.84), (0.07, y1 - y0 + 0.08, 0.07), STEEL_L, bevel=0.01)
    pc.add_box("rail_mid_" + tag, (x, (y0 + y1) * 0.5, z0 + 0.44), (0.05, y1 - y0, 0.05), STEEL)


railing_x("roof_l", -5.85, 2.25, 4.44, n=7)
railing_x("roof_r", -5.85, 2.25, -4.44, n=7)
railing_y("roof_b", -5.85, -4.44, 4.44, n=5)
railing_x("roof_f1", 2.35, 2.35, 0, n=1) if False else None
for sy in (1, -1):
    for i in range(3):
        pc.add_cyl("railpost_rf%d_%d" % (sy, i), (2.32, sy * (2.65 + 0.85 * i), 6.46), 0.035, 0.84, STEEL, vertices=8)
    pc.add_box("rail_top_rf%d" % sy, (2.32, sy * 3.50, 6.88), (0.07, 1.86, 0.07), STEEL_L, bevel=0.01)
    pc.add_box("rail_mid_rf%d" % sy, (2.32, sy * 3.50, 6.48), (0.05, 1.70, 0.05), STEEL)

# rooftop vents
def roof_vent(tag, x, y, r=0.28, h=0.95, z0=6.04):
    pc.add_box("ventpad_" + tag, (x, y, z0 + 0.05), (r * 2.7, r * 2.7, 0.10), CONC_D, bevel=0.02)
    pc.add_cyl("vent_" + tag, (x, y, z0 + 0.10 + h * 0.5), r, h, STEEL, vertices=14)
    pc.add_cyl("vent_collar_" + tag, (x, y, z0 + 0.20), r * 1.22, 0.14, STEEL_D, vertices=14)
    pc.add_cone("vent_cap_" + tag, (x, y, z0 + 0.10 + h + 0.13), r * 1.5, r * 0.45, 0.26, STEEL_D, vertices=14)


roof_vent("a", -4.6, 3.6, r=0.30, h=1.0)
roof_vent("b", -1.2, 3.6, r=0.30, h=0.9)
roof_vent("c", 0.9, -3.6, r=0.26, h=0.85)
roof_vent("d", 0.9, 3.5, r=0.24, h=0.8)
roof_vent("e", -4.7, -3.6, r=0.30, h=1.0)

# AC units on roof
def ac_unit(tag, x, y, z0=6.04, sx=1.5, sy=1.7, sz=0.85):
    pc.add_box("acpad_" + tag, (x, y, z0 + 0.06), (sx + 0.18, sy + 0.18, 0.12), CONC_D, bevel=0.02)
    pc.add_box("acbody_" + tag, (x, y, z0 + 0.12 + sz * 0.5), (sx, sy, sz), STEEL, bevel=0.04)
    pc.add_box("acgrille_" + tag, (x, y, z0 + 0.12 + sz + 0.02), (sx - 0.22, sy - 0.22, 0.05), BLACK)
    for i in range(4):
        pc.add_box("acslat_%s_%d" % (tag, i), (x - (sx - 0.34) * 0.5 + i * (sx - 0.34) / 3.0, y, z0 + 0.12 + sz + 0.055), (0.06, sy - 0.24, 0.04), STEEL_L)
    pc.add_torus("acfan_" + tag, (x, y, z0 + 0.12 + sz + 0.07), 0.30, 0.045, STEEL_D, major_segments=16, minor_segments=6)
    pc.add_cyl("achub_" + tag, (x, y, z0 + 0.12 + sz + 0.09), 0.10, 0.08, STEEL_L, vertices=10)
    pc.add_box("acside_" + tag, (x, y + sy * 0.5 + 0.01, z0 + 0.12 + sz * 0.5), (sx - 0.2, 0.04, sz * 0.55), STEEL_D)


ac_unit("a", 1.45, 1.55)
ac_unit("b", 1.45, -2.35, sx=1.2, sy=1.3, sz=0.72)

# skylight on main roof
pc.add_box("skylight_frame", (1.20, 0.20, 6.10), (1.0, 2.2, 0.14), STEEL_D, bevel=0.02)
pc.add_box("skylight_glass", (1.20, 0.20, 6.19), (0.86, 2.04, 0.08), GLASS, bevel=0.02)
for wy in (-0.42, 0.20, 0.82):
    pc.add_box("skylight_bar_%.2f" % wy, (1.20, wy, 6.24), (0.92, 0.06, 0.04), STEEL_L)

# antenna mast on tier
pc.add_box("mast_base", (-4.05, 2.0, 7.32), (0.40, 0.40, 0.16), CONC_L, bevel=0.03)
pc.add_cyl("mast", (-4.05, 2.0, 8.20), 0.045, 1.75, STEEL_L, vertices=10)
pc.add_torus("mast_ring", (-4.05, 2.0, 7.60), 0.11, 0.03, STEEL_D, major_segments=12, minor_segments=6)
for i, (mz, ml) in enumerate(((8.35, 0.80), (8.65, 0.60), (8.90, 0.42))):
    pc.add_box("mast_bar_%d" % i, (-4.05, 2.0, mz), (0.05, ml, 0.05), STEEL_L)
    pc.add_box("mast_bar2_%d" % i, (-4.05, 2.0, mz), (ml * 0.7, 0.05, 0.05), STEEL_L)
pc.add_sphere("mast_beacon", (-4.05, 2.0, 9.16), 0.075, CRIMSON, segments=10, rings=6)
pc.add_cyl("mast_tip", (-4.05, 2.0, 9.25), 0.02, 0.14, STEEL, vertices=8)

# wall louvers on side walls
for sy, sgn in ((1, 1), (-1, -1)):
    pc.add_box("louver_frame_%d" % sy, (1.4, sy * 4.33, 5.12), (1.0, 0.10, 0.56), STEEL_D, bevel=0.02)
    for i in range(4):
        pc.add_box("louver_slat_%d_%d" % (sy, i), (1.4, sy * 4.40, 4.95 + i * 0.115), (0.86, 0.05, 0.06), STEEL_L)

# ---------------------------------------------------------------- flagpole
FLX, FLY = 4.70, -3.90
pc.add_cyl("flag_base", (FLX, FLY, 0.58), 0.44, 0.36, CONC_L, vertices=18, bevel=0.04)
pc.add_cyl("flag_base2", (FLX, FLY, 0.86), 0.30, 0.22, CONC, vertices=18, bevel=0.03)
pc.add_cyl("flag_pole", (FLX, FLY, 4.72), 0.065, 7.70, STEEL_L, vertices=12)
pc.add_cyl("flag_pole_low", (FLX, FLY, 1.55), 0.10, 1.30, STEEL, vertices=12)
pc.add_sphere("flag_finial", (FLX, FLY, 8.68), 0.15, GOLD, segments=12, rings=8)
pc.add_cone("flag_finial_tip", (FLX, FLY, 8.90), 0.06, 0.005, 0.30, GOLD, vertices=10)

# flag: 5 waved panels along +X
flag_z = 7.88
for i in range(5):
    px = FLX + 0.17 + 0.31 * i
    py = FLY + 0.11 * math.sin(i * 1.3)
    rz = -0.22 * math.cos(i * 1.3)
    pc.add_box("flag_p%d" % i, (px, py, flag_z), (0.30, 0.06, 1.05), BLUE, bevel=0.02, rot=(0.0, 0.0, rz))
    pc.add_box("flag_stripe%d" % i, (px, py, flag_z - 0.40), (0.30, 0.068, 0.18), BLUE_L, bevel=0.01, rot=(0.0, 0.0, rz))
pc.add_star("flag_star", (FLX + 0.82, FLY + 0.09, flag_z + 0.10), 0.24, 0.09, WHITE, points=5)
pc.add_cyl("flag_rope", (FLX + 0.02, FLY - 0.10, 3.60), 0.018, 5.80, GUN, vertices=6)
pc.add_cyl("flag_cleat", (FLX, FLY - 0.14, 1.75), 0.04, 0.30, STEEL_D, axis="Y", vertices=8)

# ---------------------------------------------------------------- sandbags
def sandbag(tag, x, y, z, rz=0.0, mat=KHAKI):
    pc.add_sphere("sandbag_" + tag, (x, y, z), 0.25, mat, segments=12, rings=7,
                  scale=(1.15, 1.25, 0.62), rot=(0.0, 0.0, rz))


bag_idx = 0
for row, (bx, bz, off) in enumerate(((4.95, 0.565, 0.0), (4.95, 0.83, 0.21))):
    for k in range(5):
        sandbag("%d_%d" % (row, k), bx + (0.04 if row else 0.0), 2.90 + 0.41 * k + off, bz, rz=0.25 * (-1) ** k)
# short return along the side
for row, (by, bz, off) in enumerate(((4.78, 0.565, 0.0), (4.78, 0.83, 0.19))):
    for k in range(2):
        sandbag("r%d_%d" % (row, k), 4.60 - 0.40 * k - off, by, bz, rz=1.55 + 0.2 * k)
# cluster around flagpole base
for k in range(3):
    sandbag("f0_%d" % k, 4.12, -3.40 - 0.42 * k, 0.565, rz=0.3 * k)
for k in range(2):
    sandbag("f1_%d" % k, 4.16, -3.62 - 0.42 * k, 0.83, rz=1.2 + 0.3 * k)

# crates near entrance (front, -Y side)
pc.add_box("crate_a", (4.85, -2.25, 0.74), (0.72, 0.72, 0.66), WOOD, bevel=0.04)
pc.add_box("crate_a_band", (4.85, -2.25, 0.74), (0.75, 0.75, 0.10), STEEL_D)
pc.add_box("crate_a_top", (4.85, -2.25, 1.085), (0.60, 0.60, 0.05), WOOD)
pc.add_box("crate_b", (4.25, -2.45, 0.70), (0.58, 0.58, 0.58), WOOD, bevel=0.04, rot=(0.0, 0.0, math.radians(12)))
pc.add_box("crate_b_band", (4.25, -2.45, 0.70), (0.61, 0.61, 0.09), STEEL_D, rot=(0.0, 0.0, math.radians(12)))

# blue barrels by flagpole
for i, (bx, by) in enumerate(((5.05, -2.95), (4.55, -3.05))):
    pc.add_cyl("barrel_%d" % i, (bx, by, 0.83), 0.28, 0.86, BLUE, vertices=14, bevel=0.03)
    pc.add_cyl("barrel_band_%d" % i, (bx, by, 0.64), 0.295, 0.08, STEEL_D, vertices=14)
    pc.add_cyl("barrel_band2_%d" % i, (bx, by, 1.02), 0.295, 0.08, STEEL_D, vertices=14)

# ---------------------------------------------------------------- finish
pc.finish_asset("a_barracks")
