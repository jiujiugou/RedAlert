import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

pc.reset_scene()

SEED = [20261223]


def rnd():
    SEED[0] = (SEED[0] * 1103515245 + 12345) & 0x7FFFFFFF
    return SEED[0] / 0x7FFFFFFF


def ore_chunk(name, x, y, zbase, r, mat):
    sz = 0.72 + 0.18 * rnd()
    pc.add_sphere(
        name,
        (x, y, zbase + r * sz * 0.82),
        r,
        mat,
        segments=9,
        rings=6,
        scale=(1.0 + 0.35 * rnd(), 0.85 + 0.3 * rnd(), sz),
        rot=(0.0, 0.0, rnd() * 3.14),
    )


# ---------------- foundation ----------------
pc.add_box("foundation", (0, 0, 0.4), (20.0, 16.0, 0.8), "CONCRETE_DARK", bevel=0.08)
pc.add_box("foundation_rim", (0, 0, 0.86), (20.25, 16.25, 0.14), "CONCRETE_LIGHT", bevel=0.04)
pc.add_box("foundation_apron", (3.5, 0.0, 0.72), (13.0, 15.6, 0.16), "CONCRETE", bevel=0.03)

# ---------------- main hall ----------------
pc.add_box("hall_body", (-3.0, 0.0, 5.2), (12.0, 14.0, 8.8), "IVORY", bevel=0.12)
pc.add_box("hall_base_band", (-3.0, 0.0, 1.28), (12.3, 14.3, 0.6), "ALLIED_BLUE_DARK", bevel=0.05)
pc.add_box("hall_base_trim", (-3.0, 0.0, 1.66), (12.36, 14.36, 0.14), "CONCRETE_LIGHT", bevel=0.03)
pc.add_box("hall_top_band", (-3.0, 0.0, 9.0), (12.32, 14.32, 0.95), "ALLIED_BLUE", bevel=0.06)
pc.add_box("hall_top_trim", (-3.0, 0.0, 8.46), (12.4, 14.4, 0.14), "ALLIED_BLUE_LIGHT", bevel=0.03)
pc.add_box("hall_cornice", (-3.0, 0.0, 9.52), (12.55, 14.55, 0.22), "CONCRETE_LIGHT", bevel=0.04)
pc.add_box("hall_roof", (-3.0, 0.0, 9.86), (12.4, 14.4, 0.52), "STEEL_DARK", bevel=0.08)
pc.add_box("hall_roof_deck", (-3.0, 0.0, 10.15), (11.4, 13.4, 0.1), "GUNMETAL", bevel=0.03)

# horizontal grime seams / panel ribs on walls
for i, z in enumerate((3.0, 6.9)):
    pc.add_box(f"hall_rib_front_{i}", (3.04, 0.0, z), (0.14, 14.0, 0.18), "IVORY_DARK", bevel=0.02)
    pc.add_box(f"hall_rib_sideP_{i}", (-3.0, 7.04, z), (12.0, 0.14, 0.18), "IVORY_DARK", bevel=0.02)
    pc.add_box(f"hall_rib_sideN_{i}", (-3.0, -7.04, z), (12.0, 0.14, 0.18), "IVORY_DARK", bevel=0.02)
    pc.add_box(f"hall_rib_back_{i}", (-9.04, 0.0, z), (0.14, 14.0, 0.18), "IVORY_DARK", bevel=0.02)

# ---------------- windows ----------------
def window_x(y, tag):
    z = 5.65
    pc.add_box("win_frame_" + tag, (3.06, y, z), (0.22, 1.9, 2.35), "STEEL_DARK", bevel=0.04)
    pc.add_box("win_glass_" + tag, (3.14, y, z), (0.14, 1.5, 1.95), "GLASS", bevel=0.02)
    pc.add_box("win_sill_" + tag, (3.18, y, 4.42), (0.36, 2.1, 0.2), "ALLIED_BLUE", bevel=0.03)
    pc.add_box("win_mull_v_" + tag, (3.21, y, z), (0.1, 0.12, 1.95), "STEEL_LIGHT", bevel=0.01)
    pc.add_box("win_mull_h_" + tag, (3.21, y, z + 0.3), (0.1, 1.5, 0.1), "STEEL_LIGHT", bevel=0.01)
    pc.add_box("win_lintel_" + tag, (3.15, y, 6.95), (0.34, 2.1, 0.16), "CONCRETE_LIGHT", bevel=0.03)


