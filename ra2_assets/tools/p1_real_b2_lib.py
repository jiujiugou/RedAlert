"""Shared realistic-geometry helpers for the P1 Soviet/Yuri building batch B2.

Built on realistic_common; adds reusable industrial subassemblies (chamfered
slabs, snow trim, cooling towers, onion domes, parabolic dishes, arches,
louvers, railings, emblems, rivet grids). 1 BU = 1 m, +X forward, +Z up.
"""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import realistic_common as rc
import p0_common as pc

r = math.radians


def loft(name, rings, mat, cap=True, smooth=True):
    """Context-safe variant of rc.loft (activates the new object before triangulating)."""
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
    pc.activate(ob)
    if smooth:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    rc._assign(ob, mat)
    return ob


def make_palette(seed=700):
    """Return a weathered PBR material dict with a consistent Soviet snow palette."""
    def m(name, wear, rust=0.0, offset=0):
        return rc.make_material(name, wear=wear, seed=seed + offset, rust=rust)

    return {
        "CONC": m("CONCRETE", 0.62, 0.0, 1),
        "CONC_L": m("CONCRETE_LIGHT", 0.55, 0.0, 2),
        "CONC_D": m("CONCRETE_DARK", 0.70, 0.0, 3),
        "SNOW": m("IVORY_LIGHT", 0.28, 0.0, 4),
        "IVORY": m("IVORY", 0.45, 0.0, 5),
        "IVORY_D": m("IVORY_DARK", 0.58, 0.0, 6),
        "RED": m("CRIMSON", 0.42, 0.05, 7),
        "RED_L": m("CRIMSON_LIGHT", 0.38, 0.0, 8),
        "RED_D": m("CRIMSON_DARK", 0.55, 0.10, 9),
        "STEEL": m("STEEL", 0.48, 0.18, 10),
        "STEEL_L": m("STEEL_LIGHT", 0.40, 0.12, 11),
        "STEEL_D": m("STEEL_DARK", 0.55, 0.25, 12),
        "GUN": m("GUNMETAL", 0.45, 0.10, 13),
        "BLACK": m("BLACK", 0.32, 0.0, 14),
        "BRASS": m("GOLD", 0.36, 0.10, 15),
        "HAZ": m("HAZARD", 0.45, 0.0, 16),
        "CYAN": m("CYAN", 0.08, 0.0, 17),
        "GREEN": m("CYAN_LIGHT", 0.08, 0.0, 18),
        "ORANGE": m("ORANGE", 0.10, 0.0, 19),
        "RUST": m("RUST", 0.70, 0.30, 20),
        "GOLD": m("GOLD", 0.45, 0.0, 24),
        "KHAKI": m("KHAKI", 0.55, 0.0, 21),
        "OLIVE": m("OLIVE", 0.55, 0.0, 22),
        "GLASS": m("GLASS", 0.20, 0.0, 23),
    }


def slab(name, loc, size, mat, bevel=0.04, rot=(0, 0, 0), segments=2, wear=0.0, seed=1):
    ob = rc.add_box(name, loc, size, mat, bevel=min(bevel, min(size) * 0.22),
                    rot=rot, segments=segments)
    if wear > 0:
        rc.weathering_noise(ob, amount=wear, seed=seed)
    return ob


def snow_cap(name, loc, size, P, rot=(0, 0, 0), thickness=0.06, bevel=0.025):
    """Thin ivory snow crust sitting on top of a horizontal slab."""
    x, y, z = loc
    return slab(name, (x, y, z), (size[0] * 0.96, size[1] * 0.96, thickness),
                P["SNOW"], bevel=bevel, rot=rot)


