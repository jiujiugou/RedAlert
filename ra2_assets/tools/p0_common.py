"""Shared helpers for P0 3D assets (Blender 5.3, background-safe).

Conventions:
- 1 Blender unit = 1 meter.
- +X is forward/front, +Z is up, base sits on Z=0, footprint centered at origin.
- Each asset is built by its own script, then finish_asset() saves .blend/.glb
  and renders preview.png / top.png without putting the preview ground into
  the saved asset file.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

PALETTE = {
    "CONCRETE": (132, 130, 120),
    "CONCRETE_LIGHT": (166, 162, 148),
    "CONCRETE_DARK": (86, 86, 82),
    "GRIME": (66, 64, 58),
    "STEEL": (90, 96, 104),
    "STEEL_LIGHT": (128, 134, 140),
    "STEEL_DARK": (58, 62, 68),
    "GUNMETAL": (72, 76, 80),
    "BLACK": (22, 24, 28),
    "RUBBER": (30, 32, 34),
    "IVORY": (210, 202, 180),
    "IVORY_LIGHT": (230, 224, 205),
    "IVORY_DARK": (155, 150, 132),
    "CRIMSON": (158, 34, 34),
    "CRIMSON_LIGHT": (196, 52, 44),
    "CRIMSON_DARK": (104, 24, 26),
    "ALLIED_BLUE": (48, 96, 176),
    "ALLIED_BLUE_LIGHT": (78, 132, 208),
    "ALLIED_BLUE_DARK": (30, 62, 112),
    "OLIVE": (86, 94, 56),
    "OLIVE_DARK": (58, 64, 40),
    "KHAKI": (160, 146, 100),
    "SKIN": (196, 148, 112),
    "WOOD": (110, 78, 46),
    "GLASS": (60, 100, 120),
    "CYAN": (76, 196, 222),
    "CYAN_LIGHT": (168, 240, 250),
    "ORANGE": (220, 120, 40),
    "HAZARD": (204, 158, 48),
    "RUST": (122, 68, 42),
    "WHITE": (225, 225, 215),
    "GOLD": (190, 150, 60),
    "GROUND": (78, 96, 58),
}

EMISSIVE = {"CYAN", "CYAN_LIGHT", "ORANGE"}
METALLIC = {
    "STEEL": 0.85,
    "STEEL_LIGHT": 0.85,
    "STEEL_DARK": 0.85,
    "GUNMETAL": 0.8,
    "GLASS": 0.2,
}
ROUGHNESS = {
    "STEEL": 0.36,
    "STEEL_LIGHT": 0.34,
    "STEEL_DARK": 0.38,
    "GUNMETAL": 0.42,
    "BLACK": 0.66,
    "RUBBER": 0.9,
    "IVORY": 0.72,
    "IVORY_LIGHT": 0.68,
    "IVORY_DARK": 0.78,
    "CRIMSON": 0.52,
    "CRIMSON_LIGHT": 0.48,
    "CRIMSON_DARK": 0.58,
    "ALLIED_BLUE": 0.52,
    "ALLIED_BLUE_LIGHT": 0.48,
    "ALLIED_BLUE_DARK": 0.58,
    "GLASS": 0.16,
    "CYAN": 0.22,
    "CYAN_LIGHT": 0.2,
    "ORANGE": 0.3,
    "HAZARD": 0.55,
    "RUST": 0.82,
    "GROUND": 0.95,
}

MATS = {}


def _linear(rgb):
    out = []
    for value in rgb:
        c = value / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def make_material(name):
    if name in MATS:
        return MATS[name]
    if name not in PALETTE:
        raise KeyError(f"Unknown palette color: {name}")
    rgb = PALETTE[name]
    rough = ROUGHNESS.get(name, 0.78)
    metal = METALLIC.get(name, 0.0)
    mat = bpy.data.materials.new("MAT_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*_linear(rgb), 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if name in EMISSIVE:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (*_linear(rgb), 1.0)
                bsdf.inputs["Emission Strength"].default_value = 2.4
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = (*_linear(rgb), 1.0)
                bsdf.inputs["Emission Strength"].default_value = 2.4
    mat.diffuse_color = (*_linear(rgb), 1.0)
    mat.roughness = rough
    mat.metallic = metal
    MATS[name] = mat
    return mat


def activate(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def finalize(ob, bevel=0.0):
    activate(ob)
    if bevel > 0:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 1
        bpy.ops.object.modifier_apply(modifier=mod.name)
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)


def _assign(ob, mat):
    ob.data.materials.append(make_material(mat))


def add_box(name, loc, size, mat, bevel=0.0, rot=(0.0, 0.0, 0.0)):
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
    _assign(ob, mat)
    return ob


def add_cyl(name, loc, radius, depth, mat, axis="Z", vertices=16, bevel=0.0, rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    if rot is not None:
        ob.rotation_euler = rot
    elif axis == "X":
        ob.rotation_euler = (0.0, math.radians(90.0), 0.0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, bevel)
    ob.data.update()
    axis_vec = Vector((1.0, 0.0, 0.0)) if axis == "X" else Vector((0.0, 1.0, 0.0)) if axis == "Y" else Vector((0.0, 0.0, 1.0))
    for poly in ob.data.polygons:
        poly.use_smooth = abs(poly.normal.dot(axis_vec)) < 0.5
    _assign(ob, mat)
    return ob


def add_cone(name, loc, r1, r2, depth, mat, axis="Z", vertices=16, rot=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    if rot is not None:
        ob.rotation_euler = rot
    elif axis == "X":
        ob.rotation_euler = (0.0, math.radians(90.0), 0.0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, 0.0)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    _assign(ob, mat)
    return ob


def add_sphere(name, loc, radius, mat, segments=16, rings=8, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.rotation_euler = rot
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    finalize(ob, 0.0)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    _assign(ob, mat)
    return ob


def add_torus(name, loc, major, minor, mat, rot=(0.0, 0.0, 0.0), major_segments=24, minor_segments=8):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major,
        minor_radius=minor,
        major_segments=major_segments,
        minor_segments=minor_segments,
        location=loc,
        rotation=rot,
    )
    ob = bpy.context.active_object
    ob.name = name
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, 0.0)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    _assign(ob, mat)
    return ob


def add_star(name, center, radius, thickness, mat, points=5, rot=(0.0, 0.0, 0.0)):
    """Extruded star in the XZ plane, thickness along Y (facing -Y/+Y)."""
    verts = []
    faces = []
    n = points * 2
    for i in range(n):
        ang = math.pi / 2 + i * math.pi / points
        r = radius if i % 2 == 0 else radius * 0.42
        x = math.cos(ang) * r
        z = math.sin(ang) * r
        verts.append((x, -thickness / 2.0, z))
        verts.append((x, thickness / 2.0, z))
    for i in range(n):
        a = i * 2
        b = ((i + 1) % n) * 2
        faces.append((a, b, b + 1, a + 1))
    faces.append(tuple(range(0, n * 2, 2)))
    faces.append(tuple(reversed(range(1, n * 2, 2))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = center
    ob.rotation_euler = rot
    activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, 0.0)
    _assign(ob, mat)
    return ob


def _mesh_bounds():
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    found = False
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        if ob.name in {"GROUND"}:
            continue
        for corner in ob.bound_box:
            p = ob.matrix_world @ Vector(corner)
            mins.x = min(mins.x, p.x)
            mins.y = min(mins.y, p.y)
            mins.z = min(mins.z, p.z)
            maxs.x = max(maxs.x, p.x)
            maxs.y = max(maxs.y, p.y)
            maxs.z = max(maxs.z, p.z)
            found = True
    if not found:
        raise RuntimeError("No mesh objects to frame")
    return mins, maxs


def _configure_render(scene):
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


def _render(scene, path, width, height):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


def _setup_preview(scene, mins, maxs, ground_z=-0.02):
    make_material("GROUND")
    bpy.ops.mesh.primitive_plane_add(size=500.0, location=(0, 0, ground_z))
    ground = bpy.context.active_object
    ground.name = "GROUND"
    ground.data.materials.append(MATS["GROUND"])

    center = (mins + maxs) * 0.5
    dims = maxs - mins
    max_dim = max(dims.x, dims.y, dims.z, 1.0)

    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"
    cam_data.clip_start = 0.05
    cam_data.clip_end = 2000.0
    direction = Vector((0.95, -1.15, 0.82)).normalized()
    cam.location = center + direction * (max_dim * 3.0 + 8.0)
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.ortho_scale = max(max_dim * 1.45, 3.0)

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
    return cam, center, dims, max_dim


def finish_asset(asset_id, out_root=None, top=True, preview_size=(800, 600), top_size=(800, 800), ground_z=-0.02):
    """Save clean .blend and .glb, then render preview.png and top.png."""
    if out_root is None:
        out_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "p0_3d"))
    out_dir = os.path.join(out_root, asset_id)
    os.makedirs(out_dir, exist_ok=True)
    blend_path = os.path.join(out_dir, asset_id + ".blend")
    glb_path = os.path.join(out_dir, asset_id + ".glb")
    preview_path = os.path.join(out_dir, "preview.png")
    top_path = os.path.join(out_dir, "top.png")

    scene = bpy.context.scene
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB")

    mins, maxs = _mesh_bounds()
    cam, center, dims, max_dim = _setup_preview(scene, mins, maxs, ground_z=ground_z)
    _configure_render(scene)
    _render(scene, preview_path, preview_size[0], preview_size[1])

    if top:
        cam.location = Vector((center.x, center.y, center.z + max_dim * 3.0 + 8.0))
        cam.rotation_euler = (0.0, 0.0, 0.0)
        cam.data.ortho_scale = max(dims.x, dims.y, 1.0) * 1.45
        _render(scene, top_path, top_size[0], top_size[1])

    print(f"ASSET_DONE {asset_id} objects={len([o for o in scene.objects if o.type == 'MESH' and o.name != 'GROUND'])} blend={blend_path} glb={glb_path}")
    return out_dir


def out_root_default():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "p0_3d"))
