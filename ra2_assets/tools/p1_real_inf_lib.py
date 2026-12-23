"""Realistic procedural humanoid library for RA2 P1 infantry (Blender 5.3).

Built on realistic_common (weathered PBR image textures, bevel, rivets, noise)
with organic swept/lofted anatomy, UV-mapped surfaces and naming that follows
p0_rig_common.bone_for_object() / _joint_points() and p0_rig_smooth.is_body_part().

Conventions: 1 BU = 1 m, +X forward, +Z up, feet on Z=0, centered at origin.
"""
from __future__ import annotations

import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc
import realistic_common as rc

D = math.radians
V = Vector

# Runtime palette extensions (p0_common.py is never modified)
pc.PALETTE.update({
    "OLIVE_DRAB": (82, 88, 60),
    "OLIVE_FIELD": (104, 110, 74),
    "OLIVE_LIGHT": (132, 138, 96),
    "KHAKI_TAN": (168, 152, 112),
    "DESERT_TAN": (186, 168, 126),
    "SAND": (196, 178, 138),
    "LEATHER_BROWN": (92, 60, 38),
    "LEATHER_DARK": (54, 38, 28),
    "BOOT_LEATHER": (42, 36, 30),
    "WOOL_GREY": (78, 80, 82),
    "WOOL_LIGHT": (132, 134, 132),
    "CHARCOAL": (38, 40, 44),
    "NAVY": (38, 50, 78),
    "PURPLE_ROYAL": (98, 54, 146),
    "PURPLE_DARK": (58, 30, 92),
    "PURPLE_LIGHT": (142, 96, 190),
    "CRIMSON_BRIGHT": (176, 34, 34),
    "RED_SCARF": (166, 28, 30),
    "GOLD_BRASS": (186, 148, 64),
    "SKIN_PALE": (206, 164, 132),
    "SKIN_TAN": (182, 140, 106),
    "SKIN_DARK": (140, 104, 78),
    "HAIR_BLOND": (204, 174, 96),
    "HAIR_BROWN": (92, 62, 40),
    "HAIR_BLACK": (30, 28, 28),
    "BLUE_ROYAL": (46, 82, 152),
    "BLUE_STEEL": (104, 122, 148),
    "SILVER": (176, 180, 184),
    "CYAN_GLOW": (88, 220, 240),
    "GLASS_DARK": (28, 36, 44),
    "HAZARD_YELLOW": (206, 164, 52),
    "RUBBER_DARK": (28, 30, 32),
})
pc.ROUGHNESS.update({
    "OLIVE_DRAB": 0.80, "OLIVE_FIELD": 0.78, "OLIVE_LIGHT": 0.76,
    "KHAKI_TAN": 0.82, "DESERT_TAN": 0.80, "SAND": 0.82,
    "LEATHER_BROWN": 0.62, "LEATHER_DARK": 0.58, "BOOT_LEATHER": 0.56,
    "WOOL_GREY": 0.86, "WOOL_LIGHT": 0.84, "CHARCOAL": 0.80, "NAVY": 0.78,
    "PURPLE_ROYAL": 0.72, "PURPLE_DARK": 0.74, "PURPLE_LIGHT": 0.68,
    "CRIMSON_BRIGHT": 0.60, "RED_SCARF": 0.82, "GOLD_BRASS": 0.34,
    "SKIN_PALE": 0.68, "SKIN_TAN": 0.70, "SKIN_DARK": 0.72,
    "HAIR_BLOND": 0.66, "HAIR_BROWN": 0.68, "HAIR_BLACK": 0.62,
    "BLUE_ROYAL": 0.62, "BLUE_STEEL": 0.40, "SILVER": 0.30,
    "CYAN_GLOW": 0.22, "GLASS_DARK": 0.14, "HAZARD_YELLOW": 0.58,
    "RUBBER_DARK": 0.90,
})
pc.METALLIC.update({
    "GOLD_BRASS": 0.75, "BLUE_STEEL": 0.72, "SILVER": 0.80,
})


def mat(name, wear=0.35, seed=None, rust=0.0):
    return rc.make_material(name, wear=wear, seed=seed, rust=rust)


def _assign_uv_grid(ob, n_seg, n_ring, cap=True):
    """Attach cylindrical UVs for vertices ordered as n_ring rings of n_seg."""
    mesh = ob.data
    uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            ring, idx = divmod(vi, n_seg)
            u = (idx + 0.5) / n_seg
            v = ring / max(1, n_ring - 1)
            uv.data[li].uv = (u, v)
    return ob


