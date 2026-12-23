"""Realistic-leaning procedural modelling helpers for the RA2 asset batch.

Blender 5.3, background-safe, zero external assets. Built on p0_common's unit
and output conventions but adds weathered PBR image textures, chamfered/swept
geometry, panel seams, rivets, grilles and subtle surface wear.

Conventions: 1 BU = 1 m, +X forward, +Z up, base on Z=0, footprint centered.
"""
from __future__ import annotations

import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

TEX_SIZE = 256
MATS = {}


def _value_noise(w, h, cells, rng):
    grid = rng.random((cells + 1, cells + 1)).astype(np.float32)
    ys = np.linspace(0, cells, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0, cells, w, endpoint=False, dtype=np.float32)
    yi = ys.astype(np.int32)
    xi = xs.astype(np.int32)
    fy = (ys - yi)[:, None]
    fx = (xs - xi)[None, :]
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    a = grid[yi[:, None], xi[None, :]]
    b = grid[yi[:, None], xi[None, :] + 1]
    c = grid[yi[:, None] + 1, xi[None, :]]
    d = grid[yi[:, None] + 1, xi[None, :] + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _grunge_fields(seed, size=TEX_SIZE):
    rng = np.random.default_rng(seed)
    n = (_value_noise(size, size, 4, rng) * 0.55
         + _value_noise(size, size, 12, rng) * 0.30
         + _value_noise(size, size, 32, rng) * 0.15)
    streak = _value_noise(size, size, 6, rng) * 0.6 + _value_noise(size, size, 24, rng) * 0.4
    yy = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, size, dtype=np.float32)[None, :]
    streak = np.clip((streak - 0.42) * 2.2, 0, 1) * (0.35 + 0.65 * yy)
    edge = np.clip((np.abs(xx - 0.5) * 2.0) ** 3 * 0.18 + (1.0 - yy) ** 4 * 0.22, 0, 0.4)
    return n, streak, edge


def _make_image(name, rgb_arr):
    h, w, _ = rgb_arr.shape
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb_arr, 0.0, 1.0)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    return img


def make_material(name, wear=0.35, seed=None, rust=0.0):
    """Weathered PBR material with baked image texture (visible in Workbench and GLB)."""
    key = (name, round(wear, 2), round(rust, 2))
    if key in MATS:
        return MATS[key]
    if name not in pc.PALETTE:
        raise KeyError("Unknown palette color: " + name)
    base = np.array(pc.PALETTE[name], dtype=np.float32) / 255.0
    seed = seed if seed is not None else (sum(ord(c) for c in name) * 7919 + int(wear * 100))
    n, streak, edge = _grunge_fields(seed)
    grime = np.clip((n - 0.46) * 1.35 + streak * 0.35 + edge, 0.0, 1.0) * wear
    shade = 1.0 - grime * 0.46
    col = base[None, None, :] * shade[:, :, None]
    if rust > 0.0:
        rust_col = np.array((0.42, 0.21, 0.12), dtype=np.float32)
        m = np.clip((n - 0.58) * 2.4 + streak * 0.4, 0, 1) * rust
        col = col * (1 - m[:, :, None]) + rust_col[None, None, :] * m[:, :, None]
    img = _make_image("TEX_" + name + "_%d" % (seed % 100000), col)

    mat = bpy.data.materials.new("MAT_" + name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-320, 160)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    base_rough = pc.ROUGHNESS.get(name, 0.78)
    rough = np.clip(base_rough + grime * (0.22 - 0.12 * base_rough), 0.05, 0.98)
    bsdf.inputs["Roughness"].default_value = float(rough.mean())
    bsdf.inputs["Metallic"].default_value = pc.METALLIC.get(name, 0.0)
    if name in pc.EMISSIVE:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*pc._linear(pc.PALETTE[name]), 1.0)
            bsdf.inputs["Emission Strength"].default_value = 2.4
    mat.diffuse_color = (*pc._linear(pc.PALETTE[name]), 1.0)
    mat.roughness = float(rough.mean())
    mat.metallic = pc.METALLIC.get(name, 0.0)
    MATS[key] = mat
    return mat


def reset_scene():
    pc.reset_scene()
    MATS.clear()


def _assign(ob, mat):
    if isinstance(mat, str):
        mat = make_material(mat)
    ob.data.materials.clear()
    ob.data.materials.append(mat)


