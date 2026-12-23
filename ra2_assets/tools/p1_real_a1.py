"""Realistic P1 Allied/Soviet building batch A1 (GAOREP, GAPOWR, GAREFN, GAROBO).

Style anchor: tools/p1_bld_gapill.py + tools/realistic_common.py.
Run:
  "D:/Blender/blender.exe" --background --python D:/Code/RedAlert/ra2_assets/tools/p1_real_a1.py
Optional: append -- --only gaorep to build a single asset.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realistic_common as rc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
r = math.radians
PI = math.pi


def mats(seed=1000):
    """Weathered material dictionary following the GAPILL style anchor."""
    return {
        "CONC": rc.make_material("CONCRETE", wear=0.65, seed=seed + 1),
        "CONC_L": rc.make_material("CONCRETE_LIGHT", wear=0.60, seed=seed + 2),
        "CONC_D": rc.make_material("CONCRETE_DARK", wear=0.72, seed=seed + 3),
        "GRIME": rc.make_material("GRIME", wear=0.70, seed=seed + 4),
        "IVORY": rc.make_material("IVORY", wear=0.48, seed=seed + 5),
        "IVORY_L": rc.make_material("IVORY_LIGHT", wear=0.42, seed=seed + 6),
        "IVORY_D": rc.make_material("IVORY_DARK", wear=0.58, seed=seed + 7),
        "WHITE": rc.make_material("WHITE", wear=0.45, seed=seed + 8),
        "RED": rc.make_material("CRIMSON", wear=0.45, seed=seed + 9),
        "RED_L": rc.make_material("CRIMSON_LIGHT", wear=0.40, seed=seed + 10),
        "RED_D": rc.make_material("CRIMSON_DARK", wear=0.55, seed=seed + 11),
        "BLUE": rc.make_material("ALLIED_BLUE", wear=0.45, seed=seed + 12),
        "BLUE_L": rc.make_material("ALLIED_BLUE_LIGHT", wear=0.40, seed=seed + 13),
        "BLUE_D": rc.make_material("ALLIED_BLUE_DARK", wear=0.52, seed=seed + 14),
        "OLIVE": rc.make_material("OLIVE", wear=0.62, seed=seed + 15),
        "OLIVE_D": rc.make_material("OLIVE_DARK", wear=0.68, seed=seed + 16),
        "KHAKI": rc.make_material("KHAKI", wear=0.60, seed=seed + 17),
        "WOOD": rc.make_material("WOOD", wear=0.58, seed=seed + 18),
        "STEEL": rc.make_material("STEEL", wear=0.50, seed=seed + 19, rust=0.18),
        "STEEL_L": rc.make_material("STEEL_LIGHT", wear=0.45, seed=seed + 20, rust=0.12),
        "STEEL_D": rc.make_material("STEEL_DARK", wear=0.55, seed=seed + 21, rust=0.25),
        "GUN": rc.make_material("GUNMETAL", wear=0.45, seed=seed + 22, rust=0.12),
        "RUST": rc.make_material("RUST", wear=0.72, seed=seed + 23),
        "BLACK": rc.make_material("BLACK", wear=0.30, seed=seed + 24),
        "GLASS": rc.make_material("GLASS", wear=0.18, seed=seed + 25),
        "CYAN": rc.make_material("CYAN", wear=0.10, seed=seed + 26),
        "CYAN_L": rc.make_material("CYAN_LIGHT", wear=0.08, seed=seed + 27),
        "ORANGE": rc.make_material("ORANGE", wear=0.12, seed=seed + 28),
        "HAZ": rc.make_material("HAZARD", wear=0.50, seed=seed + 29),
        "GOLD": rc.make_material("GOLD", wear=0.35, seed=seed + 30),
    }


def loft(name, rings, mat, cap=True, smooth=False):
    """Same as rc.loft but activates the object before applying triangulation."""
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
    rc.pc.activate(ob)
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    ob.data.materials.append(rc.make_material(mat) if isinstance(mat, str) else mat)
    return ob


def bolt_batch(name, positions, radius=0.035, height=0.025, mat="STEEL_DARK", sides=8):
    """Many chamfered bolt heads in a single mesh object (fast, high detail)."""
    verts, faces = [], []
    for p in positions:
        x, y, z = p
        base = len(verts)
        for rr, zz in ((radius, 0.0), (radius, height * 0.68), (radius * 0.70, height)):
            for i in range(sides):
                a = i * 2.0 * PI / sides
                verts.append((x + math.cos(a) * rr, y + math.sin(a) * rr, z + zz))
        for k in range(2):
            for i in range(sides):
                a = base + k * sides + i
                b = base + k * sides + (i + 1) % sides
                c = base + (k + 1) * sides + (i + 1) % sides
                d = base + (k + 1) * sides + i
                faces.append((a, b, c, d))
        faces.append(tuple(range(base + 2 * sides, base + 3 * sides)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(rc.make_material(mat) if isinstance(mat, str) else mat)
    return ob


def ring_bolts(name, center, rad, z, count, mat="STEEL_DARK", size=0.032, phase=0.0):
    cx, cy = center
    pts = [(cx + math.cos(phase + i * 2 * PI / count) * rad,
            cy + math.sin(phase + i * 2 * PI / count) * rad, z) for i in range(count)]
    return bolt_batch(name, pts, size, size * 0.75, mat)


def face_bolts(name, p0, p1, z, count, mat="STEEL_DARK", size=0.03):
    a, b = Vector(p0), Vector(p1)
    pts = [tuple(a.lerp(b, (i + 0.5) / count)) + (z,) for i in range(count)]
    return bolt_batch(name, pts, size, size * 0.75, mat)


def chamfer_pad(name, sx, sy, h, mat, bevel=0.10, loc=(0, 0, 0), seed=1):
    """Beveled concrete foundation slab with deterministic surface wear."""
    ob = rc.add_box(name, (loc[0], loc[1], loc[2] + h * 0.5), (sx, sy, h), mat, bevel=bevel, segments=2)
    rc.weathering_noise(ob, amount=0.008, seed=seed)
    return ob


def rocky_oct_pad(name, radius, h, mat, seed=11, segs=16, jitter=0.14, loc=(0, 0, 0)):
    """Irregular faceted rocky/earth pad matching RA2 isometric base silhouettes."""
    import random
    rng = random.Random(seed)
    base_r = [radius * (1.0 + rng.uniform(-jitter, jitter)) for _ in range(segs)]
    ring0 = [(loc[0] + math.cos(i * 2 * PI / segs) * base_r[i] * 1.12,
              loc[1] + math.sin(i * 2 * PI / segs) * base_r[i] * 1.12,
              loc[2]) for i in range(segs)]
    ring1 = [(loc[0] + math.cos(i * 2 * PI / segs) * base_r[i],
              loc[1] + math.sin(i * 2 * PI / segs) * base_r[i],
              loc[2] + h * 0.55) for i in range(segs)]
    ring2 = [(loc[0] + math.cos(i * 2 * PI / segs) * base_r[i] * 0.94,
              loc[1] + math.sin(i * 2 * PI / segs) * base_r[i] * 0.94,
              loc[2] + h) for i in range(segs)]
    ob = loft(name, [ring0, ring1, ring2], mat, cap=True, smooth=False)
    rc.weathering_noise(ob, amount=0.012, seed=seed + 3)
    return ob


def arc_buttress(name, center, r_in, r_out, z0, z1, a0, a1, mat, segs=10, top_taper=0.08):
    """Curved armor rib sweeping along a circular arc (lofted solid)."""
    cx, cy = center
    rings = []
    for k in range(segs + 1):
        t = k / segs
        a = a0 + (a1 - a0) * t
        roof = z0 + (z1 - z0) * math.sin(PI * t) ** 0.7
        taper = 1.0 - top_taper * (1.0 - math.sin(PI * t))
        ca, sa = math.cos(a), math.sin(a)
        rings.append([
            (cx + ca * r_in, cy + sa * r_in, z0),
            (cx + ca * r_out, cy + sa * r_out, z0),
            (cx + ca * (r_out * taper), cy + sa * (r_out * taper), roof),
            (cx + ca * (r_in * taper), cy + sa * (r_in * taper), roof),
        ])
    return loft(name, rings, mat, cap=True, smooth=False)


def barrel_vault(name, length, radius, zbase, mat, segs=18, thickness=0.20,
                 a0=0.0, a1=PI, axis="X", center=(0, 0, 0), steps=6):
    """Thick arched vault shell lofted along an axis."""
    prof = []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * k / segs
        prof.append((math.cos(a) * radius, zbase + math.sin(a) * radius))
    for k in range(segs, -1, -1):
        a = a0 + (a1 - a0) * k / segs
        prof.append((math.cos(a) * (radius - thickness), zbase + math.sin(a) * (radius - thickness)))
    rings = []
    for j in range(steps + 1):
        u = -length * 0.5 + length * j / steps
        if axis == "X":
            rings.append([(center[0] + u, center[1] + y, center[2] + z) for y, z in prof])
        else:
            rings.append([(center[0] + y, center[1] + u, center[2] + z) for y, z in prof])
    return loft(name, rings, mat, cap=True, smooth=False)


def dish(name, center, radius, depth, mat, rot=(0, 0, 0), segs=40, rings=10, thick=0.12):
    """Parabolic communications dish revolved around its local Z axis."""
    prof = []
    for k in range(rings + 1):
        t = k / rings
        rad = radius * t
        z = depth * t * t
        prof.append((rad, z))
    for k in range(rings, -1, -1):
        t = k / rings
        rad = radius * t
        z = depth * t * t - thick
        prof.append((rad, z))
    return rc.lathe(name, prof, mat, segments=segs, loc=center, rot=rot, smooth=True, cap=True)


def hazard_strip(name, p0, p1, width, segments=12, mat_a="HAZARD", mat_b="BLACK"):
    a, b = Vector(p0), Vector(p1)
    d = b - a
    ang = math.atan2(d.y, d.x)
    length = d.length
    for i in range(segments):
        t = (i + 0.5) / segments
        c = a.lerp(b, t)
        rc.add_box("%s_%02d" % (name, i), tuple(c),
                   (length / segments * 0.96, width, 0.025),
                   mat_a if i % 2 == 0 else mat_b, bevel=0.004, rot=(0, 0, ang))


def vent_louver(name, loc, size, mat="STEEL_DARK", slats=6, rot=(0, 0, 0)):
    return rc.grille(name, loc, size, mat, slats=slats, rot=rot)


def stack_rings(name, center, profile, mat, segs=32):
    return rc.lathe(name, profile, mat, segments=segs, loc=center)


def panel_box(name, loc, size, mat, seam_mat="STEEL_DARK", bevel=0.025, rot=(0, 0, 0), bolts=0):
    ob = rc.add_box(name, loc, size, mat, bevel=bevel, rot=rot)
    x, y, z = loc
    sx, sy, sz = size
    # perimeter seam frame on +X face
    rc.add_box(name + "_seamT", (x + sx * 0.5 + 0.005, y, z + sz * 0.44),
               (0.02, sy * 0.92, 0.025), seam_mat, bevel=0.003, rot=rot)
    rc.add_box(name + "_seamB", (x + sx * 0.5 + 0.005, y, z - sz * 0.44),
               (0.02, sy * 0.92, 0.025), seam_mat, bevel=0.003, rot=rot)
    if bolts:
        pts = [(x + sx * 0.5 + 0.012, y + sy * (k / max(1, bolts - 1) - 0.5) * 0.8,
                z + sz * 0.44) for k in range(bolts)]
        bolt_batch(name + "_bolts", pts, 0.022, 0.014, seam_mat)
    return ob


# ============================================================================
# GAOREP — Allied Ore Processor (3x3)
# ============================================================================
def build_gaorep():
    rc.reset_scene()
    M = mats(1100)
    C, CL, CD = M["CONC"], M["CONC_L"], M["CONC_D"]
    IV, IVL, IVD = M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST = M["STEEL_D"], M["STEEL_L"], M["STEEL"]
    GUN, BLK, HAZ, ORG = M["GUN"], M["BLACK"], M["HAZ"], M["ORANGE"]

    # rocky pad + circular stepped concrete plinth
    rocky_oct_pad("pad", 6.5, 0.30, CD, seed=101, segs=20, jitter=0.10)
    plinth = rc.lathe("plinth", [
        (0.0, 0.0), (5.55, 0.0), (5.72, 0.08), (5.72, 0.26), (5.60, 0.34),
        (5.35, 0.36), (5.22, 0.50), (4.90, 0.54), (4.72, 0.64),
        (3.95, 0.64), (3.80, 0.80), (3.15, 0.84), (0.0, 0.84),
    ], C, segments=48)
    rc.weathering_noise(plinth, amount=0.007, seed=110)
    rc.add_torus("plinth_red_trim", (0, 0, 0.30), 5.68, 0.055, RD, major_segments=48, minor_segments=8)
    rc.add_torus("plinth_steel_ring", (0, 0, 0.60), 4.78, 0.06, SD, major_segments=48, minor_segments=8)
    ring_bolts("plinth_bolts", (0, 0), 5.42, 0.34, 40, SD, 0.045)
    ring_bolts("deck_bolts", (0, 0), 3.98, 0.65, 28, SL, 0.036)

    # concentric white conveyor rings
    rc.lathe("conveyor_ring_outer", [
        (3.35, 0.82), (3.55, 0.82), (3.60, 0.94), (3.52, 1.12),
        (3.24, 1.12), (3.18, 0.96), (3.35, 0.82),
    ], IVL, segments=48)
    rc.add_torus("conveyor_lip", (0, 0, 1.10), 3.55, 0.04, SD, major_segments=48, minor_segments=8)
    for i in range(16):
        a = i * 2 * PI / 16
        rc.add_box("ring_cleat_%02d" % i, (math.cos(a) * 3.38, math.sin(a) * 3.38, 1.15),
                   (0.30, 0.16, 0.08), SD, bevel=0.01, rot=(0, 0, a))

    # 4 crimson arched armor claws sweeping from the outer rim toward the silo
    for i in range(4):
        a = i * PI / 2.0
        ca, sa = math.cos(a), math.sin(a)
        tag = "claw_%d" % i
        arc_buttress(tag, (0, 0), 2.85, 5.30, 0.34, 3.55, a - 0.36, a + 0.36, RD, segs=12)
        arc_buttress(tag + "_inner", (0, 0), 3.00, 5.05, 0.40, 3.35, a - 0.30, a + 0.30, RDD, segs=10)
        # white spine edging and transverse ribs
        for k in range(5):
            t = (k - 2) / 2.0
            aa = a + t * 0.28
            rr = 4.15
            zz = 0.50 + (3.25 - 0.50) * math.cos(t * PI * 0.45)
            rc.add_box("%s_rib_%d" % (tag, k), (math.cos(aa) * rr, math.sin(aa) * rr, zz),
                       (1.95, 0.14, 0.18), RDL, bevel=0.025, rot=(0, 0, aa))
        for s in (-1, 1):
            aa = a + s * 0.34
            rc.pipe(tag + "_pipe_%s" % ("P" if s > 0 else "N"), [
                (math.cos(aa) * 5.20, math.sin(aa) * 5.20, 0.40),
                (math.cos(aa) * 4.60, math.sin(aa) * 4.60, 1.35),
                (math.cos(aa) * 3.70, math.sin(aa) * 3.70, 2.45),
                (math.cos(aa) * 2.95, math.sin(aa) * 2.95, 3.10),
            ], 0.055, SL)
        # bolted anchor foot
        rc.add_box(tag + "_foot", (ca * 5.15, sa * 5.15, 0.55), (0.95, 1.25, 0.42),
                   SD, bevel=0.04, rot=(0, 0, a))
        bolt_batch(tag + "_foot_bolts", [
            (ca * 5.15 + math.cos(a) * dx - sa * dy, sa * 5.15 + math.sin(a) * dx + ca * dy, 0.76)
            for dx in (-0.30, 0.30) for dy in (-0.44, 0.0, 0.44)
        ], 0.038, 0.025, SL)

    # central conical processing silo (lathed stepped concrete/steel)
    silo = rc.lathe("silo", [
        (0.0, 0.82), (2.78, 0.82), (2.82, 1.02), (2.68, 1.12),
        (2.55, 1.65), (2.48, 2.40), (2.35, 2.62), (2.28, 3.22),
        (2.20, 3.50), (1.82, 3.95), (1.60, 4.25), (1.45, 4.42),
        (0.0, 4.42),
    ], IV, segments=48)
    rc.weathering_noise(silo, amount=0.008, seed=130)
    rc.add_torus("silo_band_low", (0, 0, 1.60), 2.56, 0.055, IVD, major_segments=48, minor_segments=8)
    rc.add_torus("silo_band_mid", (0, 0, 2.55), 2.38, 0.045, SD, major_segments=48, minor_segments=8)
    # glowing yellow/orange furnace ring around the silo
    rc.add_cyl("furnace_ring", (0, 0, 3.42), 2.25, 0.42, ORG, vertices=48, bevel=0.012)
    for i in range(24):
        a = i * 2 * PI / 24
        rc.add_box("furnace_bar_%02d" % i, (math.cos(a) * 2.27, math.sin(a) * 2.27, 3.42),
                   (0.08, 0.22, 0.44), RDD if i % 2 == 0 else SD, bevel=0.008, rot=(0, 0, a))
    rc.add_torus("furnace_top", (0, 0, 3.64), 2.24, 0.055, HAZ, major_segments=48, minor_segments=8)
    rc.add_torus("furnace_bot", (0, 0, 3.20), 2.25, 0.055, SD, major_segments=48, minor_segments=8)
    ring_bolts("furnace_bolts", (0, 0), 2.30, 3.72, 32, SL, 0.032)

    # vertical armor ribs on conical section
    for i in range(12):
        a = i * 2 * PI / 12 + r(15)
        rc.add_box("silo_rib_%02d" % i, (math.cos(a) * 2.42, math.sin(a) * 2.42, 2.00),
                   (0.12, 0.18, 1.35), IVD, bevel=0.02, rot=(0, 0, a))
        rc.add_box("silo_rib_cap_%02d" % i, (math.cos(a) * 2.36, math.sin(a) * 2.36, 2.70),
                   (0.16, 0.24, 0.08), SD, bevel=0.01, rot=(0, 0, a))

    # upper fluted exhaust stack with open dark bore
    stack = rc.lathe("stack", [
        (0.0, 4.38), (1.70, 4.38), (1.62, 4.60), (1.18, 4.78),
        (0.98, 5.00), (0.92, 5.60), (0.90, 6.45), (0.96, 6.95),
        (1.02, 7.10), (0.96, 7.24), (0.74, 7.24), (0.72, 6.20), (0.0, 6.20),
    ], IVL, segments=40)
    rc.weathering_noise(stack, amount=0.006, seed=140)
    rc.add_cyl("stack_bore", (0, 0, 6.95), 0.72, 0.62, BLK, vertices=32, bevel=0.005)
    rc.add_torus("stack_rim", (0, 0, 7.22), 0.90, 0.075, SD, major_segments=40, minor_segments=10)
    rc.add_cyl("stack_red_collar", (0, 0, 4.66), 1.28, 0.16, RD, vertices=40, bevel=0.015)
    for i in range(16):
        a = i * 2 * PI / 16
        rc.add_box("stack_flute_%02d" % i, (math.cos(a) * 0.93, math.sin(a) * 0.93, 6.25),
                   (0.06, 0.11, 1.65), IVD, bevel=0.012, rot=(0, 0, a))
    ring_bolts("stack_rim_bolts", (0, 0), 0.88, 7.29, 20, SL, 0.028)

    # service fittings: ladder, conduit pipes, side vents, hazard steps
    rc.ladder("tower_ladder", (2.55, 0.0, 0.85), 3.55, 0.50, SD, rungs=12)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.pipe("ore_pipe_%s" % tag, [
            (4.90, sy * 1.45, 0.55), (4.35, sy * 1.70, 0.90),
            (3.60, sy * 1.90, 1.45), (2.85, sy * 1.65, 2.25),
        ], 0.085, SD)
        vent_louver("cooling_vent_%s" % tag, (2.55, sy * 1.15, 1.32),
                    (0.24, 0.72, 0.42), SD, slats=6)
        rc.add_box("junction_%s" % tag, (4.35, sy * 2.55, 0.72), (0.60, 0.45, 0.42),
                   GUN, bevel=0.03)
        rc.add_sphere("junction_lamp_%s" % tag, (4.66, sy * 2.55, 0.74), 0.09,
                      M["CYAN"], segments=10, rings=6)
    hazard_strip("front_hazard", (5.35, -1.25, 0.33), (5.35, 1.25, 0.33), 0.24, segments=10)

    rc.finish_asset("gaorep", out_root=OUT_ROOT)


# ============================================================================
# GAPOWR — Allied Power Plant (2x2)
# ============================================================================
def build_gapowr():
    rc.reset_scene()
    M = mats(1200)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["GUN"], M["BLACK"]
    ORG, HAZ, CY = M["ORANGE"], M["HAZ"], M["CYAN"]

    rocky_oct_pad("pad", 4.5, 0.26, CD, seed=201, segs=16, jitter=0.09)
    rc.lathe("base_deck", [
        (0.0, 0.0), (3.62, 0.0), (3.78, 0.10), (3.78, 0.30),
        (3.60, 0.40), (3.35, 0.42), (3.20, 0.50), (0.0, 0.50),
    ], C, segments=40)
    rc.add_torus("base_red_ring", (0, 0, 0.28), 3.74, 0.07, RD, major_segments=40, minor_segments=8)
    ring_bolts("deck_bolts", (0, 0), 3.50, 0.41, 32, SD, 0.04)

    # Three cooling towers on triangular layout
    tower_specs = [
        (-1.65, -1.45, 7.2, 0.72),
        (1.65, -1.45, 7.2, 0.72),
        (0.0, 1.70, 8.5, 0.80),
    ]
    for idx, (tx, ty, ht, rr) in enumerate(tower_specs):
        tag = "tower_%d" % idx
        # flared ivory base
        base = rc.lathe(tag + "_base", [
            (0.0, 0.48), (rr * 1.58, 0.48), (rr * 1.66, 0.58),
            (rr * 1.56, 0.82), (rr * 1.32, 1.20), (rr * 1.18, 1.52),
            (rr * 1.10, 1.85), (0.0, 1.85),
        ], IVL, segments=32, loc=(tx, ty, 0))
        rc.weathering_noise(base, amount=0.007, seed=210 + idx)
        rc.add_torus(tag + "_red_trim", (tx, ty, 0.60), rr * 1.63, 0.05, RD,
                     major_segments=32, minor_segments=8)
        ring_bolts(tag + "_base_bolts", (tx, ty), rr * 1.44, 0.82, 16, SD, 0.032)
        # dark steel shaft + white upper shroud
        rc.lathe(tag + "_shaft", [
            (0.0, 1.80), (rr, 1.80), (rr, ht - 1.55), (rr * 1.08, ht - 1.42),
            (rr * 1.10, ht - 0.48), (rr * 1.18, ht - 0.30), (rr * 1.12, ht),
            (rr * 0.86, ht), (rr * 0.82, ht - 0.90), (0.0, ht - 0.90),
        ], IV if idx == 2 else GUN, segments=32, loc=(tx, ty, 0))
        # crimson armor panel facing outward
        ang = math.atan2(ty, tx)
        px, py = tx + math.cos(ang) * rr * 1.05, ty + math.sin(ang) * rr * 1.05
        rc.add_box(tag + "_red_panel", (px, py, 2.95), (0.16, rr * 1.55, 2.05),
                   RD, bevel=0.03, rot=(0, 0, ang))
        rc.add_box(tag + "_red_rib", (px + math.cos(ang) * 0.09, py + math.sin(ang) * 0.09, 2.95),
                   (0.06, 0.12, 2.10), RDL, bevel=0.01, rot=(0, 0, ang))
        # glowing vertical slit in the shroud
        rc.add_box(tag + "_glow", (tx + math.cos(ang) * rr * 1.11, ty + math.sin(ang) * rr * 1.11,
                                   ht - 0.92), (0.08, 0.20, 0.95), ORG, bevel=0.008, rot=(0, 0, ang))
        rc.add_torus(tag + "_cap_ring", (tx, ty, ht - 0.34), rr * 1.14, 0.05, SD,
                     major_segments=32, minor_segments=8)
        ring_bolts(tag + "_cap_bolts", (tx, ty), rr * 1.14, ht - 0.28, 14, SL, 0.028)
        # vertical stiffeners
        for k in range(8):
            a = k * 2 * PI / 8
            rc.add_box("%s_stiff_%d" % (tag, k),
                       (tx + math.cos(a) * rr * 1.08, ty + math.sin(a) * rr * 1.08, ht - 0.95),
                       (0.05, 0.08, 1.10), IVD, bevel=0.008, rot=(0, 0, a))

    # central reactor core with stacked heat-sink discs
    core = rc.lathe("core_stack", [
        (0.0, 0.48), (1.32, 0.48), (1.38, 0.72), (1.15, 0.86),
        (0.92, 1.00), (1.08, 1.18), (0.88, 1.32), (1.04, 1.50),
        (0.84, 1.66), (1.00, 1.84), (0.82, 2.02), (0.96, 2.22),
        (0.78, 2.40), (0.92, 2.60), (0.72, 2.80), (0.86, 3.00),
        (0.70, 3.20), (0.82, 3.42), (0.66, 3.62), (0.0, 3.62),
    ], SD, segments=36)
    rc.weathering_noise(core, amount=0.005, seed=230)
    ring_bolts("core_bolts", (0, 0), 0.98, 3.05, 20, SL, 0.03)
    # glowing amber reaction bowl at top
    bowl = rc.lathe("reactor_bowl", [
        (0.0, 3.55), (1.30, 3.55), (1.46, 3.72), (1.56, 4.05),
        (1.60, 4.42), (1.52, 4.50), (1.42, 4.30), (1.24, 4.00),
        (0.92, 3.82), (0.0, 3.78),
    ], GUN, segments=40)
    rc.add_cyl("reactor_glow", (0, 0, 4.18), 1.34, 0.30, ORG, vertices=40, bevel=0.02)
    rc.add_torus("reactor_lip", (0, 0, 4.46), 1.54, 0.075, HAZ, major_segments=40, minor_segments=10)
    ring_bolts("reactor_bolts", (0, 0), 1.48, 4.52, 28, SD, 0.032)

    # cross-connecting pipes and front switchgear
    for ang in (r(30), r(150), r(270)):
        rc.pipe("link_pipe_%03d" % int(math.degrees(ang)), [
            (math.cos(ang) * 1.10, math.sin(ang) * 1.10, 1.60),
            (math.cos(ang) * 1.55, math.sin(ang) * 1.55, 1.25),
            (math.cos(ang) * 2.25, math.sin(ang) * 2.25, 1.05),
        ], 0.085, SL)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_box("switchgear_%s" % tag, (2.25, sy * 0.62, 0.82), (0.55, 0.48, 0.64),
                   RDD, bevel=0.03)
        vent_louver("switch_vent_%s" % tag, (2.54, sy * 0.62, 0.84),
                    (0.08, 0.36, 0.42), SD, slats=5)
    rc.ladder("core_ladder", (0.0, -1.42, 0.50), 3.10, 0.42, SD, rungs=10)
    hazard_strip("front_hazard", (3.30, -1.10, 0.42), (3.30, 1.10, 0.42), 0.22, segments=9)

    rc.finish_asset("gapowr", out_root=OUT_ROOT)


# ============================================================================
# GAREFN — Allied Ore Refinery (4x3)
# ============================================================================
def build_garefn():
    rc.reset_scene()
    M = mats(1300)
    C, CL, CD = M["CONC"], M["CONC_L"], M["CONC_D"]
    IV, IVL, IVD = M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, ST, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["STEEL"], M["GUN"], M["BLACK"]
    HAZ, ORG, GOLD = M["HAZ"], M["ORANGE"], M["GOLD"]

    # rectangular slab with rocky fringe
    rocky_oct_pad("pad_rock", 8.3, 0.24, CD, seed=301, segs=20, jitter=0.06)
    chamfer_pad("slab", 14.2, 11.2, 0.48, C, bevel=0.12, loc=(0, 0, 0.08), seed=302)
    rc.add_box("slab_rim_F", (7.02, 0, 0.32), (0.16, 11.1, 0.14), RD, bevel=0.015)
    rc.add_box("slab_rim_R", (0, -5.52, 0.32), (14.1, 0.16, 0.14), SD, bevel=0.015)
    hazard_strip("front_hazard", (6.80, -4.70, 0.57), (6.80, 4.70, 0.57), 0.30, segments=22)

    # two tall lathed smokestacks on round white plinths
    stacks = [(-3.90, 2.55, 6.60, 0.82), (-0.40, 3.10, 7.40, 0.88)]
    for idx, (sx, sy, ht, rr) in enumerate(stacks):
        tag = "smoke_%d" % idx
        rc.lathe(tag + "_plinth", [
            (0.0, 0.55), (rr * 1.85, 0.55), (rr * 1.92, 0.68),
            (rr * 1.72, 0.96), (rr * 1.30, 1.25), (rr * 1.04, 1.45), (0.0, 1.45),
        ], IVL, segments=36, loc=(sx, sy, 0))
        rc.add_torus(tag + "_red_ring", (sx, sy, 1.26), rr * 1.34, 0.055, RD,
                     major_segments=36, minor_segments=8)
        ring_bolts(tag + "_plinth_bolts", (sx, sy), rr * 1.70, 0.98, 18, SD, 0.035)
        sh = rc.lathe(tag + "_stack", [
            (0.0, 1.40), (rr, 1.40), (rr * 0.94, ht - 0.90),
            (rr * 1.06, ht - 0.70), (rr * 1.10, ht - 0.30),
            (rr * 1.18, ht - 0.12), (rr * 1.14, ht), (rr * 0.82, ht),
            (rr * 0.78, ht - 1.20), (0.0, ht - 1.20),
        ], SL, segments=36, loc=(sx, sy, 0))
        rc.weathering_noise(sh, amount=0.007, seed=310 + idx)
        rc.add_cyl(tag + "_bore", (sx, sy, ht - 0.22), rr * 0.80, 0.72, BLK, vertices=28)
        rc.add_torus(tag + "_rim", (sx, sy, ht - 0.02), rr * 1.12, 0.06, SL,
                     major_segments=36, minor_segments=8)
        for k in range(12):
            a = k * 2 * PI / 12
            rc.add_box("%s_flute_%02d" % (tag, k),
                       (sx + math.cos(a) * rr * 1.02, sy + math.sin(a) * rr * 1.02, ht - 0.55),
                       (0.07, 0.11, 0.86), IVD, bevel=0.01, rot=(0, 0, a))

    # central arched processing hall (barrel vault along X)
    barrel_vault("hall_vault", 8.0, 2.60, 0.56, IVL, segs=20, thickness=0.28,
                 axis="X", center=(0.6, -0.55, 0), steps=8)
    rc.add_box("hall_base_L", (0.6, -3.10, 1.05), (8.2, 0.55, 1.00), CD, bevel=0.04)
    rc.add_box("hall_base_R", (0.6, 2.00, 1.05), (8.2, 0.55, 1.00), CD, bevel=0.04)
    # transverse steel rib arches across the vault
    for k in range(7):
        ux = -3.2 + k * 1.27
        segs = 14
        pts = [(ux, -0.55 + math.cos(PI * j / segs) * 2.62,
                0.56 + math.sin(PI * j / segs) * 2.62) for j in range(segs + 1)]
        rc.pipe("vault_rib_%d" % k, pts, 0.065, SD, bevel_res=3)
        for j in (2, 6, 10):
            px, py, pz = pts[j]
            bolt_batch("vault_bolt_%d_%d" % (k, j), [(px + 0.07, py, pz)], 0.032, 0.022, SL)
    # longitudinal seams on the vault
    for j in (3, 6, 9, 12):
        a = PI * j / 14
        rc.rod("vault_seam_%02d" % j,
               (-3.40, -0.55 + math.cos(a) * 2.63, 0.56 + math.sin(a) * 2.63),
               (4.60, -0.55 + math.cos(a) * 2.63, 0.56 + math.sin(a) * 2.63),
               0.025, IVD, vertices=6)

    # crimson overhead gantry / ore bridge with bolted circular plates
    rc.add_box("gantry_beam", (0.55, 0.35, 3.55), (7.6, 0.72, 0.55), RD, bevel=0.05)
    rc.add_box("gantry_beam_top", (0.55, 0.35, 3.88), (7.7, 0.80, 0.10), RDL, bevel=0.015)
    for k in range(4):
        gx = -2.70 + k * 2.10
        rc.add_cyl("gantry_plate_%d" % k, (gx, 0.74, 3.55), 0.30, 0.10, GUN,
                   axis="Y", vertices=16, bevel=0.012)
        rc.add_cyl("gantry_cap_%d" % k, (gx, 0.81, 3.55), 0.20, 0.05, SL,
                   axis="Y", vertices=16, bevel=0.008)
        ring_bolts("gantry_bolt_%d" % k, (gx, 0.82), 0.0, 0.0, 1, SD) if False else None
        bolt_batch("gantry_plate_bolts_%d" % k,
                   [(gx + math.cos(i * PI / 4) * 0.24, 0.82, 3.55 + math.sin(i * PI / 4) * 0.24)
                    for i in range(8)], 0.028, 0.018, SD)
    for sx in (-3.15, 4.25):
        rc.add_box("gantry_leg_%s" % ("N" if sx < 0 else "P"), (sx, 0.35, 2.00),
                   (0.52, 0.62, 3.10), RD, bevel=0.04)
        rc.add_box("gantry_foot_%s" % ("N" if sx < 0 else "P"), (sx, 0.35, 0.72),
                   (0.90, 0.90, 0.34), RDD, bevel=0.03)

    # front-right ore hopper with gold ore chunks and conveyor slats
    hopper = loft("ore_hopper", [
        [(2.6, 1.55, 0.58), (6.2, 1.55, 0.58), (6.2, 4.35, 0.58), (2.6, 4.35, 0.58)],
        [(2.9, 1.80, 1.72), (5.9, 1.80, 1.72), (5.9, 4.10, 1.72), (2.9, 4.10, 1.72)],
    ], SD, cap=True, smooth=False)
    rc.add_box("ore_bed", (4.4, 2.95, 1.42), (2.85, 2.10, 0.22), GOLD, bevel=0.02)
    import random
    rng = random.Random(333)
    for i in range(34):
        ox = rng.uniform(3.15, 5.65)
        oy = rng.uniform(2.00, 3.90)
        oz = rng.uniform(1.48, 1.80)
        rad = rng.uniform(0.11, 0.24)
        rc.add_sphere("ore_chunk_%02d" % i, (ox, oy, oz), rad,
                      GOLD if i % 3 else HAZ, segments=7, rings=5,
                      scale=(1.2, 0.9, 0.65), rot=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)))
    # red-white striped discharge pipes and conveyor grating
    for sy in (-1, 1):
        rc.pipe("ore_pipe_%s" % ("P" if sy > 0 else "N"), [
            (5.85, 2.95 + sy * 0.80, 1.65), (6.45, 2.95 + sy * 0.80, 1.25),
            (6.85, 2.95 + sy * 0.80, 0.72),
        ], 0.16, RD)
        rc.add_cyl("pipe_collar_%s" % ("P" if sy > 0 else "N"),
                   (6.50, 2.95 + sy * 0.80, 1.16), 0.20, 0.14, IVL,
                   rot=(0, r(48), 0), vertices=16, bevel=0.01)
    for k in range(9):
        rc.add_box("conveyor_slat_%d" % k, (4.40, 4.55 + k * 0.16, 0.70 - k * 0.012),
                   (2.70, 0.07, 0.06), SL if k % 2 else SD, bevel=0.008)
    rc.add_box("conveyor_rail_L", (3.00, 5.15, 0.70), (0.10, 1.55, 0.20), RD, bevel=0.01)
    rc.add_box("conveyor_rail_R", (5.80, 5.15, 0.70), (0.10, 1.55, 0.20), RD, bevel=0.01)

    # front left control kiosk, vents, conduit, ladder
    panel_box("control_kiosk", (4.60, -3.60, 1.20), (1.30, 1.35, 1.25), IV, SD, bolts=4)
    vent_louver("kiosk_vent", (5.28, -3.60, 1.25), (0.08, 0.90, 0.65), SD, slats=6)
    rc.add_sphere("kiosk_beacon", (4.60, -3.60, 1.92), 0.12, ORG, segments=12, rings=7)
    rc.ladder("hall_ladder", (-3.45, -2.10, 0.55), 2.80, 0.46, SD, rungs=9)
    rc.pipe("coolant_pipe", [(-3.90, 2.55, 2.30), (-3.90, 0.80, 1.85),
                             (-2.70, 0.35, 1.60), (-1.80, 0.35, 1.30)], 0.09, SL)

    rc.finish_asset("garefn", out_root=OUT_ROOT)


# ============================================================================
# GAROBO — Allied Robot Control Center (2x2)
# ============================================================================
def build_garobo():
    rc.reset_scene()
    M = mats(1400)
    C, CD, IV, IVL, IVD = M["CONC"], M["CONC_D"], M["IVORY"], M["IVORY_L"], M["IVORY_D"]
    RD, RDL, RDD = M["RED"], M["RED_L"], M["RED_D"]
    SD, SL, GUN, BLK = M["STEEL_D"], M["STEEL_L"], M["GUN"], M["BLACK"]
    CY, HAZ, ORG = M["CYAN"], M["HAZ"], M["ORANGE"]

    # central octagonal pad with four lobed outriggers
    rc.lathe("core_pad", [
        (0.0, 0.0), (2.35, 0.0), (2.50, 0.10), (2.50, 0.28),
        (2.34, 0.38), (2.10, 0.42), (0.0, 0.42),
    ], C, segments=8, rot=(0, 0, r(22.5)))
    rc.add_torus("core_pad_trim", (0, 0, 0.24), 2.45, 0.055, RD,
                 major_segments=8, minor_segments=8, rot=(0, 0, r(22.5)))
    ring_bolts("core_pad_bolts", (0, 0), 2.18, 0.40, 24, SD, 0.036)

    # four sensor pods on flared concrete legs
    for i in range(4):
        a = i * PI / 2.0 + r(45)
        ca, sa = math.cos(a), math.sin(a)
        px, py = ca * 2.75, sa * 2.75
        tag = "pod_%d" % i
        rc.lathe(tag + "_foot", [
            (0.0, 0.0), (1.42, 0.0), (1.50, 0.10), (1.46, 0.30),
            (1.22, 0.42), (1.02, 0.62), (0.85, 0.85), (0.0, 0.85),
        ], IVL, segments=28, loc=(px, py, 0))
        rc.add_torus(tag + "_red_ring", (px, py, 0.28), 1.44, 0.055, RD,
                     major_segments=28, minor_segments=8)
        ring_bolts(tag + "_foot_bolts", (px, py), 1.28, 0.34, 16, SD, 0.032)
        # dark cylindrical pedestal
        rc.lathe(tag + "_column", [
            (0.0, 0.80), (0.76, 0.80), (0.72, 2.55), (0.78, 2.72),
            (0.74, 3.45), (0.58, 3.62), (0.0, 3.62),
        ], GUN, segments=28, loc=(px, py, 0))
        rc.add_cyl(tag + "_red_band", (px, py, 2.60), 0.80, 0.22, RD, vertices=28, bevel=0.012)
        for k in range(8):
            aa = k * 2 * PI / 8
            rc.add_box("%s_col_rib_%d" % (tag, k),
                       (px + math.cos(aa) * 0.76, py + math.sin(aa) * 0.76, 1.65),
                       (0.06, 0.09, 1.45), SD, bevel=0.008, rot=(0, 0, aa))
        # tilted ribbed white sensor array (lofted wedge pointing inward/upward)
        tilt = r(30)
        base_c = Vector((px - ca * 0.10, py - sa * 0.10, 3.55))
        up = Vector((-ca * math.sin(tilt), -sa * math.sin(tilt), math.cos(tilt)))
        tang = Vector((-sa, ca, 0.0))
        radv = Vector((ca, sa, 0.0))
        rings = []
        for h, w, th in ((0.0, 0.75, 0.50), (0.75, 0.82, 0.46), (1.55, 0.86, 0.40), (2.10, 0.70, 0.30)):
            c = base_c + up * h
            rings.append([
                tuple(c - tang * w - radv * th), tuple(c + tang * w - radv * th),
                tuple(c + tang * w + radv * th), tuple(c - tang * w + radv * th),
            ])
        loft(tag + "_array", rings, IVL, cap=True, smooth=False)
        for k in range(6):
            t = (k + 0.5) / 6
            c = base_c + up * (2.10 * t)
            rc.add_box("%s_array_rib_%d" % (tag, k), tuple(c + radv * 0.02),
                       (0.92, 1.72, 0.10), IVD, bevel=0.015,
                       rot=(0, -tilt, a + PI * 0.5))
        # dark sensor face + cyan optic
        face_c = base_c + up * 2.10
        rc.add_box(tag + "_face", tuple(face_c), (0.70, 1.36, 0.10), BLK,
                   bevel=0.01, rot=(0, -tilt, a + PI * 0.5))
        rc.add_sphere(tag + "_optic", tuple(face_c + up * 0.08), 0.16,
                      CY, segments=12, rings=7)
        # truss bridge to central core
        rc.rod(tag + "_bridge", (ca * 1.85, sa * 1.85, 1.10),
               (ca * 2.45, sa * 2.45, 1.55), 0.10, SD, vertices=8)
        rc.pipe(tag + "_conduit", [
            (ca * 2.10, sa * 2.10, 0.55), (ca * 2.35, sa * 2.35, 1.30),
            (ca * 2.70, sa * 2.70, 2.20),
        ], 0.055, SL)
        vent_louver(tag + "_vent", (px + ca * 0.75, py + sa * 0.75, 1.25),
                    (0.10, 0.55, 0.45), SD, slats=5, rot=(0, 0, a))

    # central tall faceted spire with vertical flutes and twin antenna needles
    spire = rc.lathe("core_spire", [
        (0.0, 0.40), (1.30, 0.40), (1.36, 0.62), (1.18, 0.86),
        (1.06, 1.20), (0.98, 3.20), (0.92, 5.20), (0.86, 7.10),
        (0.92, 7.45), (0.78, 7.75), (0.62, 8.10), (0.52, 8.35), (0.0, 8.35),
    ], GUN, segments=12, rot=(0, 0, r(15)))
    rc.weathering_noise(spire, amount=0.006, seed=410)
    for k in range(12):
        a = k * 2 * PI / 12 + r(15)
        rc.add_box("spire_flute_%02d" % k, (math.cos(a) * 0.96, math.sin(a) * 0.96, 3.90),
                   (0.10, 0.14, 6.20), SD if k % 2 else IVD, bevel=0.015, rot=(0, 0, a))
    for zz in (1.70, 3.60, 5.50, 7.35):
        rc.add_torus("spire_band_%d" % int(zz * 10), (0, 0, zz), 0.98 - 0.02 * zz, 0.045,
                     RD if zz > 7 else SL, major_segments=12, minor_segments=8)
    ring_bolts("spire_bolts", (0, 0), 1.20, 0.64, 20, SL, 0.035)
    # twin needle antennas
    for sy, ht in ((-0.30, 10.0), (0.32, 9.45)):
        tag = "N" if sy < 0 else "P"
        rc.add_cyl("antenna_base_%s" % tag, (0.0, sy, 8.40), 0.11, 0.35, RD, vertices=12, bevel=0.01)
        rc.add_cone("antenna_%s" % tag, (0.0, sy, 8.55 + (ht - 8.55) * 0.5),
                    0.065, 0.012, ht - 8.55, SD, vertices=10)
        rc.add_sphere("antenna_tip_%s" % tag, (0.0, sy, ht), 0.055, CY, segments=8, rings=5)
    # red central sensor housing facing +X
    rc.add_box("core_console", (1.02, 0.0, 2.40), (0.34, 0.95, 1.15), RD, bevel=0.04)
    rc.add_box("core_screen", (1.21, 0.0, 2.45), (0.06, 0.72, 0.68), BLK, bevel=0.01)
    rc.add_box("core_screen_glow", (1.25, 0.0, 2.45), (0.03, 0.58, 0.52), CY, bevel=0.005)
    rc.ladder("core_ladder", (-1.24, 0.0, 0.45), 6.80, 0.44, SD, rungs=20)

    rc.finish_asset("garobo", out_root=OUT_ROOT)


BUILDERS = {
    "gaorep": build_gaorep,
    "gapowr": build_gapowr,
    "garefn": build_garefn,
    "garobo": build_garobo,
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = None
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].lower()
    for key, fn in BUILDERS.items():
        if only is None or key == only:
            print("=== BUILD", key, "===")
            fn()


if __name__ == "__main__":
    main()