for idx, y in enumerate((0.85, 2.15, 3.45, 6.3)):
    window_x(y, f"front{idx}")


def window_y(x, side, tag):
    z = 5.65
    y = 7.0 * side
    s = 1.0 if side > 0 else -1.0
    pc.add_box("win_frame_" + tag, (x, y + 0.06 * s, z), (1.9, 0.22, 2.35), "STEEL_DARK", bevel=0.04)
    pc.add_box("win_glass_" + tag, (x, y + 0.14 * s, z), (1.5, 0.14, 1.95), "GLASS", bevel=0.02)
    pc.add_box("win_sill_" + tag, (x, y + 0.18 * s, 4.42), (2.1, 0.36, 0.2), "ALLIED_BLUE", bevel=0.03)
    pc.add_box("win_mull_v_" + tag, (x, y + 0.21 * s, z), (0.12, 0.1, 1.95), "STEEL_LIGHT", bevel=0.01)
    pc.add_box("win_mull_h_" + tag, (x, y + 0.21 * s, z + 0.3), (1.5, 0.1, 0.1), "STEEL_LIGHT", bevel=0.01)
    pc.add_box("win_lintel_" + tag, (x, y + 0.15 * s, 6.95), (2.1, 0.34, 0.16), "CONCRETE_LIGHT", bevel=0.03)


for idx, x in enumerate((-6.8, -4.6, -2.4, -0.2)):
    window_y(x, 1, f"sideP{idx}")
    window_y(x, -1, f"sideN{idx}")

# ---------------- entrance door (front, +Y half) ----------------
pc.add_box("door_step", (3.5, 5.0, 0.95), (0.8, 2.2, 0.3), "CONCRETE_LIGHT", bevel=0.04)
pc.add_box("door_frame", (3.2, 5.0, 2.1), (0.4, 2.0, 2.65), "STEEL_DARK", bevel=0.05)
pc.add_box("door_panel", (3.4, 5.0, 2.02), (0.16, 1.5, 2.35), "ALLIED_BLUE", bevel=0.04)
pc.add_box("door_inlay", (3.49, 5.0, 1.6), (0.06, 1.1, 0.9), "ALLIED_BLUE_DARK", bevel=0.02)
pc.add_box("door_glass", (3.49, 5.0, 2.55), (0.08, 0.95, 0.62), "GLASS", bevel=0.02)
pc.add_box("door_handle", (3.54, 4.45, 1.95), (0.08, 0.1, 0.35), "STEEL_LIGHT", bevel=0.02)
pc.add_cyl("door_lamp", (3.42, 5.0, 3.55), 0.16, 0.16, "CYAN_LIGHT", axis="X", vertices=12)

# ---------------- wall vents / louvers ----------------
def louver_x(y, z, tag):
    pc.add_box("louver_box_" + tag, (3.1, y, z), (0.28, 1.7, 1.05), "STEEL_DARK", bevel=0.04)
    for i in range(4):
        pc.add_box(f"louver_slat_{tag}_{i}", (3.26, y, z - 0.36 + i * 0.24), (0.12, 1.45, 0.11), "STEEL_LIGHT",
                   rot=(math.radians(28), 0, 0))


def louver_y(x, side, z, tag):
    y = 7.0 * side
    s = 1.0 if side > 0 else -1.0
    pc.add_box("louver_box_" + tag, (x, y + 0.12 * s, z), (1.7, 0.28, 1.05), "STEEL_DARK", bevel=0.04)
    for i in range(4):
        pc.add_box(f"louver_slat_{tag}_{i}", (x, y + 0.28 * s, z - 0.36 + i * 0.24), (1.45, 0.12, 0.11), "STEEL_LIGHT",
                   rot=(math.radians(-28) * s, 0, 0))


louver_x(2.15, 2.85, "front")
louver_y(-3.5, 1, 2.85, "sideP")
louver_x(6.3, 3.0, "front_b")

# back service hatch
pc.add_box("back_hatch_frame", (-9.08, 0.0, 5.2), (0.25, 3.8, 3.6), "STEEL_DARK", bevel=0.05)
pc.add_box("back_hatch_door", (-9.2, 0.0, 5.2), (0.16, 3.2, 3.0), "STEEL", bevel=0.04)
pc.add_box("back_hatch_band", (-9.3, 0.0, 5.2), (0.08, 3.0, 0.35), "ALLIED_BLUE", bevel=0.02)
for i in range(3):
    pc.add_box(f"back_hatch_rib_{i}", (-9.29, 0.0, 4.15 + i * 1.0), (0.07, 2.9, 0.12), "STEEL_DARK", bevel=0.01)