def chamfer_pad(name, half_x, half_y, height, P, seg=8):
    """Chamfered-corner rectangular base pad with stepped perimeter and snow top."""
    c = min(half_x, half_y) * 0.22
    pts = [(-half_x + c, -half_y), (half_x - c, -half_y),
           (half_x, -half_y + c), (half_x, half_y - c),
           (half_x - c, half_y), (-half_x + c, half_y),
           (-half_x, half_y - c), (-half_x, -half_y + c)]
    for k, (z0, z1, inset, mat) in enumerate([
        (0.0, height * 0.35, 0.0, P["CONC_D"]),
        (height * 0.35, height * 0.78, 0.12, P["CONC"]),
        (height * 0.78, height, 0.22, P["CONC_L"]),
    ]):
        rings = []
        for z in (z0, z1):
            rings.append([(x * (1 - inset / max(half_x, half_y)),
                           y * (1 - inset / max(half_x, half_y)), z) for x, y in pts])
        loft("%s_tier_%d" % (name, k), rings, mat, smooth=False)
    # snow crust on top
    inset = 0.28 / max(half_x, half_y)
    ring = [(x * (1 - inset), y * (1 - inset), height + 0.03) for x, y in pts]
    loft(name + "_snow", [ring, [(x, y, height + 0.065) for x, y, _ in ring]],
         P["SNOW"], smooth=False)
    return pts


def rivet_line(name, p0, p1, count, mat, size=0.032, offset=(0, 0, 0)):
    a, b = Vector(p0), Vector(p1)
    for i in range(count):
        t = (i + 0.5) / count
        p = a.lerp(b, t) + Vector(offset)
        rc.add_sphere("%s_%02d" % (name, i), tuple(p), size, mat, segments=7, rings=4)


def bolt_grid(name, x, y, z, nx, ny, sx, sy, mat, size=0.028):
    for i in range(nx):
        for j in range(ny):
            px = x + (i - (nx - 1) * 0.5) * sx
            py = y + (j - (ny - 1) * 0.5) * sy
            rc.add_sphere("%s_%d_%d" % (name, i, j), (px, py, z), size, mat,
                          segments=7, rings=4)


def louvers(name, loc, size, P, slats=6, rot=(0, 0, 0), frame_mat=None):
    """Recessed dark louver vent with angled steel slats on the +X face."""
    fm = frame_mat or P["STEEL_D"]
    x, y, z = loc
    sx, sy, sz = size
    slab(name + "_frame", loc, size, fm, bevel=0.015, rot=rot)
    slab(name + "_back", (x + sx * 0.51, y, z), (0.03, sy * 0.86, sz * 0.86),
         P["BLACK"], bevel=0.004, rot=rot)
    for k in range(slats):
        t = (k + 0.5) / slats - 0.5
        slab("%s_slat_%02d" % (name, k), (x + sx * 0.56, y, z + t * sz * 0.80),
             (0.05, sy * 0.80, sz * 0.075), P["GUN"], bevel=0.006,
             rot=(rot[0], rot[1] + r(22), rot[2]))


def ribbed_band(name, center, radius, z, h, count, P, rib_w=0.12, rib_t=0.07,
                mat=None, cap_snow=False):
    """Circular collar with evenly spaced vertical reinforcement ribs."""
    rm = mat or P["STEEL_D"]
    rc.add_cyl(name + "_ring", (center[0], center[1], z), radius, h, rm,
               vertices=32, bevel=0.012)
    for i in range(count):
        a = i * 2.0 * math.pi / count
        px = center[0] + math.cos(a) * (radius + rib_t * 0.4)
        py = center[1] + math.sin(a) * (radius + rib_t * 0.4)
        rc.add_box("%s_rib_%02d" % (name, i), (px, py, z), (rib_t, rib_w, h * 0.92),
                   P["STEEL"] if i % 2 == 0 else rm, bevel=0.01, rot=(0, 0, a))
    if cap_snow:
        rc.add_torus(name + "_snow", (center[0], center[1], z + h * 0.5 + 0.015),
                     radius * 0.98, 0.038, P["SNOW"], major_segments=32, minor_segments=8)


