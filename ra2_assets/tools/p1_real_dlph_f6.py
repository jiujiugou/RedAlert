"""P1 DLPH Allied Dolphin - realistic procedural 3D master (Blender 5.3).

Organic lofted body along a spine with countershaded PBR texture, falcate
dorsal fin, swept pectoral flippers, forked tail flukes and anatomical detail.
1 BU = 1 m, +X forward, +Z up, base on Z=0, footprint centered.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realistic_common as rc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
TEX_SIZE = 256


def custom_material(name, rgb_fn, wear=0.25, rough=0.62, metallic=0.0, seed=11):
    """Baked UV texture material driven by a (u, v, noise, streak) -> rgb callback."""
    n, streak, edge = rc._grunge_fields(seed)
    yy, xx = np.mgrid[0:TEX_SIZE, 0:TEX_SIZE].astype(np.float32)
    u = xx / (TEX_SIZE - 1)
    v = yy / (TEX_SIZE - 1)
    col = np.asarray(rgb_fn(u, v, n, streak, edge), dtype=np.float32)
    col = np.clip(col, 0.0, 1.0)
    img = rc._make_image("TEX_" + name, col)
    mat = bpy.data.materials.new("MAT_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-320, 160)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = (*col.mean(axis=(0, 1)), 1.0)
    mat.roughness = rough
    mat.metallic = metallic
    return mat


def loft_uv(name, rings, mat, cap=True, smooth=True):
    """Skin equal-length 3D rings with UVs (u along spine, v around ring)."""
    n = len(rings[0])
    m = len(rings)
    verts = [tuple(Vector(p)) for ring in rings for p in ring]
    faces = []
    uv_coords = [(0.0, 0.0)] * len(verts)
    for j, ring in enumerate(rings):
        for i in range(n):
            uv_coords[j * n + i] = (j / max(1, m - 1), i / n)
    for j in range(m - 1):
        for i in range(n):
            a = j * n + i
            b = j * n + (i + 1) % n
            c = (j + 1) * n + (i + 1) % n
            d = (j + 1) * n + i
            faces.append((a, b, c, d))
    if cap:
        faces.append(tuple(reversed(range(n))))
        last = (m - 1) * n
        faces.append(tuple(range(last, last + n)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.validate()
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv.data[li].uv = uv_coords[vi]
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    rc.pc.activate(ob)
    bpy.ops.object.modifier_apply(modifier=tri.name)
    ob.data.materials.append(mat)
    return ob


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t
                  + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def sample_controls(ctrls, steps_per_seg=4):
    out = []
    for i in range(len(ctrls) - 1):
        p0 = ctrls[max(0, i - 1)]
        p1 = ctrls[i]
        p2 = ctrls[i + 1]
        p3 = ctrls[min(len(ctrls) - 1, i + 2)]
        for s in range(steps_per_seg):
            t = s / steps_per_seg
            out.append(tuple(catmull(p0[k], p1[k], p2[k], p3[k], t) for k in range(len(p1))))
    out.append(ctrls[-1])
    return out


def ground_center():
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for ob in objs:
        for c in ob.bound_box:
            p = ob.matrix_world @ Vector(c)
            mins = Vector((min(mins.x, p.x), min(mins.y, p.y), min(mins.z, p.z)))
            maxs = Vector((max(maxs.x, p.x), max(maxs.y, p.y), max(maxs.z, p.z)))
    shift = Vector((-(mins.x + maxs.x) * 0.5, -(mins.y + maxs.y) * 0.5, -mins.z))
    for ob in objs:
        ob.location += shift
        rc.pc.activate(ob)
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)


def build_dolphin():
    rc.reset_scene()

    # Countershaded dolphin skin: dark navy dorsum, slate flanks, pale silver belly
    def skin_fn(u, v, n, streak, edge):
        dorsal = np.clip(0.5 + 0.5 * np.sin(2.0 * np.pi * v), 0.0, 1.0)
        # countershading: pale silver-grey up to the midline, dark navy on the back
        t = np.clip((dorsal - 0.46) / 0.34, 0.0, 1.0)
        t = t * t * (3.0 - 2.0 * t)
        belly = np.array([0.78, 0.80, 0.83], dtype=np.float32)
        flank = np.array([0.36, 0.46, 0.60], dtype=np.float32)
        back = np.array([0.075, 0.155, 0.315], dtype=np.float32)
        col = belly[None, None, :] * (1 - t[:, :, None]) + back[None, None, :] * t[:, :, None]
        band = np.exp(-((dorsal - 0.58) / 0.13) ** 2)[:, :, None]
        col = col * (1 - 0.38 * band) + flank[None, None, :] * (0.38 * band)
        # fine mottling, light scar streaks and grime
        mottle = (n - 0.5) * 0.14 + (streak - 0.3) * 0.04
        col = col * (1.0 + mottle[:, :, None])
        scar = np.clip((streak - 0.56) * 3.0, 0, 1) * 0.09
        col = col + scar[:, :, None] * np.array([0.24, 0.25, 0.26], dtype=np.float32)
        return col

    SKIN = custom_material("DLPH_SKIN", skin_fn, rough=0.42, seed=611)
    DORSAL = rc.make_material("ALLIED_BLUE_DARK", wear=0.30, seed=612)
    DARK = rc.make_material("BLACK", wear=0.25, seed=613)
    EYE = custom_material("DLPH_EYE", lambda u, v, n, s, e: np.full((TEX_SIZE, TEX_SIZE, 3),
                          [0.02, 0.025, 0.035], dtype=np.float32), rough=0.10, seed=614)
    RIM = rc.make_material("STEEL_LIGHT", wear=0.35, seed=615)
    GROOVE = rc.make_material("IVORY_DARK", wear=0.30, seed=616)

    # ---- main fusiform body: spine (x, cz, ry, rz, yoff) tail -> rostrum
    ctrls = [
        (-1.58, 0.42, 0.045, 0.055, 0.00),
        (-1.42, 0.42, 0.085, 0.095, 0.00),
        (-1.18, 0.43, 0.145, 0.165, 0.005),
        (-0.90, 0.45, 0.230, 0.260, 0.012),
        (-0.58, 0.47, 0.320, 0.365, 0.018),
        (-0.22, 0.49, 0.385, 0.440, 0.015),
        (0.14, 0.50, 0.415, 0.465, 0.008),
        (0.46, 0.50, 0.405, 0.460, 0.000),
        (0.74, 0.50, 0.360, 0.430, 0.000),
        (0.96, 0.49, 0.285, 0.365, 0.000),
        (1.14, 0.46, 0.205, 0.285, 0.000),
        (1.32, 0.43, 0.140, 0.165, 0.000),
        (1.52, 0.405, 0.098, 0.110, 0.000),
        (1.70, 0.392, 0.065, 0.072, 0.000),
        (1.82, 0.386, 0.022, 0.026, 0.000),
    ]
    spine = sample_controls(ctrls, steps_per_seg=4)
    nseg = 36
    rings = []
    for x, cz, ry, rz, yoff in spine:
        ring = []
        for i in range(nseg):
            a = 2.0 * math.pi * i / nseg
            ca, sa = math.cos(a), math.sin(a)
            y = yoff + ry * ca
            dz = rz * sa
            if sa < 0.0:
                dz *= 0.84  # flatter ventral surface
            else:
                # subtle melon forehead bulge and dorsal ridge
                melon = math.exp(-((x - 0.98) / 0.24) ** 2) * 0.055 * max(0.0, sa) ** 2
                dz += melon
            ring.append((x, y, cz + dz))
        rings.append(ring)
    body = loft_uv("dolphin_body", rings, SKIN)

    # ---- falcate dorsal fin (swept back, thin airfoil)
    fin_ctrl = [
        (0.30, 0.0, 0.88, 0.34, 0.075),
        (0.22, 0.0, 0.98, 0.30, 0.055),
        (0.08, 0.0, 1.10, 0.23, 0.038),
        (-0.10, 0.0, 1.22, 0.15, 0.022),
        (-0.28, 0.0, 1.32, 0.07, 0.010),
        (-0.38, 0.0, 1.35, 0.018, 0.004),
    ]
    fin_rings = []
    for x, y, z, chord, thick in sample_controls(fin_ctrl, 3):
        ring = []
        for i in range(16):
            a = 2.0 * math.pi * i / 16
            ring.append((x + chord * math.cos(a), y + thick * math.sin(a), z))
        fin_rings.append(ring)
    loft_uv("dorsal_fin", fin_rings, DORSAL, cap=True)

    # ---- pectoral flippers (swept out, back and slightly down)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        pec_ctrl = [
            (0.68, sy * 0.30, 0.38, 0.32, 0.065),
            (0.48, sy * 0.50, 0.30, 0.29, 0.052),
            (0.22, sy * 0.74, 0.21, 0.22, 0.036),
            (-0.05, sy * 0.96, 0.13, 0.14, 0.022),
            (-0.24, sy * 1.10, 0.09, 0.05, 0.010),
        ]
        prings = []
        for x, y, z, chord, thick in sample_controls(pec_ctrl, 4):
            ring = []
            for i in range(16):
                a = 2.0 * math.pi * i / 16
                ring.append((x + chord * math.cos(a), y, z + thick * math.sin(a)))
            prings.append(ring)
        loft_uv("pectoral_fin_" + tag, prings, SKIN, cap=True)

    # ---- horizontal forked tail flukes
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        fluke_ctrl = [
            (-1.54, sy * 0.075, 0.42, 0.15, 0.052),
            (-1.63, sy * 0.25, 0.41, 0.24, 0.042),
            (-1.77, sy * 0.50, 0.395, 0.19, 0.028),
            (-1.94, sy * 0.74, 0.38, 0.10, 0.015),
            (-2.08, sy * 0.90, 0.365, 0.014, 0.005),
        ]
        frings = []
        for x, y, z, chord, thick in sample_controls(fluke_ctrl, 4):
            ring = []
            for i in range(16):
                a = 2.0 * math.pi * i / 16
                ring.append((x + chord * math.cos(a), y, z + thick * math.sin(a)))
            frings.append(ring)
        loft_uv("tail_fluke_" + tag, frings, SKIN, cap=True)

    # ---- eyes, mouth line, blowhole and ventral throat pleats
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_sphere("eye_socket_" + tag, (1.03, sy * 0.242, 0.535), 0.056,
                      DARK, segments=14, rings=8, scale=(1.0, 0.65, 0.85))
        rc.add_sphere("eye_" + tag, (1.045, sy * 0.268, 0.538), 0.037,
                      EYE, segments=14, rings=8, scale=(1.0, 0.70, 0.90))
        rc.add_torus("eye_rim_" + tag, (1.04, sy * 0.260, 0.538), 0.048, 0.010,
                     RIM, rot=(0.0, math.radians(90.0), 0.0), major_segments=14, minor_segments=6)
        # mouth / rostrum seam
        rc.pipe("mouth_seam_" + tag, [
            (1.13, sy * 0.195, 0.370), (1.32, sy * 0.135, 0.365),
            (1.52, sy * 0.093, 0.372), (1.72, sy * 0.058, 0.378),
            (1.80, sy * 0.020, 0.382),
        ], 0.010, DARK, bevel_res=3)
        # faint prevomer/rostrum ridge
        rc.pipe("rostrum_ridge_" + tag, [
            (1.16, sy * 0.06, 0.485), (1.40, sy * 0.045, 0.455),
            (1.66, sy * 0.028, 0.435),
        ], 0.007, DARK, bevel_res=3)

    rc.add_sphere("blowhole_rim", (0.72, 0.0, 0.918), 0.070, DARK,
                  segments=16, rings=8, scale=(1.25, 0.85, 0.25))
    rc.add_torus("blowhole_lip", (0.72, 0.0, 0.928), 0.058, 0.012,
                 RIM, major_segments=16, minor_segments=6)

    # throat pleats along the ventral jaw/throat
    for k in range(-3, 4):
        y0 = k * 0.045
        rc.pipe("throat_pleat_%d" % (k + 3), [
            (1.10, y0 * 0.55, 0.305), (0.88, y0 * 0.90, 0.245),
            (0.60, y0 * 1.25, 0.165), (0.30, y0 * 1.35, 0.110),
        ], 0.006, GROOVE, bevel_res=2)

    # subtle organic irregularity on the large body shell
    rc.weathering_noise(body, amount=0.0035, seed=901, frequency=2.2)

    ground_center()
    rc.finish_asset("dlph", out_root=OUT_ROOT)


if __name__ == "__main__":
    build_dolphin()