def sweep(name, centers, radii, material, segs=18, shape=None, cap=True,
          smooth=True, wear=0.0, seed=0):
    """Loft elliptical cross-sections along a 3D centerline (parallel transport).

    centers: sequence of 3D points (length >= 2)
    radii: scalar or (rx, ry) per center, where rx is roughly forward/back depth
           and ry is roughly lateral width.
    shape: optional fn(angle, t) -> radial multiplier for anatomical shaping.
    """
    pts = [V(p) for p in centers]
    nr = len(pts)
    if isinstance(radii, (int, float)):
        rs = [(float(radii), float(radii))] * nr
    else:
        rs = [(float(r), float(r)) if isinstance(r, (int, float)) else (float(r[0]), float(r[1]))
              for r in radii]
    assert len(rs) == nr, (name, len(rs), nr)

    tangents = []
    for j in range(nr):
        if j == 0:
            t = (pts[1] - pts[0]).normalized()
        elif j == nr - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[j + 1] - pts[j - 1]).normalized()
        tangents.append(t)

    ref = V((1, 0, 0)) if abs(tangents[0].x) < 0.88 else V((0, 1, 0))
    u = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
    frames = []
    for j, t in enumerate(tangents):
        if j > 0:
            q = tangents[j - 1].rotation_difference(t)
            u = q @ u
            u = (u - t * u.dot(t)).normalized()
        v = t.cross(u).normalized()
        frames.append((u, v))

    verts = []
    for j, c in enumerate(pts):
        u, v = frames[j]
        rx, ry = rs[j]
        t = j / max(1, nr - 1)
        for i in range(segs):
            a = i * 2.0 * math.pi / segs
            sm = shape(a, t) if shape else 1.0
            p = c + u * (math.cos(a) * rx * sm) + v * (math.sin(a) * ry * sm)
            verts.append(tuple(p))
    faces = []
    for j in range(nr - 1):
        for i in range(segs):
            a = j * segs + i
            b = j * segs + (i + 1) % segs
            c = (j + 1) * segs + (i + 1) % segs
            d = (j + 1) * segs + i
            faces.append((a, b, c, d))
    if cap:
        faces.append(tuple(reversed(range(segs))))
        last = (nr - 1) * segs
        faces.append(tuple(range(last, last + segs)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.validate()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    _assign_uv_grid(ob, segs, nr)
    if wear > 0:
        rc.weathering_noise(ob, amount=wear, seed=seed or 17)
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    pc.activate(ob)
    bpy.ops.object.modifier_apply(modifier=tri.name)
    rc._assign(ob, material)
    return ob


def uv_lathe(name, profile, material, segments=28, loc=(0, 0, 0), rot=(0, 0, 0),
             wear=0.0, seed=0):
    """Revolved profile with cylindrical UVs (weathered texture visible)."""
    ob = rc.lathe(name, profile, material, segments=segments, loc=loc, rot=rot)
    _assign_uv_grid(ob, segments, len(profile))
    if wear > 0:
        rc.weathering_noise(ob, amount=wear, seed=seed or 29)
    return ob


def shell(name, loc, radius, material, scale=(1, 1, 1), rot=(0, 0, 0),
          segments=20, rings=10, wear=0.0, seed=0):
    ob = rc.add_sphere(name, loc, radius, material, segments=segments, rings=rings,
                       scale=scale, rot=rot)
    if wear > 0:
        rc.weathering_noise(ob, amount=wear, seed=seed or 31)
    return ob


def block(name, loc, size, material, bevel=0.012, rot=(0, 0, 0), segments=2, wear=0.0, seed=0):
    ob = rc.add_box(name, loc, size, material, bevel=bevel, rot=rot, segments=segments)
    if wear > 0:
        rc.weathering_noise(ob, amount=wear, seed=seed or 41)
    return ob


def cylinder(name, loc, radius, depth, material, axis="Z", vertices=20,
             bevel=0.006, rot=None, wear=0.0, seed=0):
    ob = rc.add_cyl(name, loc, radius, depth, material, axis=axis, vertices=vertices,
                    bevel=bevel, rot=rot)
    if wear > 0:
        rc.weathering_noise(ob, amount=wear, seed=seed or 43)
    return ob


def rod(name, p0, p1, radius, material, vertices=10, bevel_cap=False):
    return rc.rod(name, p0, p1, radius, material, vertices=vertices, bevel_cap=bevel_cap)


def hose(name, points, radius, material, bevel_res=3):
    return rc.pipe(name, points, radius, material, bevel_res=bevel_res)


def rivets(name, center, radius, z, count, material, size=0.008):
    return rc.rivet_ring(name, center, radius, z, count, material, size=size)


def band(name, z_center, rx, ry, height, material, segs=24, thickness=0.008,
         x_off=0.0, tilt=0.0):
    """Elliptical waist/collar/belt band with thickness and bevelled edges."""
    prof = [
        (0.0, -height * 0.5),
        (1.0, -height * 0.5),
        (1.0 + thickness / max(rx, 0.02), -height * 0.5 + 0.006),
        (1.0 + thickness / max(rx, 0.02), height * 0.5 - 0.006),
        (1.0, height * 0.5),
        (0.0, height * 0.5),
    ]
    ob = uv_lathe(name, prof, material, segments=segs,
                  loc=(x_off, 0.0, z_center), rot=(0, tilt, 0))
    # scale elliptical: lathe revolves radius in X/Y; apply anisotropic Y scale
    ob.scale = (rx, ry, 1.0)
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return ob


class Along:
    """Local coordinate frame for weapons / long props: +X along axis, +Z up."""

    def __init__(self, origin, direction):
        self.o = V(origin)
        self.d = V(direction).normalized()
        self.q = self.d.to_track_quat("X", "Z")
        self.rot = self.q.to_euler()
        self.axes = [self.q @ V((1, 0, 0)), self.q @ V((0, 1, 0)), self.q @ V((0, 0, 1))]

    def pt(self, t, y=0.0, z=0.0):
        return self.o + self.q @ V((t, y, z))

    def box(self, name, t, y, z, size, material, bevel=0.008, rot=None):
        r = self.rot if rot is None else (self.q.to_matrix().to_4x4() @
                                          __import__("mathutils").Euler(rot).to_matrix().to_4x4()).to_euler()
        return block(name, self.pt(t, y, z), size, material, bevel=bevel, rot=r)

    def cyl(self, name, t, y, z, r, depth, material, axis="X", vertices=16, bevel=0.005):
        vec = self.axes[{"X": 0, "Y": 1, "Z": 2}[axis]]
        rot = vec.to_track_quat("Z", "Y").to_euler()
        return cylinder(name, self.pt(t, y, z), r, depth, material, vertices=vertices,
                        bevel=bevel, rot=rot)

    def cone(self, name, t, y, z, r1, r2, depth, material, vertices=16):
        vec = self.axes[0]
        rot = vec.to_track_quat("Z", "Y").to_euler()
        return rc.add_cone(name, self.pt(t, y, z), r1, r2, depth, material,
                           axis="X", vertices=vertices, rot=rot)

    def ball(self, name, t, y, z, r, material, scale=(1, 1, 1), segments=14, rings=7):
        return shell(name, self.pt(t, y, z), r, material, scale=scale, rot=self.rot,
                     segments=segments, rings=rings)


# ----------------------------------------------------------------------------
# Anatomical body parts (names matched to p0_rig_smooth.is_body_part)
# ----------------------------------------------------------------------------
def _chest_shape(a, t):
    # front (+X -> cos a ~ 1) pectoral fullness, back shoulder blades
    front = max(0.0, math.cos(a))
    back = max(0.0, -math.cos(a))
    pec = 1.0 + 0.13 * math.exp(-((t - 0.62) / 0.23) ** 2) * front ** 2
    scap = 1.0 + 0.07 * math.exp(-((t - 0.75) / 0.22) ** 2) * back ** 2
    return pec * scap


def build_torso(skin="SKIN_PALE", shirt="OLIVE_DRAB", pants="OLIVE_DARK",
                chest_w=0.205, waist_w=0.155, seed=100):
    """Lofty anatomical pelvis / torso_lower / chest / neck."""
    sweep("pelvis",
          [(0.000, 0, 0.880), (0.004, 0, 0.915), (0.006, 0, 0.960), (0.003, 0, 1.005),
           (0.000, 0, 1.055)],
          [(0.118, 0.168), (0.125, 0.178), (0.122, 0.176), (0.115, 0.166), (0.108, 0.158)],
          pants, segs=22, wear=0.003, seed=seed)
    sweep("torso_lower",
          [(0.000, 0, 1.035), (0.002, 0, 1.085), (0.006, 0, 1.145), (0.008, 0, 1.205),
           (0.008, 0, 1.255)],
          [(0.108, 0.157), (0.107, waist_w), (0.114, waist_w + 0.010),
           (0.122, chest_w - 0.020), (0.130, chest_w - 0.010)],
          shirt, segs=22, wear=0.003, seed=seed + 1)
    sweep("chest",
          [(0.008, 0, 1.225), (0.010, 0, 1.290), (0.012, 0, 1.355), (0.008, 0, 1.410),
           (0.000, 0, 1.452), (-0.004, 0, 1.472)],
          [(0.128, chest_w - 0.015), (0.136, chest_w), (0.140, chest_w + 0.005),
           (0.132, chest_w + 0.010), (0.105, chest_w - 0.030), (0.070, 0.095)],
          shirt, segs=24, shape=_chest_shape, wear=0.003, seed=seed + 2)
    sweep("neck",
          [(0.000, 0, 1.445), (0.008, 0, 1.480), (0.016, 0, 1.520), (0.020, 0, 1.560)],
          [(0.070, 0.078), (0.060, 0.065), (0.055, 0.060), (0.054, 0.058)],
          skin, segs=16, wear=0.0)


def build_head(skin="SKIN_PALE", hair=None, hair_style="short", seed=200):
    """Sculpted head with jaw, nose, brows, eyes, ears and optional hair."""
    sweep("head",
          [(0.056, 0, 1.552), (0.046, 0, 1.585), (0.032, 0, 1.625),
           (0.022, 0, 1.665), (0.014, 0, 1.710), (0.006, 0, 1.752),
           (0.000, 0, 1.782), (-0.002, 0, 1.795)],
          [(0.042, 0.052), (0.068, 0.074), (0.086, 0.088),
           (0.094, 0.093), (0.095, 0.095), (0.082, 0.082),
           (0.048, 0.048), (0.014, 0.014)],
          skin, segs=24, wear=0.0)
    # jaw / chin
    shell("jaw", (0.062, 0, 1.575), 0.055, skin, scale=(0.95, 1.18, 0.68), segments=16, rings=8)
    # nose bridge + tip
    sweep("nose", [(0.112, 0, 1.676), (0.128, 0, 1.648), (0.120, 0, 1.634)],
          [(0.014, 0.014), (0.018, 0.019), (0.015, 0.021)], skin, segs=10)
    # mouth crease
    block("mouth_line", (0.112, 0, 1.606), (0.010, 0.046, 0.007), "LEATHER_DARK", bevel=0.002)
    shell("lip_lower", (0.108, 0, 1.594), 0.018, skin, scale=(0.6, 1.7, 0.5), segments=10, rings=5)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        shell("eye_" + tag, (0.106, sy * 0.037, 1.673), 0.014, "WOOL_LIGHT",
              scale=(0.55, 1.0, 0.68), segments=10, rings=5)
        shell("pupil_" + tag, (0.114, sy * 0.037, 1.673), 0.008, "GLASS_DARK",
              scale=(0.45, 0.9, 0.85), segments=8, rings=4)
        block("brow_" + tag, (0.108, sy * 0.038, 1.695), (0.016, 0.042, 0.011),
              hair or "HAIR_BLACK", bevel=0.003, rot=(0, D(-8), D(sy * -6)))
        shell("ear_" + tag, (0.018, sy * 0.094, 1.655), 0.022, skin,
              scale=(0.58, 0.42, 1.18), segments=10, rings=6)
        shell("earlobe_" + tag, (0.024, sy * 0.098, 1.631), 0.010, skin, segments=8, rings=4)
    if hair:
        _build_hair(hair, hair_style)


def _build_hair(mat_name, style="short"):
    if style == "bald":
        return
    if style in ("short", "buzz"):
        sweep("hair_cap",
              [(-0.004, 0, 1.716), (0.020, 0, 1.752), (0.006, 0, 1.780), (-0.006, 0, 1.800)],
              [(0.098, 0.098), (0.095, 0.096), (0.072, 0.074), (0.028, 0.030)],
              mat_name, segs=22)
        shell("hair_back", (-0.072, 0, 1.690), 0.072, mat_name,
              scale=(0.75, 1.12, 0.98), segments=16, rings=8)
        for sy in (-1, 1):
            block("hair_side_" + ("L" if sy > 0 else "R"),
                  (0.018, sy * 0.092, 1.700), (0.070, 0.016, 0.060),
                  mat_name, bevel=0.006)
    elif style == "ponytail":
        sweep("hair_cap",
              [(-0.002, 0, 1.714), (0.018, 0, 1.752), (0.006, 0, 1.782), (-0.006, 0, 1.802)],
              [(0.098, 0.098), (0.096, 0.097), (0.076, 0.078), (0.030, 0.032)],
              mat_name, segs=22)
        for sy in (-1, 1):
            sweep("hair_lock_" + ("L" if sy > 0 else "R"),
                  [(0.055, sy * 0.068, 1.735), (0.010, sy * 0.098, 1.690),
                   (-0.035, sy * 0.090, 1.620), (-0.050, sy * 0.080, 1.575)],
                  [0.024, 0.026, 0.020, 0.010], mat_name, segs=10)
        hose("hair_ponytail",
             [(-0.088, 0, 1.730), (-0.120, 0, 1.675), (-0.118, 0, 1.595),
              (-0.095, 0, 1.535)], 0.032, mat_name)
        block("hair_tie", (-0.088, 0, 1.728), (0.030, 0.040, 0.024), "BLACK", bevel=0.005)
    elif style == "long":
        sweep("hair_cap",
              [(0.010, 0, 1.700), (0.016, 0, 1.755), (0.006, 0, 1.786), (-0.006, 0, 1.802)],
              [(0.100, 0.101), (0.097, 0.098), (0.075, 0.078), (0.026, 0.028)],
              mat_name, segs=22)
        sweep("hair_back_long",
              [(-0.068, 0, 1.735), (-0.092, 0, 1.670), (-0.096, 0, 1.580),
               (-0.082, 0, 1.505)],
              [(0.055, 0.095), (0.058, 0.102), (0.052, 0.098), (0.030, 0.078)],
              mat_name, segs=18)


def build_legs(pants="OLIVE_DARK", boot="BOOT_LEATHER", sole="RUBBER_DARK",
               cuff=None, knee_mat=None, seed=300):
    """Tapered muscular legs with knee pads and detailed leather boots."""
    for side, sy, fx in (("L", 1.0, 0.045), ("R", -1.0, -0.035)):
        fy = sy * 0.118
        hip = V((0.002, sy * 0.102, 0.945))
        kn = V((fx * 0.6, fy, 0.510))
        ank = V((fx, fy, 0.135))
        tag = side.lower()
        sweep("thigh_" + tag,
              [hip, hip.lerp(kn, 0.25), hip.lerp(kn, 0.55), hip.lerp(kn, 0.82), kn],
              [(0.098, 0.096), (0.095, 0.093), (0.087, 0.086), (0.078, 0.078), (0.070, 0.072)],
              pants, segs=18, wear=0.003, seed=seed + (1 if sy > 0 else 2))
        shell("knee_" + tag, kn + V((0.012, 0, 0.005)), 0.076, knee_mat or pants,
              scale=(0.88, 0.95, 1.02), segments=16, rings=8)
        sweep("shin_" + tag,
              [kn, kn.lerp(ank, 0.22), kn.lerp(ank, 0.48), kn.lerp(ank, 0.78), ank],
              [(0.072, 0.074), (0.078, 0.080), (0.068, 0.071), (0.055, 0.058), (0.049, 0.052)],
              pants, segs=18, wear=0.003, seed=seed + (3 if sy > 0 else 4))
        _build_boot(side, fx, fy, boot, sole, cuff or boot, seed)


def _build_boot(side, fx, fy, boot, sole, cuff, seed):
    tag = side.lower()
    # outsole with heel and toe lift
    block("boot_sole_" + tag, (fx + 0.040, fy, 0.020), (0.285, 0.128, 0.040),
          sole, bevel=0.012, wear=0.002, seed=seed)
    block("boot_heel_" + tag, (fx - 0.062, fy, 0.042), (0.085, 0.122, 0.044),
          sole, bevel=0.010)
    for k in range(4):
        block("boot_tread_%s_%d" % (tag, k), (fx - 0.035 + k * 0.055, fy, 0.004),
              (0.026, 0.122, 0.010), "BLACK", bevel=0.002)
    # vamp / foot upper, swept from heel to toe
    sweep("boot_upper_" + tag,
          [(fx - 0.075, fy, 0.072), (fx - 0.015, fy, 0.092), (fx + 0.065, fy, 0.082),
           (fx + 0.145, fy, 0.062)],
          [(0.060, 0.062), (0.068, 0.066), (0.058, 0.062), (0.036, 0.048)],
          boot, segs=16, wear=0.003, seed=seed + 11)
    shell("boot_toe_" + tag, (fx + 0.150, fy, 0.058), 0.050, boot,
          scale=(1.15, 0.94, 0.72), segments=14, rings=7)
    # ankle shaft / cuff
    sweep("boot_cuff_" + tag,
          [(fx - 0.010, fy, 0.080), (fx - 0.004, fy, 0.145), (fx - 0.002, fy, 0.225),
           (fx, fy, 0.290)],
          [(0.068, 0.072), (0.070, 0.072), (0.068, 0.070), (0.072, 0.074)],
          boot, segs=16, wear=0.003, seed=seed + 13)
    block("boot_cuff_top_" + tag, (fx, fy, 0.290), (0.145, 0.150, 0.030),
          cuff, bevel=0.010)
    # laces + eyelets on front of shaft
    for k in range(4):
        z = 0.115 + k * 0.038
        rod("boot_lace_%s_%d" % (tag, k),
            (fx + 0.060, fy - 0.026, z), (fx + 0.060, fy + 0.026, z + 0.012),
            0.005, "WOOL_LIGHT", vertices=6)
        for sy in (-1, 1):
            shell("boot_eyelet_%s_%d_%s" % (tag, k, "P" if sy > 0 else "N"),
                  (fx + 0.062, fy + sy * 0.027, z), 0.006, "STEEL_DARK",
                  segments=6, rings=3)


def build_arms(sleeve="OLIVE_DRAB", glove=None, hand="SKIN_PALE",
               pose=None, shoulder_y=0.212, seed=400):
    """Sculpted upper arms / forearms / hands. Pose dict gives elbow & wrist."""
    pose = pose or {}
    for side, sy in (("L", 1.0), ("R", -1.0)):
        tag = side.lower()
        cfg = pose.get(side, {})
        sh = V((0.002, sy * shoulder_y, 1.412))
        el = V(cfg.get("elbow", (0.000, sy * 0.258, 1.135)))
        wr = V(cfg.get("wrist", (0.032, sy * 0.278, 0.925)))
        sweep("upperarm_" + tag,
              [sh, sh.lerp(el, 0.20), sh.lerp(el, 0.50), sh.lerp(el, 0.80), el],
              [(0.076, 0.076), (0.074, 0.073), (0.068, 0.066), (0.060, 0.058), (0.056, 0.056)],
              sleeve, segs=16, wear=0.003, seed=seed + (1 if sy > 0 else 2))
        shell("shoulder_" + tag, sh + V((0, sy * 0.014, 0.004)), 0.078, sleeve,
              scale=(1.0, 0.92, 1.05), segments=16, rings=8)
        shell("elbow_" + tag, el, 0.058, sleeve, segments=14, rings=7)
        sweep("forearm_" + tag,
              [el, el.lerp(wr, 0.25), el.lerp(wr, 0.55), el.lerp(wr, 0.82), wr],
              [(0.058, 0.058), (0.062, 0.060), (0.053, 0.052), (0.044, 0.043), (0.040, 0.040)],
              sleeve, segs=16, wear=0.003, seed=seed + (3 if sy > 0 else 4))
        _build_hand(side, el, wr, glove or hand, seed)


def _build_hand(side, elbow, wrist, material, seed):
    tag = side.lower()
    d = (wrist - elbow).normalized()
    palm_c = wrist + d * 0.048
    q = d.to_track_quat("Z", "Y")
    sweep("hand_" + tag,
          [wrist, wrist + d * 0.035, wrist + d * 0.082],
          [(0.038, 0.046), (0.032, 0.050), (0.024, 0.046)],
          material, segs=12)
    # four curled fingers + thumb
    side_v = q @ V((0, 1, 0))
    front_v = q @ V((1, 0, 0))
    for k in range(4):
        off = -0.034 + k * 0.023
        p0 = palm_c + d * 0.038 + side_v * off
        p1 = p0 + d * 0.032 - front_v * 0.008
        p2 = p1 + d * 0.018 - front_v * 0.025
        hose("finger_%s_%d" % (tag, k), [tuple(p0), tuple(p1), tuple(p2)],
             0.0085, material, bevel_res=2)
    th0 = palm_c + side_v * (0.048 if side == "L" else -0.048) + front_v * 0.014
    th1 = th0 + d * 0.026 + front_v * 0.020
    hose("thumb_" + tag, [tuple(th0), tuple(th1)], 0.011, material, bevel_res=2)
    return palm_c


# ----------------------------------------------------------------------------
# Clothing / equipment detail helpers
# ----------------------------------------------------------------------------
def belt(z=1.065, material="LEATHER_DARK", buckle="GOLD_BRASS", rx=0.116, ry=0.166):
    band("belt", z, rx, ry, 0.058, material, segs=28, thickness=0.012)
    block("buckle", (rx + 0.012, 0, z), (0.018, 0.068, 0.052), buckle, bevel=0.006)
    block("buckle_pin", (rx + 0.022, 0, z), (0.008, 0.010, 0.034), "STEEL_DARK", bevel=0.002)
    for sy in (-1, 1):
        block("belt_keeper_" + ("L" if sy > 0 else "R"),
              (rx * 0.62, sy * ry * 0.82, z), (0.030, 0.022, 0.064), material, bevel=0.006)


def pouch(name, loc, size=(0.060, 0.095, 0.115), mat="OLIVE_DRAB",
          flap="OLIVE_FIELD", snap="STEEL_LIGHT", rot=(0, 0, 0)):
    block(name, loc, size, mat, bevel=0.012, rot=rot, wear=0.002, seed=hash(name) % 997)
    top = loc[2] + size[2] * 0.38
    block(name + "_flap", (loc[0] + 0.004, loc[1], top),
          (size[0] + 0.010, size[1] + 0.008, size[2] * 0.26), flap, bevel=0.008, rot=rot)
    shell(name + "_snap", (loc[0] + size[0] * 0.55, loc[1], top - size[2] * 0.10),
          0.007, snap, segments=8, rings=4)


def chest_straps(material="LEATHER_DARK", y=0.115, front_x=0.140, back_x=-0.128,
                 z_top=1.445, z_bot=1.075):
    """Two shoulder straps running over shoulders down front and back."""
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        hose("strap_front_" + tag, [
            (0.045, sy * y, z_top), (front_x, sy * y, z_top - 0.045),
            (front_x + 0.008, sy * y * 0.95, 1.300),
            (front_x, sy * y * 0.90, 1.180), (front_x - 0.010, sy * y * 0.88, z_bot),
        ], 0.014, material)
        hose("strap_back_" + tag, [
            (0.045, sy * y, z_top), (back_x * 0.45, sy * y, z_top - 0.025),
            (back_x, sy * y * 0.95, 1.320), (back_x, sy * y * 0.90, z_bot + 0.05),
        ], 0.014, material)


def backpack(body="OLIVE_DRAB", flap="OLIVE_FIELD", accent="KHAKI_TAN",
             width=0.270, height=0.310, depth=0.140, x=-0.205, z=1.290,
             antenna=False, bedroll=False, seed=500):
    block("backpack", (x, 0, z), (depth, width, height), body, bevel=0.035,
          wear=0.004, seed=seed)
    block("backpack_flap", (x - 0.008, 0, z + height * 0.40),
          (depth + 0.012, width + 0.010, height * 0.26), flap, bevel=0.020)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        pouch("backpack_pocket_" + tag, (x - 0.010, sy * (width * 0.55), z - height * 0.22),
              (0.075, 0.065, 0.150), flap, accent)
        block("backpack_buckle_" + tag, (x - depth * 0.54, sy * 0.065, z + height * 0.28),
              (0.018, 0.026, 0.036), "STEEL_LIGHT", bevel=0.004)
    if bedroll:
        cylinder("bedroll", (x + 0.010, 0, z + height * 0.56), 0.055, width + 0.06,
                 accent, axis="Y", vertices=16, bevel=0.010)
        for sy in (-1, 1):
            cylinder("bedroll_strap_" + ("L" if sy > 0 else "R"),
                     (x + 0.010, sy * 0.095, z + height * 0.56), 0.059, 0.022,
                     "LEATHER_DARK", axis="Y", vertices=14, bevel=0.004)
    if antenna:
        rod("radio_antenna", (x - 0.04, 0.100, z + height * 0.45),
            (x - 0.07, 0.115, z + height * 0.45 + 0.330), 0.008, "RUBBER_DARK", vertices=8)
        block("radio_unit", (x - depth * 0.55, -0.080, z + 0.020),
              (0.075, 0.085, 0.100), "STEEL_DARK", bevel=0.012)
    chest_straps("LEATHER_DARK")


def collar_ring(z=1.470, rx=0.082, ry=0.095, height=0.055, material="OLIVE_FIELD",
                tilt=0.0):
    return band("collar", z, rx, ry, height, material, segs=24, thickness=0.010, tilt=tilt)


def scarf(material="RED_SCARF", z=1.485, tails=True):
    """Draped scarf with folded loops and hanging tails."""
    band("scarf_wrap", z, 0.092, 0.104, 0.072, material, segs=26, thickness=0.014)
    band("scarf_fold", z + 0.038, 0.088, 0.100, 0.034, material, segs=26, thickness=0.012)
    if tails:
        sweep("scarf_tail_l",
              [(0.086, 0.060, z - 0.010), (0.130, 0.078, z - 0.095),
               (0.140, 0.088, z - 0.190)],
              [(0.026, 0.040), (0.022, 0.046), (0.014, 0.042)], material, segs=12)
        sweep("scarf_tail_r",
              [(0.086, -0.055, z - 0.010), (0.110, -0.075, z - 0.075),
               (0.100, -0.082, z - 0.155)],
              [(0.024, 0.038), (0.020, 0.042), (0.012, 0.036)], material, segs=12)


def shoulder_pad(side, material="OLIVE_FIELD", rim=None, size=1.0, rivet_mat="STEEL_LIGHT"):
    sy = 1.0 if side == "L" else -1.0
    tag = side.lower()
    shell("shoulder_pad_" + tag, (0.000, sy * 0.225, 1.425), 0.098 * size, material,
          scale=(1.08, 0.78, 0.90), segments=18, rings=9)
    block("shoulder_pad_rim_" + tag, (0.002, sy * 0.255, 1.395),
          (0.160 * size, 0.036, 0.042), rim or material, bevel=0.010)
    for dx in (-0.045, 0.045):
        shell("shoulder_rivet_%s_%s" % (tag, "F" if dx > 0 else "B"),
              (dx, sy * 0.272, 1.432), 0.008, rivet_mat, segments=8, rings=4)


def knee_pad(side, material="OLIVE_DRAB", rim="LEATHER_DARK"):
    sy = 1.0 if side == "L" else -1.0
    tag = side.lower()
    shell("kneepad_" + tag, (0.088, sy * 0.118, 0.512), 0.075, material,
          scale=(0.72, 0.92, 1.05), segments=14, rings=7)
    for k, z in enumerate((0.478, 0.545)):
        pts = []
        for i in range(13):
            a = i * 2.0 * math.pi / 12.0
            pts.append((0.035 + math.cos(a) * 0.076,
                        sy * 0.118 + math.sin(a) * 0.080, z))
        hose("kneepad_strap_%s_%d" % (tag, k), pts, 0.008, rim, bevel_res=2)


def helmet_dome(name="helmet_dome", material="OLIVE_DARK", rim="LEATHER_DARK",
                z=1.745, x=-0.010, radius=0.120, scale_y=1.0, visor=False,
                chinstrap="LEATHER_DARK", insignia=None):
    """Revolved steel helmet with brim, chinstrap and optional visor/insignia."""
    prof = [
        (0.000, z - 0.055), (radius * 0.96, z - 0.055),
        (radius * 1.02, z - 0.040), (radius * 1.00, z - 0.010),
        (radius * 0.97, z + 0.030), (radius * 0.84, z + 0.068),
        (radius * 0.58, z + 0.095), (radius * 0.24, z + 0.108),
        (0.000, z + 0.112),
    ]
    ob = uv_lathe(name, prof, material, segments=28, loc=(x, 0, 0), wear=0.003, seed=611)
    ob.scale = (1.0, scale_y, 1.0)
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    band("helmet_rim", z - 0.050, radius * 1.04, radius * 1.04 * scale_y, 0.028,
         rim, segs=28, thickness=0.008, x_off=x)
    if visor:
        block("helmet_visor", (x + radius * 0.82, 0, z - 0.048),
              (0.095, radius * 1.62 * scale_y, 0.018), rim, bevel=0.006, rot=(0, D(12), 0))
    if chinstrap:
        hose("chinstrap_l", [(x + 0.070, 0.098, z - 0.052), (0.050, 0.076, 1.570),
                             (0.058, 0.000, 1.545)], 0.008, chinstrap)
        hose("chinstrap_r", [(x + 0.070, -0.098, z - 0.052), (0.050, -0.076, 1.570),
                             (0.058, 0.000, 1.545)], 0.008, chinstrap)
    if insignia:
        shell("helmet_insignia", (x + radius * 0.88, 0, z + 0.035), 0.026, insignia,
              scale=(0.45, 1.0, 1.0), segments=10, rings=6)
    return ob


def cap_peaked(material="CHARCOAL", band_mat="LEATHER_DARK", crown_mat=None,
               z=1.770, brim=0.105, badge="GOLD_BRASS"):
    """Fedora / officer peaked cap."""
    band("cap_band", z - 0.030, 0.106, 0.108, 0.068, band_mat, segs=26, thickness=0.006)
    prof = [(0.0, z + 0.000), (0.108, z + 0.000), (0.112, z + 0.032),
            (0.108, z + 0.068), (0.090, z + 0.086), (0.0, z + 0.090)]
    uv_lathe("cap_crown", prof, crown_mat or material, segments=26, wear=0.002, seed=615)
    sweep("cap_brim",
          [(0.085, 0, z - 0.052), (0.145, 0, z - 0.058), (0.085 + brim, 0, z - 0.070)],
          [(0.018, 0.120), (0.013, 0.118), (0.008, 0.098)], material, segs=14)
    if badge:
        shell("cap_badge", (0.114, 0, z + 0.010), 0.024, badge,
              scale=(0.35, 1.15, 0.85), segments=10, rings=6)


def goggles(material="LEATHER_DARK", lens="GLASS_DARK", z=1.710):
    band("goggle_strap", z, 0.098, 0.100, 0.034, material, segs=24, thickness=0.006)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        cylinder("goggle_frame_" + tag, (0.105, sy * 0.042, z), 0.030, 0.032,
                 material, axis="X", vertices=16, bevel=0.006)
        cylinder("goggle_lens_" + tag, (0.122, sy * 0.042, z), 0.023, 0.010,
                 lens, axis="X", vertices=16, bevel=0.003)


def gas_mask(mat="RUBBER_DARK", filter="STEEL_DARK", lens="GLASS_DARK"):
    sweep("face_mask",
          [(0.115, 0, 1.680), (0.126, 0, 1.635), (0.100, 0, 1.585)],
          [(0.066, 0.078), (0.064, 0.074), (0.048, 0.060)], mat, segs=18)
    for sy in (-1, 1):
        tag = "L" if sy > 0 else "R"
        cylinder("face_lens_" + tag, (0.152, sy * 0.042, 1.670), 0.026, 0.014,
                 lens, axis="X", vertices=14, bevel=0.004)
    cylinder("face_filter", (0.148, 0, 1.608), 0.030, 0.055, filter,
             axis="X", vertices=16, bevel=0.006)
    cylinder("face_filter_cap", (0.178, 0, 1.608), 0.026, 0.012, "STEEL_LIGHT",
             axis="X", vertices=14, bevel=0.003)


def coat_skirt(material="OLIVE_DRAB", hem="OLIVE_DARK", z_top=1.100, z_bot=0.680,
               width=0.210, flare=1.20):
    sweep("coat_skirt",
          [(0.000, 0, z_top), (0.000, 0, (z_top + z_bot) * 0.55), (0.000, 0, z_bot)],
          [(0.125, width), (0.135, width * 1.08), (0.145, width * flare)],
          material, segs=24)
    band("coat_hem", z_bot + 0.012, 0.145, width * flare, 0.030, hem,
         segs=24, thickness=0.008)


# ----------------------------------------------------------------------------
# Weapons / props
# ----------------------------------------------------------------------------
def rifle(origin=(-0.15, -0.20, 1.05), direction=(1, 0.20, -0.04),
          body="GUNMETAL", stock="WOOD", mag="STEEL_DARK", scope=True,
          length=0.95, prefix="rifle"):
    g = Along(origin, direction)
    L = length
    g.box(prefix + "_stock", 0.080, 0, -0.020, (0.190, 0.052, 0.095), stock, bevel=0.014)
    g.box(prefix + "_butt", -0.015, 0, -0.025, (0.035, 0.058, 0.125), "RUBBER_DARK", bevel=0.010)
    g.box(prefix + "_receiver", 0.275, 0, 0.000, (0.230, 0.058, 0.075), body, bevel=0.010)
    g.box(prefix + "_handguard", 0.515, 0, -0.006, (0.190, 0.050, 0.058), stock, bevel=0.012)
    g.cyl(prefix + "_barrel", L * 0.75, 0, 0.014, 0.013, L * 0.42, body, vertices=14)
    g.cyl(prefix + "_muzzle", L - 0.010, 0, 0.014, 0.019, 0.055, "STEEL_DARK", vertices=14, bevel=0.004)
    g.box(prefix + "_mag", 0.320, 0, -0.090, (0.055, 0.038, 0.130), mag, bevel=0.008,
          rot=(0, D(-10), 0))
    g.box(prefix + "_trigger_guard", 0.215, 0, -0.050, (0.075, 0.022, 0.022), body, bevel=0.004)
    g.box(prefix + "_front_sight", L - 0.095, 0, 0.046, (0.016, 0.012, 0.048), body, bevel=0.003)
    g.box(prefix + "_rear_sight", 0.390, 0, 0.048, (0.028, 0.026, 0.034), body, bevel=0.003)
    if scope:
        g.cyl(prefix + "_scope_tube", 0.355, 0, 0.090, 0.021, 0.230, "STEEL_DARK", vertices=14)
        g.cyl(prefix + "_scope_bell", 0.470, 0, 0.090, 0.028, 0.045, "BLACK", vertices=14)
        g.box(prefix + "_scope_mount", 0.320, 0, 0.060, (0.032, 0.030, 0.040), body, bevel=0.004)
    return g


def pistol(name="rifle_pistol_r", origin=(0.24, -0.16, 1.05), direction=(1, 0, 0),
           slide="GUNMETAL", grip="LEATHER_DARK"):
    g = Along(origin, direction)
    g.box(name + "_slide", 0.095, 0, 0.008, (0.185, 0.030, 0.040), slide, bevel=0.006)
    g.box(name + "_barrel", 0.195, 0, 0.010, (0.030, 0.022, 0.024), "STEEL_DARK", bevel=0.004)
    g.box(name + "_grip", 0.010, 0, -0.068, (0.045, 0.032, 0.105), grip, bevel=0.010,
          rot=(0, D(-14), 0))
    g.box(name + "_trigger", 0.065, 0, -0.025, (0.036, 0.014, 0.014), "STEEL_DARK", bevel=0.003)
    g.box(name + "_sight", 0.185, 0, 0.035, (0.012, 0.012, 0.010), "STEEL_LIGHT", bevel=0.002)
    return g


def wrench(name="wrench", origin=(0.28, 0.20, 0.95), direction=(0.4, 0.1, 0.9)):
    g = Along(origin, direction)
    g.cyl(name + "_shaft", 0.150, 0, 0, 0.013, 0.300, "STEEL", vertices=12)
    g.box(name + "_head", 0.310, 0, 0, (0.065, 0.095, 0.036), "STEEL_LIGHT", bevel=0.008)
    g.box(name + "_jaw_a", 0.350, 0, 0.034, (0.055, 0.026, 0.026), "STEEL_LIGHT", bevel=0.004)
    g.box(name + "_jaw_b", 0.350, 0, -0.034, (0.055, 0.026, 0.026), "STEEL_LIGHT", bevel=0.004)
    return g


OUT_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p1_3d"))


def finish_one(asset_id, build_fn, do_rig=True):
    """Build one asset, write .blend/.glb/preview/top, then smooth-rig it."""
    rc.reset_scene()
    build_fn()
    rc.finish_asset(asset_id, out_root=OUT_ROOT)
    if do_rig:
        import p0_rig_smooth
        p0_rig_smooth.rig_asset_smooth(asset_id, root=OUT_ROOT)