# ---------------- star emblem on front wall above bay ----------------
pc.add_cyl("emblem_back", (3.08, -3.5, 7.55), 1.42, 0.26, "ALLIED_BLUE_DARK", axis="X", vertices=28, bevel=0.03)
pc.add_cyl("emblem_ring", (3.14, -3.5, 7.55), 1.52, 0.1, "GOLD", axis="X", vertices=28)
pc.add_cyl("emblem_back2", (3.2, -3.5, 7.55), 1.26, 0.2, "ALLIED_BLUE", axis="X", vertices=28)
pc.add_star("emblem_star", (3.34, -3.5, 7.55), 1.15, 0.26, "GOLD", points=5, rot=(0.0, 0.0, math.pi / 2))
pc.add_box("emblem_bar_l", (3.2, -6.1, 7.55), (0.22, 1.5, 0.42), "ALLIED_BLUE_LIGHT", bevel=0.04)
pc.add_box("emblem_bar_r", (3.2, -0.9, 7.55), (0.22, 1.5, 0.42), "ALLIED_BLUE_LIGHT", bevel=0.04)

# front wall pipe run on +Y half
pc.add_cyl("front_pipe", (3.3, 3.5, 8.05), 0.19, 6.6, "STEEL_LIGHT", axis="Y", vertices=12)
for i, y in enumerate((0.4, 2.1, 3.8, 5.5, 6.6)):
    pc.add_box(f"front_pipe_brk_{i}", (3.2, y, 8.05), (0.24, 0.18, 0.62), "STEEL_DARK", bevel=0.02)
pc.add_sphere("front_pipe_elbow", (3.3, 0.3, 8.05), 0.21, "STEEL_LIGHT", segments=12, rings=6)

# ---------------- roof equipment: tank, vents, stacks, railings ----------------
pc.add_cyl("tank_body", (-1.0, 0.0, 11.1), 1.12, 6.0, "IVORY_LIGHT", axis="Y", vertices=24)
for i, y in enumerate((-2.4, 0.0, 2.4)):
    pc.add_torus(f"tank_band_{i}", (-1.0, y, 11.1), 1.14, 0.09, "STEEL", rot=(math.radians(90), 0, 0), major_segments=24, minor_segments=6)
pc.add_sphere("tank_end_f", (-1.0, 3.0, 11.1), 1.12, "IVORY_DARK", segments=24, rings=10, scale=(1, 0.32, 1))
pc.add_sphere("tank_end_b", (-1.0, -3.0, 11.1), 1.12, "IVORY_DARK", segments=24, rings=10, scale=(1, 0.32, 1))
for i, y in enumerate((-2.1, 2.1)):
    pc.add_box(f"tank_saddle_{i}", (-1.0, y, 10.55), (1.9, 0.5, 0.8), "STEEL_DARK", bevel=0.05)
pc.add_cyl("tank_manhole", (-1.0, 0.6, 12.26), 0.34, 0.3, "STEEL", vertices=16)
pc.add_cyl("tank_valve", (-1.0, -0.9, 12.2), 0.12, 0.55, "CRIMSON", vertices=10)

def roof_vent(x, y, tag):
    pc.add_box("roof_vent_" + tag, (x, y, 10.62), (1.4, 1.4, 1.0), "STEEL", bevel=0.05)
    pc.add_box("roof_vent_cap_" + tag, (x, y, 11.18), (1.66, 1.66, 0.16), "STEEL_DARK", bevel=0.04)
    for i in range(3):
        pc.add_box(f"roof_vent_louver_{tag}_{i}", (x, y + 0.72, 10.35 + i * 0.26), (1.0, 0.08, 0.12), "STEEL_DARK", bevel=0.01)


roof_vent(0.4, 4.3, "a")
roof_vent(-3.3, 4.6, "b")
roof_vent(0.4, 6.2, "c")

