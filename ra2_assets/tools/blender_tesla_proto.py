"""Build a Soviet Tesla Reactor (s_power) 3D master in Blender and export voxel slices.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/blender_tesla_proto.py
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

W, H, L = 84, 84, 46
X0, Y0 = -42.0, -42.0

PALETTE = {
    "CONCRETE": (132, 130, 120),
    "CONCRETE_LIGHT": (166, 162, 148),
    "CONCRETE_WARM": (146, 138, 120),
    "CONCRETE_MID": (110, 108, 100),
    "CONCRETE_DARK": (86, 86, 82),
    "GRIME": (66, 64, 58),
    "STEEL_BLUE": (78, 86, 98),
    "IVORY": (210, 202, 180),
    "IVORY_LIGHT": (230, 224, 205),
    "IVORY_DARK": (155, 150, 132),
    "CRIMSON": (158, 34, 34),
    "CRIMSON_LIGHT": (196, 52, 44),
    "CRIMSON_DARK": (104, 24, 26),
    "STEEL": (90, 96, 104),
    "STEEL_LIGHT": (128, 134, 140),
    "STEEL_DARK": (58, 62, 68),
    "BLACK": (22, 24, 28),
    "CYAN": (76, 196, 222),
    "CYAN_LIGHT": (168, 240, 250),
    "HAZARD": (204, 158, 48),
    "RUST": (122, 68, 42),
    "GRASS": (64, 92, 50),
}

MAT_CLASS = {
    "CONCRETE": "concrete",
    "CONCRETE_LIGHT": "concrete",
    "CONCRETE_WARM": "concrete",
    "CONCRETE_MID": "concrete",
    "CONCRETE_DARK": "concrete",
    "GRIME": "dark",
    "STEEL_BLUE": "steel",
    "IVORY": "ivory",
    "IVORY_LIGHT": "ivory",
    "IVORY_DARK": "ivory",
    "CRIMSON": "paint",
    "CRIMSON_LIGHT": "paint",
    "CRIMSON_DARK": "paint",
    "STEEL": "steel",
    "STEEL_LIGHT": "steel",
    "STEEL_DARK": "steel",
    "BLACK": "dark",
    "CYAN": "energy",
    "CYAN_LIGHT": "energy",
    "HAZARD": "paint",
    "RUST": "steel",
}

CLASS_ID = {"concrete": 0, "paint": 1, "steel": 2, "ivory": 3, "energy": 4, "dark": 5}

MATS = {}
UNITS = []


def linear(rgb):
    out = []
    for value in rgb:
        c = value / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def make_material(name):
    rgb = PALETTE[name]
    cls = MAT_CLASS.get(name, "concrete")
    metallic = 0.85 if cls == "steel" else 0.15 if name == "BLACK" else 0.0
    roughness = {"concrete": 0.88, "paint": 0.52, "steel": 0.34, "ivory": 0.72, "energy": 0.22, "dark": 0.64}[cls]
    mat = bpy.data.materials.new("MAT_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*linear(rgb), 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if cls == "energy":
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (*linear(rgb), 1.0)
                bsdf.inputs["Emission Strength"].default_value = 2.4
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = (*linear(rgb), 1.0)
                bsdf.inputs["Emission Strength"].default_value = 2.4
    mat.diffuse_color = (*linear(rgb), 1.0)
    mat.roughness = roughness
    mat.metallic = metallic
    MATS[name] = mat


def activate(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def finalize(ob, bevel):
    activate(ob)
    if bevel > 0:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 1
        bpy.ops.object.modifier_apply(modifier=mod.name)
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)


def register(ob, mat, priority):
    ob.data.materials.append(MATS[mat])
    UNITS.append((ob.name, mat, priority))


def add_box(name, loc, size, mat, bevel=0.0, rot=(0.0, 0.0, 0.0), priority=1):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.rotation_euler = rot
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, bevel)
    register(ob, mat, priority)


def add_cyl(name, loc, radius, depth, mat, axis="Z", vertices=16, priority=1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    if axis == "X":
        ob.rotation_euler = (0.0, math.radians(90.0), 0.0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, 0.0)
    ob.data.update()
    axis_vec = Vector((1.0, 0.0, 0.0)) if axis == "X" else Vector((0.0, 1.0, 0.0)) if axis == "Y" else Vector((0.0, 0.0, 1.0))
    for poly in ob.data.polygons:
        poly.use_smooth = abs(poly.normal.dot(axis_vec)) < 0.5
    register(ob, mat, priority)


def add_torus(name, loc, major, minor, mat, priority=1):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major,
        minor_radius=minor,
        major_segments=24,
        minor_segments=6,
        location=loc,
    )
    ob = bpy.context.active_object
    ob.name = name
    finalize(ob, 0.0)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    register(ob, mat, priority)


def add_sphere(name, loc, radius, mat, priority=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=radius, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    finalize(ob, 0.0)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    register(ob, mat, priority)


def add_star(name, center, radius, thickness, mat, priority=1):
    points = []
    for i in range(10):
        angle = math.pi / 2.0 + i * math.pi / 5.0
        r = radius if i % 2 == 0 else radius * 0.42
        points.append((r * math.cos(angle), r * math.sin(angle)))
    cx, cy, cz = center
    front = [(cx + thickness / 2.0, cy + u, cz + v) for u, v in points]
    back = [(cx - thickness / 2.0, cy + u, cz + v) for u, v in points]
    center_f = (cx + thickness / 2.0, cy, cz)
    center_b = (cx - thickness / 2.0, cy, cz)
    verts = front + back + [center_f, center_b]
    faces = []
    for i in range(10):
        j = (i + 1) % 10
        faces.append((20, i, j))
        faces.append((21, 10 + j, 10 + i))
        faces.append((i, 10 + i, 10 + j, j))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    finalize(ob, 0.0)
    register(ob, mat, priority)


def build_model():
    add_box("foundation", (0, 0, 2.0), (64, 64, 4.0), "CONCRETE_DARK", 1.2, priority=1)
    add_box("plinth", (0, 0, 4.5), (58, 58, 1.0), "CONCRETE", 0.5, priority=2)
    add_box("entry_pad", (32.0, 0, 1.2), (9.0, 14.0, 2.4), "CONCRETE_DARK", 0.4, priority=1)

    for i, x in enumerate((-10.0, 10.0)):
        add_box(f"plinth_seam_x_{i}", (x, 0, 5.05), (0.45, 54.0, 0.35), "CONCRETE_DARK", 0.0, priority=4)
    for i, y in enumerate((-10.0, 10.0)):
        add_box(f"plinth_seam_y_{i}", (0, y, 5.05), (54.0, 0.45, 0.35), "CONCRETE_DARK", 0.0, priority=4)

    add_cyl("reactor_foot", (4, 0, 6.5), 23.0, 3.0, "CONCRETE_DARK", axis="Z", vertices=20, priority=2)
    add_cyl("reactor_drum", (4, 0, 16.5), 18.5, 17.0, "CONCRETE", axis="Z", vertices=20, priority=3)
    add_cyl("drum_band_low", (4, 0, 11.5), 19.2, 3.0, "CRIMSON", axis="Z", vertices=20, priority=4)
    add_cyl("drum_band_high", (4, 0, 24.0), 19.2, 2.2, "STEEL", axis="Z", vertices=20, priority=4)
    add_cyl("drum_top", (4, 0, 25.6), 17.0, 1.2, "CONCRETE_DARK", axis="Z", vertices=20, priority=4)

    for i in range(8):
        angle = math.radians(22.5 + i * 45.0)
        rx = 4.0 + math.cos(angle) * 18.0
        ry = math.sin(angle) * 18.0
        add_box(
            f"rib_{i}",
            (rx, ry, 16.5),
            (2.6, 3.2, 14.5),
            "STEEL_DARK",
            0.25,
            rot=(0.0, 0.0, angle),
            priority=5,
        )

    add_star("reactor_star", (23.0, 0, 18.5), 4.0, 0.9, "CRIMSON_LIGHT", priority=6)
    add_star("reactor_star_core", (23.55, 0, 18.5), 1.35, 0.35, "IVORY_LIGHT", priority=7)

    add_box("porch", (25.5, 0, 7.0), (9.0, 16.0, 6.0), "CONCRETE_LIGHT", 0.8, priority=5)
    add_box("porch_roof", (25.5, 0, 10.6), (10.5, 18.0, 1.2), "STEEL_DARK", 0.4, priority=6)
    add_box("door_frame", (30.0, 0, 7.2), (0.9, 8.2, 6.0), "CRIMSON_DARK", 0.2, priority=6)
    add_box("door", (30.35, 0, 7.0), (0.7, 6.4, 5.0), "BLACK", 0.0, priority=7)
    for i in range(3):
        add_box(
            f"step_{i}",
            (31.1 + i * 1.25, 0, 3.5 - i * 0.85),
            (1.35, 9.0, 2.0 - i * 0.2),
            "CONCRETE_LIGHT",
            0.2,
            priority=4,
        )

    add_box("hall", (-21, 13, 9.0), (20, 22, 10), "CONCRETE", 0.9, priority=4)
    add_box("hall_base", (-21, 13, 4.5), (21, 23, 1.0), "CONCRETE_DARK", 0.3, priority=4)
    add_box("hall_roof", (-21, 13, 14.7), (21.5, 23.5, 1.4), "CRIMSON_DARK", 0.4, priority=5)
    add_box("hall_vent_1", (-26, 7.5, 16.0), (4.0, 5.0, 1.6), "STEEL", 0.3, priority=6)
    add_box("hall_vent_2", (-17, 18.5, 16.0), (4.0, 5.0, 1.6), "STEEL", 0.3, priority=6)
    add_cyl("chimney", (-27, 20, 19.2), 2.0, 9.0, "STEEL_DARK", axis="Z", vertices=12, priority=6)
    add_cyl("chimney_rim", (-27, 20, 24.0), 2.35, 1.2, "CRIMSON_LIGHT", axis="Z", vertices=12, priority=7)
    for i, x in enumerate((-28.0, -22.0, -16.0)):
        add_box(f"hall_window_{i}", (x, 1.65, 9.2), (3.2, 0.5, 2.8), "BLACK", 0.0, priority=6)
    add_cyl("roof_pipe", (-21, 14, 15.9), 0.95, 18.0, "STEEL", axis="X", vertices=10, priority=6)

    add_cyl("turbine", (-20, -19, 10.5), 5.6, 16.0, "STEEL", axis="X", vertices=16, priority=4)
    add_cyl("turbine_band_a", (-24.5, -19, 10.5), 6.0, 2.0, "CRIMSON", axis="X", vertices=16, priority=5)
    add_cyl("turbine_band_b", (-14.5, -19, 10.5), 6.0, 2.0, "CRIMSON", axis="X", vertices=16, priority=5)
    add_cyl("turbine_cap_a", (-28.7, -19, 10.5), 3.8, 1.4, "STEEL_DARK", axis="X", vertices=12, priority=5)
    add_cyl("turbine_cap_b", (-11.3, -19, 10.5), 3.8, 1.4, "STEEL_DARK", axis="X", vertices=12, priority=5)
    for i, x in enumerate((-25.0, -20.0, -15.0)):
        add_box(f"turbine_fin_{i}", (x, -19, 16.2), (1.5, 8.5, 1.1), "STEEL_DARK", 0.2, priority=6)

    add_cyl("feed_pipe_a", (-11.0, -16.5, 16.0), 1.45, 11.0, "STEEL_LIGHT", axis="X", vertices=10, priority=6)
    add_cyl("feed_pipe_b", (-6.5, -10.5, 16.0), 1.45, 12.0, "STEEL_LIGHT", axis="Y", vertices=10, priority=6)

    add_cyl("coil_base", (4, 0, 27.0), 7.0, 3.0, "STEEL_DARK", axis="Z", vertices=16, priority=5)
    add_cyl("insulator_1", (4, 0, 29.5), 4.8, 2.0, "IVORY_LIGHT", axis="Z", vertices=16, priority=6)
    add_cyl("insulator_2", (4, 0, 32.0), 4.2, 2.0, "STEEL_LIGHT", axis="Z", vertices=16, priority=6)
    add_cyl("insulator_3", (4, 0, 34.5), 3.6, 2.0, "IVORY_LIGHT", axis="Z", vertices=16, priority=6)
    add_cyl("coil_core", (4, 0, 36.8), 2.5, 7.5, "STEEL", axis="Z", vertices=12, priority=5)

    add_torus("coil_ring_1", (4, 0, 31.0), 8.0, 0.9, "CYAN", priority=8)
    add_torus("coil_ring_2", (4, 0, 35.5), 6.2, 0.9, "CYAN_LIGHT", priority=8)
    add_torus("coil_ring_3", (4, 0, 38.5), 4.5, 0.8, "CYAN", priority=8)
    for i in range(4):
        angle = math.radians(45.0 + i * 90.0)
        add_cyl(
            f"arc_rod_{i}",
            (4.0 + math.cos(angle) * 6.8, math.sin(angle) * 6.8, 34.5),
            0.55,
            8.0,
            "CYAN_LIGHT",
            axis="Z",
            vertices=8,
            priority=9,
        )
    add_sphere("coil_orb", (4, 0, 42.0), 2.6, "CYAN_LIGHT", priority=9)
    add_cyl("lightning_rod", (4, 0, 45.6), 0.7, 5.0, "STEEL_DARK", axis="Z", vertices=8, priority=8)

    for i, x in enumerate((-28.0, 28.0)):
        for j, y in enumerate((-28.0, 28.0)):
            add_box(f"post_{i}_{j}", (x, y, 8.5), (4.2, 4.2, 9.0), "CONCRETE_DARK", 0.5, priority=3)
            add_box(f"post_cap_{i}_{j}", (x, y, 13.4), (5.0, 5.0, 1.2), "CRIMSON", 0.25, priority=4)

    for i, (x, y) in enumerate(((23.0, -25.0), (25.5, -23.0))):
        add_cyl(f"barrel_{i}", (x, y, 6.5), 2.1, 5.0, "CRIMSON_DARK", axis="Z", vertices=12, priority=3)
        add_cyl(f"barrel_band_{i}", (x, y, 7.2), 2.25, 0.8, "STEEL_DARK", axis="Z", vertices=12, priority=4)

    for i, (x, y) in enumerate(((-8.0, -27.0), (-3.0, -27.0))):
        add_box(f"crate_{i}", (x, y, 7.2), (4.5, 4.0, 5.0), "IVORY_DARK", 0.35, priority=3)


def add_details():
    for i, (x, y, mat) in enumerate(
        ((19, 19, "CONCRETE_WARM"), (19, -19, "CONCRETE_LIGHT"), (-19, 19, "CONCRETE_MID"), (-19, -19, "CONCRETE_WARM"))
    ):
        add_box(f"slab_{i}", (x, y, 5.2), (14, 14, 0.5), mat, 0.12, priority=3)

    for i, x in enumerate((-10.0, 10.0)):
        add_box(f"base_seam_x_{i}", (x, 0, 5.45), (0.6, 56.0, 0.45), "GRIME", 0.0, priority=5)
    for i, y in enumerate((-10.0, 10.0)):
        add_box(f"base_seam_y_{i}", (0, y, 5.45), (56.0, 0.6, 0.45), "GRIME", 0.0, priority=5)

    for i, (x, y, sx, sy) in enumerate(
        ((24, -14, 0.8, 12), (16, -27, 10, 0.8), (-10, -27, 8, 0.8), (27, 14, 0.8, 10), (-12, 27, 10, 0.8))
    ):
        add_box(f"stain_{i}", (x, y, 5.45), (sx, sy, 0.45), "GRIME", 0.0, priority=6)

    for i, x in enumerate((-26.0, -13.0, 13.0, 26.0)):
        for j, y in enumerate((-26.0, 26.0)):
            add_box(f"base_bolt_{i}_{j}", (x, y, 5.45), (1.2, 1.2, 0.5), "STEEL_LIGHT", 0.1, priority=6)

    for i, z in enumerate((17.6, 21.3)):
        add_cyl(f"drum_seam_ring_{i}", (4, 0, z), 18.8, 0.65, "CONCRETE_DARK", axis="Z", vertices=20, priority=5)
    for i in range(8):
        angle = math.radians(i * 45.0)
        add_box(
            f"drum_seam_v_{i}",
            (4.0 + math.cos(angle) * 18.7, math.sin(angle) * 18.7, 17.0),
            (0.9, 0.9, 10.0),
            "CONCRETE_DARK",
            0.0,
            rot=(0.0, 0.0, angle),
            priority=5,
        )
    for i, ang in enumerate((-70.0, -25.0, 110.0, 200.0, 290.0)):
        angle = math.radians(ang)
        add_box(
            f"streak_{i}",
            (4.0 + math.cos(angle) * 18.9, math.sin(angle) * 18.9, 15.2),
            (0.7, 1.5, 5.2),
            "GRIME",
            0.0,
            rot=(0.0, 0.0, angle),
            priority=6,
        )

    for i, ang in enumerate((-48.0, 38.0)):
        angle = math.radians(ang)
        cx = 4.0 + math.cos(angle) * 19.4
        cy = math.sin(angle) * 19.4
        add_cyl(f"conduit_{i}", (cx, cy, 16.0), 1.05, 12.0, "STEEL", axis="Z", vertices=10, priority=6)
        add_cyl(f"conduit_clamp_a_{i}", (cx, cy, 13.0), 1.3, 1.0, "STEEL_DARK", axis="Z", vertices=10, priority=7)
        add_cyl(f"conduit_clamp_b_{i}", (cx, cy, 20.0), 1.3, 1.0, "STEEL_DARK", axis="Z", vertices=10, priority=7)
        add_box(f"valve_{i}", (cx, cy, 16.8), (2.2, 2.2, 1.6), "CRIMSON_LIGHT", 0.2, rot=(0.0, 0.0, angle), priority=8)

    add_cyl("top_ring", (4, 0, 26.35), 15.4, 0.55, "STEEL", axis="Z", vertices=20, priority=5)
    for i, (x, y, mat) in enumerate(
        ((4, 11, "STEEL"), (4, -11, "STEEL_BLUE"), (14, 0, "STEEL"), (-6, 0, "STEEL_BLUE"))
    ):
        if x == 4:
            add_box(f"deck_panel_{i}", (x, y, 26.4), (11.0, 4.6, 0.5), mat, 0.12, priority=5)
        else:
            add_box(f"deck_panel_{i}", (x, y, 26.4), (4.6, 11.0, 0.5), mat, 0.12, priority=5)
    for i, y in enumerate((11.0, -11.0)):
        add_box(f"deck_grille_{i}", (4, y, 26.8), (9.5, 3.4, 0.5), "BLACK", 0.1, priority=6)
        for j, dy in enumerate((-1.0, 0.0, 1.0)):
            add_box(f"deck_slat_{i}_{j}", (4, y + dy, 27.15), (8.6, 0.5, 0.5), "STEEL_LIGHT", 0.0, priority=7)
    for i in range(8):
        angle = math.radians(22.5 + i * 45.0)
        add_box(
            f"rim_bolt_{i}",
            (4.0 + math.cos(angle) * 15.9, math.sin(angle) * 15.9, 26.75),
            (1.1, 1.1, 0.5),
            "STEEL_LIGHT",
            0.1,
            rot=(0.0, 0.0, angle),
            priority=6,
        )

    add_box("hall_roof_panel", (-21, 13, 15.65), (10.0, 18.0, 0.5), "CRIMSON", 0.12, priority=6)
    for i, x in enumerate((-26.0, -16.0)):
        add_box(f"hall_roof_seam_{i}", (x, 13, 15.65), (0.65, 22.5, 0.55), "STEEL_DARK", 0.0, priority=7)
    add_box("hall_roof_rim_a", (-21, 1.4, 15.65), (21.8, 1.1, 0.55), "STEEL", 0.1, priority=6)
    add_box("hall_roof_rim_b", (-21, 24.6, 15.65), (21.8, 1.1, 0.55), "STEEL", 0.1, priority=6)
    for i, x in enumerate((-25.0, -19.0, -13.0)):
        add_box(f"hall_wall_seam_{i}", (x, 1.75, 9.1), (0.7, 0.55, 9.4), "CONCRETE_DARK", 0.0, priority=5)
    add_box("hall_louver", (-22.0, 1.7, 12.5), (6.0, 0.65, 1.8), "STEEL_DARK", 0.1, priority=6)
    for i, z in enumerate((12.0, 12.5, 13.0)):
        add_box(f"hall_louver_slat_{i}", (-22.0, 1.55, z), (5.4, 0.65, 0.45), "STEEL_LIGHT", 0.0, priority=7)
    for i, x in enumerate((-27.0, -21.0, -15.0)):
        add_cyl(f"roof_pipe_flange_{i}", (x, 14, 15.9), 1.3, 0.8, "STEEL_DARK", axis="X", vertices=10, priority=7)
    add_cyl("roof_hatch", (-17, 10, 15.85), 2.2, 0.7, "STEEL", axis="Z", vertices=12, priority=6)

    add_cyl("turbine_grille", (-10.3, -19, 10.5), 2.6, 0.8, "BLACK", axis="X", vertices=12, priority=6)
    add_cyl("turbine_hub", (-9.8, -19, 10.5), 1.1, 0.9, "STEEL_LIGHT", axis="X", vertices=10, priority=7)
    for i, x in enumerate((-15.5, -11.0, -6.5)):
        add_cyl(f"pipe_a_flange_{i}", (x, -16.5, 16.0), 1.9, 0.8, "STEEL_DARK", axis="X", vertices=10, priority=7)
    for i, y in enumerate((-15.5, -10.5, -5.5)):
        add_cyl(f"pipe_b_flange_{i}", (-6.5, y, 16.0), 1.9, 0.8, "STEEL_DARK", axis="Y", vertices=10, priority=7)
    add_cyl("pipe_valve", (-6.5, -10.5, 17.85), 1.7, 0.9, "CRIMSON_LIGHT", axis="Z", vertices=10, priority=8)

    for i, (x, y, _mat) in enumerate(((-8.0, -27.0, ""), (-3.0, -27.0, ""))):
        for j, dx in enumerate((-1.2, 1.2)):
            add_box(f"crate_strap_{i}_{j}", (x + dx, y, 9.75), (0.6, 4.1, 0.6), "STEEL_DARK", 0.0, priority=4)
    for i, x in enumerate((-28.0, 28.0)):
        for j, y in enumerate((-28.0, 28.0)):
            add_box(f"post_band_{i}_{j}", (x, y, 8.0), (4.5, 4.5, 0.8), "STEEL", 0.1, priority=4)

    add_torus("hazard_ring", (4, 0, 7.9), 20.4, 0.55, "HAZARD", priority=5)
    for i, (x, y, ang, length) in enumerate(((22.0, -18.0, 28.0, 4.5), (15.0, -25.0, -32.0, 4.0), (-7.0, -25.0, 18.0, 3.5))):
        add_box(
            f"slab_crack_{i}",
            (x, y, 5.45),
            (length, 0.5, 0.45),
            "GRIME",
            0.0,
            rot=(0.0, 0.0, math.radians(ang)),
            priority=6,
        )

    for i in range(8):
        angle = math.radians(22.5 + i * 45.0)
        for j, z in enumerate((12.0, 16.5, 21.0)):
            add_box(
                f"rib_rivet_{i}_{j}",
                (4.0 + math.cos(angle) * 19.45, math.sin(angle) * 19.45, z),
                (0.8, 0.8, 0.8),
                "STEEL_LIGHT",
                0.0,
                rot=(0.0, 0.0, angle),
                priority=6,
            )

    ladder_angle = math.radians(-75.0)
    ladder_cx = 4.0 + math.cos(ladder_angle) * 19.25
    ladder_cy = math.sin(ladder_angle) * 19.25
    for i, dt in enumerate((-0.85, 0.85)):
        add_box(
            f"drum_ladder_rail_{i}",
            (
                ladder_cx - math.sin(ladder_angle) * dt,
                ladder_cy + math.cos(ladder_angle) * dt,
                17.2,
            ),
            (0.55, 0.55, 11.0),
            "STEEL_DARK",
            0.0,
            rot=(0.0, 0.0, ladder_angle),
            priority=7,
        )
    for i in range(8):
        z = 12.2 + i * 1.35
        add_box(
            f"drum_ladder_rung_{i}",
            (ladder_cx, ladder_cy, z),
            (0.5, 2.0, 0.45),
            "STEEL_LIGHT",
            0.0,
            rot=(0.0, 0.0, ladder_angle),
            priority=8,
        )

    for i, x in enumerate((-29.5, -25.0, -20.5, -13.0)):
        add_box(f"roof_rail_post_{i}", (x, 2.15, 16.35), (0.5, 0.5, 1.9), "STEEL_DARK", 0.0, priority=7)
    add_box("roof_rail_top", (-21.25, 2.15, 17.25), (17.0, 0.5, 0.5), "STEEL_DARK", 0.0, priority=8)
    add_box("roof_rail_mid", (-21.25, 2.15, 16.35), (17.0, 0.45, 0.45), "STEEL", 0.0, priority=8)

    add_box("wall_conduit", (-21.0, 1.62, 13.55), (18.5, 0.65, 0.65), "STEEL_DARK", 0.0, priority=6)
    for i, x in enumerate((-29.0, -21.0, -13.0)):
        add_box(f"wall_conduit_clamp_{i}", (x, 1.55, 13.55), (0.9, 0.8, 1.0), "STEEL_LIGHT", 0.0, priority=7)

    for i, (x, y) in enumerate(((-26.0, 7.5), (-17.0, 18.5))):
        for j, dy in enumerate((-1.2, 0.0, 1.2)):
            add_box(f"hall_vent_slat_{i}_{j}", (x, y + dy, 16.9), (3.4, 0.55, 0.6), "BLACK", 0.0, priority=7)

    add_cyl("antenna_mast", (-30.0, 22.0, 19.5), 0.5, 8.0, "STEEL_DARK", axis="Z", vertices=8, priority=8)
    add_cyl("antenna_tip", (-30.0, 22.0, 23.9), 0.9, 1.0, "CRIMSON_LIGHT", axis="Z", vertices=8, priority=9)


def build_ground_and_camera(scene):
    make_material("GRASS")
    bpy.ops.mesh.primitive_plane_add(size=320.0, location=(0, 0, -0.12))
    ground = bpy.context.active_object
    ground.name = "GROUND"
    ground.data.materials.append(MATS["GRASS"])

    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 88.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 1200.0
    cam.location = (52.0, -64.0, 78.0)
    target = Vector((0.0, 0.0, 14.0))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

    sun_data = bpy.data.lights.new("Key", "SUN")
    sun_data.energy = 3.0
    sun = bpy.data.objects.new("Key", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50.0), 0.0, math.radians(-35.0))
    fill_data = bpy.data.lights.new("Fill", "SUN")
    fill_data.energy = 1.2
    fill = bpy.data.objects.new("Fill", fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(65.0), 0.0, math.radians(140.0))
    return cam


def configure_render(scene):
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    try:
        scene.render.engine = "BLENDER_WORKBENCH"
        shading = scene.display.shading
        shading.light = "STUDIO"
        shading.color_type = "MATERIAL"
        shading.show_shadows = True
        shading.shadow_intensity = 0.52
        shading.show_cavity = True
        shading.cavity_type = "BOTH"
        shading.curvature_ridge_factor = 1.7
        shading.curvature_valley_factor = 1.25
        shading.show_specular_highlight = True
        scene.display.render_aa = "8"
    except Exception as exc:
        print("Workbench setup failed, using EEVEE:", exc)
        scene.render.engine = "BLENDER_EEVEE_NEXT"


def render_view(scene, path, width, height):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


MAT_NAMES = [name for name in PALETTE if name != "GRASS"]
MAT_INDEX = {name: i for i, name in enumerate(MAT_NAMES)}
MAT_CLASS_IDS = np.array([CLASS_ID[MAT_CLASS[name]] for name in MAT_NAMES], np.uint8)


def _hash3(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 144665) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFF).astype(np.float32) / 65535.0


def _value_noise(x, y, z, sx, sy, sz, seed):
    px = x / sx
    py = y / sy
    pz = z / sz
    ix = np.floor(px).astype(np.int64)
    iy = np.floor(py).astype(np.int64)
    iz = np.floor(pz).astype(np.int64)
    fx = (px - ix).astype(np.float32)
    fy = (py - iy).astype(np.float32)
    fz = (pz - iz).astype(np.float32)
    u = fx * fx * (3.0 - 2.0 * fx)
    v = fy * fy * (3.0 - 2.0 * fy)
    w = fz * fz * (3.0 - 2.0 * fz)

    n000 = _hash3(ix, iy, iz, seed)
    n100 = _hash3(ix + 1, iy, iz, seed)
    n010 = _hash3(ix, iy + 1, iz, seed)
    n110 = _hash3(ix + 1, iy + 1, iz, seed)
    n001 = _hash3(ix, iy, iz + 1, seed)
    n101 = _hash3(ix + 1, iy, iz + 1, seed)
    n011 = _hash3(ix, iy + 1, iz + 1, seed)
    n111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    n00 = n000 * (1.0 - u) + n100 * u
    n10 = n010 * (1.0 - u) + n110 * u
    n01 = n001 * (1.0 - u) + n101 * u
    n11 = n011 * (1.0 - u) + n111 * u
    n0 = n00 * (1.0 - v) + n10 * v
    n1 = n01 * (1.0 - v) + n11 * v
    return n0 * (1.0 - w) + n1 * w


def _smoothstep(edge0, edge1, value):
    t = np.clip((value - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def weather_swatches(name):
    base = np.array(PALETTE[name], np.float32)
    cls = MAT_CLASS[name]
    grime = np.array((64.0, 60.0, 54.0), np.float32)
    rust = np.array((132.0, 72.0, 44.0), np.float32)
    chip = np.array((112.0, 108.0, 98.0), np.float32)
    sw = []
    if cls == "concrete":
        for f in (0.82, 0.90, 0.97, 1.04, 1.11):
            sw.append(base * f)
        sw.append(base * 0.86 * 0.65 + grime * 0.35)
        sw.append(base * 0.78 * 0.45 + grime * 0.55)
    elif cls == "paint":
        for f in (0.84, 0.93, 1.0, 1.07):
            sw.append(base * f)
        sw.append(base * 0.86 * 0.70 + grime * 0.30)
        sw.append(base * 0.88 * 0.60 + chip * 0.40)
        sw.append(base * 0.90 * 0.40 + chip * 0.60)
    elif cls == "steel":
        for f in (0.78, 0.88, 0.98, 1.08):
            sw.append(base * f)
        sw.append(base * 0.82 * 0.70 + rust * 0.30)
        sw.append(base * 0.74 * 0.50 + rust * 0.50)
        sw.append(base * 0.80 * 0.72 + grime * 0.28)
    elif cls == "ivory":
        for f in (0.88, 0.95, 1.02, 1.08):
            sw.append(base * f)
        sw.append(base * 0.88 * 0.80 + grime * 0.20)
    elif cls == "energy":
        for f in (0.92, 1.0, 1.10):
            sw.append(base * f)
    else:
        for f in (0.88, 0.97, 1.06):
            sw.append(base * f)
    return np.clip(np.round(np.array(sw)), 0, 255).astype(np.uint8)


def apply_weathering(grid, mat_idx):
    occ = grid[..., 3] > 0
    coords = np.argwhere(occ)
    if len(coords) == 0:
        return
    layers, rows, cols = coords[:, 0], coords[:, 1], coords[:, 2]
    x = X0 + cols.astype(np.float32) + 0.5
    y = Y0 + (H - 1 - rows).astype(np.float32) + 0.5
    z = layers.astype(np.float32) + 0.5
    mat_ids = mat_idx[layers, rows, cols]

    coarse = _value_noise(x, y, z, 10.0, 10.0, 7.0, 101)
    mid = _value_noise(x, y, z, 4.5, 4.5, 4.0, 211)
    fine = _value_noise(x, y, z, 2.0, 2.0, 2.0, 307)
    streak = _value_noise(x, y, z, 3.0, 3.0, 14.0, 401)
    rust_n = _value_noise(x, y, z, 5.5, 5.5, 3.2, 503)
    chip_n = _value_noise(x, y, z, 2.4, 2.4, 2.0, 601)
    combined = np.clip(0.45 * coarse + 0.35 * mid + 0.20 * fine, 0.0, 1.0)
    low = 1.0 - _smoothstep(5.0, 12.5, z)
    grime_mask = _smoothstep(0.56, 0.82, 0.60 * streak + 0.40 * mid) * (0.45 + 0.55 * low)
    rust_mask = _smoothstep(0.60, 0.84, 0.70 * rust_n + 0.30 * mid) * (0.35 + 0.65 * low)
    chip_mask = _smoothstep(0.68, 0.88, chip_n)

    out = np.zeros((len(coords), 3), np.uint8)
    for mat_id, mat_name in enumerate(MAT_NAMES):
        m = mat_ids == mat_id
        if not m.any():
            continue
        sw = weather_swatches(mat_name)
        cls = MAT_CLASS[mat_name]
        tone = combined[m]
        if cls == "concrete":
            idx = np.minimum((tone * 5.0).astype(np.int32), 4)
            g = grime_mask[m]
            idx = np.where(g > 0.74, 6, np.where(g > 0.54, 5, idx))
        elif cls == "paint":
            idx = np.minimum((tone * 4.0).astype(np.int32), 3)
            c = chip_mask[m]
            g = grime_mask[m]
            idx = np.where(c > 0.78, 6, np.where(c > 0.60, 5, np.where(g > 0.62, 4, idx)))
        elif cls == "steel":
            idx = np.minimum((tone * 4.0).astype(np.int32), 3)
            r = rust_mask[m]
            g = grime_mask[m]
            idx = np.where(r > 0.72, 6, np.where(r > 0.52, 5, np.where(g > 0.66, 7, idx)))
        elif cls == "ivory":
            idx = np.minimum((tone * 4.0).astype(np.int32), 3)
            idx = np.where(grime_mask[m] > 0.62, 4, idx)
        elif cls == "energy":
            idx = np.minimum((tone * 3.0).astype(np.int32), 2)
        else:
            idx = np.minimum((tone * 3.0).astype(np.int32), 2)
        out[m] = sw[np.clip(idx, 0, len(sw) - 1)]

    grid[layers, rows, cols, :3] = out


def voxelize(npz_path):
    bpy.context.view_layer.update()
    objs = []
    for name, mat, priority in UNITS:
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        mesh = ob.data
        verts = [ob.matrix_world @ v.co for v in mesh.vertices]
        polys = [tuple(p.vertices) for p in mesh.polygons]
        bvh = BVHTree.FromPolygons(verts, polys)
        objs.append((name, PALETTE[mat], priority, MAT_INDEX[mat], bvh))

    grid = np.zeros((L, H, W, 4), np.uint8)
    prio = np.full((L, H, W), -1, np.int16)
    mat_idx = np.full((L, H, W), -1, np.int16)
    for ix in range(W):
        x = X0 + ix + 0.5
        for iy in range(H):
            y = Y0 + iy + 0.5
            row = H - 1 - iy
            for _name, rgb, priority, m_idx, bvh in objs:
                hits = []
                origin = Vector((x, y, -2.0))
                for _ in range(16):
                    loc, _normal, _idx, _dist = bvh.ray_cast(origin, Vector((0.0, 0.0, 1.0)), 70.0)
                    if loc is None:
                        break
                    z = float(loc.z)
                    if z < -1.0 or z > 50.0:
                        break
                    hits.append(z)
                    origin = Vector((x, y, z + 0.001))
                if len(hits) < 2:
                    continue
                for k in range(0, len(hits) - 1, 2):
                    z0, z1 = hits[k], hits[k + 1]
                    if z1 <= 0.0 or z0 >= float(L):
                        continue
                    lo = max(0, int(math.floor(z0)))
                    hi = min(L, int(math.ceil(z1)))
                    for layer in range(lo, hi):
                        overlap = min(z1, layer + 1.0) - max(z0, float(layer))
                        if overlap >= 0.35 and priority >= prio[layer, row, ix]:
                            prio[layer, row, ix] = priority
                            grid[layer, row, ix, :3] = rgb
                            grid[layer, row, ix, 3] = 255
                            mat_idx[layer, row, ix] = m_idx

    apply_weathering(grid, mat_idx)
    mat_out = np.full((L, H, W), 255, np.uint8)
    filled_mat = mat_idx >= 0
    mat_out[filled_mat] = MAT_CLASS_IDS[mat_idx[filled_mat]]

    os.makedirs(os.path.dirname(npz_path), exist_ok=True)
    np.savez_compressed(
        npz_path,
        grid=grid,
        mat=mat_out,
        cell_w=W,
        cell_h=H,
        layers=L,
        x0=X0,
        y0=Y0,
        source="blender_tesla_proto",
    )
    print(f"voxelized {len(objs)} objects -> {W}x{H}x{L}, filled={int((grid[..., 3] > 0).sum())}")


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--npz", default=os.path.join(os.environ.get("TEMP", "."), "opencode", "tesla_voxels.npz"))
    parser.add_argument("--render", default=None)
    parser.add_argument("--top", default=None)
    parser.add_argument("--blend", default=None)
    args = parser.parse_args(argv)

    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    render_path = args.render or os.path.join(root, "docs", "preview", "tesla_proto_3q.png")
    top_path = args.top or os.path.join(root, "docs", "preview", "tesla_proto_top.png")
    blend_path = args.blend or os.path.join(root, "ra2_assets", "blender", "tesla_proto.blend")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for name in PALETTE:
        if name != "GRASS":
            make_material(name)

    build_model()
    add_details()
    voxelize(args.npz)

    cam = build_ground_and_camera(scene)
    configure_render(scene)
    render_view(scene, render_path, 640, 480)

    cam.data.ortho_scale = 88.0
    cam.location = (0.0, 0.0, 160.0)
    cam.rotation_euler = (0.0, 0.0, 0.0)
    render_view(scene, top_path, 640, 640)

    os.makedirs(os.path.dirname(blend_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("saved", blend_path)


if __name__ == "__main__":
    main()
