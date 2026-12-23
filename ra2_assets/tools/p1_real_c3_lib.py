"""Shared realistic-modelling helpers for the P1 Yuri/Soviet building batch.

Only registers extra palette entries in memory; never modifies existing files.
Conventions: 1 BU = 1 m, +X forward, +Z up, base on Z=0, centered at origin.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc
import realistic_common as rc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
R = math.radians


def init_palette():
    extra = {
        "YURI_GOLD": (184, 148, 74),
        "YURI_BRASS": (142, 110, 60),
        "YURI_BRONZE": (94, 72, 46),
        "YURI_PURPLE": (112, 50, 152),
        "YURI_PURPLE_D": (62, 28, 92),
        "YURI_DARK": (44, 41, 38),
        "YURI_SAND": (170, 152, 116),
        "YURI_OCHRE": (196, 152, 62),
    }
    for k, v in extra.items():
        pc.PALETTE[k] = v
    pc.ROUGHNESS.update({
        "YURI_GOLD": 0.42, "YURI_BRASS": 0.46, "YURI_BRONZE": 0.56,
        "YURI_PURPLE": 0.50, "YURI_PURPLE_D": 0.58, "YURI_DARK": 0.62,
        "YURI_SAND": 0.80, "YURI_OCHRE": 0.44,
    })
    pc.METALLIC.update({
        "YURI_GOLD": 0.78, "YURI_BRASS": 0.80, "YURI_BRONZE": 0.72,
        "YURI_OCHRE": 0.70,
    })


init_palette()


def make_mats(tag=0):
    """Consistent weathered material bundle, seed-offset per asset."""
    s = 900 + tag * 41
    mk = rc.make_material
    return {
        "CONC": mk("CONCRETE", wear=0.68, seed=s + 1),
        "CONC_L": mk("CONCRETE_LIGHT", wear=0.60, seed=s + 2),
        "CONC_D": mk("CONCRETE_DARK", wear=0.72, seed=s + 3),
        "IVORY": mk("IVORY", wear=0.54, seed=s + 4),
        "IVORY_L": mk("IVORY_LIGHT", wear=0.44, seed=s + 5),
        "IVORY_D": mk("IVORY_DARK", wear=0.62, seed=s + 6),
        "STEEL": mk("STEEL", wear=0.52, seed=s + 7, rust=0.20),
        "STEEL_L": mk("STEEL_LIGHT", wear=0.46, seed=s + 8, rust=0.14),
        "STEEL_D": mk("STEEL_DARK", wear=0.58, seed=s + 9, rust=0.28),
        "GUN": mk("GUNMETAL", wear=0.50, seed=s + 10, rust=0.16),
        "BLACK": mk("BLACK", wear=0.32, seed=s + 11),
        "RED": mk("CRIMSON", wear=0.44, seed=s + 12),
        "RED_L": mk("CRIMSON_LIGHT", wear=0.38, seed=s + 13),
        "RED_D": mk("CRIMSON_DARK", wear=0.56, seed=s + 14),
        "GOLD": mk("YURI_GOLD", wear=0.48, seed=s + 15, rust=0.12),
        "BRASS": mk("YURI_BRASS", wear=0.54, seed=s + 16, rust=0.18),
        "BRONZE": mk("YURI_BRONZE", wear=0.60, seed=s + 17, rust=0.24),
        "OCHRE": mk("YURI_OCHRE", wear=0.46, seed=s + 18, rust=0.10),
        "PURPLE": mk("YURI_PURPLE", wear=0.40, seed=s + 19),
        "PURPLE_D": mk("YURI_PURPLE_D", wear=0.50, seed=s + 20),
        "HAZ": mk("HAZARD", wear=0.48, seed=s + 21),
        "DARK": mk("YURI_DARK", wear=0.55, seed=s + 22),
        "SAND": mk("YURI_SAND", wear=0.60, seed=s + 23),
        "CYAN": mk("CYAN_LIGHT", wear=0.08, seed=s + 24),
        "ORANGE": mk("ORANGE", wear=0.18, seed=s + 25),
        "WHITE": mk("WHITE", wear=0.42, seed=s + 26),
        "GLASS": mk("GLASS", wear=0.18, seed=s + 27),
        "OLIVE": mk("OLIVE", wear=0.62, seed=s + 28),
        "OLIVE_D": mk("OLIVE_DARK", wear=0.68, seed=s + 29),
    }


def bolt_row(prefix, p0, p1, count, M, size=0.04, mat="STEEL_L"):
    a, b = Vector(p0), Vector(p1)
    for k in range(count):
        t = (k + 0.5) / count
        p = a.lerp(b, t)
        rc.add_sphere("%s_%02d" % (prefix, k), p, size, M[mat], segments=8, rings=5)


def flange_ring(prefix, center, radius, z, count, M, mat="STEEL_D", size=0.042):
    rc.rivet_ring(prefix, center, radius, z, count, M[mat], size=size)


def base_slab(prefix, sx, sy, h, M, trim="RED", deck=True, bolts=True):
    """Chamfered rectangular foundation apron with trim bands and anchor bolts."""
    slab = rc.add_box(prefix + "_slab", (0, 0, h * 0.5), (sx, sy, h),
                      M["CONC_D"], bevel=0.10, segments=2)
    rc.weathering_noise(slab, amount=0.012, seed=100 + int(sx * 7))
    if deck:
        rc.add_box(prefix + "_deck", (0, 0, h + 0.05), (sx - 0.55, sy - 0.55, 0.10),
                   M["CONC"], bevel=0.04)
    for sy_sign in (-1, 1):
        rc.add_box("%s_trim_y%s" % (prefix, "P" if sy_sign > 0 else "N"),
                   (0, sy_sign * (sy * 0.5 - 0.10), h * 0.72),
                   (sx - 0.35, 0.14, 0.16), M[trim], bevel=0.02)
    for sx_sign in (-1, 1):
        rc.add_box("%s_trim_x%s" % (prefix, "P" if sx_sign > 0 else "N"),
                   (sx_sign * (sx * 0.5 - 0.10), 0, h * 0.72),
                   (0.14, sy - 0.35, 0.16), M[trim], bevel=0.02)
    if bolts:
        for sx_sign in (-1, 1):
            for sy_sign in (-1, 1):
                rc.add_cyl("%s_corner_%s%s" % (prefix, sx_sign, sy_sign),
                           (sx_sign * (sx * 0.5 - 0.45), sy_sign * (sy * 0.5 - 0.45), h + 0.12),
                           0.20, 0.24, M["STEEL_D"], vertices=12, bevel=0.02)
                rc.add_cyl("%s_corner_cap_%s%s" % (prefix, sx_sign, sy_sign),
                           (sx_sign * (sx * 0.5 - 0.45), sy_sign * (sy * 0.5 - 0.45), h + 0.26),
                           0.13, 0.06, M["GOLD"], vertices=12, bevel=0.01)
    return h + (0.10 if deck else 0.0)


def round_base(prefix, radius, h, M, trim="RED", segs=40):
    """Lathed circular/octagonal foundation with stepped lip."""
    rc.lathe(prefix + "_plinth", [
        (0.0, 0.0), (radius, 0.0), (radius + 0.06, 0.05), (radius + 0.06, h * 0.55),
        (radius - 0.04, h * 0.62), (radius - 0.04, h * 0.88), (radius - 0.14, h),
        (0.0, h),
    ], M["CONC_D"], segments=segs)
    rc.add_cyl(prefix + "_trim", (0, 0, h * 0.62), radius + 0.075, 0.14,
               M[trim], vertices=segs, bevel=0.015)
    rc.add_cyl(prefix + "_deck", (0, 0, h + 0.04), radius - 0.18, 0.08,
               M["CONC"], vertices=segs, bevel=0.02)
    flange_ring(prefix + "_anchor", (0, 0), radius - 0.34, h + 0.09, 24, M, "STEEL_D", 0.038)
    return h + 0.08


def tapered_prism(prefix, cx, cy, z0, z1, r0, r1, sides, M, mat,
                  rot=0.0, rings=4, bulge=0.0, smooth=False):
    """Regular-polygon tapered solid with optional mid-profile bulge."""
    ring_pts = []
    for j in range(rings):
        t = j / (rings - 1)
        rad = r0 * (1 - t) + r1 * t + bulge * math.sin(math.pi * t)
        z = z0 + (z1 - z0) * t
        pts = []
        for i in range(sides):
            a = rot + i * 2.0 * math.pi / sides
            pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad, z))
        ring_pts.append(pts)
    return rc.loft(prefix, ring_pts, M[mat], smooth=smooth)


def arch_vault(prefix, x0, x1, yc, half_w, base_z, spring_z, rise, M, mat,
               segs=16, n_ribs=7, rib_mat="BRONZE", rib_r=0.075):
    """Barrel-vaulted industrial hangar along X with exterior ribs."""
    def section(x, hw, sz, rz):
        pts = [(x, yc - hw, base_z)]
        for i in range(segs + 1):
            a = math.pi - i * math.pi / segs
            pts.append((x, yc + math.cos(a) * hw, sz + math.sin(a) * rz))
        pts.append((x, yc + hw, base_z))
        return pts

    rings = [section(x0 + (x1 - x0) * k / 5.0, half_w, spring_z, rise) for k in range(6)]
    ob = rc.loft(prefix + "_shell", rings, M[mat], smooth=False)
    rc.weathering_noise(ob, amount=0.010, seed=int(abs(x0 + x1) * 31) + 7)
    for k in range(n_ribs):
        x = x0 + (x1 - x0) * (k + 0.5) / n_ribs
        pts = [(x, yc + math.cos(math.pi - i * math.pi / segs) * (half_w + 0.05),
                spring_z + math.sin(math.pi - i * math.pi / segs) * (rise + 0.05))
               for i in range(segs + 1)]
        rc.pipe("%s_rib_%02d" % (prefix, k), pts, rib_r, M[rib_mat], bevel_res=3)
    # longitudinal ridge & eave rails
    for sy in (-1, 1):
        rc.rod("%s_eave_%s" % (prefix, "P" if sy > 0 else "N"),
               (x0, yc + sy * (half_w + 0.05), spring_z),
               (x1, yc + sy * (half_w + 0.05), spring_z), 0.085, M["STEEL_D"], vertices=8)
    rc.rod(prefix + "_ridge", (x0, yc, spring_z + rise + 0.06),
           (x1, yc, spring_z + rise + 0.06), 0.07, M["GOLD"], vertices=8)
    return ob


def lattice_boom(prefix, p0, p1, w0, h0, bays, M, mat="GOLD", chord=0.045):
    """Tapered open-truss crane jib with cross bracing."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    length = d.length
    fwd = d.normalized()
    up_ref = Vector((0, 0, 1))
    if abs(fwd.dot(up_ref)) > 0.92:
        up_ref = Vector((0, 1, 0))
    right = fwd.cross(up_ref).normalized()
    up = right.cross(fwd).normalized()

    def node(k, sr, su):
        t = k / bays
        scale = 1.0 - 0.56 * t
        return a + fwd * (length * t) + right * (sr * w0 * 0.5 * scale) + up * (su * h0 * 0.5 * scale)

    for sr in (-1, 1):
        for su in (-1, 1):
            for k in range(bays):
                rc.rod("%s_chord_%d%d_%d" % (prefix, sr, su, k),
                       node(k, sr, su), node(k + 1, sr, su), chord, M[mat], vertices=6)
    for k in range(bays + 1):
        for sr in (-1, 1):
            rc.rod("%s_frame_%d_%d" % (prefix, k, sr),
                   node(k, sr, -1), node(k, sr, 1), chord * 0.8, M[mat], vertices=6)
        for su in (-1, 1):
            rc.rod("%s_cross_%d_%d" % (prefix, k, su),
                   node(k, -1, su), node(k, 1, su), chord * 0.8, M[mat], vertices=6)
    for k in range(bays):
        rc.rod("%s_diag_a_%d" % (prefix, k),
               node(k, -1, 1), node(k + 1, 1, -1), chord * 0.7, M["STEEL_D"], vertices=6)
        rc.rod("%s_diag_b_%d" % (prefix, k),
               node(k, 1, 1), node(k + 1, -1, -1), chord * 0.7, M["STEEL_D"], vertices=6)
    return node(bays, 0, 0)