def finalize(ob, bevel=0.0, segments=2, smooth=False):
    pc.activate(ob)
    if bevel > 0:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(25.0)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)


def add_box(name, loc, size, mat, bevel=0.02, rot=(0.0, 0.0, 0.0), segments=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.rotation_euler = rot
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, bevel, segments)
    _assign(ob, mat)
    return ob


def add_cyl(name, loc, radius, depth, mat, axis="Z", vertices=24, bevel=0.015, rot=None, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    if rot is not None:
        ob.rotation_euler = rot
    elif axis == "X":
        ob.rotation_euler = (0.0, math.radians(90.0), 0.0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, bevel, 2, smooth=False)
    axis_vec = Vector((1, 0, 0)) if axis == "X" else Vector((0, 1, 0)) if axis == "Y" else Vector((0, 0, 1))
    for poly in ob.data.polygons:
        poly.use_smooth = abs(poly.normal.dot(axis_vec)) < 0.55
    _assign(ob, mat)
    return ob


def add_cone(name, loc, r1, r2, depth, mat, axis="Z", vertices=24, rot=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    if rot is not None:
        ob.rotation_euler = rot
    elif axis == "X":
        ob.rotation_euler = (0.0, math.radians(90.0), 0.0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, 0.0)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    _assign(ob, mat)
    return ob


def add_sphere(name, loc, radius, mat, segments=24, rings=12, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.rotation_euler = rot
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    finalize(ob, 0.0, smooth=True)
    _assign(ob, mat)
    return ob


def add_torus(name, loc, major, minor, mat, rot=(0.0, 0.0, 0.0), major_segments=32, minor_segments=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=major_segments, minor_segments=minor_segments,
                                     location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    finalize(ob, 0.0, smooth=True)
    _assign(ob, mat)
    return ob


def lathe(name, profile, mat, segments=32, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, cap=True):
    """Revolve a 2D (radius, z) profile around the local Z axis."""
    verts = []
    faces = []
    for rad, z in profile:
        for i in range(segments):
            a = i * 2.0 * math.pi / segments
            verts.append((math.cos(a) * rad, math.sin(a) * rad, z))
    for j in range(len(profile) - 1):
        for i in range(segments):
            a = j * segments + i
            b = j * segments + (i + 1) % segments
            c = (j + 1) * segments + (i + 1) % segments
            d = (j + 1) * segments + i
            faces.append((a, b, c, d))
    if cap:
        if profile[0][0] > 1e-5:
            faces.append(tuple(reversed(range(segments))))
        if profile[-1][0] > 1e-5:
            last = (len(profile) - 1) * segments
            faces.append(tuple(range(last, last + segments)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.validate()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if smooth:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    _assign(ob, mat)
    return ob


def loft(name, rings, mat, cap=True, smooth=True):
    """Skin a sequence of equal-length 3D point rings into a closed solid."""
    n = len(rings[0])
    verts = [tuple(Vector(p)) for ring in rings for p in ring]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(n):
            a = j * n + i
            b = j * n + (i + 1) % n
            c = (j + 1) * n + (i + 1) % n
            d = (j + 1) * n + i
            faces.append((a, b, c, d))
    if cap:
        faces.append(tuple(reversed(range(n))))
        last = (len(rings) - 1) * n
        faces.append(tuple(range(last, last + n)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.validate()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    _assign(ob, mat)
    return ob


def rod(name, p0, p1, radius, mat, vertices=12, bevel_cap=False):
    a = Vector(p0)
    b = Vector(p1)
    d = b - a
    ob = add_cyl(name, (a + b) * 0.5, radius, d.length, mat, vertices=vertices,
                 bevel=0.008 if bevel_cap else 0.0)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


def pipe(name, points, radius, mat, bevel_res=4):
    """Smooth swept tube along a polyline."""
    curve = bpy.data.curves.new(name + "_c", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = bevel_res
    curve.resolution_u = 8
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1.0)
    ob = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(ob)
    pc.activate(ob)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.active_object
    ob.name = name
    for poly in ob.data.polygons:
        poly.use_smooth = True
    _assign(ob, mat)
    return ob


def rivet_ring(name, center, radius, z, count, mat, size=0.045):
    cx, cy = center
    for i in range(count):
        a = i * 2.0 * math.pi / count
        add_sphere("%s_%02d" % (name, i), (cx + math.cos(a) * radius, cy + math.sin(a) * radius, z),
                   size, mat, segments=8, rings=5, scale=(1, 1, 0.55))


def panel_seam(name, p0, p1, width, mat="STEEL_DARK", depth=0.02):
    return rod(name, p0, p1, width, mat, vertices=6)


def ladder(name, base, height, width, mat="STEEL_DARK", rungs=8):
    x, y, z = base
    for sy in (-1, 1):
        rod("%s_rail_%s" % (name, "P" if sy > 0 else "N"), (x, y + sy * width * 0.5, z),
            (x, y + sy * width * 0.5, z + height), 0.035, mat, vertices=8)
    for k in range(rungs):
        rz = z + height * (k + 0.5) / rungs
        rod("%s_rung_%d" % (name, k), (x, y - width * 0.5, rz), (x, y + width * 0.5, rz),
            0.024, "STEEL_LIGHT", vertices=6)


def grille(name, loc, size, mat="STEEL_DARK", slats=5, rot=(0, 0, 0)):
    add_box(name + "_frame", loc, size, mat, bevel=0.015, rot=rot)
    x, y, z = loc
    sx, sy, sz = size
    for k in range(slats):
        t = (k + 0.5) / slats - 0.5
        add_box("%s_slat_%d" % (name, k), (x + sx * 0.52, y, z + t * sz * 0.82),
                (0.04, sy * 0.82, sz * 0.07), "BLACK", bevel=0.005, rot=rot)


def weathering_noise(ob, amount=0.012, seed=7, frequency=3.0):
    """Subtle deterministic vertex-level wear on large flat surfaces."""
    rng = random.Random(seed)
    phases = [(rng.uniform(0, 6.28), rng.uniform(0.6, 1.6)) for _ in range(3)]
    for v in ob.data.vertices:
        p = v.co
        w = (math.sin(p.x * frequency + phases[0][0]) * math.sin(p.y * frequency * 1.3 + phases[1][0])
             + 0.5 * math.cos(p.z * frequency * 1.7 + phases[2][0])) / 1.5
        v.co += v.normal * (w * amount)
    ob.data.update()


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
        shading.color_type = "TEXTURE"
        shading.show_shadows = True
        shading.shadow_intensity = 0.55
        shading.show_cavity = True
        shading.cavity_type = "BOTH"
        shading.curvature_ridge_factor = 1.35
        shading.curvature_valley_factor = 1.45
        shading.show_specular_highlight = True
        scene.display.render_aa = "16"
    except Exception as exc:
        print("Workbench setup failed, using EEVEE:", exc)
        scene.render.engine = "BLENDER_EEVEE_NEXT"


def finish_asset(asset_id, out_root=None, top=True, preview_size=(800, 600), top_size=(800, 800), ground_z=-0.02):
    """Save clean .blend/.glb with baked textures, then render preview/top."""
    if out_root is None:
        out_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "p1_3d"))
    out_dir = os.path.join(out_root, asset_id)
    os.makedirs(out_dir, exist_ok=True)
    blend_path = os.path.join(out_dir, asset_id + ".blend")
    glb_path = os.path.join(out_dir, asset_id + ".glb")
    preview_path = os.path.join(out_dir, "preview.png")
    top_path = os.path.join(out_dir, "top.png")

    scene = bpy.context.scene
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB",
                              export_image_format="AUTO", export_materials="EXPORT")
    mins, maxs = pc._mesh_bounds()
    pc._setup_preview(scene, mins, maxs, ground_z=ground_z)
    _configure_render(scene)
    pc._render(scene, preview_path, preview_size[0], preview_size[1])
    if top:
        cam = scene.camera
        center = (mins + maxs) * 0.5
        dims = maxs - mins
        max_dim = max(dims.x, dims.y, dims.z, 1.0)
        cam.location = Vector((center.x, center.y, center.z + max_dim * 3.0 + 8.0))
        cam.rotation_euler = (0.0, 0.0, 0.0)
        cam.data.ortho_scale = max(dims.x, dims.y, 1.0) * 1.45
        pc._render(scene, top_path, top_size[0], top_size[1])
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)
    objs = [o for o in scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    verts = sum(len(o.data.vertices) for o in objs)
    print("ASSET_DONE %s objects=%d tris=%d verts=%d blend=%s glb=%s" %
          (asset_id, len(objs), tris, verts, blend_path, glb_path))
    return out_dir