def cooling_tower(name, center, height, base_r, throat_r, top_r, P, vents=18, seed=11):
    """Hyperboloid cooling tower with flared lip, snow rim and lower intake slats."""
    cx, cy = center
    prof = []
    n = 14
    for k in range(n + 1):
        t = k / n
        z = t * height
        # smooth flared curve: wide at bottom, narrow at ~0.72, flared at top
        rad = base_r * (1 - t) ** 2 + throat_r * 2 * t * (1 - t) + top_r * t ** 2
        rad *= 1.0 + 0.10 * math.exp(-((t - 0.72) / 0.22) ** 2)
        if k == 0:
            rad = base_r
        if k == n:
            rad = top_r
        prof.append((rad, z))
    prof.insert(0, (base_r * 1.04, 0.0))
    prof.append((top_r * 1.08, height))
    prof.append((top_r * 1.08, height + 0.12))
    prof.append((top_r * 0.94, height + 0.12))
    prof.append((top_r * 0.90, height - 0.25))
    body = rc.lathe(name + "_shell", prof, P["RUST"], segments=36, loc=(cx, cy, 0.0))
    rc.weathering_noise(body, amount=0.014, seed=seed)
    rc.add_torus(name + "_lip", (cx, cy, height + 0.13), top_r * 1.03, 0.08,
                 P["SNOW"], major_segments=36, minor_segments=8)
    rc.add_cyl(name + "_throat_dark", (cx, cy, height - 0.35), top_r * 0.88, 0.18,
               P["BLACK"], vertices=32, bevel=0.01)
    # base intake ring: dark recess between concrete piers
    rc.add_cyl(name + "_base_dark", (cx, cy, 0.46), base_r * 0.99, 0.86,
               P["BLACK"], vertices=36, bevel=0.0)
    for i in range(vents):
        a = i * 2.0 * math.pi / vents
        px = cx + math.cos(a) * base_r * 0.96
        py = cy + math.sin(a) * base_r * 0.96
        rc.add_box("%s_pier_%02d" % (name, i), (px, py, 0.48),
                   (0.14, 0.22 * (base_r / 2.0), 0.92), P["CONC_L"],
                   bevel=0.02, rot=(0, 0, a))
        if i % 3 == 0:
            rc.add_box("%s_intake_%02d" % (name, i), (px * 1.0, py * 1.0, 0.46),
                       (0.06, 0.18, 0.70), P["STEEL_L"], bevel=0.008, rot=(0, 0, a))
    rc.add_torus(name + "_base_band", (cx, cy, 0.94), base_r * 0.99, 0.09,
                 P["CONC_L"], major_segments=36, minor_segments=8)
    rc.add_torus(name + "_snow_band", (cx, cy, 1.02), base_r * 0.98, 0.045,
                 P["SNOW"], major_segments=36, minor_segments=8)
    for k in range(4):
        a = k * math.pi / 2.0 + r(45)
        rc.rod(name + "_strut_%d" % k,
               (cx + math.cos(a) * base_r * 0.86, cy + math.sin(a) * base_r * 0.86, 0.96),
               (cx + math.cos(a) * top_r * 0.88, cy + math.sin(a) * top_r * 0.88, height - 0.1),
               0.055, P["STEEL_D"], vertices=8)


def onion_dome(name, loc, radius, height, P, spire=0.6):
    """Bulbous Russian onion dome with ribbed panels and gold finial spire."""
    cx, cy, cz = loc
    prof = [(0.0, 0.0)]
    n = 16
    for k in range(n + 1):
        t = k / n
        # bulb: widest around t=0.35, tapers to a point
        rad = radius * math.sin(math.pi * (0.12 + 0.88 * t)) ** 0.85 * (1.0 - 0.45 * t)
        z = t * height
        prof.append((max(0.0, rad), z))
    prof.append((0.0, height))
    body = rc.lathe(name + "_shell", prof, P["SNOW"], segments=32, loc=(cx, cy, cz))
    rc.weathering_noise(body, amount=0.008, seed=88)
    for i in range(8):
        a = i * math.pi / 4.0
        pts = []
        for k in range(1, n):
            t = k / n
            rad = radius * math.sin(math.pi * (0.12 + 0.88 * t)) ** 0.85 * (1.0 - 0.45 * t) * 1.015
            pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad, cz + t * height))
        if len(pts) >= 2:
            for j in range(len(pts) - 1):
                rc.rod("%s_rib_%d_%d" % (name, i, j), pts[j], pts[j + 1], 0.022,
                       P["STEEL_D"], vertices=6)
    rc.add_cyl(name + "_collar", (cx, cy, cz + 0.02), radius * 0.62, 0.14,
               P["RED"], vertices=24, bevel=0.015)
    rc.add_torus(name + "_collar_rim", (cx, cy, cz + 0.10), radius * 0.62, 0.035,
                 P["RED_L"], major_segments=24, minor_segments=8)
    if spire > 0:
        rc.add_cyl(name + "_spire_base", (cx, cy, cz + height + spire * 0.22),
                   0.09, spire * 0.45, P["BRASS"], vertices=12, bevel=0.01)
        rc.add_cone(name + "_spire", (cx, cy, cz + height + spire * 0.72),
                    0.075, 0.008, spire * 0.65, P["BRASS"], vertices=12)
        rc.add_sphere(name + "_finial", (cx, cy, cz + height + spire * 0.42),
                      0.10, P["BRASS"], segments=12, rings=7)
    return body