def stack(x, y, r, h, tag):
    z0 = 10.2
    pc.add_cyl("stack_collar_" + tag, (x, y, z0 + 0.42), r + 0.34, 0.84, "STEEL_DARK", vertices=20, bevel=0.04)
    pc.add_cyl("stack_body_" + tag, (x, y, z0 + h * 0.5), r, h, "IVORY_DARK", vertices=20)
    pc.add_cyl("stack_band_lo_" + tag, (x, y, z0 + 1.2), r + 0.06, 0.24, "CONCRETE_LIGHT", vertices=20)
    pc.add_cyl("stack_band_blue_" + tag, (x, y, z0 + h - 0.95), r + 0.09, 0.62, "ALLIED_BLUE", vertices=20)
    pc.add_cyl("stack_band_hi_" + tag, (x, y, z0 + h - 0.35), r + 0.12, 0.3, "STEEL_DARK", vertices=20, bevel=0.03)
    pc.add_cone("stack_cap_" + tag, (x, y, z0 + h + 0.12), r + 0.14, r * 0.62, 0.42, "STEEL_DARK", vertices=20)
    pc.add_cyl("stack_inner_" + tag, (x, y, z0 + h + 0.36), r * 0.5, 0.1, "BLACK", vertices=16)
    pc.add_box("stack_hatch_" + tag, (x + r * 0.98, y, z0 + 2.4), (0.14, 0.5, 0.7), "STEEL_DARK", bevel=0.03)
    pc.add_box("stack_hatch2_" + tag, (x, y + r * 0.98, z0 + 3.3), (0.5, 0.14, 0.7), "STEEL_DARK", bevel=0.03)


stack(-7.5, -4.5, 0.82, 3.65, "a")
stack(-7.5, 4.3, 0.7, 3.15, "b")

# roof railings
def railing_x(x, y0, y1, z0, tag, posts=None):
    n = 9
    for i in range(n):
        y = y0 + (y1 - y0) * i / (n - 1)
        pc.add_box(f"rail_post_{tag}_{i}", (x, y, z0 + 0.48), (0.09, 0.09, 0.96), "STEEL_DARK", bevel=0.01)
    L = abs(y1 - y0) + 0.1
    yc = (y0 + y1) * 0.5
    pc.add_box(f"rail_top_{tag}", (x, yc, z0 + 0.96), (0.09, L, 0.09), "STEEL_LIGHT", bevel=0.02)
    pc.add_box(f"rail_mid_{tag}", (x, yc, z0 + 0.55), (0.07, L, 0.07), "STEEL_LIGHT", bevel=0.01)


def railing_y(y, x0, x1, z0, tag):
    n = 9
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        pc.add_box(f"rail_post_{tag}_{i}", (x, y, z0 + 0.48), (0.09, 0.09, 0.96), "STEEL_DARK", bevel=0.01)
    L = abs(x1 - x0) + 0.1
    xc = (x0 + x1) * 0.5
    pc.add_box(f"rail_top_{tag}", (xc, y, z0 + 0.96), (L, 0.09, 0.09), "STEEL_LIGHT", bevel=0.02)
    pc.add_box(f"rail_mid_{tag}", (xc, y, z0 + 0.55), (L, 0.07, 0.07), "STEEL_LIGHT", bevel=0.01)


railing_x(2.95, -6.8, 6.8, 10.2, "front")
railing_x(-8.85, -6.8, 6.8, 10.2, "back")
railing_y(6.85, -8.7, 2.9, 10.2, "sideP")
railing_y(-6.85, -8.7, 2.9, 10.2, "sideN")

# ---------------- back wall pipe manifold ----------------
for i, y in enumerate((-3.6, -2.8, 1.9, 2.75, 3.6)):
    pc.add_cyl(f"back_pipe_{i}", (-9.32, y, 4.85), 0.2, 8.1, "STEEL_LIGHT", vertices=12)
    pc.add_sphere(f"back_pipe_elbow_{i}", (-9.32, y, 8.9), 0.22, "STEEL_LIGHT", segments=12, rings=6)
    for z in (3.0, 6.4):
        pc.add_box(f"back_pipe_brk_{i}_{int(z)}", (-9.16, y, z), (0.3, 0.52, 0.26), "STEEL_DARK", bevel=0.02)
pc.add_cyl("back_manifold", (-9.32, 0.0, 8.9), 0.24, 8.4, "STEEL", axis="Y", vertices=12)
pc.add_cyl("back_riser", (-9.32, 4.0, 9.35), 0.22, 3.4, "STEEL", axis="Y", vertices=12)