def pipe_run(prefix, pts, radius, M, mat="BRASS", flanges=True, bevel_res=4):
    ob = rc.pipe(prefix, pts, radius, M[mat], bevel_res=bevel_res)
    if flanges:
        for i, p in enumerate(pts[1:-1]):
            rc.add_sphere("%s_joint_%d" % (prefix, i), p, radius * 1.65,
                          M["STEEL_D"], segments=10, rings=6)
    return ob


def spire(prefix, base, height, M, mat="STEEL_D", collar="GOLD", fins=3):
    x, y, z = base
    rc.lathe(prefix + "_shaft", [
        (0.0, z), (0.22, z), (0.20, z + height * 0.18), (0.13, z + height * 0.55),
        (0.08, z + height * 0.78), (0.025, z + height), (0.0, z + height),
    ], M[mat], segments=12, loc=(x, y, 0.0))
    for k in range(3):
        t = 0.16 + k * 0.22
        rad = 0.21 * (1 - t) + 0.10
        rc.add_cyl("%s_collar_%d" % (prefix, k), (x, y, z + height * t),
                   rad, 0.07, M[collar], vertices=12, bevel=0.01)
    for i in range(fins):
        a = i * 2.0 * math.pi / fins
        px, py = x + math.cos(a) * 0.14, y + math.sin(a) * 0.14
        rc.add_box("%s_fin_%d" % (prefix, i), (px, py, z + height * 0.36),
                   (0.06, 0.22, height * 0.42), M[mat], bevel=0.01, rot=(0, 0, a))