def parabolic_dish(name, center, radius, depth, mat, P, tilt=r(18), yaw=r(0), ribs=12):
    """Concave parabolic dish facing +X (tilted upward by tilt), with radial ribs & feed."""
    cx, cy, cz = center
    prof = []
    n = 12
    for k in range(n + 1):
        t = k / n
        rad = radius * t
        # dish concave along +X: rim at +x, center at -depth
        x = -depth * (1.0 - t * t)
        prof.append((rad, x))
    # lathe revolves around Z; build around Z then rotate to +X
    dish = rc.lathe(name + "_reflector", prof, mat, segments=40,
                    loc=(0, 0, 0), rot=(0, r(90), 0), smooth=True, cap=False)
    # transform vertices into world position with tilt & yaw
    ct, st = math.cos(tilt), math.sin(tilt)
    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    for v in dish.data.vertices:
        p = v.co
        # local +Z = dish forward after rot; rotate about Y by -tilt then Z by yaw
        x1 = p.x * ct - p.z * st
        z1 = p.x * st + p.z * ct
        x2 = x1 * cyaw - p.y * syaw
        y2 = x1 * syaw + p.y * cyaw
        v.co = Vector((x2 + cx, y2 + cy, z1 + cz))
    dish.data.update()
    # back rim & radial ribs
    fwd = Vector((ct * cyaw, ct * syaw, st))
    up = Vector((-st * cyaw, -st * syaw, ct))
    right = Vector((-syaw, cyaw, 0.0))
    rim_center = Vector(center)
    rc.add_torus(name + "_rim", tuple(rim_center), radius, 0.055, P["STEEL_L"],
                 rot=(0, r(90) - tilt, yaw), major_segments=40, minor_segments=8)
    for i in range(ribs):
        a = i * 2.0 * math.pi / ribs
        radial = right * math.cos(a) + up * math.sin(a)
        p0 = rim_center - fwd * depth
        p1 = rim_center + radial * radius
        rc.rod("%s_rib_%02d" % (name, i), tuple(p0), tuple(p1), 0.024,
               P["STEEL_D"], vertices=6)
    hub = rim_center - fwd * depth * 0.65
    rc.add_sphere(name + "_hub", tuple(hub), 0.30, P["STEEL_D"], segments=16, rings=9)
    feed = rim_center + fwd * (radius * 0.62)
    for i in range(3):
        a = i * 2.0 * math.pi / 3.0 + r(30)
        radial = right * math.cos(a) + up * math.sin(a)
        rc.rod("%s_strut_%d" % (name, i), tuple(rim_center + radial * radius * 0.88),
               tuple(feed), 0.026, P["STEEL"], vertices=6)
    rc.add_cyl(name + "_feed", tuple(feed), 0.14, 0.26, P["RED"],
               vertices=12, bevel=0.01, rot=(0, r(90) - tilt, yaw))
    rc.add_sphere(name + "_feed_tip", tuple(feed + fwd * 0.15), 0.10,
                  P["CYAN"], segments=10, rings=6)
    return dish


def arch_pipe(name, p0, p1, rise, radius, P, segs=14, mat=None):
    """Semicircular arched conduit between two points."""
    a, b = Vector(p0), Vector(p1)
    pts = []
    for i in range(segs + 1):
        t = i / segs
        p = a.lerp(b, t)
        p.z += rise * math.sin(math.pi * t)
        pts.append(tuple(p))
    return rc.pipe(name, pts, radius, mat or P["STEEL_L"], bevel_res=3)