# ---------------- unloading bay (front, -Y side): canopy, columns, conveyor ----------------
BX0, BX1 = 3.0, 9.0
pc.add_box("bay_canopy", (6.0, -3.5, 5.45), (6.3, 7.3, 0.4), "STEEL_DARK", bevel=0.06)
pc.add_box("bay_canopy_top", (6.0, -3.5, 5.68), (6.0, 7.0, 0.1), "GUNMETAL", bevel=0.03)
pc.add_box("bay_fascia_front", (9.1, -3.5, 5.45), (0.2, 7.34, 0.5), "ALLIED_BLUE", bevel=0.05)
pc.add_box("bay_fascia_sideP", (6.0, 0.1, 5.45), (6.3, 0.2, 0.5), "ALLIED_BLUE", bevel=0.05)
pc.add_box("bay_fascia_sideN", (6.0, -7.1, 5.45), (6.3, 0.2, 0.5), "ALLIED_BLUE", bevel=0.05)
pc.add_box("bay_fascia_light", (9.21, -3.5, 5.45), (0.05, 6.9, 0.14), "ALLIED_BLUE_LIGHT", bevel=0.01)
for i, rx in enumerate((4.2, 6.0, 7.8)):
    pc.add_box(f"bay_roof_rib_{i}", (rx, -3.5, 5.76), (0.22, 6.9, 0.14), "STEEL", bevel=0.03)
pc.add_box("bay_roof_hazard", (8.82, -3.5, 5.77), (0.34, 6.9, 0.13), "HAZARD", bevel=0.02)
pc.add_box("lane_stripe", (6.5, 4.2, 0.82), (6.6, 0.22, 0.06), "HAZARD", bevel=0.01)
pc.add_box("lane_stripe2", (6.5, 5.9, 0.82), (6.6, 0.22, 0.06), "HAZARD", bevel=0.01)
pc.add_box("bay_canopy_back", (3.05, -3.5, 5.45), (0.3, 7.3, 0.46), "ALLIED_BLUE_DARK", bevel=0.04)

for i, (cx, cy) in enumerate(((8.7, -6.7), (8.7, -0.3), (6.0, -6.7), (6.0, -0.3))):
    h = 4.4
    pc.add_box(f"bay_col_{i}", (cx, cy, 0.8 + h * 0.5 - 0.05), (0.5, 0.5, h), "STEEL", bevel=0.05)
    pc.add_box(f"bay_col_base_{i}", (cx, cy, 0.98), (0.72, 0.72, 0.36), "CONCRETE_LIGHT", bevel=0.04)
    pc.add_box(f"bay_col_band_{i}", (cx, cy, 4.95), (0.56, 0.56, 0.34), "ALLIED_BLUE", bevel=0.04)
    pc.add_box(f"bay_col_cap_{i}", (cx, cy, 5.12), (0.68, 0.68, 0.28), "STEEL_DARK", bevel=0.04)

for i, y in enumerate((-6.7, -0.3)):
    pc.add_box(f"bay_beam_{i}", (5.85, y, 5.12), (6.0, 0.34, 0.42), "STEEL_DARK", bevel=0.04)
for i, x in enumerate((4.2, 6.0, 7.9)):
    pc.add_box(f"bay_joist_{i}", (x, -3.5, 5.14), (0.24, 7.0, 0.26), "STEEL_DARK", bevel=0.03)

# conveyor: low end at +X on slab, high end into hall wall opening
ang = 0.51
cl, cyc = 5.6, -3.5
pc.add_cyl("conveyor_port_frame", (3.16, cyc, 4.3), 1.55, 0.4, "STEEL_DARK", axis="X", vertices=16, bevel=0.04)
pc.add_cyl("conveyor_port_hole", (3.26, cyc, 4.3), 1.22, 0.3, "BLACK", axis="X", vertices=16)
pc.add_torus("conveyor_port_ring", (3.38, cyc, 4.3), 1.4, 0.12, "ALLIED_BLUE", rot=(0, math.radians(90), 0), major_segments=24, minor_segments=6)

