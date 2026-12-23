"""Build Allied construction yard (a_construction_yard) -> .blend/.glb/preview/top.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_bld_a_construction_yard.py
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import p0_common as pc

R = math.radians


def pipe(name, p1, p2, radius, mat, vertices=10, bevel=0.0):
    a = Vector(p1)
    b = Vector(p2)
    d = b - a
    rot = d.to_track_quat("Z", "Y").to_euler()
    return pc.add_cyl(name, (a + b) * 0.5, radius, d.length, mat, rot=rot, vertices=vertices, bevel=bevel)


def beam(name, p1, p2, width, height, mat, bevel=0.0):
    a = Vector(p1)
    b = Vector(p2)
    d = b - a
    rot = d.to_track_quat("Z", "Y").to_euler()
    return pc.add_box(name, (a + b) * 0.5, (width, height, d.length), mat, bevel=bevel, rot=rot)


def hazard_x(nm, fx, s, y0, y1, z, h, thick=0.12, n=8):
    L = y1 - y0
    cx = fx + s * thick * 0.5
    for i in range(n):
        m = "HAZARD" if i % 2 == 0 else "BLACK"
        pc.add_box(f"{nm}_{i}", (cx, y0 + (i + 0.5) * L / n, z), (thick, L / n, h), m, 0.03)


def hazard_y(nm, fy, s, x0, x1, z, h, thick=0.12, n=8):
    L = x1 - x0
    cy = fy + s * thick * 0.5
    for i in range(n):
        m = "HAZARD" if i % 2 == 0 else "BLACK"
        pc.add_box(f"{nm}_{i}", (x0 + (i + 0.5) * L / n, cy, z), (L / n, thick, h), m, 0.03)


def win_x(nm, fx, s, y, z, w, h, mull=1, glass="GLASS", frame="STEEL_DARK", sill="ALLIED_BLUE_DARK"):
    pc.add_box(nm + "_fr", (fx + s * 0.07, y, z), (0.34, w + 0.34, h + 0.34), frame, 0.05)
    pc.add_box(nm + "_gl", (fx + s * 0.16, y, z), (0.3, w, h), glass, 0.0)
    for i in range(mull):
        yy = y - w / 2 + (i + 1) * w / (mull + 1)
        pc.add_box(f"{nm}_mv{i}", (fx + s * 0.27, yy, z), (0.12, 0.12, h), frame, 0.0)
    pc.add_box(nm + "_mh", (fx + s * 0.27, y, z), (0.12, w, 0.12), frame, 0.0)
    if sill:
        pc.add_box(nm + "_sl", (fx + s * 0.14, y, z - h / 2 - 0.17), (0.5, w + 0.5, 0.22), sill, 0.05)


def win_y(nm, fy, s, x, z, w, h, mull=1, glass="GLASS", frame="STEEL_DARK", sill="ALLIED_BLUE_DARK"):
    pc.add_box(nm + "_fr", (x, fy + s * 0.07, z), (w + 0.34, 0.34, h + 0.34), frame, 0.05)
    pc.add_box(nm + "_gl", (x, fy + s * 0.16, z), (w, 0.3, h), glass, 0.0)
    for i in range(mull):
        xx = x - w / 2 + (i + 1) * w / (mull + 1)
        pc.add_box(f"{nm}_mv{i}", (xx, fy + s * 0.27, z), (0.12, 0.12, h), frame, 0.0)
    pc.add_box(nm + "_mh", (x, fy + s * 0.27, z), (w, 0.12, 0.12), frame, 0.0)
    if sill:
        pc.add_box(nm + "_sl", (x, fy + s * 0.14, z - h / 2 - 0.17), (w + 0.5, 0.5, 0.22), sill, 0.05)


def door_y(nm, fy, s, x, z0, w, h, frame="ALLIED_BLUE_DARK", leaf="GUNMETAL", leaf2=None):
    zc = z0 + h / 2
    pc.add_box(nm + "_fr", (x, fy + s * 0.1, zc), (w + 0.6, 0.4, h + 0.3), frame, 0.08)
    lw = w / 2 - 0.06
    for i, dx in enumerate((-(w / 4 + 0.02), (w / 4 + 0.02))):
        m = leaf if (i == 0 or leaf2 is None) else leaf2
        pc.add_box(f"{nm}_lf{i}", (x + dx, fy + s * 0.26, zc), (lw, 0.2, h - 0.12), m, 0.05)
        pc.add_box(f"{nm}_rb{i}a", (x + dx, fy + s * 0.37, z0 + h * 0.26), (lw * 0.78, 0.06, 0.16), "STEEL_DARK", 0.0)
        pc.add_box(f"{nm}_rb{i}b", (x + dx, fy + s * 0.37, z0 + h * 0.74), (lw * 0.78, 0.06, 0.16), "STEEL_DARK", 0.0)
    pc.add_box(nm + "_hd", (x, fy + s * 0.42, z0 + h * 0.48), (0.16, 0.14, 0.5), "STEEL_LIGHT", 0.03)
    pc.add_box(nm + "_ml", (x, fy + s * 0.14, z0 + h + 0.2), (w + 0.9, 0.55, 0.28), "CONCRETE_LIGHT", 0.06)


def star_x(nm, fx, s, y, z, r, mat="ALLIED_BLUE_LIGHT", back="IVORY_LIGHT"):
    rot = (0.0, 0.0, math.pi / 2.0)
    pc.add_star(nm + "_b", (fx + s * 0.07, y, z), r * 1.22, 0.14, back, rot=rot)
    pc.add_star(nm, (fx + s * 0.22, y, z), r, 0.2, mat, rot=rot)


def barrel(nm, x, y, z0, mat="ALLIED_BLUE_DARK", r=0.4, h=1.1, band="STEEL_DARK"):
    pc.add_cyl(nm, (x, y, z0 + h / 2), r, h, mat, vertices=12, bevel=0.04)
    for i, z in enumerate((0.3, 0.72)):
        pc.add_cyl(f"{nm}_b{i}", (x, y, z0 + h * z), r + 0.035, 0.12, band, vertices=12)


def crate(nm, x, y, z0, sx, sy, sz, mat="WOOD", strap="STEEL_DARK"):
    pc.add_box(nm, (x, y, z0 + sz / 2), (sx, sy, sz), mat, 0.08)
    for i, dx in enumerate((-sx * 0.3, sx * 0.3)):
        pc.add_box(f"{nm}_s{i}", (x + dx, y, z0 + sz / 2), (0.12, sy + 0.06, sz + 0.06), strap, 0.02)


def roof_vent(nm, x, y, z, r=0.55):
    pc.add_cyl(nm, (x, y, z + r * 0.9), r, r * 1.9, "STEEL_DARK", vertices=12)
    pc.add_cyl(nm + "_c", (x, y, z + r * 1.95), r * 0.78, r * 0.2, "STEEL_LIGHT", vertices=12, bevel=0.04)
    pc.add_cone(nm + "_k", (x, y, z + r * 2.2), r * 0.7, r * 0.15, r * 0.3, "STEEL_DARK", vertices=12)


def railing_y(nm, x, y0, y1, z0, h, posts, mat="STEEL_DARK"):
    for i in range(posts):
        y = y0 + (y1 - y0) * i / max(posts - 1, 1)
        pc.add_box(f"{nm}_p{i}", (x, y, z0 + h * 0.5), (0.11, 0.11, h), mat, 0.0)
    L = abs(y1 - y0)
    yc = (y0 + y1) * 0.5
    pc.add_box(nm + "_t", (x, yc, z0 + h), (0.13, L, 0.12), mat, 0.02)
    pc.add_box(nm + "_m", (x, yc, z0 + h * 0.55), (0.09, L, 0.08), "STEEL", 0.0)


def railing_x(nm, y, x0, x1, z0, h, posts, mat="STEEL_DARK"):
    for i in range(posts):
        x = x0 + (x1 - x0) * i / max(posts - 1, 1)
        pc.add_box(f"{nm}_p{i}", (x, y, z0 + h * 0.5), (0.11, 0.11, h), mat, 0.0)
    L = abs(x1 - x0)
    xc = (x0 + x1) * 0.5
    pc.add_box(nm + "_t", (xc, y, z0 + h), (L, 0.13, 0.12), mat, 0.02)
    pc.add_box(nm + "_m", (xc, y, z0 + h * 0.55), (L, 0.09, 0.08), "STEEL", 0.0)


def build():
    pc.reset_scene()
    Z = 0.8
    BZ = 1.04

    # ---------------- foundation slab ----------------
    pc.add_box("cy_slab", (0, 0, 0.4), (24, 22, 0.8), "CONCRETE_DARK", 0.25)
    for i, x in enumerate((-8.4, -4.2, 0.0, 4.2, 8.4)):
        pc.add_box(f"cy_seam_x{i}", (x, 0, 0.815), (0.13, 21.3, 0.05), "GRIME", 0.0)
    for i, y in enumerate((-7.2, -2.4, 2.4, 7.2)):
        pc.add_box(f"cy_seam_y{i}", (0, y, 0.815), (23.3, 0.13, 0.05), "GRIME", 0.0)
    for i, (x, y) in enumerate(((3.2, 3.6), (6.6, 5.0), (10.6, -9.4), (-10.8, -9.6), (-10.8, 9.6))):
        pc.add_box(f"cy_deck_panel{i}", (x, y, 0.84), (2.8, 2.4, 0.08), "CONCRETE", 0.04)

    # ---------------- rear main hall ----------------
    HX, HY = -5.6, -0.2
    pc.add_box("cy_hall", (HX, HY, 5.1), (11.0, 15.6, 8.6), "IVORY", 0.3)
    pc.add_box("cy_hall_base", (HX, HY, 1.55), (11.5, 16.1, 1.5), "CONCRETE_DARK", 0.15)
    pc.add_box("cy_hall_band", (HX, HY, 8.5), (11.24, 15.84, 0.75), "ALLIED_BLUE", 0.1)
    pc.add_box("cy_hall_cornice", (HX, HY, 9.24), (11.5, 16.1, 0.36), "CONCRETE_LIGHT", 0.08)
    pc.add_box("cy_hall_roof", (HX, HY, 9.62), (11.4, 16.0, 0.5), "CONCRETE_DARK", 0.1)
    # parapet
    pc.add_box("cy_par_f", (0.0, HY, 10.0), (0.3, 15.6, 0.5), "ALLIED_BLUE", 0.06)
    pc.add_box("cy_par_b", (-11.2, HY, 10.0), (0.3, 15.6, 0.5), "CONCRETE_LIGHT", 0.06)
    pc.add_box("cy_par_py", (HX, 7.6, 10.0), (11.0, 0.3, 0.5), "CONCRETE_LIGHT", 0.06)
    pc.add_box("cy_par_ny", (HX, -8.0, 10.0), (11.0, 0.3, 0.5), "CONCRETE_LIGHT", 0.06)
    # band rivets
    for i in range(17):
        pc.add_box(f"cy_hriv_y{i}", (-10.8 + i * 0.64, -8.15, 8.5), (0.16, 0.1, 0.16), "STEEL_LIGHT", 0.03)
    for i in range(10):
        pc.add_box(f"cy_hriv_py{i}", (-10.75 + i * 0.68, 7.75, 8.5), (0.16, 0.1, 0.16), "STEEL_LIGHT", 0.03)
    # -Y wall pilasters + windows
    for i, x in enumerate((-10.5, -8.25, -5.95, -3.65, -1.35)):
        pc.add_box(f"cy_hpil{i}", (x, -8.08, 5.1), (0.6, 0.42, 6.1), "CONCRETE_LIGHT", 0.08)
    for i, x in enumerate((-9.38, -7.1, -4.8, -2.5)):
        win_y(f"cy_hw{i}", -8.0, -1, x, 5.75, 1.2, 2.35, mull=1)
    # wall pipe run (-Y)
    pipe("cy_wpipe", (-10.85, -8.42, 3.1), (-1.45, -8.42, 3.1), 0.24, "STEEL")
    for i, x in enumerate((-9.6, -6.8, -3.9, -1.45)):
        pc.add_box(f"cy_wpipe_cl{i}", (x, -8.2, 3.1), (0.26, 0.62, 0.56), "STEEL_DARK", 0.03)
    pc.add_sphere("cy_wpipe_el", (-1.45, -8.42, 3.1), 0.3, "STEEL_DARK", segments=10, rings=6)
    pipe("cy_wpipe_dn", (-1.45, -8.42, 3.1), (-1.45, -8.42, 0.86), 0.24, "STEEL")
    pc.add_box("cy_wpipe_valve", (-6.8, -8.45, 3.1), (0.56, 0.62, 0.62), "ALLIED_BLUE_LIGHT", 0.08)
    pc.add_cyl("cy_wpipe_stem", (-6.8, -8.5, 3.62), 0.08, 0.5, "STEEL_DARK", vertices=8)
    pc.add_torus("cy_wpipe_wheel", (-6.8, -8.5, 3.9), 0.3, 0.07, "HAZARD", major_segments=16, minor_segments=6)
    # +Y wall
    for i, x in enumerate((-10.5, -8.25, -5.95)):
        pc.add_box(f"cy_hpil_py{i}", (x, 7.72, 5.1), (0.6, 0.42, 6.1), "CONCRETE_LIGHT", 0.08)
    for i, x in enumerate((-9.4, -7.1, -4.8)):
        win_y(f"cy_hw_py{i}", 7.6, 1, x, 5.65, 1.2, 2.35, mull=1)
    # -X wall
    for i, y in enumerate((-6.4, -2.6, 1.2, 5.0)):
        pc.add_box(f"cy_hpil_b{i}", (-11.12, y, 5.1), (0.42, 0.6, 6.1), "CONCRETE_LIGHT", 0.08)
    for i, y in enumerate((-4.5, -0.7, 3.1)):
        win_x(f"cy_hw_b{i}", -11.1, -1, y, 5.65, 1.5, 2.35, mull=1)
    for i, yy in enumerate((-6.5, 0.2, 3.6)):
        pc.add_box(f"cy_louv{i}", (-11.22, yy, 3.6), (0.2, 1.8, 1.5), "STEEL_DARK", 0.05)
        for k in range(4):
            pc.add_box(f"cy_louv{i}_s{k}", (-11.34, yy, 3.1 + k * 0.34), (0.08, 1.6, 0.12), "STEEL", 0.0)
    # front pipes rising from bay roof to hall roof
    for i, y in enumerate((2.15, 2.72)):
        pc.add_cyl(f"cy_fpipe{i}", (0.18, y, 8.38), 0.19, 3.06, "STEEL_LIGHT", vertices=10)
        pc.add_cyl(f"cy_fpipe_el{i}", (0.18, y, 9.72), 0.26, 0.26, "STEEL_DARK", axis="X", vertices=10)
        for k, z in enumerate((7.35, 9.15)):
            pc.add_box(f"cy_fpipe_cl{i}{k}", (0.08, y, z), (0.5, 0.52, 0.18), "STEEL_DARK", 0.03)

    # hall roof equipment (surface z=9.87)
    RZ = 9.87
    pc.add_box("cy_ac1", (-9.2, 3.4, RZ + 0.65), (3.0, 2.4, 1.3), "STEEL", 0.12)
    for j in range(4):
        pc.add_box(f"cy_ac1_s{j}", (-10.2 + j * 0.66, 3.4, RZ + 1.34), (0.28, 2.0, 0.07), "BLACK", 0.0)
    pc.add_box("cy_ac1_b", (-9.2, 3.4, RZ + 0.12), (3.2, 2.6, 0.24), "STEEL_DARK", 0.05)
    pipe("cy_ac1_pipe", (-7.65, 3.4, RZ + 0.35), (-5.2, 3.4, RZ + 0.35), 0.28, "STEEL_LIGHT")
    pc.add_cyl("cy_ac1_pipe_dn", (-5.2, 3.4, RZ + 0.18), 0.32, 0.36, "STEEL_DARK", vertices=10)
    pc.add_box("cy_ac2", (-9.4, -5.4, RZ + 0.55), (2.4, 2.8, 1.1), "STEEL_DARK", 0.1)
    hazard_x("cy_ac2_hz", -8.2, 1, -6.5, -4.3, RZ + 0.55, 0.34, 0.09, 5)
    for j in range(3):
        pc.add_box(f"cy_ac2_s{j}", (-9.4, -6.3 + j * 0.9, RZ + 1.13), (1.9, 0.3, 0.07), "BLACK", 0.0)
    roof_vent("cy_rv0", -8.0, 0.4, RZ, 0.55)
    roof_vent("cy_rv1", -2.5, -2.1, RZ, 0.5)
    roof_vent("cy_rv2", -2.4, 1.3, RZ, 0.5)
    pc.add_box("cy_sky_fr", (-6.3, -1.4, RZ + 0.16), (4.0, 1.6, 0.32), "STEEL_DARK", 0.06)
    pc.add_box("cy_sky_gl", (-6.3, -1.4, RZ + 0.3), (3.6, 1.2, 0.14), "GLASS", 0.0)
    for j in range(4):
        pc.add_box(f"cy_sky_bar{j}", (-8.0 + j * 1.13, -1.4, RZ + 0.38), (0.12, 1.6, 0.1), "STEEL_DARK", 0.0)
    pc.add_box("cy_hatch", (-7.2, 5.4, RZ + 0.14), (1.1, 1.1, 0.28), "STEEL", 0.05)
    railing_y("cy_roof_rail", -0.12, -7.3, 2.9, 10.25, 0.8, 6)

    # ---------------- command tower ----------------
    tx, ty = -1.6, 6.0
    pc.add_box("cy_tw_plinth", (tx, ty, 1.6), (5.4, 5.4, 1.6), "CONCRETE_DARK", 0.15)
    pc.add_box("cy_tw_shaft", (tx, ty, 6.0), (4.8, 4.8, 10.4), "CONCRETE_LIGHT", 0.25)
    pc.add_box("cy_tw_belt", (tx, ty, 3.15), (5.06, 5.06, 0.7), "ALLIED_BLUE", 0.1)
    pc.add_box("cy_tw_topbelt", (tx, ty, 10.75), (5.06, 5.06, 0.45), "ALLIED_BLUE", 0.08)
    for j, (dx, dy) in enumerate(((-2.2, -2.2), (2.2, -2.2), (-2.2, 2.2), (2.2, 2.2))):
        pc.add_box(f"cy_tw_rib{j}", (tx + dx, ty + dy, 6.1), (0.55, 0.55, 10.2), "IVORY_LIGHT", 0.08)
    for j, wy in enumerate((4.9, 7.1)):
        for k, wz in enumerate((6.2, 8.6)):
            win_x(f"cy_tw_w{j}{k}", 0.8, 1, wy, wz, 0.62, 1.85, mull=0)
    for j, wx in enumerate((-2.5, -0.7)):
        for k, wz in enumerate((6.2, 8.6)):
            win_y(f"cy_tw_wy{j}{k}", 8.4, 1, wx, wz, 0.62, 1.85, mull=0)
    star_x("cy_tw_star", 0.8, 1, 6.0, 9.88, 0.7)
    # entrance +Y
    door_y("cy_tw_door", 8.4, 1, tx, Z, 1.25, 2.45)
    pc.add_box("cy_tw_step", (tx, 9.05, 0.92), (2.1, 1.0, 0.24), "CONCRETE_LIGHT", 0.05)
    hazard_y("cy_tw_step_hz", 9.55, 1, -2.5, -0.7, 0.92, 0.12, 0.08, 6)
    for j, wx in enumerate((-3.0, -0.15)):
        win_y(f"cy_tw_wyl{j}", 8.4, 1, wx, 4.1, 0.55, 1.5, mull=0)
    # observation deck
    pc.add_box("cy_tw_deck", (tx, ty, 11.4), (6.2, 6.2, 0.5), "CONCRETE_DARK", 0.12)
    pc.add_box("cy_tw_obs", (tx, ty, 12.75), (5.4, 5.4, 2.2), "IVORY", 0.15)
    pc.add_box("cy_tw_obsl", (tx, ty, 12.05), (5.46, 5.46, 0.55), "ALLIED_BLUE", 0.08)
    # +X glass
    pc.add_box("cy_tw_gl_x", (1.17, ty, 13.05), (0.16, 4.6, 1.0), "GLASS", 0.0)
    for j, dy in enumerate((-1.55, -0.5, 0.5, 1.55)):
        pc.add_box(f"cy_tw_glx_m{j}", (1.26, ty + dy, 13.05), (0.14, 0.14, 1.1), "STEEL_DARK", 0.0)
    for j, z in enumerate((12.48, 13.62)):
        pc.add_box(f"cy_tw_glx_r{j}", (1.25, ty, z), (0.18, 4.9, 0.16), "STEEL_DARK", 0.03)
    # +Y glass
    pc.add_box("cy_tw_gl_py", (tx, 8.77, 13.05), (4.6, 0.16, 1.0), "GLASS", 0.0)
    for j, dx in enumerate((-1.55, -0.5, 0.5, 1.55)):
        pc.add_box(f"cy_tw_glpy_m{j}", (tx + dx, 8.86, 13.05), (0.14, 0.14, 1.1), "STEEL_DARK", 0.0)
    for j, z in enumerate((12.48, 13.62)):
        pc.add_box(f"cy_tw_glpy_r{j}", (tx, 8.85, z), (4.9, 0.18, 0.16), "STEEL_DARK", 0.03)
    # -Y glass
    pc.add_box("cy_tw_gl_ny", (tx, 3.23, 13.05), (4.6, 0.16, 1.0), "GLASS", 0.0)
    for j, dx in enumerate((-1.55, 0.0, 1.55)):
        pc.add_box(f"cy_tw_glny_m{j}", (tx + dx, 3.14, 13.05), (0.14, 0.14, 1.1), "STEEL_DARK", 0.0)
    for j, z in enumerate((12.48, 13.62)):
        pc.add_box(f"cy_tw_glny_r{j}", (tx, 3.15, z), (4.9, 0.18, 0.16), "STEEL_DARK", 0.03)
    # -X glass
    pc.add_box("cy_tw_gl_nx", (-4.37, ty, 13.05), (0.16, 4.6, 1.0), "GLASS", 0.0)
    for j, dy in enumerate((-1.55, 0.0, 1.55)):
        pc.add_box(f"cy_tw_glnx_m{j}", (-4.46, ty + dy, 13.05), (0.14, 0.14, 1.1), "STEEL_DARK", 0.0)
    for j, z in enumerate((12.48, 13.62)):
        pc.add_box(f"cy_tw_glnx_r{j}", (-4.45, ty, z), (0.18, 4.9, 0.16), "STEEL_DARK", 0.03)
    # obs trim + roof
    pc.add_box("cy_tw_trim", (tx, ty, 13.97), (5.9, 5.9, 0.3), "STEEL_DARK", 0.06)
    pc.add_box("cy_tw_roof", (tx, ty, 14.35), (6.4, 6.4, 0.55), "CONCRETE_DARK", 0.12)
    pc.add_box("cy_tw_par_f", (tx + 3.0, ty, 14.75), (0.2, 6.2, 0.35), "ALLIED_BLUE", 0.05)
    pc.add_box("cy_tw_par_py", (tx, ty + 3.0, 14.75), (6.2, 0.2, 0.35), "ALLIED_BLUE", 0.05)
    pc.add_box("cy_tw_par_ny", (tx, ty - 3.0, 14.75), (6.2, 0.2, 0.35), "ALLIED_BLUE", 0.05)
    # roof detail
    pc.add_box("cy_tw_ac", (-2.9, 7.3, 14.95), (1.8, 1.4, 0.7), "STEEL", 0.08)
    for j in range(3):
        pc.add_box(f"cy_tw_ac_s{j}", (-3.45 + j * 0.55, 7.3, 15.33), (0.24, 1.2, 0.06), "BLACK", 0.0)
    pc.add_cyl("cy_tw_mast", (0.5, 5.1, 15.5), 0.12, 1.75, "STEEL_DARK", vertices=8)
    pc.add_cyl("cy_tw_mast_b", (0.5, 5.1, 14.85), 0.34, 0.5, "STEEL_DARK", vertices=8)
    pc.add_box("cy_tw_mast_x0", (0.5, 5.1, 15.7), (0.75, 0.07, 0.07), "STEEL_DARK", 0.0)
    pc.add_box("cy_tw_mast_x1", (0.5, 5.1, 16.0), (0.5, 0.07, 0.07), "STEEL_DARK", 0.0)
    pc.add_sphere("cy_tw_beacon", (0.5, 5.1, 16.44), 0.18, "ORANGE", segments=10, rings=6)
    pc.add_cyl("cy_tw_ant2", (-3.3, 4.7, 15.35), 0.06, 1.5, "STEEL_DARK", vertices=6)
    pc.add_sphere("cy_tw_ant2_tip", (-3.3, 4.7, 16.15), 0.11, "ORANGE", segments=8, rings=5)
    pc.add_cyl("cy_tw_dish_ped", (-0.7, 7.7, 14.95), 0.15, 0.9, "STEEL_DARK", vertices=8)
    pc.add_cone("cy_tw_dish", (-0.6, 7.7, 15.72), 0.24, 1.0, 0.58, "IVORY_LIGHT", vertices=14, rot=(0.0, R(58), 0.0))
    pc.add_cyl("cy_tw_dish_feed", (-0.08, 7.7, 16.13), 0.07, 0.58, "STEEL_DARK", vertices=6, rot=(0.0, R(58), 0.0))
    pc.add_box("cy_tw_hatch", (-3.6, 6.2, 14.72), (1.0, 1.0, 0.22), "STEEL", 0.05)
    railing_y("cy_tw_rail", 1.35, 3.4, 8.6, 14.62, 0.7, 5)

    # ---------------- vehicle bay ----------------
    bx0, bw = 1.55, 0.7
    pc.add_box("cy_bay_pad", (5.3, -3.4, 0.92), (8.8, 9.8, 0.24), "CONCRETE_LIGHT", 0.06)
    pc.add_box("cy_bay_back", (bx0, -3.4, 3.69), (0.7, 9.6, 5.3), "IVORY", 0.15)
    pc.add_box("cy_bay_wp", (5.95, 1.2, 3.69), (8.1, 0.8, 5.3), "IVORY", 0.15)
    pc.add_box("cy_bay_wn", (5.95, -8.0, 3.69), (8.1, 0.8, 5.3), "IVORY", 0.15)
    pc.add_box("cy_bay_base_b", (bx0, -3.4, 1.6), (0.86, 9.8, 1.2), "CONCRETE_DARK", 0.08)
    pc.add_box("cy_bay_base_p", (5.95, 1.2, 1.6), (8.3, 0.98, 1.2), "CONCRETE_DARK", 0.08)
    pc.add_box("cy_bay_base_n", (5.95, -8.0, 1.6), (8.3, 0.98, 1.2), "CONCRETE_DARK", 0.08)
    pc.add_box("cy_bay_belt_p", (5.95, 1.2, 5.85), (8.14, 0.88, 0.42), "ALLIED_BLUE", 0.06)
    pc.add_box("cy_bay_belt_n", (5.95, -8.0, 5.85), (8.14, 0.88, 0.42), "ALLIED_BLUE", 0.06)
    pc.add_box("cy_bay_belt_b", (bx0, -3.4, 5.85), (0.8, 9.68, 0.42), "ALLIED_BLUE", 0.06)
    pc.add_box("cy_bay_roof", (5.85, -3.4, 6.59), (9.2, 10.2, 0.5), "CONCRETE_DARK", 0.12)
    pc.add_box("cy_bay_fascia", (10.28, -3.4, 6.55), (0.36, 10.5, 1.05), "ALLIED_BLUE", 0.1)
    pc.add_box("cy_bay_fascia_cap", (10.28, -3.4, 7.12), (0.46, 10.6, 0.16), "IVORY_LIGHT", 0.04)
    hazard_x("cy_bay_fhz_a", 10.46, 1, -8.2, -6.9, 6.55, 0.6, 0.1, 4)
    hazard_x("cy_bay_fhz_b", 10.46, 1, 0.1, 1.4, 6.55, 0.6, 0.1, 4)
    star_x("cy_bay_star", 10.44, 1, -3.4, 6.58, 0.52)
    pc.add_box("cy_bay_header", (9.85, -3.4, 5.72), (0.85, 8.6, 0.8), "STEEL_DARK", 0.1)
    hazard_y("cy_bay_hhz", 10.28, 1, -7.4, 0.6, 5.72, 0.44, 0.1, 14)
    pc.add_box("cy_bay_black", (2.0, -3.4, 3.1), (0.2, 8.4, 4.2), "BLACK", 0.0)
    for i in range(5):
        m = "GUNMETAL" if i % 2 == 0 else "STEEL"
        pc.add_box(f"cy_bay_slat{i}", (9.7, -3.4, 4.05 + i * 0.27), (0.16, 8.3, 0.24), m, 0.04)
    pc.add_box("cy_bay_slatbar", (9.68, -3.4, 3.92), (0.24, 8.4, 0.22), "STEEL_DARK", 0.04)
    for i, y in enumerate((-5.9, -1.0)):
        pc.add_box(f"cy_bay_slathz{i}", (9.82, y, 3.92), (0.06, 0.9, 0.16), "HAZARD", 0.0)
    for i, y in enumerate((0.62, -7.42)):
        pc.add_box(f"cy_bay_guide{i}", (9.7, y, 3.2), (0.34, 0.36, 4.6), "ALLIED_BLUE_DARK", 0.06)
    pc.add_box("cy_bay_strip", (9.6, -3.4, 1.06), (0.3, 8.4, 0.05), "STEEL_LIGHT", 0.0)
    # side wall windows
    for i, x in enumerate((3.6, 6.4)):
        win_y(f"cy_bay_wp{i}", 1.6, 1, x, 4.2, 1.4, 1.4, mull=1)
        win_y(f"cy_bay_wn{i}", -8.4, -1, x, 4.2, 1.4, 1.4, mull=1)
    for i, x in enumerate((2.4, 5.0, 7.6)):
        pc.add_box(f"cy_bay_pil_p{i}", (x, 1.62, 4.25), (0.5, 0.3, 4.5), "CONCRETE_LIGHT", 0.06)
        pc.add_box(f"cy_bay_pil_n{i}", (x, -8.42, 4.25), (0.5, 0.3, 4.5), "CONCRETE_LIGHT", 0.06)
    # floor hazard strip at entrance
    hazard_x("cy_bay_hzfl", 8.85, 1, -7.3, 0.5, 1.075, 0.08, 0.55, 8)
    # interior props
    crate("cy_bcrate0", 3.5, -6.1, BZ, 1.4, 1.4, 1.2)
    crate("cy_bcrate1", 3.5, -6.05, BZ + 1.2, 1.0, 1.0, 0.85, mat="OLIVE_DARK")
    crate("cy_bcrate2", 3.4, 0.0, BZ, 1.15, 1.1, 1.0, mat="IVORY_DARK")
    barrel("cy_bbar0", 3.15, -0.95, BZ, r=0.36, h=1.0)
    barrel("cy_bbar1", 3.95, -0.95, BZ, mat="OLIVE_DARK", r=0.36, h=1.0)
    pc.add_box("cy_bbm0", (4.4, -2.6, BZ + 0.1), (0.46, 4.6, 0.2), "STEEL", 0.04)
    pc.add_box("cy_bbm1", (4.4, -2.6, BZ + 0.3), (0.46, 4.6, 0.2), "STEEL_DARK", 0.04)
    pc.add_box("cy_bbm2", (4.95, -2.4, BZ + 0.1), (0.4, 4.2, 0.2), "STEEL_LIGHT", 0.04)
    # bay roof equipment
    pc.add_box("cy_bay_ac", (4.2, 0.7, 7.15), (2.2, 1.8, 0.62), "STEEL", 0.08)
    for j in range(3):
        pc.add_box(f"cy_bay_ac_s{j}", (3.6 + j * 0.6, 0.7, 7.48), (0.28, 1.5, 0.06), "BLACK", 0.0)
    roof_vent("cy_bay_rv", 7.6, -6.2, 6.84, 0.55)
    roof_vent("cy_bay_rv2", 3.6, -5.6, 6.84, 0.46)
    railing_y("cy_bay_rail", 10.2, -8.1, 1.3, 6.84, 0.72, 5)
    pipe("cy_bay_rpipe", (5.5, -6.8, 7.12), (7.0, -6.8, 7.12), 0.2, "STEEL_LIGHT")

    # ---------------- roof-mounted telescopic crane ----------------
    cx, cy = -4.2, -4.8
    pc.add_box("cy_cr_ped", (cx, cy, 10.5), (1.9, 1.9, 1.3), "CONCRETE", 0.12)
    pc.add_cyl("cy_cr_table", (cx, cy, 11.34), 1.05, 0.36, "STEEL", vertices=16)
    pc.add_box("cy_cr_turret", (-4.5, cy, 12.0), (2.0, 1.8, 1.3), "STEEL", 0.12)
    pc.add_box("cy_cr_turband", (-4.5, cy, 12.12), (2.06, 1.86, 0.3), "ALLIED_BLUE", 0.04)
    pc.add_box("cy_cr_cab", (-3.2, cy, 12.15), (1.4, 1.5, 1.4), "STEEL_DARK", 0.1)
    pc.add_box("cy_cr_cabgl", (-2.47, cy, 12.32), (0.12, 1.1, 0.6), "GLASS", 0.0)
    pc.add_box("cy_cr_cabtop", (-3.2, cy, 12.93), (1.6, 1.7, 0.16), "ALLIED_BLUE", 0.05)
    pc.add_box("cy_cr_cw", (-6.0, cy, 11.75), (1.5, 1.9, 1.25), "CONCRETE_DARK", 0.12)
    hazard_x("cy_cr_cwhz", -6.75, -1, -5.55, -4.05, 11.75, 0.4, 0.08, 5)
    pc.add_box("cy_cr_apex", (-4.3, cy, 13.4), (0.36, 0.36, 1.9), "STEEL_DARK", 0.05)
    # telescopic boom sections
    beam("cy_cr_boom0", (-4.0, cy, 12.45), (1.2, cy + 0.14, 13.95), 0.95, 0.86, "STEEL_DARK", 0.06)
    beam("cy_cr_boom0b", (-3.0, cy + 0.04, 12.68), (-2.1, cy + 0.09, 12.91), 1.0, 0.92, "ALLIED_BLUE", 0.04)
    beam("cy_cr_boom1", (0.95, cy + 0.13, 13.92), (4.95, cy + 0.3, 14.92), 0.72, 0.66, "STEEL", 0.05)
    beam("cy_cr_boom2", (4.7, cy + 0.29, 14.86), (7.85, cy + 0.42, 15.46), 0.52, 0.48, "STEEL_LIGHT", 0.04)
    pc.add_box("cy_cr_head", (7.85, cy + 0.42, 15.44), (0.56, 0.72, 0.6), "STEEL_DARK", 0.06)
    pc.add_cyl("cy_cr_pulley", (7.95, cy + 0.42, 15.22), 0.27, 0.3, "STEEL_LIGHT", axis="Y", vertices=12)
    beam("cy_cr_pendant", (-4.3, cy, 14.28), (2.6, cy + 0.22, 14.72), 0.07, 0.07, "STEEL_DARK")
    for s in (-1, 1):
        yy = cy + s * 0.55
        pipe(f"cy_cr_hyd{s}", (-3.2, yy, 11.3), (-0.9, yy, 12.3), 0.17, "STEEL_LIGHT", vertices=10)
        pipe(f"cy_cr_rod{s}", (-0.9, yy, 12.3), (0.9, yy, 13.3), 0.09, "STEEL", vertices=8)
    # hoist cable + hook + lifted girder
    hx, hy = 7.95, cy + 0.42
    pc.add_cyl("cy_cr_cable", (hx, hy, 13.25), 0.05, 3.9, "STEEL_DARK", vertices=6)
    pc.add_box("cy_cr_hookblk", (hx, hy, 11.05), (0.62, 0.5, 0.62), "HAZARD", 0.08)
    pc.add_torus("cy_cr_hook", (hx, hy, 10.46), 0.2, 0.06, "STEEL_DARK", rot=(R(90), 0, 0), major_segments=16, minor_segments=6)
    beam("cy_cr_sling0", (hx, hy, 10.8), (hx - 0.95, hy, 10.0), 0.06, 0.06, "STEEL_DARK")
    beam("cy_cr_sling1", (hx, hy, 10.8), (hx + 0.95, hy, 10.0), 0.06, 0.06, "STEEL_DARK")
    pc.add_box("cy_cr_load", (hx, hy, 9.75), (2.9, 0.7, 0.45), "STEEL_LIGHT", 0.08)
    pc.add_box("cy_cr_load_s", (hx, hy, 9.75), (0.62, 0.76, 0.5), "ALLIED_BLUE", 0.04)
    pc.add_box("cy_cr_load_h0", (hx - 1.3, hy, 9.75), (0.12, 0.74, 0.48), "BLACK", 0.0)
    pc.add_box("cy_cr_load_h1", (hx + 1.3, hy, 9.75), (0.12, 0.74, 0.48), "BLACK", 0.0)

    # ---------------- front apron props ----------------
    crate("cy_crate0", 9.9, 3.5, Z, 1.45, 1.45, 1.35)
    crate("cy_crate1", 9.9, 3.5, Z + 1.37, 1.05, 1.05, 0.9, mat="OLIVE_DARK")
    crate("cy_crate2", 10.15, 5.2, Z, 1.25, 1.2, 1.05, mat="IVORY_DARK")
    barrel("cy_barr0", 10.75, 2.35, Z)
    barrel("cy_barr1", 10.75, 3.2, Z)
    pc.add_box("cy_sign_post", (9.7, 7.0, 1.85), (0.22, 0.22, 1.9), "STEEL_DARK", 0.04)
    pc.add_box("cy_sign", (9.72, 7.0, 3.0), (0.14, 1.9, 0.8), "ALLIED_BLUE", 0.08)
    pc.add_box("cy_sign_in", (9.8, 7.0, 3.0), (0.06, 1.4, 0.36), "IVORY_LIGHT", 0.03)
    pc.add_star("cy_sign_star", (9.86, 7.0, 3.0), 0.14, 0.04, "ALLIED_BLUE", rot=(0.0, 0.0, math.pi / 2.0))
    for i, (y, m) in enumerate(((-7.4, "ALLIED_BLUE_LIGHT"), (-5.2, "HAZARD"), (-3.0, "ALLIED_BLUE_LIGHT"), (-0.8, "HAZARD"), (1.6, "ALLIED_BLUE_LIGHT"), (4.0, "HAZARD"))):
        pc.add_box(f"cy_bollard{i}", (11.45, y, 1.25), (0.42, 0.42, 0.9), "STEEL_DARK", 0.08)
        pc.add_box(f"cy_bollard_cap{i}", (11.45, y, 1.74), (0.46, 0.46, 0.14), m, 0.04)
    # low concrete blocks at rear corners
    for i, (x, y) in enumerate(((-11.1, -10.2), (-11.1, 10.0))):
        pc.add_box(f"cy_curb{i}", (x, y, 0.98), (1.6, 1.4, 0.4), "CONCRETE", 0.08)


def refit_preview(out_dir, margin=1.1, width=800, height=600):
    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        return
    mins, maxs = pc._mesh_bounds()
    center = (mins + maxs) * 0.5
    max_dim = max(maxs.x - mins.x, maxs.y - mins.y, maxs.z - mins.z, 1.0)
    direction = Vector((0.95, -1.15, 0.82)).normalized()
    cam.location = center + direction * (max_dim * 3.0 + 8.0)
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    rot = cam.rotation_euler.to_matrix()
    right = rot @ Vector((1.0, 0.0, 0.0))
    up = rot @ Vector((0.0, 1.0, 0.0))
    us, vs = [], []
    for px in (mins.x, maxs.x):
        for py in (mins.y, maxs.y):
            for pz in (mins.z, maxs.z):
                rel = Vector((px, py, pz)) - cam.location
                us.append(rel.dot(right))
                vs.append(rel.dot(up))
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    scale = max(u1 - u0, (v1 - v0) * width / height) * margin
    cam.location = cam.location + right * ((u0 + u1) * 0.5) + up * ((v0 + v1) * 0.5)
    cam.data.ortho_scale = max(scale, 3.0)
    pc._render(scene, os.path.join(out_dir, "preview.png"), width, height)


def main():
    build()
    out_dir = pc.finish_asset("a_construction_yard")
    refit_preview(out_dir)


if __name__ == "__main__":
    main()