def grate_disc(prefix, center, radius, z, M, rings=5, spokes=12, mat="STEEL_D"):
    cx, cy = center
    for k in range(1, rings + 1):
        r = radius * k / rings
        rc.add_torus("%s_ring_%d" % (prefix, k), (cx, cy, z), r, 0.032,
                     M[mat], major_segments=32, minor_segments=6)
    for k in range(spokes):
        a = k * 2.0 * math.pi / spokes
        rc.rod("%s_spoke_%d" % (prefix, k),
               (cx + math.cos(a) * 0.22, cy + math.sin(a) * 0.22, z),
               (cx + math.cos(a) * radius, cy + math.sin(a) * radius, z),
               0.028, M["STEEL_L"], vertices=6)


def louvers(prefix, center, size, count, M, mat="BLACK", frame="STEEL_D", axis="X"):
    """Recessed louvered vent panel; axis='X' means normal along +X."""
    x, y, z = center
    sx, sy, sz = size
    rc.add_box(prefix + "_frame", center, size, M[frame], bevel=0.018)
    if axis == "X":
        rc.add_box(prefix + "_back", (x + sx * 0.30, y, z),
                   (0.04, sy * 0.82, sz * 0.82), M[mat], bevel=0.005)
        for k in range(count):
            t = (k + 0.5) / count - 0.5
            rc.add_box("%s_slat_%d" % (prefix, k),
                       (x + sx * 0.52, y, z + t * sz * 0.78),
                       (0.06, sy * 0.80, sz * 0.075), M["GUN"], bevel=0.008,
                       rot=(R(28), 0, 0))
    else:
        rc.add_box(prefix + "_back", (x, y + sy * 0.30, z),
                   (sx * 0.82, 0.04, sz * 0.82), M[mat], bevel=0.005)
        for k in range(count):
            t = (k + 0.5) / count - 0.5
            rc.add_box("%s_slat_%d" % (prefix, k),
                       (x, y + sy * 0.52, z + t * sz * 0.78),
                       (sx * 0.80, 0.06, sz * 0.075), M["GUN"], bevel=0.008,
                       rot=(0, R(-28), 0))