def railing(name, pts, height, P, post_step=1.6, mat=None):
    """Perimeter pipe railing with posts and top/mid rails."""
    m = mat or P["STEEL_D"]
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        n = max(2, int((b - a).length / post_step) + 1)
        for k in range(n):
            p = a.lerp(b, k / (n - 1))
            rc.rod("%s_post_%d_%d" % (name, i, k), tuple(p), tuple(p + Vector((0, 0, height))),
                   0.032, m, vertices=7)
        rc.rod("%s_top_%d" % (name, i), tuple(a + Vector((0, 0, height))),
               tuple(b + Vector((0, 0, height))), 0.026, P["STEEL_L"], vertices=7)
        rc.rod("%s_mid_%d" % (name, i), tuple(a + Vector((0, 0, height * 0.52))),
               tuple(b + Vector((0, 0, height * 0.52))), 0.020, m, vertices=6)


def red_star(name, center, radius, P, normal="+X", thickness=0.07):
    """Faceted 5-point crimson emblem star."""
    cx, cy, cz = center
    pts = []
    for i in range(10):
        a = r(90) + i * r(36)
        rr = radius if i % 2 == 0 else radius * 0.42
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    for i in range(10):
        p0, p1 = pts[i], pts[(i + 1) % 10]
        if normal == "+X":
            a = (cx, cy + p0[0], cz + p0[1])
            b = (cx, cy + p1[0], cz + p1[1])
        elif normal == "+Y":
            a = (cx + p0[0], cy, cz + p0[1])
            b = (cx + p1[0], cy, cz + p1[1])
        else:
            a = (cx + p0[0], cy + p0[1], cz)
            b = (cx + p1[0], cy + p1[1], cz)
        mid = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5)
        rc.rod("%s_edge_%d" % (name, i), a, b, thickness * 0.55, P["RED_L"], vertices=6)
        rc.rod("%s_spoke_%d" % (name, i), (cx, cy, cz), mid, thickness * 0.48,
               P["RED"], vertices=6)
    rc.add_sphere(name + "_hub", center, radius * 0.20, P["RED_L"],
                  segments=10, rings=6)


def hammer_sickle(name, center, radius, P, normal="+X"):
    """Stylized Soviet hammer-and-sickle relief built from curved rods."""
    cx, cy, cz = center
    if normal == "+X":
        def P3(u, v):
            return (cx, cy + u * radius, cz + v * radius)
    elif normal == "+Y":
        def P3(u, v):
            return (cx - u * radius, cy, cz + v * radius)
    else:
        def P3(u, v):
            return (cx + u * radius, cy + v * radius, cz)
    # sickle arc
    arc = []
    for k in range(11):
        t = k / 10.0
        a = r(-140 + 250 * t)
        arc.append(P3(math.cos(a) * 0.72, math.sin(a) * 0.72 - 0.06))
    rc.pipe(name + "_sickle", arc, radius * 0.085, P["RED_L"], bevel_res=2)
    rc.add_cone(name + "_sickle_tip", arc[-1], radius * 0.11, 0.01, radius * 0.24,
                P["RED_L"], vertices=8, rot=(r(90), 0, 0))
    # hammer handle diagonal
    rc.rod(name + "_handle", P3(-0.45, -0.50), P3(0.46, 0.46), radius * 0.075,
           P["RED_L"], vertices=7)
    # hammer head
    rc.rod(name + "_head", P3(0.20, 0.38), P3(0.60, 0.62), radius * 0.16,
           P["RED"], vertices=8)
    rc.add_sphere(name + "_star", P3(0.0, 0.0), radius * 0.10, P["RED"],
                  segments=8, rings=5)


def floodlight(name, loc, aim, P, scale=1.0):
    """Armoured floodlight housing with emissive lens."""
    x, y, z = loc
    rc.add_cyl(name + "_can", (x, y, z), 0.16 * scale, 0.24 * scale, P["STEEL_D"],
               axis="X", vertices=16, bevel=0.012)
    rc.add_cyl(name + "_lens", (x + 0.13 * scale, y, z), 0.13 * scale, 0.03 * scale,
               P["CYAN"], axis="X", vertices=16, bevel=0.005)
    rc.add_torus(name + "_rim", (x + 0.12 * scale, y, z), 0.15 * scale, 0.022 * scale,
                 P["STEEL_L"], rot=(0, r(90), 0), major_segments=16, minor_segments=6)
    rc.rod(name + "_arm", (x - 0.12 * scale, y, z - 0.15 * scale),
           (x - 0.12 * scale, y, z - 0.45 * scale), 0.028 * scale, P["STEEL_D"], vertices=7)
