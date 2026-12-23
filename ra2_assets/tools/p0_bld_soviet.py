"""Build 5 Soviet P0 building assets and export .blend/.glb/preview/top.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_bld_soviet.py
"""
from __future__ import annotations

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import p0_common as pc

R = math.radians


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def mesh_object(name, verts, faces, mat, bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    pc.activate(ob)
    pc.finalize(ob, bevel)
    ob.data.materials.append(pc.make_material(mat))
    return ob


def gable_x(name, x0, x1, yc, hw, z0, za, mat, bevel=0.1):
    verts = [
        (x0, yc - hw, z0), (x0, yc + hw, z0), (x0, yc, za),
        (x1, yc - hw, z0), (x1, yc + hw, z0), (x1, yc, za),
    ]
    faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    return mesh_object(name, verts, faces, mat, bevel)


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


def rivets_x(nm, x, y0, y1, count, z, mat="STEEL_LIGHT", size=(0.16, 0.1, 0.16)):
    for i in range(count):
        y = y0 + (y1 - y0) * i / max(count - 1, 1)
        pc.add_box(f"{nm}_{i}", (x, y, z), size, mat, 0.03)


def rivets_y(nm, fx, y, z0, z1, count, mat="STEEL_LIGHT", size=(0.16, 0.1, 0.16)):
    for i in range(count):
        z = z0 + (z1 - z0) * i / max(count - 1, 1)
        pc.add_box(f"{nm}_{i}", (fx, y, z), size, mat, 0.03)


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


def win_x(nm, fx, s, y, z, w, h, mull=1, glass="GLASS", frame="STEEL_DARK", sill="CRIMSON_DARK"):
    pc.add_box(nm + "_fr", (fx + s * 0.07, y, z), (0.34, w + 0.34, h + 0.34), frame, 0.05)
    pc.add_box(nm + "_gl", (fx + s * 0.16, y, z), (0.3, w, h), glass, 0.0)
    for i in range(mull):
        yy = y - w / 2 + (i + 1) * w / (mull + 1)
        pc.add_box(f"{nm}_mv{i}", (fx + s * 0.27, yy, z), (0.12, 0.12, h), frame, 0.0)
    pc.add_box(nm + "_mh", (fx + s * 0.27, y, z), (0.12, w, 0.12), frame, 0.0)
    if sill:
        pc.add_box(nm + "_sl", (fx + s * 0.14, y, z - h / 2 - 0.17), (0.5, w + 0.5, 0.22), sill, 0.05)


def win_y(nm, fy, s, x, z, w, h, mull=1, glass="GLASS", frame="STEEL_DARK", sill="CRIMSON_DARK"):
    pc.add_box(nm + "_fr", (x, fy + s * 0.07, z), (w + 0.34, 0.34, h + 0.34), frame, 0.05)
    pc.add_box(nm + "_gl", (x, fy + s * 0.16, z), (w, 0.3, h), glass, 0.0)
    for i in range(mull):
        xx = x - w / 2 + (i + 1) * w / (mull + 1)
        pc.add_box(f"{nm}_mv{i}", (xx, fy + s * 0.27, z), (0.12, 0.12, h), frame, 0.0)
    pc.add_box(nm + "_mh", (x, fy + s * 0.27, z), (w, 0.12, 0.12), frame, 0.0)
    if sill:
        pc.add_box(nm + "_sl", (x, fy + s * 0.14, z - h / 2 - 0.17), (w + 0.5, 0.5, 0.22), sill, 0.05)


def door_x(nm, fx, s, y, z0, w, h, frame="CRIMSON_DARK", leaf="GUNMETAL", leaf2=None):
    zc = z0 + h / 2
    pc.add_box(nm + "_fr", (fx + s * 0.1, y, zc), (0.4, w + 0.6, h + 0.3), frame, 0.08)
    lw = w / 2 - 0.06
    for i, dy in enumerate((-(w / 4 + 0.02), (w / 4 + 0.02))):
        m = leaf if (i == 0 or leaf2 is None) else leaf2
        pc.add_box(f"{nm}_lf{i}", (fx + s * 0.26, y + dy, zc), (0.2, lw, h - 0.12), m, 0.05)
        pc.add_box(f"{nm}_rb{i}a", (fx + s * 0.37, y + dy, z0 + h * 0.26), (0.06, lw * 0.78, 0.16), "STEEL_DARK", 0.0)
        pc.add_box(f"{nm}_rb{i}b", (fx + s * 0.37, y + dy, z0 + h * 0.74), (0.06, lw * 0.78, 0.16), "STEEL_DARK", 0.0)
    pc.add_box(nm + "_hd", (fx + s * 0.42, y, z0 + h * 0.48), (0.14, 0.16, 0.5), "STEEL_LIGHT", 0.03)
    pc.add_box(nm + "_ml", (fx + s * 0.14, y, z0 + h + 0.2), (0.55, w + 0.9, 0.28), "CONCRETE_LIGHT", 0.06)


def door_y(nm, fy, s, x, z0, w, h, frame="CRIMSON_DARK", leaf="GUNMETAL", leaf2=None):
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


def star_x(nm, fx, s, y, z, r, mat="CRIMSON_LIGHT", back="GOLD"):
    rot = (0.0, 0.0, math.pi / 2.0)
    pc.add_star(nm + "_b", (fx + s * 0.07, y, z), r * 1.2, 0.14, back, rot=rot)
    pc.add_star(nm, (fx + s * 0.24, y, z), r, 0.2, mat, rot=rot)


def star_y(nm, fy, s, x, z, r, mat="CRIMSON_LIGHT", back="GOLD"):
    pc.add_star(nm + "_b", (x, fy + s * 0.07, z), r * 1.2, 0.14, back)
    pc.add_star(nm, (x, fy + s * 0.24, z), r, 0.2, mat)


def barrel(nm, x, y, z0, mat="CRIMSON_DARK", r=0.42, h=1.15, band="STEEL_DARK"):
    pc.add_cyl(nm, (x, y, z0 + h / 2), r, h, mat, vertices=12, bevel=0.04)
    for i, z in enumerate((0.3, 0.72)):
        pc.add_cyl(f"{nm}_b{i}", (x, y, z0 + h * z), r + 0.035, 0.12, band, vertices=12)


def crate(nm, x, y, z0, sx, sy, sz, mat="WOOD", strap="STEEL_DARK"):
    pc.add_box(nm, (x, y, z0 + sz / 2), (sx, sy, sz), mat, 0.08)
    for i, dx in enumerate((-sx * 0.3, sx * 0.3)):
        pc.add_box(f"{nm}_s{i}", (x + dx, y, z0 + sz / 2), (0.12, sy + 0.06, sz + 0.06), strap, 0.02)


def sandbag_wall(nm, x0, y0, dx, dy, n, rows, z0, along="y"):
    for r in range(rows):
        cnt = n if r % 2 == 0 else n - 1
        off = 0.0 if r % 2 == 0 else 0.5
        for i in range(cnt):
            cx = x0 + dx * (i + off)
            cy = y0 + dy * (i + off)
            size = (0.56, 0.95, 0.34) if along == "y" else (0.95, 0.56, 0.34)
            m = "KHAKI" if (i + r) % 2 == 0 else "IVORY_DARK"
            pc.add_box(f"{nm}_{r}_{i}", (cx, cy, z0 + 0.17 + r * 0.3), size, m, 0.14)


def lattice_mast(nm, x, y, z0, z1, hx, hy, mat="STEEL_DARK", levels=6):
    cs = [(x - hx, y - hy), (x + hx, y - hy), (x - hx, y + hy), (x + hx, y + hy)]
    for i, (cx, cy) in enumerate(cs):
        pc.add_box(f"{nm}_post{i}", (cx, cy, (z0 + z1) / 2), (0.26, 0.26, z1 - z0), mat, 0.04)
    step = (z1 - z0) / levels
    for k in range(levels):
        za = z0 + k * step
        zb = za + step
        pc.add_box(f"{nm}_hx{k}", (x, y - hy, za), (2 * hx, 0.16, 0.16), mat, 0.0)
        pc.add_box(f"{nm}_hy{k}", (x + hx, y, za), (0.16, 2 * hy, 0.16), mat, 0.0)
        if k % 2 == 0:
            beam(f"{nm}_d0_{k}", (x - hx, y - hy, za), (x + hx, y - hy, zb), 0.13, 0.13, mat)
            beam(f"{nm}_d1_{k}", (x + hx, y + hy, za), (x - hx, y + hy, zb), 0.13, 0.13, mat)
            beam(f"{nm}_dsx{k}", (x + hx, y - hy, za), (x + hx, y + hy, zb), 0.13, 0.13, mat)
        else:
            beam(f"{nm}_d0_{k}", (x + hx, y - hy, za), (x - hx, y - hy, zb), 0.13, 0.13, mat)
            beam(f"{nm}_d1_{k}", (x - hx, y + hy, za), (x + hx, y + hy, zb), 0.13, 0.13, mat)
            beam(f"{nm}_dsy{k}", (x + hx, y - hy, zb), (x + hx, y + hy, za), 0.13, 0.13, mat)
    pc.add_box(f"{nm}_top", (x, y, z1), (2 * hx + 0.12, 2 * hy + 0.12, 0.2), mat, 0.04)


# ----------------------------------------------------------------------------
# 1. construction yard (24 x 22, h ~17 crane)
# ----------------------------------------------------------------------------
def build_construction_yard():
    pc.reset_scene()
    Z = 0.9
    pc.add_box("cy_slab", (0, 0, 0.45), (24, 22, 0.9), "CONCRETE_DARK", 0.3)
    for i, x in enumerate((-9.0, -4.5, 0.0, 4.5, 9.0)):
        pc.add_box(f"cy_seam_x{i}", (x, 0, 0.915), (0.14, 21.4, 0.05), "GRIME", 0.0)
    for i, y in enumerate((-7.0, -2.4, 2.2, 6.8)):
        pc.add_box(f"cy_seam_y{i}", (0, y, 0.915), (23.4, 0.14, 0.05), "GRIME", 0.0)
    for i, (x, y) in enumerate(((2.6, -3.0), (6.2, -6.6), (8.2, -3.6), (3.6, 8.4), (9.6, 8.0))):
        pc.add_box(f"cy_deck_panel{i}", (x, y, 0.945), (3.4, 3.2, 0.09), "CONCRETE", 0.04)

    # rear hall
    pc.add_box("cy_hall", (-5.75, 0.0, 4.9), (12.5, 17.0, 8.0), "CONCRETE", 0.35)
    pc.add_box("cy_hall_base", (-5.75, 0.0, 1.75), (13.0, 17.5, 1.7), "CONCRETE_DARK", 0.2)
    pc.add_box("cy_hall_band", (-5.75, 0.0, 8.15), (12.9, 17.4, 1.0), "CRIMSON", 0.15)
    pc.add_box("cy_hall_trim", (-5.75, 0.0, 8.85), (13.2, 17.7, 0.45), "CONCRETE_LIGHT", 0.1)
    pc.add_box("cy_hall_roof", (-5.75, 0.0, 9.3), (12.7, 17.2, 0.5), "CONCRETE_DARK", 0.15)
    for i in range(21):
        pc.add_box(f"cy_hriv_y{i}", (-11.3 + i * 0.55, -8.76, 8.15), (0.16, 0.1, 0.16), "STEEL_LIGHT", 0.03)
    for i in range(14):
        pc.add_box(f"cy_hriv_x{i}", (0.76, -3.9 + i * 0.6, 8.15), (0.1, 0.16, 0.16), "STEEL_LIGHT", 0.03)
    for i, x in enumerate((-11.0, -8.8, -6.6, -4.4, -2.2, 0.0)):
        pc.add_box(f"cy_pil{i}", (x, -8.63, 4.75), (0.7, 0.36, 5.2), "CONCRETE_LIGHT", 0.08)
    for i, x in enumerate((-9.9, -7.7, -5.5, -3.3, -1.1)):
        win_y(f"cy_hw{i}", -8.5, -1, x, 5.7, 1.15, 2.5, mull=1)
    pipe("cy_wall_pipe", (-11.3, -8.72, 3.05), (0.3, -8.72, 3.05), 0.26, "STEEL")
    for i, x in enumerate((-10.0, -6.8, -3.6, -0.4)):
        pc.add_box(f"cy_wall_pipe_cl{i}", (x, -8.72, 3.05), (0.24, 0.66, 0.7), "STEEL_DARK", 0.03)
    # +X hall face between towers
    win_x("cy_fw_a", 0.5, 1, -2.95, 6.55, 0.8, 2.0, mull=0)
    win_x("cy_fw_b", 0.5, 1, 2.95, 6.55, 0.8, 2.0, mull=0)
    win_x("cy_fw_c", 0.5, 1, -2.95, 3.2, 0.8, 1.2, mull=0)
    win_x("cy_fw_d", 0.5, 1, 2.95, 3.2, 0.8, 1.2, mull=0)
    star_x("cy_hall_star", 0.5, 1, 0.0, 6.2, 1.55)
    door_x("cy_halldoor", 0.5, 1, 0.0, Z, 1.8, 2.9)
    pc.add_box("cy_hall_step", (1.35, 0.0, 1.0), (1.8, 4.4, 0.24), "CONCRETE_LIGHT", 0.06)
    hazard_x("cy_hall_hz", 2.26, 1, -2.2, 2.2, 1.02, 0.2, 0.08, 8)

    # twin control towers
    for ti, sy in enumerate((-1, 1)):
        ty = sy * 7.0
        tx = -0.9
        pc.add_box(f"cy_t{ti}_shaft", (tx, ty, 5.6), (5.0, 5.0, 9.4), "CONCRETE", 0.25)
        pc.add_box(f"cy_t{ti}_base", (tx, ty, 1.75), (5.4, 5.4, 1.7), "CONCRETE_DARK", 0.15)
        pc.add_box(f"cy_t{ti}_belt", (tx, ty, 3.0), (5.24, 5.24, 0.6), "CRIMSON", 0.1)
        for j, (dx, dy) in enumerate(((-2.35, -2.35), (2.35, -2.35), (-2.35, 2.35), (2.35, 2.35))):
            pc.add_box(f"cy_t{ti}_rib{j}", (tx + dx, ty + dy, 5.55), (0.7, 0.7, 8.8), "CONCRETE_LIGHT", 0.1)
        for j, wy in enumerate((-1.35, 1.35)):
            win_x(f"cy_t{ti}_sw{j}", 1.6, 1, ty + wy, 5.85, 0.7, 2.3, mull=0)
        for j, wx in enumerate((-1.25, 1.25)):
            win_y(f"cy_t{ti}_swy{j}", ty + sy * 2.5, sy, tx + wx, 5.85, 0.7, 2.3, mull=0)
        star_x(f"cy_t{ti}_star", 1.6, 1, ty, 8.95, 1.1)
        star_y(f"cy_t{ti}_star_y", ty + sy * 2.5, sy, tx, 8.95, 1.1)
        pc.add_box(f"cy_t{ti}_deck", (tx, ty, 10.55), (6.4, 6.4, 0.5), "CONCRETE_DARK", 0.12)
        pc.add_box(f"cy_t{ti}_obs", (tx, ty, 11.65), (5.6, 5.6, 2.2), "CONCRETE", 0.15)
        pc.add_box(f"cy_t{ti}_obs_gl_f", (1.97, ty, 11.85), (0.2, 4.7, 1.0), "GLASS", 0.0)
        for j, dy in enumerate((-1.55, 0.0, 1.55)):
            pc.add_box(f"cy_t{ti}_obs_mf{j}", (2.1, ty + dy, 11.85), (0.14, 0.14, 1.1), "STEEL_DARK", 0.0)
        pc.add_box(f"cy_t{ti}_obs_ftop", (2.1, ty, 12.42), (0.2, 5.0, 0.2), "STEEL_DARK", 0.03)
        pc.add_box(f"cy_t{ti}_obs_gl_s", (tx, ty + sy * 2.85, 11.85), (4.7, 0.2, 1.0), "GLASS", 0.0)
        for j, dx in enumerate((-1.55, 0.0, 1.55)):
            pc.add_box(f"cy_t{ti}_obs_ms{j}", (tx + dx, ty + sy * 2.98, 11.85), (0.14, 0.14, 1.1), "STEEL_DARK", 0.0)
        pc.add_box(f"cy_t{ti}_obs_stop", (tx, ty + sy * 2.98, 12.42), (5.0, 0.2, 0.2), "STEEL_DARK", 0.03)
        pc.add_box(f"cy_t{ti}_obs_trim", (tx, ty, 12.88), (6.0, 6.0, 0.34), "STEEL_DARK", 0.06)
        pc.add_box(f"cy_t{ti}_roof", (tx, ty, 13.3), (6.6, 6.6, 0.62), "CRIMSON_DARK", 0.12)
        pc.add_box(f"cy_t{ti}_parapet", (tx, ty, 13.75), (5.6, 5.6, 0.34), "CRIMSON", 0.06)
        for j, dy in enumerate((-3.05, -1.5, 0.0, 1.5, 3.05)):
            pc.add_box(f"cy_t{ti}_railp{j}", (2.2, ty + dy, 14.15), (0.12, 0.12, 0.8), "STEEL_DARK", 0.0)
        pc.add_box(f"cy_t{ti}_railt", (2.2, ty, 14.55), (0.14, 6.2, 0.12), "STEEL_DARK", 0.02)
        pc.add_box(f"cy_t{ti}_railm", (2.2, ty, 14.2), (0.1, 6.2, 0.08), "STEEL", 0.0)
        pc.add_box(f"cy_t{ti}_ac", (tx - 0.6, ty + sy * 1.2, 14.0), (2.2, 1.8, 0.8), "STEEL", 0.1)
        for j in range(3):
            pc.add_box(f"cy_t{ti}_acsl{j}", (tx - 0.6, ty + sy * 1.2 - 0.6 + j * 0.6, 14.42), (1.8, 0.3, 0.06), "BLACK", 0.0)
        pc.add_cyl(f"cy_t{ti}_mast", (tx - 2.0, ty + sy * 1.9, 15.4), 0.11, 3.3, "STEEL_DARK", vertices=8)
        pc.add_cyl(f"cy_t{ti}_mast_b", (tx - 2.0, ty + sy * 1.9, 13.9), 0.36, 0.6, "STEEL_DARK", vertices=8)
        pc.add_box(f"cy_t{ti}_mast_x", (tx - 2.0, ty + sy * 1.9, 16.2), (0.9, 0.07, 0.07), "STEEL_DARK", 0.0)
        pc.add_sphere(f"cy_t{ti}_beacon", (tx - 2.0, ty + sy * 1.9, 17.12), 0.2, "CRIMSON_LIGHT", segments=10, rings=6)
        px, py = tx + 0.7, ty - sy * 1.6
        pc.add_cyl(f"cy_t{ti}_dish_ped", (px, py, 14.0), 0.16, 1.0, "STEEL_DARK", vertices=8)
        pc.add_cone(f"cy_t{ti}_dish", (px + 0.1, py, 14.75), 0.25, 1.05, 0.6, "IVORY_LIGHT", vertices=14, rot=(0.0, R(58), 0.0))
        pc.add_cyl(f"cy_t{ti}_dish_feed", (px + 0.62, py, 15.16), 0.07, 0.6, "STEEL_DARK", vertices=6, rot=(0.0, R(58), 0.0))
        pc.add_box(f"cy_t{ti}_hatch", (tx + 1.4, ty + sy * 0.4, 13.72), (1.0, 1.0, 0.25), "STEEL", 0.05)

    # hall roof equipment
    pc.add_box("cy_roof_ac1", (-8.4, -4.8, 10.1), (3.2, 2.6, 1.2), "STEEL", 0.12)
    for j in range(4):
        pc.add_box(f"cy_roof_ac1_s{j}", (-9.55 + j * 0.75, -4.8, 10.73), (0.3, 2.1, 0.07), "BLACK", 0.0)
    pc.add_box("cy_roof_ac2", (-9.0, 4.2, 10.05), (2.6, 2.2, 1.1), "STEEL_DARK", 0.1)
    hazard_x("cy_roof_ac2_hz", -7.7, 1, 3.2, 5.2, 10.05, 0.3, 0.09, 4)
    for i, (vx, vy) in enumerate(((-4.2, -4.6), (-4.2, 4.8), (-0.6, 5.4))):
        pc.add_cyl(f"cy_roof_vent{i}", (vx, vy, 10.05), 0.62, 1.0, "STEEL_DARK", vertices=12)
        pc.add_cyl(f"cy_roof_ventc{i}", (vx, vy, 10.65), 0.86, 0.22, "STEEL_LIGHT", vertices=12, bevel=0.04)
        pc.add_cone(f"cy_roof_ventk{i}", (vx, vy, 10.92), 0.76, 0.2, 0.32, "STEEL_DARK", vertices=12)
    pipe("cy_roof_pipe", (-7.0, -4.8, 10.2), (-4.8, -4.8, 10.2), 0.32, "STEEL_LIGHT")
    pipe("cy_roof_pipe2", (-9.0, 3.2, 10.2), (-9.0, 1.2, 10.2), 0.28, "STEEL_LIGHT")
    pc.add_box("cy_sky_fr", (-5.4, 1.8, 9.82), (4.8, 1.5, 0.36), "STEEL_DARK", 0.06)
    pc.add_box("cy_sky_gl", (-5.4, 1.8, 10.0), (4.4, 1.1, 0.14), "GLASS", 0.0)
    for i in range(4):
        pc.add_box(f"cy_sky_bar{i}", (-7.0 + i * 1.07, 1.8, 10.08), (0.12, 1.5, 0.1), "STEEL_DARK", 0.0)
    for j, y in enumerate((-3.9, -2.0, 0.0, 2.0, 3.9)):
        pc.add_box(f"cy_rrail_p{j}", (0.32, y, 9.95), (0.12, 0.12, 0.85), "STEEL_DARK", 0.0)
    pc.add_box("cy_rrail_t", (0.32, 0.0, 10.38), (0.14, 8.1, 0.12), "STEEL_DARK", 0.02)
    pc.add_box("cy_rrail_m", (0.32, 0.0, 10.05), (0.1, 8.1, 0.08), "STEEL", 0.0)
    pc.add_cyl("cy_roof_antenna", (-11.2, 7.6, 11.6), 0.1, 4.2, "STEEL_DARK", vertices=8)
    pc.add_sphere("cy_roof_ant_tip", (-11.2, 7.6, 13.75), 0.16, "CRIMSON_LIGHT", segments=10, rings=6)

    # annex (front +Y)
    pc.add_box("cy_anx", (3.7, 6.2, 3.05), (4.2, 4.6, 4.3), "CONCRETE", 0.22)
    pc.add_box("cy_anx_base", (3.7, 6.2, 1.4), (4.5, 4.9, 1.0), "CONCRETE_DARK", 0.12)
    pc.add_box("cy_anx_band", (3.7, 6.2, 4.75), (4.44, 4.84, 0.62), "CRIMSON", 0.1)
    pc.add_box("cy_anx_trim", (3.7, 6.2, 5.3), (4.5, 4.9, 0.24), "CONCRETE_LIGHT", 0.06)
    pc.add_box("cy_anx_roof", (3.7, 6.2, 5.56), (4.7, 5.1, 0.34), "CONCRETE_DARK", 0.1)
    win_x("cy_anx_w1", 5.8, 1, 5.1, 3.35, 1.25, 1.5, mull=1)
    win_x("cy_anx_w2", 5.8, 1, 7.3, 3.35, 1.25, 1.5, mull=1)
    win_y("cy_anx_w3", 3.9, -1, 4.55, 3.4, 1.35, 1.45, mull=1)
    win_y("cy_anx_w4", 3.9, -1, 2.45, 4.4, 0.7, 0.7, mull=0)
    door_y("cy_anx_door", 3.9, -1, 2.55, Z, 1.05, 2.55)
    pc.add_box("cy_anx_step", (2.55, 3.55, 0.98), (1.5, 0.8, 0.2), "CONCRETE_LIGHT", 0.05)
    pc.add_box("cy_anx_ac", (4.3, 6.8, 6.15), (1.6, 1.4, 0.8), "STEEL", 0.08)
    for j in range(3):
        pc.add_box(f"cy_anx_ac_s{j}", (3.8 + j * 0.5, 6.8, 6.57), (0.26, 1.15, 0.06), "BLACK", 0.0)
    pc.add_cyl("cy_anx_flue", (2.6, 5.1, 6.25), 0.2, 1.3, "STEEL_DARK", vertices=10)
    pc.add_cyl("cy_anx_flue_cap", (2.6, 5.1, 6.95), 0.34, 0.16, "STEEL_LIGHT", vertices=10)
    pipe("cy_anx_drain", (5.9, 4.1, 5.4), (5.9, 4.1, 1.05), 0.11, "STEEL_DARK", vertices=8)

    # vehicle bay (front -Y), open front facing +X
    pc.add_box("cy_bay_pad", (6.3, -4.4, 1.02), (8.8, 9.8, 0.24), "CONCRETE_LIGHT", 0.06)
    pc.add_box("cy_bay_back", (2.6, -4.4, 3.55), (0.8, 10.0, 4.8), "CONCRETE", 0.15)
    pc.add_box("cy_bay_wl", (6.3, 0.2, 3.55), (8.2, 0.8, 4.8), "CONCRETE", 0.15)
    pc.add_box("cy_bay_wr", (6.3, -9.0, 3.55), (8.2, 0.8, 4.8), "CONCRETE", 0.15)
    for i, (x, y, sx, sy) in enumerate(((6.3, 0.2, 8.6, 1.06), (6.3, -9.0, 8.6, 1.06), (2.6, -4.4, 1.06, 10.4))):
        pc.add_box(f"cy_bay_wbase{i}", (x, y, 1.6), (sx, sy, 1.4), "CONCRETE_DARK", 0.08)
    pc.add_box("cy_bay_roof", (6.3, -4.4, 6.2), (9.0, 10.6, 0.7), "CONCRETE_DARK", 0.15)
    pc.add_box("cy_bay_fascia", (10.82, -4.4, 6.2), (0.34, 10.8, 0.9), "CRIMSON", 0.1)
    hazard_x("cy_bay_fascia_hz_a", 10.99, 1, -9.4, -8.0, 6.2, 0.36, 0.1, 4)
    hazard_x("cy_bay_fascia_hz_b", 10.99, 1, -0.8, 0.6, 6.2, 0.36, 0.1, 4)
    pc.add_box("cy_bay_header", (10.42, -4.4, 5.45), (0.8, 9.2, 0.85), "STEEL_DARK", 0.1)
    hazard_x("cy_bay_hz", 10.82, 1, -8.4, -0.4, 5.45, 0.42, 0.1, 12)
    pc.add_box("cy_bay_black", (6.92, -4.4, 3.1), (0.3, 8.4, 4.0), "BLACK", 0.0)
    for i in range(7):
        pc.add_box(f"cy_bay_slat{i}", (10.3, -4.4, 3.42 + i * 0.27), (0.16, 8.3, 0.24), "GUNMETAL" if i % 2 == 0 else "STEEL", 0.04)
    pc.add_box("cy_bay_slatbar", (10.28, -4.4, 3.14), (0.22, 8.4, 0.2), "STEEL_DARK", 0.04)
    pc.add_box("cy_bay_slathz_a", (10.41, -6.2, 3.14), (0.06, 0.9, 0.16), "HAZARD", 0.0)
    pc.add_box("cy_bay_slathz_b", (10.41, -2.6, 3.14), (0.06, 0.9, 0.16), "HAZARD", 0.0)
    for i, y in enumerate((-0.28, -8.52)):
        pc.add_box(f"cy_bay_guide{i}", (10.46, y, 3.1), (0.34, 0.34, 4.3), "CRIMSON_DARK", 0.06)
    for i, x in enumerate((4.4, 8.2)):
        win_y(f"cy_bay_w{i}", -9.4, -1, x, 3.95, 1.5, 1.4, mull=1)
    star_y("cy_bay_star", -9.4, -1, 6.3, 3.9, 1.05)
    for i, x in enumerate((4.0, 6.3, 8.6)):
        pc.add_box(f"cy_bay_pil{i}", (x, -9.5, 3.2), (0.5, 0.3, 4.4), "CONCRETE_LIGHT", 0.06)
    # tank inside bay
    pc.add_box("cy_tank_hull", (7.15, -4.6, 1.98), (4.9, 2.0, 0.85), "GUNMETAL", 0.14)
    pc.add_box("cy_tank_up", (7.3, -4.6, 2.52), (3.6, 2.1, 0.46), "GUNMETAL", 0.14)
    pc.add_box("cy_tank_stripeL", (7.2, -3.57, 2.02), (2.4, 0.08, 0.24), "CRIMSON", 0.02)
    pc.add_box("cy_tank_stripeR", (7.2, -5.63, 2.02), (2.4, 0.08, 0.24), "CRIMSON", 0.02)
    for sy in (-1, 1):
        ty = -4.6 + sy * 1.02
        pc.add_box(f"cy_tank_trk{sy}", (7.15, ty, 1.53), (4.95, 0.62, 0.78), "RUBBER", 0.12)
        for k in range(5):
            pc.add_cyl(f"cy_tank_wh{sy}{k}", (5.45 + k * 0.85, ty + sy * 0.34, 1.52), 0.3, 0.14, "STEEL_DARK", axis="Y", vertices=10)
    pc.add_box("cy_tank_tur", (7.0, -4.6, 3.02), (2.1, 1.7, 0.76), "STEEL_DARK", 0.2)
    pc.add_box("cy_tank_turtop", (6.85, -4.6, 3.46), (1.25, 1.05, 0.24), "STEEL", 0.08)
    pc.add_cyl("cy_tank_mant", (8.0, -4.6, 3.05), 0.3, 0.45, "STEEL", axis="X", vertices=10)
    pc.add_cyl("cy_tank_gun", (8.75, -4.6, 3.08), 0.13, 2.7, "STEEL_LIGHT", axis="X", vertices=10)
    pc.add_cyl("cy_tank_muz", (9.95, -4.6, 3.08), 0.19, 0.46, "STEEL_DARK", axis="X", vertices=10)
    star_y("cy_tank_star", -5.46, -1, 7.0, 3.02, 0.4, back="CRIMSON")
    pc.add_cyl("cy_tank_hatch", (6.5, -4.6, 3.63), 0.28, 0.1, "STEEL", vertices=10)
    pc.add_cyl("cy_tank_ant", (6.2, -4.2, 4.15), 0.03, 1.3, "STEEL_DARK", vertices=6)
    # bay interior props
    barrel("cy_barr0", 3.35, -1.2, 1.14)
    barrel("cy_barr1", 3.4, -2.15, 1.14, mat="OLIVE_DARK")
    crate("cy_bcrate0", 3.45, -8.2, 1.14, 1.3, 1.1, 0.95)
    crate("cy_bcrate1", 3.4, -8.15, 2.09, 1.0, 0.9, 0.8, mat="IVORY_DARK")
    pc.add_box("cy_bay_bench", (3.25, -6.6, 1.55), (0.7, 2.4, 0.8), "WOOD", 0.06)
    pc.add_box("cy_bay_bench_top", (3.2, -6.6, 2.0), (0.9, 2.6, 0.12), "STEEL_DARK", 0.03)
    # bay roof details
    pc.add_box("cy_bayroof_ac", (5.2, -6.6, 6.95), (2.4, 2.0, 0.8), "STEEL", 0.08)
    pc.add_cyl("cy_bayroof_vent", (8.4, -3.0, 6.95), 0.6, 0.8, "STEEL_DARK", vertices=12)
    pc.add_cyl("cy_bayroof_ventc", (8.4, -3.0, 7.42), 0.8, 0.2, "STEEL_LIGHT", vertices=12)
    pc.add_box("cy_bayroof_rail_t", (10.55, -4.4, 7.35), (0.12, 10.2, 0.12), "STEEL_DARK", 0.02)
    for i, y in enumerate((-9.2, -6.2, -3.2, -0.2)):
        pc.add_box(f"cy_bayroof_railp{i}", (10.55, y, 6.98), (0.12, 0.12, 0.75), "STEEL_DARK", 0.0)

    # tower crane
    cx, cy = -3.6, -9.8
    pc.add_box("cy_crane_base", (cx, cy, 1.45), (3.2, 2.6, 1.1), "CONCRETE_DARK", 0.15)
    lattice_mast("cy_crane_mast", cx, cy, 2.0, 15.2, 0.56, 0.5, "STEEL_DARK", levels=7)
    pc.add_box("cy_crane_turntable", (cx, cy, 15.4), (1.9, 1.7, 0.4), "STEEL", 0.08)
    pc.add_box("cy_crane_cab", (cx - 0.75, cy, 16.1), (1.6, 1.4, 1.15), "STEEL", 0.12)
    pc.add_box("cy_crane_cab_gl", (cx + 0.075, cy, 16.22), (0.14, 1.05, 0.55), "BLACK", 0.0)
    pc.add_box("cy_crane_cab_roof", (cx - 0.75, cy, 16.78), (1.8, 1.6, 0.16), "CRIMSON", 0.05)
    pc.add_box("cy_crane_apex", (cx, cy, 16.15), (0.36, 0.36, 2.0), "STEEL_DARK", 0.05)
    pc.add_sphere("cy_crane_beacon", (cx, cy, 17.24), 0.17, "CRIMSON_LIGHT", segments=10, rings=6)
    j0, j1, jz = -2.9, 10.6, 15.95
    for s in (-1, 1):
        pc.add_box(f"cy_jib_low{s}", ((j0 + j1) / 2, cy + s * 0.42, jz), (j1 - j0, 0.16, 0.2), "STEEL", 0.04)
    pc.add_box("cy_jib_top", ((j0 + j1) / 2, cy, jz + 0.58), (j1 - j0, 0.18, 0.2), "STEEL_DARK", 0.04)
    bays = 9
    bl = (j1 - j0) / bays
    for k in range(bays):
        x0 = j0 + k * bl
        beam(f"cy_jib_da{k}", (x0, cy - 0.42, jz), (x0 + bl, cy, jz + 0.58), 0.12, 0.12, "STEEL_DARK")
        beam(f"cy_jib_db{k}", (x0, cy + 0.42, jz), (x0 + bl, cy, jz + 0.58), 0.12, 0.12, "STEEL_DARK")
        pc.add_box(f"cy_jib_v{k}", (x0 + bl * 0.5, cy, jz + 0.29), (0.08, 0.84, 0.08), "STEEL_DARK", 0.0)
    pc.add_box("cy_jib_tip", (j1, cy, jz + 0.1), (0.3, 0.9, 0.5), "STEEL_DARK", 0.05)
    pc.add_cyl("cy_jib_pulley", (j1 - 0.2, cy, jz - 0.15), 0.3, 0.26, "STEEL_LIGHT", axis="Y", vertices=10)
    pc.add_box("cy_cjib", (-4.95, cy, jz + 0.05), (2.7, 1.0, 0.3), "STEEL", 0.07)
    pc.add_box("cy_cweight", (-5.85, cy, 15.3), (1.5, 1.5, 1.2), "CONCRETE_DARK", 0.12)
    hazard_y("cy_cweight_hz", cy - 0.75, -1, -6.45, -5.25, 15.3, 0.36, 0.08, 4)
    beam("cy_tie_front", (cx, cy, 17.05), (4.0, cy, jz + 0.64), 0.07, 0.07, "STEEL_DARK")
    beam("cy_tie_back", (cx, cy, 17.05), (-6.2, cy, jz + 0.2), 0.07, 0.07, "STEEL_DARK")
    hx = 10.3
    pc.add_cyl("cy_cable", (hx, cy, 12.45), 0.045, 6.7, "STEEL_DARK", vertices=6)
    pc.add_box("cy_trolley", (hx, cy, jz - 0.04), (0.6, 0.8, 0.28), "STEEL_DARK", 0.05)
    pc.add_box("cy_hookblock", (hx, cy, 8.9), (0.62, 0.48, 0.62), "HAZARD", 0.08)
    pc.add_torus("cy_hook", (hx, cy, 8.34), 0.2, 0.06, "STEEL_DARK", rot=(R(90), 0, 0), major_segments=16, minor_segments=6)
    beam("cy_sling_a", (hx, cy, 8.6), (hx - 1.0, cy, 8.08), 0.06, 0.06, "STEEL_DARK")
    beam("cy_sling_b", (hx, cy, 8.6), (hx + 1.0, cy, 8.08), 0.06, 0.06, "STEEL_DARK")
    pc.add_box("cy_load", (hx, cy, 7.78), (2.7, 0.7, 0.5), "STEEL_LIGHT", 0.08)
    pc.add_box("cy_load_stripe", (hx, cy, 7.78), (0.8, 0.76, 0.56), "CRIMSON", 0.04)

    # front apron props
    crate("cy_crate0", 9.3, 3.3, Z, 1.4, 1.4, 1.3)
    crate("cy_crate1", 9.3, 3.3, Z + 1.32, 1.05, 1.05, 0.9, mat="OLIVE_DARK")
    crate("cy_crate2", 9.6, 5.0, Z, 1.2, 1.1, 1.05, mat="IVORY_DARK")
    for i, (x, y) in enumerate(((10.95, 2.2), (10.95, 3.1))):
        barrel(f"cy_barr_f{i}", x, y, Z)
    pc.add_box("cy_sign_post", (10.4, 6.8, 1.85), (0.24, 0.24, 1.9), "STEEL_DARK", 0.04)
    pc.add_box("cy_sign", (10.42, 6.8, 3.0), (0.14, 1.8, 0.75), "CRIMSON", 0.08)
    pc.add_box("cy_sign_inset", (10.5, 6.8, 3.0), (0.06, 1.3, 0.32), "IVORY_LIGHT", 0.03)
    for i, (y, m) in enumerate(((-10.2, "HAZARD"), (-6.2, "CRIMSON"), (-2.2, "HAZARD"), (1.8, "CRIMSON"))):
        pc.add_box(f"cy_bollard{i}", (11.55, y, 1.35), (0.44, 0.44, 0.9), "STEEL_DARK", 0.08)
        pc.add_box(f"cy_bollard_top{i}", (11.55, y, 1.83), (0.48, 0.48, 0.14), m, 0.04)
    sandbag_wall("cy_sb_front", 11.05, 5.6, 0.0, 0.95, 3, 3, Z, along="y")
# ----------------------------------------------------------------------------
# 2. power plant (14 x 12, h ~13.7)
# ----------------------------------------------------------------------------
def transformer(nm, x, y, z0, s=1.0):
    pc.add_box(nm + "_pad", (x, y, z0 + 0.12), (2.6 * s, 2.4 * s, 0.24), "CONCRETE_DARK", 0.06)
    zb = z0 + 0.24
    pc.add_box(nm + "_body", (x, y, zb + 1.1 * s), (2.0 * s, 1.8 * s, 2.2 * s), "GUNMETAL", 0.1)
    pc.add_box(nm + "_top", (x, y, zb + 2.32 * s), (2.2 * s, 2.0 * s, 0.24 * s), "STEEL_DARK", 0.06)
    pc.add_box(nm + "_stripe", (x, y, zb + 1.98 * s), (2.07 * s, 1.87 * s, 0.2 * s), "CRIMSON", 0.03)
    for i in range(4):
        dx = (-0.7 + i * 0.47) * s
        for sy in (-1, 1):
            pc.add_box(f"{nm}_fin{i}_{sy}", (x + dx, y + sy * (0.9 * s + 0.11), zb + 1.08 * s), (0.14, 0.26, 1.68 * s), "STEEL", 0.03)
    zt = zb + 2.44 * s
    for i, dx in enumerate((-0.55 * s, 0.0, 0.55 * s)):
        pc.add_cyl(f"{nm}_bush{i}", (x + dx, y, zt + 0.4 * s), 0.12 * s, 0.8 * s, "IVORY_LIGHT", vertices=10)
        for j, dz in enumerate((0.12, 0.34, 0.56)):
            pc.add_cyl(f"{nm}_bd{i}_{j}", (x + dx, y, zt + dz * s), 0.23 * s, 0.1, "IVORY", vertices=10)


def build_power_plant():
    pc.reset_scene()
    Z = 0.7
    pc.add_box("pp_slab", (0, 0, 0.35), (14, 12, 0.7), "CONCRETE_DARK", 0.22)
    for i, x in enumerate((-4.5, 0.0, 4.5)):
        pc.add_box(f"pp_seam_x{i}", (x, 0, 0.71), (0.12, 11.6, 0.04), "GRIME", 0.0)
    pc.add_box("pp_seam_y", (0, -1.0, 0.71), (13.6, 0.12, 0.04), "GRIME", 0.0)

    # hall
    pc.add_box("pp_hall", (-1.2, -0.2, 4.5), (8.8, 8.6, 7.6), "CONCRETE", 0.3)
    pc.add_box("pp_hall_base", (-1.2, -0.2, 1.45), (9.2, 9.0, 1.5), "CONCRETE_DARK", 0.15)
    pc.add_box("pp_hall_band", (-1.2, -0.2, 7.75), (9.1, 8.9, 0.9), "CRIMSON", 0.12)
    pc.add_box("pp_hall_cornice", (-1.2, -0.2, 8.35), (9.4, 9.2, 0.4), "CONCRETE_LIGHT", 0.1)
    for i in range(17):
        pc.add_box(f"pp_riv_y{i}", (-5.5 + i * 0.54, -4.66, 7.75), (0.15, 0.1, 0.15), "STEEL_LIGHT", 0.03)
    # -Y wall
    for i, x in enumerate((-5.25, -3.2, -1.15, 0.9, 2.9)):
        pc.add_box(f"pp_pil{i}", (x, -4.63, 4.65), (0.55, 0.36, 4.9), "CONCRETE_LIGHT", 0.08)
    for i, x in enumerate((-4.22, -2.18, -0.13, 1.9)):
        win_y(f"pp_wy{i}", -4.5, -1, x, 5.15, 1.35, 2.65, mull=1)
    pipe("pp_wall_pipe", (-5.3, -4.95, 3.1), (2.9, -4.95, 3.1), 0.26, "STEEL")
    pc.add_sphere("pp_wall_pipe_el", (2.9, -4.95, 3.1), 0.3, "STEEL_DARK", segments=10, rings=6)
    pipe("pp_wall_pipe_dn", (2.9, -4.95, 3.1), (2.9, -4.95, 0.72), 0.26, "STEEL")
    for i, x in enumerate((-4.4, -2.2, 0.4, 1.9)):
        pc.add_box(f"pp_pipe_br{i}", (x, -4.68, 2.92), (0.22, 0.72, 0.2), "STEEL_DARK", 0.03)
    pc.add_box("pp_valve", (-2.2, -5.12, 3.1), (0.58, 0.56, 0.62), "CRIMSON_LIGHT", 0.08)
    pc.add_cyl("pp_valve_stem", (-2.2, -5.2, 3.62), 0.08, 0.55, "STEEL_DARK", vertices=8)

    # front +X face
    door_x("pp_door", 3.2, 1, 0.95, Z, 2.0, 2.9)
    win_x("pp_wx", 3.2, 1, -1.1, 4.95, 1.25, 2.6, mull=1)
    star_x("pp_star", 3.2, 1, -3.2, 6.3, 1.05)
    pc.add_box("pp_step", (3.95, 0.95, 0.83), (1.5, 2.9, 0.26), "CONCRETE_LIGHT", 0.06)
    hazard_x("pp_step_hz", 4.7, 1, -0.4, 2.3, 0.83, 0.2, 0.08, 7)
    pc.add_box("pp_canopy", (3.78, 0.95, 4.04), (1.3, 3.0, 0.24), "STEEL_DARK", 0.06)
    pc.add_box("pp_canopy_fr", (4.44, 0.95, 4.04), (0.08, 3.02, 0.28), "CRIMSON", 0.03)
    for s in (-1, 1):
        beam(f"pp_canopy_strut{s}", (3.24, 0.95 + s * 1.28, 3.3), (4.3, 0.95 + s * 1.28, 3.98), 0.09, 0.09, "STEEL_DARK")

    # annex on front +Y corner
    pc.add_box("pp_anx", (4.85, 4.2, 2.85), (3.1, 3.0, 4.3), "CONCRETE", 0.2)
    pc.add_box("pp_anx_base", (4.85, 4.2, 1.15), (3.4, 3.3, 0.9), "CONCRETE_DARK", 0.1)
    pc.add_box("pp_anx_band", (4.85, 4.2, 4.55), (3.36, 3.26, 0.55), "CRIMSON", 0.08)
    pc.add_box("pp_anx_roof", (4.85, 4.2, 5.17), (3.5, 3.4, 0.35), "CONCRETE_DARK", 0.1)
    win_x("pp_anx_wx", 6.4, 1, 4.2, 3.35, 1.7, 1.3, mull=1)
    win_y("pp_anx_wy", 2.7, -1, 4.85, 3.35, 1.4, 1.3, mull=1)
    pc.add_box("pp_anx_ac", (4.6, 4.4, 5.72), (1.6, 1.4, 0.76), "STEEL", 0.08)
    for i in range(3):
        pc.add_box(f"pp_anx_ac_s{i}", (4.1 + i * 0.5, 4.4, 6.12), (0.26, 1.15, 0.06), "BLACK", 0.0)
    pc.add_cyl("pp_anx_flue", (5.6, 3.4, 5.85), 0.18, 1.2, "STEEL_DARK", vertices=10)
    pc.add_cyl("pp_anx_flue_cap", (5.6, 3.4, 6.5), 0.32, 0.16, "STEEL_LIGHT", vertices=10)
    pipe("pp_anx_drain", (6.42, 3.3, 5.0), (6.42, 3.3, 0.76), 0.1, "STEEL_DARK", vertices=8)

    # gable roof
    gable_x("pp_roof", -6.0, 3.6, -0.2, 4.8, 8.3, 9.7, "CONCRETE_DARK", 0.12)
    # monitor
    pc.add_box("pp_mon", (-1.6, -0.2, 9.85), (4.2, 6.2, 1.3), "CONCRETE", 0.15)
    for s, fy in ((-1, -3.3), (1, 2.9)):
        pc.add_box(f"pp_mon_gl{s}", (-1.6, fy + s * 0.03, 10.0), (3.8, 0.16, 0.6), "GLASS", 0.0)
        for i in range(5):
            pc.add_box(f"pp_mon_mu{s}{i}", (-3.3 + i * 0.85, fy + s * 0.12, 10.0), (0.1, 0.14, 0.68), "STEEL_DARK", 0.0)
    pc.add_box("pp_mon_cap", (-1.6, -0.2, 10.63), (4.6, 6.8, 0.26), "CRIMSON_DARK", 0.08)
    # roof vents + skylight
    for i, (vx, vy) in enumerate(((-4.8, -2.6), (1.0, -2.7))):
        pc.add_cyl(f"pp_rvent{i}", (vx, vy, 9.45), 0.46, 1.1, "STEEL_DARK", vertices=12)
        pc.add_cyl(f"pp_rvent_c{i}", (vx, vy, 10.04), 0.64, 0.2, "STEEL_LIGHT", vertices=12, bevel=0.04)
        pc.add_cone(f"pp_rvent_k{i}", (vx, vy, 10.25), 0.56, 0.16, 0.24, "STEEL_DARK", vertices=12)
    pc.add_box("pp_sky_fr", (-1.0, 2.55, 9.1), (3.0, 1.3, 0.14), "STEEL_DARK", 0.04, rot=(R(-22), 0, 0))
    pc.add_box("pp_sky_gl", (-1.0, 2.55, 9.16), (2.7, 1.0, 0.1), "GLASS", 0.0, rot=(R(-22), 0, 0))

    # thick smokestacks
    for si, sy in enumerate((-3.1, 2.8)):
        sx = -3.9
        pc.add_cyl(f"pp_stk{si}_skirt", (sx, sy, 9.55), 2.0, 1.1, "CONCRETE_DARK", vertices=20, bevel=0.12)
        pc.add_cyl(f"pp_stk{si}_low", (sx, sy, 10.85), 1.55, 2.5, "CONCRETE", vertices=20)
        pc.add_cyl(f"pp_stk{si}_ring1", (sx, sy, 10.2), 1.64, 0.65, "CRIMSON", vertices=20)
        pc.add_cone(f"pp_stk{si}_up", (sx, sy, 12.55), 1.55, 1.2, 1.9, "CONCRETE_LIGHT", vertices=20)
        pc.add_cyl(f"pp_stk{si}_ring2", (sx, sy, 12.2), 1.49, 0.4, "CRIMSON", vertices=20)
        pc.add_cyl(f"pp_stk{si}_rim", (sx, sy, 13.45), 1.34, 0.36, "STEEL_DARK", vertices=20)
        pc.add_cyl(f"pp_stk{si}_soot", (sx, sy, 13.6), 1.12, 0.12, "BLACK", vertices=20)
        for s in (-1, 1):
            pc.add_box(f"pp_stk{si}_lrail{s}", (-2.31, sy + s * 0.27, 11.3), (0.08, 0.08, 3.7), "STEEL_DARK", 0.0)
        for k in range(9):
            pc.add_box(f"pp_stk{si}_rung{k}", (-2.3, sy, 9.8 + k * 0.4), (0.07, 0.56, 0.07), "STEEL_DARK", 0.0)
    pipe("pp_stk_pipe", (-3.9, -3.1, 10.75), (-3.9, 2.8, 10.75), 0.42, "STEEL")
    for i, y in enumerate((-2.0, 0.0, 2.0)):
        pc.add_cyl(f"pp_stk_pipe_fl{i}", (-3.9, y, 10.75), 0.56, 0.26, "STEEL_DARK", axis="Y", vertices=12)

    # transformers
    transformer("pp_tr0", 5.0, -4.2, Z)
    transformer("pp_tr1", 5.0, -1.9, Z)
    pipe("pp_tr_bus", (6.1, -4.2, 4.25), (5.0, -4.2, 4.25), 0.09, "CRIMSON_DARK", vertices=8)
    pc.add_box("pp_tr_cable", (3.5, -3.05, 4.65), (0.5, 1.9, 0.12), "STEEL_DARK", 0.03)
    pc.add_box("pp_tr_cable2", (3.5, -3.05, 4.0), (0.16, 0.16, 1.5), "STEEL_DARK", 0.03)

    # props
    barrel("pp_barr0", 6.4, 0.85, Z, r=0.36, h=1.0)
    barrel("pp_barr1", 6.4, 1.68, Z, r=0.36, h=1.0)
    crate("pp_crate0", 6.4, -5.4, Z, 0.9, 0.9, 0.85)
    hazard_x("pp_slab_hz", 6.28, 1, -0.2, 2.4, 0.76, 0.12, 0.08, 8)
# ----------------------------------------------------------------------------
# 3. ore refinery (20 x 16, h ~13.8)
# ----------------------------------------------------------------------------
def belt_conv(nm, p1, p2, w=1.5, main="STEEL_DARK", rail="STEEL", belt="BLACK"):
    a = Vector(p1)
    b = Vector(p2)
    d = (b - a).normalized()
    lat = Vector((0, 0, 1)).cross(d)
    lat.normalize()
    beam(nm, a, b, w, 0.4, main, 0.06)
    up = Vector((0, 0, 0.22))
    beam(nm + "_belt", a + up, b + up, w * 0.7, 0.12, belt, 0.0)
    for s in (-1, 1):
        o = lat * (s * w * 0.5) + Vector((0, 0, 0.08))
        beam(f"{nm}_rail{s}", a + o, b + o, 0.12, 0.64, rail, 0.03)
    for ti, t in enumerate((0.3, 0.6, 0.88)):
        pm = a + (b - a) * t
        for s in (-1, 1):
            o = lat * (s * w * 0.5)
            base = Vector((pm.x + o.x, pm.y + o.y, 0.75))
            top = Vector((pm.x + o.x, pm.y + o.y, pm.z - 0.22))
            beam(f"{nm}_leg{ti}_{s}", base, top, 0.17, 0.17, main, 0.03)
        bl = pm + lat * (-w * 0.5)
        br = pm + lat * (w * 0.5)
        zt = 0.75 + (pm.z - 0.97) * 0.45
        beam(f"{nm}_tie{ti}", (bl.x, bl.y, zt), (br.x, br.y, zt), 0.13, 0.13, main)
        beam(f"{nm}_br{ti}", (bl.x, bl.y, zt), (br.x, br.y, zt + (pm.z - 0.97) * 0.4), 0.11, 0.11, main)


def build_ore_refinery():
    pc.reset_scene()
    Z = 0.8
    pc.add_box("or_slab", (0, 0, 0.4), (20, 16, 0.8), "CONCRETE_DARK", 0.25)
    for i, x in enumerate((-6.4, -2.2, 2.0, 6.4)):
        pc.add_box(f"or_seam_x{i}", (x, 0, 0.815), (0.14, 15.5, 0.05), "GRIME", 0.0)
    pc.add_box("or_seam_y", (0, 0.5, 0.815), (19.5, 0.14, 0.05), "GRIME", 0.0)

    # main hall
    pc.add_box("or_hall", (-3.0, 1.5, 5.1), (11.0, 10.5, 8.6), "CONCRETE", 0.32)
    pc.add_box("or_hall_base", (-3.0, 1.5, 1.5), (11.4, 10.9, 1.4), "CONCRETE_DARK", 0.16)
    pc.add_box("or_hall_band", (-3.0, 1.5, 8.85), (11.3, 10.8, 0.9), "CRIMSON", 0.12)
    pc.add_box("or_hall_cornice", (-3.0, 1.5, 9.45), (11.6, 11.1, 0.35), "CONCRETE_LIGHT", 0.1)
    for i in range(17):
        pc.add_box(f"or_riv_y{i}", (-8.1 + i * 0.64, -3.96, 8.85), (0.16, 0.1, 0.16), "STEEL_LIGHT", 0.03)
    for i in range(16):
        pc.add_box(f"or_riv_x{i}", (2.71, -3.3 + i * 0.64, 8.85), (0.1, 0.16, 0.16), "STEEL_LIGHT", 0.03)

    # -Y wall: pilasters, windows, pipe run
    for i, x in enumerate((-7.9, -4.9, -1.9, 1.1)):
        pc.add_box(f"or_pil{i}", (x, -3.88, 4.9), (0.6, 0.4, 5.2), "CONCRETE_LIGHT", 0.08)
    for i, x in enumerate((-6.4, -3.4, -0.4)):
        win_y(f"or_wy{i}", -3.75, -1, x, 6.6, 1.5, 1.7, mull=1)
    pipe("or_pipe_a", (-5.6, -4.35, 5.3), (2.0, -4.35, 5.3), 0.4, "STEEL")
    pipe("or_pipe_b", (2.0, -4.35, 5.3), (2.0, -3.7, 5.3), 0.4, "STEEL")
    pc.add_sphere("or_pipe_el", (2.0, -4.35, 5.3), 0.46, "STEEL_DARK", segments=12, rings=6)
    pc.add_cyl("or_pipe_fl0", (2.0, -3.9, 5.3), 0.56, 0.24, "STEEL_DARK", axis="Y", vertices=12)
    for i, x in enumerate((-3.5, -1.2, 1.0)):
        pc.add_cyl(f"or_pipe_fl{i+1}", (x, -4.35, 5.3), 0.52, 0.24, "STEEL_DARK", axis="X", vertices=12)
    pc.add_cyl("or_valve_stem", (-0.2, -4.35, 5.98), 0.11, 0.78, "STEEL_DARK", vertices=8)
    pc.add_torus("or_valve_wheel", (-0.2, -4.35, 6.4), 0.38, 0.08, "CRIMSON_LIGHT", major_segments=16, minor_segments=6)
    for i, x in enumerate((-3.5, -0.2, 1.9)):
        pc.add_box(f"or_pipe_br{i}", (x, -3.95, 4.86), (0.24, 0.88, 0.2), "STEEL_DARK", 0.03)
    pipe("or_pipe_low", (-4.8, -4.18, 3.2), (1.6, -4.18, 3.2), 0.22, "STEEL_LIGHT")
    for i, x in enumerate((-3.4, -1.2, 1.6)):
        pc.add_box(f"or_pipe_low_cl{i}", (x, -3.95, 3.2), (0.24, 0.62, 0.52), "STEEL_DARK", 0.03)

    # front +X wall
    door_x("or_door", 2.5, 1, 0.2, Z, 1.8, 3.0)
    win_x("or_wx", 2.5, 1, -2.35, 6.6, 1.4, 2.0, mull=1)
    star_x("or_star", 2.5, 1, 0.2, 6.55, 1.3)
    pc.add_box("or_step", (3.35, 0.2, 0.92), (1.5, 2.6, 0.24), "CONCRETE_LIGHT", 0.06)
    hazard_x("or_step_hz", 4.1, 1, -1.1, 1.5, 0.92, 0.2, 0.08, 7)

    # gable roof + ridge vent + secondary stack
    gable_x("or_roof", -9.0, 3.0, 1.5, 5.8, 9.4, 10.9, "CONCRETE_DARK", 0.12)
    pc.add_box("or_rvent", (-3.3, 1.5, 10.95), (7.0, 1.6, 0.7), "STEEL_DARK", 0.1)
    for s, y in ((-1, 0.67), (1, 2.33)):
        pc.add_box(f"or_rvent_gl{s}", (-3.3, y, 10.95), (6.4, 0.14, 0.42), "BLACK", 0.0)
        for k in range(4):
            pc.add_box(f"or_rvent_sl{s}{k}", (-3.3, y + s * 0.03, 10.8 + k * 0.1), (6.5, 0.14, 0.06), "STEEL_LIGHT", 0.0)
    pc.add_box("or_rvent_cap", (-3.3, 1.5, 11.38), (7.2, 1.9, 0.16), "CRIMSON_DARK", 0.06)
    pc.add_cyl("or_stk2", (-0.6, 4.6, 10.9), 0.85, 3.4, "CONCRETE", vertices=16)
    pc.add_cyl("or_stk2_ring", (-0.6, 4.6, 11.0), 0.93, 0.5, "CRIMSON", vertices=16)
    pc.add_cone("or_stk2_up", (-0.6, 4.6, 13.05), 0.85, 0.68, 0.9, "CONCRETE_LIGHT", vertices=16)
    pc.add_cyl("or_stk2_rim", (-0.6, 4.6, 13.63), 0.78, 0.26, "STEEL_DARK", vertices=16)
    pc.add_cyl("or_stk2_soot", (-0.6, 4.6, 13.77), 0.6, 0.1, "BLACK", vertices=16)
    pc.add_box("or_roof_ac", (-7.2, 3.6, 10.3), (2.2, 1.8, 0.8), "STEEL", 0.08)
    pc.add_box("or_roof_ac_s", (-7.2, 3.6, 10.72), (1.7, 0.3, 0.06), "BLACK", 0.0)

    # thick chimney (-6.9, -5.2)
    cx, cy = -6.9, -5.2
    pc.add_box("or_ch_plinth", (cx, cy, 1.3), (4.6, 4.6, 1.0), "CONCRETE_DARK", 0.15)
    pc.add_cyl("or_ch_shaft", (cx, cy, 6.0), 1.65, 8.4, "CONCRETE", vertices=20)
    pc.add_cyl("or_ch_collar", (cx, cy, 2.4), 1.8, 1.2, "CONCRETE_DARK", vertices=20, bevel=0.1)
    pc.add_cyl("or_ch_ring", (cx, cy, 7.6), 1.74, 0.8, "CRIMSON", vertices=20)
    pc.add_cyl("or_ch_band", (cx, cy, 9.0), 1.73, 0.3, "STEEL_DARK", vertices=20)
    pc.add_cone("or_ch_up", (cx, cy, 11.7), 1.65, 1.3, 3.0, "CONCRETE_LIGHT", vertices=20)
    pc.add_cyl("or_ch_ring2", (cx, cy, 12.4), 1.43, 0.45, "CRIMSON", vertices=20)
    pc.add_cyl("or_ch_rim", (cx, cy, 13.35), 1.42, 0.5, "STEEL_DARK", vertices=20)
    pc.add_cyl("or_ch_soot", (cx, cy, 13.63), 1.2, 0.12, "BLACK", vertices=20)
    for s in (-1, 1):
        pc.add_box(f"or_ch_lr{s}", (cx + 1.66, cy + s * 0.28, 6.1), (0.08, 0.08, 8.2), "STEEL_DARK", 0.0)
    for k in range(12):
        pc.add_box(f"or_ch_rung{k}", (cx + 1.68, cy, 2.5 + k * 0.65), (0.08, 0.58, 0.07), "STEEL_DARK", 0.0)
    pipe("or_ch_pipe", (cx + 1.2, cy + 0.9, 3.6), (cx + 1.2, cy + 0.9, 2.0), 0.2, "STEEL_DARK", vertices=8)

    # control annex (front +Y)
    pc.add_box("or_anx", (4.55, 4.8, 2.9), (4.1, 4.4, 4.2), "CONCRETE", 0.2)
    pc.add_box("or_anx_base", (4.55, 4.8, 1.3), (4.4, 4.7, 1.0), "CONCRETE_DARK", 0.12)
    pc.add_box("or_anx_band", (4.55, 4.8, 4.65), (4.35, 4.65, 0.55), "CRIMSON", 0.08)
    pc.add_box("or_anx_roof", (4.55, 4.8, 5.2), (4.4, 4.7, 0.4), "CONCRETE_DARK", 0.1)
    win_x("or_anx_wx", 6.6, 1, 4.8, 3.3, 1.8, 1.4, mull=1)
    win_y("or_anx_wy", 2.6, -1, 5.0, 3.3, 1.5, 1.4, mull=1)
    door_y("or_anx_door", 2.6, -1, 3.3, Z, 1.0, 2.5)
    pc.add_box("or_anx_step", (3.3, 2.15, 0.9), (1.5, 0.8, 0.2), "CONCRETE_LIGHT", 0.05)
    pc.add_box("or_anx_ac", (4.8, 5.2, 5.75), (1.5, 1.3, 0.7), "STEEL", 0.08)
    for i in range(3):
        pc.add_box(f"or_anx_ac_s{i}", (4.35 + i * 0.45, 5.2, 6.12), (0.24, 1.05, 0.06), "BLACK", 0.0)
    pc.add_cyl("or_anx_flue", (3.2, 4.0, 5.9), 0.18, 1.0, "STEEL_DARK", vertices=10)
    pc.add_cyl("or_anx_flue_cap", (3.2, 4.0, 6.46), 0.32, 0.14, "STEEL_LIGHT", vertices=10)
    pipe("or_anx_drain", (6.62, 3.6, 5.0), (6.62, 3.6, 0.82), 0.1, "STEEL_DARK", vertices=8)

    # ore unloading bay
    pc.add_box("or_pad", (6.6, -4.8, 0.9), (6.4, 5.6, 0.2), "GRIME", 0.05)
    pc.add_box("or_ret_w", (6.6, -7.7, 1.25), (6.6, 0.3, 0.9), "CONCRETE", 0.08)
    pc.add_box("or_ret_e", (9.85, -4.8, 1.25), (0.3, 5.6, 0.9), "CONCRETE", 0.08)
    for i in range(8):
        pc.add_box(f"or_hz_curb{i}", (3.9 + i * 0.74, -7.89, 1.45), (0.72, 0.12, 0.22), "HAZARD" if i % 2 == 0 else "BLACK", 0.03)
    pile = ((7.3, -5.5, 1.05, "GOLD"), (8.0, -6.0, 0.8, "RUST"), (7.7, -4.8, 0.75, "HAZARD"), (6.5, -5.9, 0.72, "RUST"),
            (8.2, -5.2, 0.62, "GOLD"), (6.8, -4.7, 0.55, "GUNMETAL"), (7.4, -5.1, 0.6, "HAZARD"), (8.9, -5.6, 0.5, "GOLD"))
    for i, (x, y, r, m) in enumerate(pile):
        pc.add_sphere(f"or_ore{i}", (x, y, 1.0 + r * 0.5), r, m, segments=10, rings=6, scale=(1.0, 1.0, 0.75))
    # conveyor inlet hopper
    pc.add_box("or_hop_in", (5.2, -3.2, 1.6), (1.9, 2.1, 1.3), "STEEL_DARK", 0.1)
    pc.add_box("or_hop_in_rim", (5.2, -3.2, 2.32), (2.08, 2.28, 0.22), "CRIMSON", 0.06)
    hazard_y("or_hop_in_hz", -4.25, -1, 4.35, 6.05, 1.62, 0.3, 0.08, 4)
    # conveyor belt + discharge hopper
    belt_conv("or_conv", (5.2, -3.2, 2.25), (3.75, -1.55, 9.05), 1.5)
    pc.add_box("or_hop_out", (2.9, -1.2, 9.9), (2.3, 2.5, 1.7), "STEEL_DARK", 0.12)
    pc.add_box("or_hop_out_rim", (2.9, -1.2, 10.82), (2.52, 2.72, 0.22), "CRIMSON", 0.06)
    pc.add_box("or_hop_out_stripe", (4.07, -1.2, 9.9), (0.08, 2.1, 0.4), "CRIMSON_DARK", 0.02)
    for s in (-1, 1):
        pc.add_box(f"or_hop_out_br{s}", (2.55, -1.2 + s * 0.8, 8.95), (0.3, 0.3, 0.9), "STEEL_DARK", 0.04)

    # props
    barrel("or_barr0", 9.2, 2.0, Z, r=0.4)
    barrel("or_barr1", 9.2, 2.85, Z, r=0.4)
    crate("or_crate0", 8.5, 0.5, Z, 1.2, 1.2, 1.1)
    crate("or_crate1", 8.5, 0.5, Z + 1.12, 0.95, 0.95, 0.8, mat="OLIVE_DARK")
    pc.add_box("or_road_hz_a", (5.0, -1.75, 0.84), (2.6, 0.22, 0.08), "HAZARD", 0.02)
    pc.add_box("or_road_hz_b", (5.0, -1.75, 0.84), (0.5, 0.24, 0.09), "BLACK", 0.02)
# ----------------------------------------------------------------------------
# 4. barracks (12 x 10, h ~7.9)
# ----------------------------------------------------------------------------
def build_barracks():
    pc.reset_scene()
    Z = 0.6
    pc.add_box("br_slab", (0, 0, 0.3), (12, 10, 0.6), "CONCRETE_DARK", 0.2)
    for i, x in enumerate((-4.0, -1.0, 2.0, 4.6)):
        pc.add_box(f"br_seam_x{i}", (x, 0, 0.608), (0.12, 9.7, 0.04), "GRIME", 0.0)
    pc.add_box("br_seam_y", (0, -2.0, 0.608), (11.7, 0.12, 0.04), "GRIME", 0.0)

    # building shell
    pc.add_box("br_body", (-0.8, 0.3, 2.875), (8.4, 7.4, 4.55), "CONCRETE", 0.25)
    pc.add_box("br_base", (-0.8, 0.3, 1.25), (8.8, 7.8, 1.3), "OLIVE_DARK", 0.12)
    pc.add_box("br_belt", (-0.8, 0.3, 2.08), (8.56, 7.56, 0.24), "CRIMSON", 0.08)
    gable_x("br_roof", -5.5, 3.9, 0.3, 4.3, 5.1, 6.75, "OLIVE_DARK", 0.12)
    pc.add_box("br_ridge", (-0.8, 0.3, 6.82), (9.6, 0.44, 0.22), "CRIMSON", 0.06)
    pc.add_box("br_fascia_f", (3.98, 0.3, 5.12), (0.24, 8.8, 0.28), "CRIMSON_DARK", 0.05)
    pc.add_box("br_fascia_r", (-5.58, 0.3, 5.12), (0.24, 8.8, 0.28), "CRIMSON_DARK", 0.05)
    pc.add_sphere("br_finial", (3.96, 0.3, 6.84), 0.18, "GOLD", segments=10, rings=6)
    star_x("br_star", 3.9, 1, 0.3, 5.92, 0.9)
    # eave brackets (front gable)
    for i, wy in enumerate((-3.4, 3.95)):
        pc.add_box(f"br_eave_br{i}", (3.85, wy, 5.0), (0.4, 0.3, 0.5), "WOOD", 0.04)

    # front door + stoop + canopy
    door_x("br_door", 3.4, 1, 0.3, Z, 2.2, 2.8)
    pc.add_box("br_stoop", (4.15, 0.3, 0.75), (1.5, 3.0, 0.3), "CONCRETE_LIGHT", 0.08)
    pc.add_box("br_stoop2", (5.2, 0.3, 0.675), (0.7, 3.2, 0.15), "CONCRETE", 0.05)
    pc.add_box("br_canopy", (3.98, 0.3, 3.9), (1.2, 3.2, 0.22), "STEEL_DARK", 0.06)
    pc.add_box("br_canopy_edge", (4.58, 0.3, 3.9), (0.1, 3.22, 0.26), "CRIMSON", 0.03)
    for s in (-1, 1):
        beam(f"br_canopy_strut{s}", (3.42, 0.3 + s * 1.3, 3.2), (4.48, 0.3 + s * 1.3, 3.82), 0.09, 0.09, "STEEL_DARK")

    # front windows + shutters
    for i, wy in enumerate((-2.1, 2.7)):
        win_x(f"br_fw{i}", 3.4, 1, wy, 3.7, 1.2, 1.3, mull=1)
        for s in (-1, 1):
            pc.add_box(f"br_fsh{i}_{s}", (3.44, wy + s * 0.79, 3.7), (0.14, 0.38, 1.32), "CRIMSON_DARK", 0.03)
    # -Y side wall
    for i, x in enumerate((-3.6, -1.7, 0.2, 2.1)):
        win_y(f"br_sw{i}", -3.4, -1, x, 3.55, 1.2, 1.4, mull=1)
        for s in (-1, 1):
            pc.add_box(f"br_ssh{i}_{s}", (x + s * 0.79, -3.44, 3.55), (0.38, 0.14, 1.42), "CRIMSON_DARK", 0.03)
    for i, x in enumerate((-4.65, -2.65, -0.75, 1.15, 3.05)):
        pc.add_box(f"br_spil{i}", (x, -3.5, 3.4), (0.42, 0.3, 3.4), "CONCRETE_DARK", 0.05)
    # +Y wall
    for i, x in enumerate((-3.6, -0.8, 2.0)):
        win_y(f"br_nw{i}", 4.0, 1, x, 3.6, 1.2, 1.4, mull=1)
    for i, x in enumerate((-4.65, -2.2, 0.6, 3.05)):
        pc.add_box(f"br_npil{i}", (x, 4.1, 3.4), (0.42, 0.3, 3.4), "CONCRETE_DARK", 0.05)
    # rear -X wall
    for i, wy in enumerate((-1.2, 2.0)):
        win_x(f"br_rw{i}", -5.0, -1, wy, 3.6, 1.2, 1.4, mull=1)
    # corner crimson strips
    for i, (cx, cy) in enumerate(((3.42, -3.38), (3.42, 3.98), (-5.02, -3.38), (-5.02, 3.98))):
        pc.add_box(f"br_corner{i}", (cx, cy, 3.0), (0.18, 0.44, 4.2), "CRIMSON_DARK", 0.04)

    # roof vents + antenna
    for i, (vx, vy, rz) in enumerate(((-2.8, 1.2, 6.75), (0.9, -1.2, 6.55))):
        pc.add_cyl(f"br_rvent{i}", (vx, vy, rz), 0.28, 0.9, "STEEL_DARK", vertices=12)
        pc.add_cone(f"br_rvent_c{i}", (vx, vy, rz + 0.55), 0.46, 0.12, 0.24, "STEEL_LIGHT", vertices=12)
        pc.add_cyl(f"br_rvent_b{i}", (vx, vy, rz - 0.42), 0.4, 0.14, "CRIMSON", vertices=12)
    pc.add_cyl("br_ant", (-2.0, 0.3, 7.3), 0.05, 1.15, "STEEL_DARK", vertices=8)
    pc.add_box("br_ant_x", (-2.0, 0.3, 7.62), (0.55, 0.05, 0.05), "STEEL_DARK", 0.0)
    pc.add_sphere("br_ant_tip", (-2.0, 0.3, 7.91), 0.1, "CRIMSON_LIGHT", segments=8, rings=5)

    # flagpole with waving red flag
    fx, fy = 5.0, 3.2
    pc.add_box("br_flag_base", (fx, fy, 0.75), (0.56, 0.56, 0.3), "CONCRETE_DARK", 0.06)
    pc.add_cyl("br_pole", (fx, fy, 4.05), 0.085, 6.3, "STEEL", vertices=10)
    pc.add_sphere("br_pole_fin", (fx, fy, 7.28), 0.13, "GOLD", segments=10, rings=6)
    flag = ((0.0, 6.55, 0.14, "CRIMSON_LIGHT"), (0.05, 6.62, -0.2, "CRIMSON"), (-0.02, 6.55, 0.16, "CRIMSON"))
    for i, (dx, fz, ang, m) in enumerate(flag):
        pc.add_box(f"br_flag{i}", (fx + dx, fy - 0.36 - i * 0.56, fz), (0.07, 0.56, 0.8), m, 0.02, rot=(0, 0, ang))
    pc.add_star("br_flag_star", (fx + 0.1, fy - 0.36, 6.56), 0.17, 0.06, "GOLD", rot=(0.0, 0.0, math.pi / 2))

    # sandbag redoubt + props
    sandbag_wall("br_sb_a", 4.9, -4.15, 0.0, 0.95, 4, 3, Z, along="y")
    sandbag_wall("br_sb_b", 4.35, -4.05, 0.95, 0.0, 2, 3, Z, along="x")
    barrel("br_barr0", 5.4, 2.2, Z, r=0.38, h=1.05)
    barrel("br_barr1", 5.4, 1.42, Z, r=0.38, h=1.05)
    crate("br_crate0", 5.35, -0.4, Z, 0.95, 0.95, 0.85)
# ----------------------------------------------------------------------------
# 5. war factory (22 x 18, h ~12.4)
# ----------------------------------------------------------------------------
def build_war_factory():
    pc.reset_scene()
    Z = 1.0
    pc.add_box("wf_slab", (0, 0, 0.5), (22, 18, 1.0), "CONCRETE_DARK", 0.3)
    for i, x in enumerate((-7.0, -3.0, 1.0, 5.0, 9.0)):
        pc.add_box(f"wf_seam_x{i}", (x, 0, 1.015), (0.14, 17.4, 0.05), "GRIME", 0.0)
    for i, y in enumerate((-4.5, 0.0, 4.5)):
        pc.add_box(f"wf_seam_y{i}", (0, y, 1.015), (21.4, 0.14, 0.05), "GRIME", 0.0)
    for i, (x, y) in enumerate(((9.2, -5.6), (9.4, 0.6), (9.3, -2.4))):
        pc.add_box(f"wf_deck_panel{i}", (x, y, 1.045), (2.6, 2.6, 0.09), "CONCRETE", 0.04)

    # main hall
    pc.add_box("wf_hall", (-1.0, 0.0, 5.3), (16.0, 14.0, 8.6), "CONCRETE", 0.3)
    pc.add_box("wf_base", (-1.0, 0.0, 1.8), (16.4, 14.4, 1.6), "CONCRETE_DARK", 0.18)
    pc.add_box("wf_band", (-1.0, 0.0, 8.9), (16.3, 14.3, 0.75), "CRIMSON", 0.12)
    pc.add_box("wf_cornice", (-1.0, 0.0, 9.65), (16.6, 14.6, 0.35), "CONCRETE_LIGHT", 0.1)
    for i in range(26):
        pc.add_box(f"wf_riv_y{i}", (-8.8 + i * 0.62, -7.21, 8.9), (0.16, 0.1, 0.16), "STEEL_LIGHT", 0.03)
    for i in range(23):
        pc.add_box(f"wf_riv_x{i}", (7.21, -6.8 + i * 0.62, 8.9), (0.1, 0.16, 0.16), "STEEL_LIGHT", 0.03)

    # gable roof, ridge cap, front star, monitor
    gable_x("wf_roof", -9.5, 7.5, 0.0, 7.5, 9.7, 11.5, "CONCRETE_DARK", 0.12)
    pc.add_box("wf_ridge", (-1.0, 0.0, 11.52), (17.4, 0.55, 0.28), "STEEL_DARK", 0.06)
    star_x("wf_star", 7.5, 1, 0.0, 10.55, 1.0)
    pc.add_box("wf_mon", (-1.0, 0.0, 11.3), (9.0, 4.6, 1.4), "CONCRETE", 0.15)
    for s in (-1, 1):
        pc.add_box(f"wf_mon_gl{s}", (-1.0, s * 2.36, 11.5), (8.2, 0.14, 0.7), "GLASS", 0.0)
        for i in range(8):
            pc.add_box(f"wf_mon_mu{s}{i}", (-4.5 + i * 1.0, s * 2.43, 11.5), (0.1, 0.14, 0.76), "STEEL_DARK", 0.0)
    pc.add_box("wf_mon_cap", (-1.0, 0.0, 12.15), (9.8, 5.2, 0.4), "CONCRETE_DARK", 0.1)
    for s in (-1, 1):
        pc.add_box(f"wf_mon_cap_fr{s}", (-1.0, s * 2.62, 12.15), (9.84, 0.14, 0.3), "CRIMSON", 0.03)
    # roof vents + equipment
    for i, (vx, vy) in enumerate(((-7.6, -4.5), (-7.6, 4.5), (4.4, 4.4))):
        pc.add_cyl(f"wf_rv{i}", (vx, vy, 10.7), 0.82, 1.4, "STEEL_DARK", vertices=16)
        pc.add_cone(f"wf_rv_c{i}", (vx, vy, 11.56), 1.05, 0.3, 0.45, "STEEL_LIGHT", vertices=16)
        pc.add_cyl(f"wf_rv_gl{i}", (vx, vy, 10.7), 0.86, 0.24, "BLACK", vertices=16)
    pc.add_box("wf_roof_ac", (-3.2, -4.6, 10.9), (3.0, 2.0, 0.9), "STEEL", 0.1)
    for i in range(4):
        pc.add_box(f"wf_roof_ac_s{i}", (-4.3 + i * 0.72, -4.6, 11.38), (0.3, 1.6, 0.06), "BLACK", 0.0)
    pc.add_box("wf_roof_ac2", (-8.0, 0.6, 11.15), (2.2, 2.6, 0.9), "STEEL_DARK", 0.1)
    hazard_x("wf_roof_ac2_hz", -6.9, 1, -0.4, 1.6, 11.15, 0.26, 0.08, 4)
    pipe("wf_roof_pipe", (-6.2, 4.2, 11.05), (-2.6, 4.2, 11.05), 0.28, "STEEL_LIGHT")
    for i, x in enumerate((-5.6, -3.2)):
        pc.add_box(f"wf_roof_pipe_s{i}", (x, 4.2, 10.72), (0.24, 0.5, 0.7), "STEEL_DARK", 0.03)
    pc.add_cyl("wf_roof_ant", (-8.4, 2.2, 11.9), 0.07, 3.0, "STEEL_DARK", vertices=8)
    pc.add_sphere("wf_roof_ant_tip", (-8.4, 2.2, 13.42), 0.13, "CRIMSON_LIGHT", segments=8, rings=5)

    # massive roller door (front +X, wall face x=7)
    pc.add_box("wf_door_black", (6.85, 0.0, 4.1), (0.3, 5.2, 6.2), "BLACK", 0.0)
    for i in range(13):
        m = "GUNMETAL" if i % 2 == 0 else "STEEL"
        pc.add_box(f"wf_slat{i}", (7.06, 0.0, 2.05 + i * 0.42), (0.16, 5.2, 0.36), m, 0.04)
    pc.add_box("wf_slat_bar", (7.1, 0.0, 1.92), (0.24, 5.36, 0.26), "STEEL_DARK", 0.05)
    hazard_x("wf_slat_hz", 7.22, 1, -2.6, 2.6, 1.92, 0.2, 0.08, 10)
    pc.add_box("wf_door_box", (7.15, 0.0, 7.6), (0.5, 5.7, 0.8), "STEEL_DARK", 0.08)
    for i, y in enumerate((-2.72, 2.72)):
        pc.add_box(f"wf_guide{i}", (7.2, y, 4.2), (0.4, 0.38, 6.4), "CRIMSON_DARK", 0.06)
    for i, y in enumerate((-3.32, 3.32)):
        pc.add_box(f"wf_col{i}", (7.2, y, 4.5), (0.55, 0.7, 7.0), "CRIMSON_DARK", 0.08)
        for k in range(4):
            pc.add_box(f"wf_col{i}_rv{k}", (7.48, y, 2.0 + k * 1.7), (0.08, 0.4, 0.16), "STEEL_LIGHT", 0.0)
    hazard_x("wf_col_hz_a", 7.48, 1, -3.65, -2.99, 1.6, 0.95, 0.1, 2)
    hazard_x("wf_col_hz_b", 7.48, 1, 2.99, 3.65, 1.6, 0.95, 0.1, 2)
    pc.add_box("wf_header", (7.2, 0.0, 8.3), (0.6, 7.4, 0.6), "CRIMSON_DARK", 0.08)
    pc.add_box("wf_lintel", (7.25, 0.0, 8.68), (0.85, 7.9, 0.5), "CONCRETE_LIGHT", 0.1)
    # front flank windows (left of the door)
    for i, y in enumerate((-5.75, -4.45)):
        win_x(f"wf_ffw{i}", 7.0, 1, y, 6.6, 1.1, 2.2, mull=1)
    pc.add_box("wf_flank_stripe", (7.06, -5.2, 3.1), (0.14, 2.4, 0.55), "CRIMSON", 0.04)
    pc.add_box("wf_flank_stripe2", (7.06, -5.2, 3.1), (0.16, 0.5, 0.6), "HAZARD", 0.03)
    # corner strips
    for i, (cx, cy) in enumerate(((7.04, -6.95), (7.04, 6.95), (-9.04, -6.95), (-9.04, 6.95))):
        pc.add_box(f"wf_corner{i}", (cx, cy, 5.4), (0.18, 0.42, 8.0), "CRIMSON_DARK", 0.04)

    # -Y wall: pilasters, windows, pipes, personnel door
    for i, x in enumerate((-8.5, -5.4, -2.3, 0.8, 3.9, 6.4)):
        pc.add_box(f"wf_pil{i}", (x, -7.15, 5.8), (0.8, 0.5, 6.4), "CONCRETE_LIGHT", 0.08)
    for i, x in enumerate((-3.85, -0.75, 2.35, 5.15)):
        win_y(f"wf_wy{i}", -7.0, -1, x, 6.4, 1.9, 3.0, mull=2)
    pipe("wf_vpipe", (1.7, -7.38, 2.6), (1.7, -7.38, 9.0), 0.24, "STEEL_LIGHT")
    pipe("wf_hpipe", (-5.0, -7.38, 4.2), (1.7, -7.38, 4.2), 0.22, "STEEL_LIGHT")
    for i, z in enumerate((3.0, 5.0, 7.0, 8.8)):
        pc.add_box(f"wf_vpipe_cl{i}", (1.7, -7.3, z), (0.62, 0.55, 0.22), "STEEL_DARK", 0.03)
    for i, x in enumerate((-4.6, -1.6, 1.0)):
        pc.add_box(f"wf_hpipe_cl{i}", (x, -7.3, 4.2), (0.22, 0.55, 0.58), "STEEL_DARK", 0.03)
    door_y("wf_sdoor", -7.0, -1, -6.95, Z, 1.2, 2.6)
    pc.add_box("wf_sdoor_step", (-6.95, -7.32, 1.1), (1.6, 0.75, 0.2), "CONCRETE_LIGHT", 0.05)
    pc.add_box("wf_sdoor_canopy", (-6.95, -7.45, 3.95), (1.9, 1.0, 0.18), "STEEL_DARK", 0.05)
    hazard_y("wf_sdoor_hz", -7.95, -1, -7.6, -6.3, 3.95, 0.22, 0.08, 5)
    # exterior workbench
    pc.add_box("wf_bench", (-2.0, -7.42, 1.75), (2.4, 0.62, 1.4), "WOOD", 0.08)
    pc.add_box("wf_bench_top", (-2.0, -7.42, 2.5), (2.6, 0.75, 0.12), "STEEL_DARK", 0.04)
    pc.add_box("wf_toolbox", (-2.5, -7.44, 2.82), (0.7, 0.45, 0.5), "CRIMSON", 0.06)
    pc.add_box("wf_toolbox2", (-1.4, -7.44, 2.74), (0.5, 0.4, 0.34), "GUNMETAL", 0.05)

    # control annex (front +Y)
    pc.add_box("wf_anx", (8.7, 5.3, 3.2), (3.4, 3.8, 4.4), "CONCRETE", 0.2)
    pc.add_box("wf_anx_base", (8.7, 5.3, 1.45), (3.6, 4.0, 0.9), "CONCRETE_DARK", 0.1)
    pc.add_box("wf_anx_band", (8.7, 5.3, 4.95), (3.5, 3.9, 0.5), "CRIMSON", 0.08)
    pc.add_box("wf_anx_roof", (8.7, 5.3, 5.57), (3.7, 4.1, 0.35), "CONCRETE_DARK", 0.1)
    win_x("wf_anx_wx", 10.4, 1, 5.3, 3.4, 1.8, 1.3, mull=1)
    win_y("wf_anx_wy", 3.4, -1, 9.3, 3.4, 1.4, 1.3, mull=1)
    door_y("wf_anx_door", 3.4, -1, 7.7, Z, 1.0, 2.5)
    pc.add_box("wf_anx_step", (7.7, 2.95, 1.1), (1.5, 0.8, 0.2), "CONCRETE_LIGHT", 0.05)
    pc.add_box("wf_anx_ac", (8.9, 5.6, 6.1), (1.5, 1.3, 0.7), "STEEL", 0.08)
    for i in range(3):
        pc.add_box(f"wf_anx_ac_s{i}", (8.45 + i * 0.45, 5.6, 6.47), (0.24, 1.05, 0.06), "BLACK", 0.0)
    pc.add_cyl("wf_anx_flue", (7.7, 6.5, 6.2), 0.18, 1.0, "STEEL_DARK", vertices=10)
    pc.add_cyl("wf_anx_flue_cap", (7.7, 6.5, 6.76), 0.32, 0.14, "STEEL_LIGHT", vertices=10)
    pipe("wf_anx_drain", (10.42, 4.0, 5.4), (10.42, 4.0, 1.02), 0.1, "STEEL_DARK", vertices=8)

    # side crane on -Y apron
    cx, cy = -0.5, -7.9
    pc.add_box("wf_crane_base", (cx, cy, 1.45), (2.8, 2.0, 0.9), "CONCRETE_DARK", 0.12)
    lattice_mast("wf_crane_mast", cx, cy, 1.9, 10.5, 0.5, 0.42, "STEEL_DARK", levels=6)
    pc.add_box("wf_crane_tt", (cx, cy, 10.67), (1.8, 1.5, 0.34), "STEEL", 0.07)
    pc.add_box("wf_crane_cab", (cx - 0.75, cy, 11.3), (1.5, 1.3, 1.1), "STEEL", 0.12)
    pc.add_box("wf_crane_cab_gl", (cx + 0.03, cy, 11.42), (0.14, 0.95, 0.52), "BLACK", 0.0)
    pc.add_box("wf_crane_cab_roof", (cx - 0.75, cy, 11.92), (1.7, 1.5, 0.14), "CRIMSON", 0.04)
    pc.add_box("wf_crane_apex", (cx, cy, 11.5), (0.34, 0.34, 1.6), "STEEL_DARK", 0.05)
    pc.add_sphere("wf_crane_beacon", (cx, cy, 12.36), 0.16, "CRIMSON_LIGHT", segments=10, rings=6)
    j0, j1, jz = 0.3, 9.3, 10.75
    for s in (-1, 1):
        pc.add_box(f"wf_jib_low{s}", ((j0 + j1) / 2, cy + s * 0.36, jz), (j1 - j0, 0.14, 0.18), "STEEL", 0.04)
    pc.add_box("wf_jib_top", ((j0 + j1) / 2, cy, jz + 0.52), (j1 - j0, 0.16, 0.18), "STEEL_DARK", 0.04)
    bays = 7
    bl = (j1 - j0) / bays
    for k in range(bays):
        x0 = j0 + k * bl
        beam(f"wf_jib_da{k}", (x0, cy - 0.36, jz), (x0 + bl, cy, jz + 0.52), 0.11, 0.11, "STEEL_DARK")
        beam(f"wf_jib_db{k}", (x0, cy + 0.36, jz), (x0 + bl, cy, jz + 0.52), 0.11, 0.11, "STEEL_DARK")
        pc.add_box(f"wf_jib_v{k}", (x0 + bl * 0.5, cy, jz + 0.26), (0.08, 0.72, 0.08), "STEEL_DARK", 0.0)
    pc.add_box("wf_jib_tip", (j1, cy, jz + 0.08), (0.3, 0.8, 0.45), "STEEL_DARK", 0.05)
    pc.add_cyl("wf_jib_pulley", (j1 - 0.2, cy, jz - 0.14), 0.26, 0.24, "STEEL_LIGHT", axis="Y", vertices=10)
    pc.add_box("wf_cjib", (-1.9, cy, jz + 0.02), (2.6, 0.9, 0.28), "STEEL", 0.06)
    pc.add_box("wf_cweight", (-2.75, cy, 10.3), (1.3, 1.2, 1.0), "CONCRETE_DARK", 0.1)
    hazard_y("wf_cweight_hz", cy - 0.6, -1, -3.3, -2.2, 10.3, 0.34, 0.08, 4)
    beam("wf_tie_front", (cx, cy, 12.2), (4.2, cy, jz + 0.58), 0.07, 0.07, "STEEL_DARK")
    beam("wf_tie_back", (cx, cy, 12.2), (-2.75, cy, jz + 0.18), 0.07, 0.07, "STEEL_DARK")
    hx = 7.9
    pc.add_cyl("wf_trolley", (hx, cy, jz - 0.04), 0.3, 0.26, "STEEL_DARK", axis="Y", vertices=10)
    pc.add_cyl("wf_cable", (hx, cy, 8.02), 0.045, 4.85, "STEEL_DARK", vertices=6)
    pc.add_cyl("wf_cable2", (hx + 0.14, cy, 8.02), 0.04, 4.85, "STEEL_DARK", vertices=6)
    pc.add_box("wf_hookblock", (hx, cy, 5.14), (0.56, 0.42, 0.56), "HAZARD", 0.07)
    beam("wf_sling_a", (hx, cy, 4.88), (hx - 0.8, cy, 4.72), 0.05, 0.05, "STEEL_DARK")
    beam("wf_sling_b", (hx, cy, 4.88), (hx + 0.8, cy, 4.72), 0.05, 0.05, "STEEL_DARK")
    pc.add_box("wf_load", (hx, cy, 4.34), (2.0, 0.9, 0.75), "CRIMSON_DARK", 0.08)
    pc.add_box("wf_load_stripe", (hx, cy, 4.34), (0.5, 0.96, 0.81), "GUNMETAL", 0.04)
    for i, dx in enumerate((-0.75, 0.75)):
        pc.add_box(f"wf_load_band{i}", (hx + dx, cy, 4.34), (0.14, 0.94, 0.79), "STEEL_LIGHT", 0.03)

    # apron props
    crate("wf_crate0", 9.6, -6.6, Z, 1.5, 1.4, 1.3)
    crate("wf_crate1", 9.6, -6.6, Z + 1.32, 1.1, 1.05, 0.9, mat="OLIVE_DARK")
    crate("wf_crate2", 9.7, -4.1, Z, 1.3, 1.2, 1.1, mat="IVORY_DARK")
    barrel("wf_barr0", 10.35, -5.3, Z)
    barrel("wf_barr1", 10.35, -4.45, Z)
    barrel("wf_barr2", 10.3, -0.9, Z, mat="OLIVE_DARK")
    hazard_x("wf_apron_hz", 10.92, 1, -3.4, 0.4, 1.06, 0.12, 0.08, 10)
    for i, y in enumerate((-8.4, -5.5)):
        pc.add_box(f"wf_bollard{i}", (10.7, y, 1.4), (0.44, 0.44, 0.8), "STEEL_DARK", 0.08)
        pc.add_box(f"wf_bollard_t{i}", (10.7, y, 1.84), (0.48, 0.48, 0.14), "HAZARD", 0.04)


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def refit_preview(out_dir, margin=1.12, width=800, height=600):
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
    us = []
    vs = []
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


BUILDERS = (
    ("s_construction_yard", build_construction_yard),
    ("s_power_plant", build_power_plant),
    ("s_ore_refinery", build_ore_refinery),
    ("s_barracks", build_barracks),
    ("s_war_factory", build_war_factory),
)


def main():
    only = os.environ.get("P0_ONLY", "").strip()
    wanted = {s.strip() for s in only.split(",") if s.strip()}
    for asset_id, fn in BUILDERS:
        if wanted and asset_id not in wanted:
            continue
        print("=== BUILD", asset_id)
        fn()
        out_dir = pc.finish_asset(asset_id)
        refit_preview(out_dir)


if __name__ == "__main__":
    main()