def sloped_ramp(prefix, x0, x1, width, z0, z1, M, mat="STEEL_D", tread="STEEL_L", treads=7):
    """Sloped entry ramp with raised transverse treads and side rails."""
    dx = x1 - x0
    dz = z1 - z0
    length = math.hypot(dx, dz)
    ang = math.atan2(dz, dx)
    cx, cz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
    rc.add_box(prefix + "_deck", (cx, 0, cz), (length, width, 0.16),
               M[mat], bevel=0.02, rot=(0, -ang, 0))
    for k in range(treads):
        t = (k + 0.5) / treads
        px = x0 + dx * t
        pz = z0 + dz * t + 0.10
        rc.add_box("%s_tread_%d" % (prefix, k), (px, 0, pz),
                   (0.14, width * 0.88, 0.05), M[tread], bevel=0.008,
                   rot=(0, -ang, 0))
    for sy in (-1, 1):
        rc.rod("%s_rail_%s" % (prefix, "P" if sy > 0 else "N"),
               (x0, sy * width * 0.52, z0 + 0.24),
               (x1, sy * width * 0.52, z1 + 0.24), 0.06, M["GOLD"], vertices=8)
        for k in range(3):
            t = k / 2.0
            rc.rod("%s_post_%s_%d" % (prefix, "P" if sy > 0 else "N", k),
                   (x0 + dx * t, sy * width * 0.52, z0 + dz * t),
                   (x0 + dx * t, sy * width * 0.52, z0 + dz * t + 0.26),
                   0.045, M["STEEL_D"], vertices=6)


def armored_leg(prefix, p0, p1, w, d, M, mat="BRONZE", trim="RED", bands=3):
    """Sloped armored buttress leg with banding and bolts."""
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    length = vec.length
    mid = (a + b) * 0.5
    quat = vec.to_track_quat("Z", "Y")
    ob = rc.add_box(prefix + "_beam", mid, (w, d, length), M[mat], bevel=0.04)
    ob.rotation_euler = quat.to_euler()
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    up = vec.normalized()
    right = up.cross(Vector((0, 1, 0)))
    if right.length < 1e-4:
        right = up.cross(Vector((1, 0, 0)))
    right.normalize()
    for k in range(bands):
        t = (k + 0.5) / bands
        p = a.lerp(b, t)
        band = rc.add_box("%s_band_%d" % (prefix, k), p,
                          (w + 0.12, d + 0.12, 0.16), M[trim], bevel=0.015)
        band.rotation_euler = quat.to_euler()
        pc.activate(band)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


def fin_blade(prefix, center, size, M, mat="RED", rot=(0, 0, 0)):
    return rc.add_box(prefix, center, size, M[mat], bevel=0.035, rot=rot, segments=2)