pc.add_box("conveyor_body", (cl, cyc, 2.75), (6.15, 1.66, 0.38), "STEEL_DARK", rot=(0.0, ang, 0.0), bevel=0.05)
pc.add_box("conveyor_belt", (cl + 0.1, cyc, 2.93), (5.75, 1.24, 0.1), "RUBBER", rot=(0.0, ang, 0.0), bevel=0.02)
for s_i, sy in enumerate((-0.72, 0.72)):
    pc.add_box(f"conveyor_rail_{s_i}", (cl, cyc + sy, 3.0), (6.15, 0.14, 0.36), "STEEL", rot=(0.0, ang, 0.0), bevel=0.03)
for s_i in range(7):
    px = 3.2 + s_i * 0.82
    pz = 2.75 - ((px - cl) / math.cos(ang)) * math.sin(ang) + 0.24
    pc.add_box(f"conveyor_tie_{s_i}", (px, cyc, pz), (0.16, 1.7, 0.12), "STEEL_LIGHT", rot=(0.0, ang, 0.0), bevel=0.02)
pc.add_cyl("conveyor_roller_hi", (3.12, cyc, 4.22), 0.48, 1.55, "STEEL_LIGHT", axis="Y", vertices=16)
pc.add_cyl("conveyor_roller_lo", (8.35, cyc, 1.2), 0.42, 1.55, "STEEL_LIGHT", axis="Y", vertices=16)
pc.add_cyl("conveyor_motor", (8.5, cyc + 0.95, 1.35), 0.36, 0.9, "ALLIED_BLUE_DARK", axis="Y", vertices=16, bevel=0.04)
pc.add_cyl("conveyor_motor_cap", (8.5, cyc + 1.42, 1.35), 0.22, 0.12, "STEEL_DARK", axis="Y", vertices=12)

for i, lx in enumerate((4.9, 6.6, 7.9)):
    s = (lx - cl) / math.cos(ang)
    zc = 2.75 - s * math.sin(ang)
    under = zc - 0.22
    h = max(under - 0.8, 0.55)
    for j, ly in enumerate((-4.12, -2.88)):
        pc.add_box(f"conveyor_leg_{i}_{j}", (lx, ly, 0.8 + h * 0.5), (0.22, 0.22, h), "STEEL", bevel=0.03)
        pc.add_box(f"conveyor_foot_{i}_{j}", (lx, ly, 0.9), (0.46, 0.46, 0.2), "CONCRETE_LIGHT", bevel=0.03)
    pc.add_box(f"conveyor_cross_{i}", (lx, cyc, 0.8 + h - 0.12), (0.18, 1.5, 0.18), "STEEL_DARK", bevel=0.03)

# ---------------- ore storage pile in bay ----------------
PILE_MATS = ("GOLD", "OLIVE", "GOLD", "HAZARD", "OLIVE_DARK", "GOLD", "KHAKI", "OLIVE")


def conveyor_limit(x):
    if 3.0 <= x <= 8.9:
        s = (x - cl) / math.cos(ang)
        return (2.75 - s * math.sin(ang)) - 0.26
    return 99.0


def fit_r(x, zbase, r):
    lim = conveyor_limit(x)
    if zbase + 1.5 * r > lim:
        r = (lim - zbase) / 1.5
    return r


count = 0
for gi in range(7):
    for gj in range(5):
        if rnd() < 0.12:
            continue
        x = 4.45 + gi * 0.62 + (rnd() - 0.5) * 0.34
        y = -6.45 + gj * 1.28 + (rnd() - 0.5) * 0.6
        d = math.hypot((x - 6.1) / 2.1, (y + 3.6) / 3.0)
        fall = max(0.0, 1.0 - 0.75 * d)
        r = fit_r(x, 0.8, 0.34 + 0.3 * fall * rnd())
        if r < 0.22:
            continue
        ore_chunk(f"ore_base_{count}", x, y, 0.8, r, PILE_MATS[count % len(PILE_MATS)])
        count += 1

for i in range(18):
    a = rnd() * math.tau
    rr = math.sqrt(rnd())
    x = 5.75 + math.cos(a) * 1.35 * rr
    y = -3.55 + math.sin(a) * 2.1 * rr
    r = fit_r(x, 1.32, 0.36 + 0.16 * rnd())
    if r < 0.24:
        continue
    ore_chunk(f"ore_upper_{i}", x, y, 1.34, r, PILE_MATS[(i + 2) % len(PILE_MATS)])

for i in range(6):
    a = rnd() * math.tau
    rr = math.sqrt(rnd())
    x = 5.55 + math.cos(a) * 0.72 * rr
    y = -3.6 + math.sin(a) * 1.15 * rr
    r = fit_r(x, 1.8, 0.32 + 0.1 * rnd())
    if r < 0.2:
        continue
    ore_chunk(f"ore_top_{i}", x, y, 1.8, r, PILE_MATS[(i + 1) % len(PILE_MATS)])

# ---------------- front yard silo + scattered ore ----------------
SX, SY = 7.35, 6.35
pc.add_cyl("silo_base", (SX, SY, 0.98), 1.34, 0.36, "CONCRETE_LIGHT", vertices=20, bevel=0.04)
pc.add_cyl("silo_body", (SX, SY, 2.45), 1.12, 2.7, "IVORY_DARK", vertices=20)
pc.add_cyl("silo_band_lo", (SX, SY, 1.5), 1.17, 0.3, "STEEL_DARK", vertices=20)
pc.add_cyl("silo_band_blue", (SX, SY, 3.1), 1.19, 0.42, "ALLIED_BLUE", vertices=20)
pc.add_cone("silo_cone", (SX, SY, 4.08), 1.16, 0.34, 0.56, "STEEL_DARK", vertices=20)
pc.add_cyl("silo_cap", (SX, SY, 4.42), 0.38, 0.16, "STEEL", vertices=16)
pc.add_cyl("silo_hatch", (SX - 1.1, SY, 2.2), 0.42, 0.3, "STEEL_DARK", axis="X", vertices=16)
pc.add_cyl("silo_gauge", (SX, SY - 1.1, 2.3), 0.16, 0.2, "CYAN", axis="Y", vertices=10)
for i, (lx, ly) in enumerate(((SX - 1.2, SY + 0.8), (SX + 1.1, SY - 1.4))):
    pc.add_box(f"silo_rib_{i}", (lx, ly, 2.45), (0.14, 0.14, 2.6), "STEEL", bevel=0.02, rot=(0, 0, 0.6 + i * 0.8))

for i, (gx, gy, gr, gm) in enumerate((
    (5.85, 6.9, 0.34, "GOLD"),
    (6.25, 5.45, 0.27, "OLIVE"),
    (8.95, 5.3, 0.32, "GOLD"),
    (5.15, 6.35, 0.25, "HAZARD"),
    (8.85, 7.05, 0.3, "OLIVE"),
    (6.45, 7.3, 0.22, "GOLD"),
    (4.5, 6.6, 0.24, "OLIVE_DARK"),
)):
    ore_chunk(f"ore_yard_{i}", gx, gy, 0.8, gr, gm)

# hazard bollards along front of yard
for i, by in enumerate((-7.1, -5.3, -3.5, -1.7, 0.2, 2.0, 3.9)):
    if abs(by + 3.5) < 0.2:
        continue
    pc.add_cyl(f"bollard_{i}", (9.55, by, 1.32), 0.17, 1.04, "HAZARD", vertices=12, bevel=0.03)
    pc.add_cyl(f"bollard_band_{i}", (9.55, by, 1.55), 0.18, 0.18, "STEEL_DARK", vertices=12)

# bay side rail / low fence on the +Y edge of bay next to entrance lane
for i, fx in enumerate((3.6, 5.2, 6.8, 8.4)):
    pc.add_box(f"bay_fence_post_{i}", (fx, 0.15, 1.32), (0.1, 0.1, 1.04), "STEEL_DARK", bevel=0.01)
pc.add_box("bay_fence_top", (6.0, 0.15, 1.8), (5.0, 0.09, 0.09), "STEEL_LIGHT", bevel=0.02)
pc.add_box("bay_fence_mid", (6.0, 0.15, 1.38), (5.0, 0.07, 0.07), "STEEL_LIGHT", bevel=0.01)
pc.add_box("bay_fence_kick", (6.0, 0.15, 1.0), (5.0, 0.07, 0.2), "HAZARD", bevel=0.01)

# junction box + electrical conduit on hall front near bay
pc.add_box("jbox", (3.18, 0.35, 3.4), (0.28, 0.7, 0.9), "STEEL", bevel=0.04)
pc.add_box("jbox_light", (3.35, 0.35, 3.6), (0.08, 0.32, 0.14), "CYAN_LIGHT", bevel=0.02)
pc.add_cyl("conduit", (3.18, 0.35, 6.0), 0.07, 4.3, "STEEL_DARK", vertices=8)

pc.finish_asset("a_ore_refinery")
