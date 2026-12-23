"""P2 building pilot: CAAIRP (Tech Airport), CAHOSP (Old Civilian Hospital), CASLAB (Tech Secret Lab).
Blender 5.3, background-safe. Low-poly stylized-realistic 3D massing based on RA2 SHP previews.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p2_3d"))
r = math.radians


def report(asset_id):
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "GROUND"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    verts = sum(len(o.data.vertices) for o in objs)
    print("TRIS %s objects=%d tris=%d verts=%d" % (asset_id, len(objs), tris, verts))


def rod(name, p0, p1, radius, mat, vertices=10):
    a = Vector(p0)
    b = Vector(p1)
    d = b - a
    ob = pc.add_cyl(name, (a + b) * 0.5, radius, d.length, mat, vertices=vertices)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


def ring_x(name, loc, radius, mat, minor=0.08, maj_seg=20, plane="XZ"):
    rot = (0, r(90), 0) if plane == "XZ" else (r(90), 0, 0)
    return pc.add_torus(name, loc, radius, minor, mat, rot=rot, major_segments=maj_seg, minor_segments=8)


SEG7 = {
    "1": "bc",
    "3": "abgcd",
    "6": "afgcde",
}


def seg_digit(prefix, cx, cz, y, w, h, t, segs, mat="CRIMSON"):
    hw = w / 2.0
    hh = h / 2.0
    parts = {
        "a": ((cx, y, cz + hh - t / 2.0), (w, 0.08, t)),
        "d": ((cx, y, cz - hh + t / 2.0), (w, 0.08, t)),
        "g": ((cx, y, cz), (w, 0.08, t)),
        "f": ((cx - hw + t / 2.0, y, cz + hh / 2.0), (t, 0.08, hh - t)),
        "b": ((cx + hw - t / 2.0, y, cz + hh / 2.0), (t, 0.08, hh - t)),
        "e": ((cx - hw + t / 2.0, y, cz - hh / 2.0), (t, 0.08, hh - t)),
        "c": ((cx + hw - t / 2.0, y, cz - hh / 2.0), (t, 0.08, hh - t)),
    }
    for s in segs:
        loc, size = parts[s]
        pc.add_box("%s_%s" % (prefix, s), loc, size, mat)


def bollard(name, x, y, z=0.35):
    pc.add_box(name, (x, y, z + 0.20), (0.26, 0.26, 0.40), "STEEL_DARK", bevel=0.03)
    pc.add_sphere(name + "_lamp", (x, y, z + 0.50), 0.12, "CYAN_LIGHT", segments=10, rings=6)


def yellow_flag(prefix, x, y, z, w=1.30, h=0.74):
    pc.add_box(prefix + "_flag", (x, y + w / 2.0 + 0.05, z), (0.07, w, h), "HAZARD")
    pc.add_box(prefix + "_flag_emb", (x, y + w * 0.52, z + 0.02), (0.09, w * 0.30, h * 0.46), "CRIMSON")
    pc.add_box(prefix + "_flag_band", (x, y + w * 0.28, z - h * 0.30), (0.09, w * 0.40, h * 0.16), "ORANGE")
    pc.add_box(prefix + "_flag_tip", (x, y + w * 0.86, z - h * 0.12), (0.09, w * 0.20, h * 0.52), "HAZARD")


def half_tube(name, cx, cy, z0, R, length, mat, n=14):
    """Solid half-cylinder (arch roof), ridge along X, flat underside at z0."""
    prof = []
    for i in range(n + 1):
        a = math.pi * i / n
        prof.append((cy - R * math.cos(a), z0 + R * math.sin(a)))
    m = len(prof)
    verts = []
    for x in (cx - length / 2.0, cx + length / 2.0):
        for (y, z) in prof:
            verts.append((x, y, z))
    faces = []
    for i in range(m - 1):
        faces.append((i, i + 1, m + i + 1, m + i))
    faces.append(tuple(range(m)))
    faces.append(tuple(reversed(range(m, 2 * m))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    pc.activate(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for poly in ob.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    pc.finalize(ob, 0.0)
    ob.data.materials.append(pc.make_material(mat))
    return ob


# =====================================================================
# CAAIRP  Tech Airport (control tower + snow quonset terminal + airfield apron)
# =====================================================================
def build_caairp():
    pc.reset_scene()
    SNOW = "IVORY_LIGHT"
    HAZ = "HAZARD"

    # ---- concrete slab
    pc.add_box("slab", (0, 0, 0.14), (15.4, 14.4, 0.28), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("deck", (0, 0, 0.30), (15.0, 14.0, 0.10), "CONCRETE", bevel=0.03)
    for i, (sx, sy, x, y) in enumerate(((4.8, 1.9, -5.3, -5.7), (3.2, 1.5, -6.2, 5.5), (2.6, 2.3, 6.0, 5.4), (1.9, 1.0, 6.0, -6.2))):
        pc.add_box("snow_%d" % i, (x, y, 0.365), (sx, sy, 0.05), SNOW)

    # ---- control tower (rear-left)
    TX, TY = -5.3, 3.4
    pc.add_box("tw_base", (TX, TY, 0.85), (3.5, 3.5, 1.0), "CONCRETE", bevel=0.06)
    pc.add_box("tw_base_snow", (TX, TY, 1.38), (3.58, 3.58, 0.10), SNOW)
    pc.add_box("tw_shaft", (TX, TY, 4.70), (2.3, 2.3, 6.6), "CONCRETE", bevel=0.05)
    for i, (ix, iy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        pc.add_box("tw_rib_%d" % i, (TX + ix * 1.02, TY + iy * 1.02, 4.70), (0.42, 0.42, 6.7), "CONCRETE_LIGHT", bevel=0.02)
    for k, z in enumerate((2.6, 4.1, 5.6, 7.1)):
        pc.add_box("tw_seam_%d" % k, (TX, TY, z), (2.34, 2.34, 0.10), "CONCRETE_DARK")
    # stacked red "163" on the -Y tower face
    ny = TY - 1.19
    seg_digit("num1", TX, 6.86, ny, 0.56, 0.80, 0.13, SEG7["1"])
    seg_digit("num6", TX, 5.98, ny, 0.56, 0.80, 0.13, SEG7["6"])
    seg_digit("num3", TX, 5.10, ny, 0.56, 0.80, 0.13, SEG7["3"])

    # observation cab (octagonal), red bands, dark glazing, snow cap
    oct_rot = (0, 0, r(22.5))
    pc.add_cyl("cab_floor", (TX, TY, 7.90), 1.90, 0.30, "STEEL_DARK", vertices=8, bevel=0.04, rot=oct_rot)
    pc.add_cyl("cab_body", (TX, TY, 9.15), 2.02, 1.90, "IVORY", vertices=8, rot=oct_rot)
    pc.add_cyl("cab_glass", (TX, TY, 9.20), 2.05, 0.66, "BLACK", vertices=8, rot=oct_rot)
    pc.add_cyl("cab_red_lo", (TX, TY, 8.42), 2.10, 0.34, "CRIMSON", vertices=8, bevel=0.03, rot=oct_rot)
    pc.add_cyl("cab_red_hi", (TX, TY, 9.98), 2.12, 0.32, "CRIMSON", vertices=8, bevel=0.03, rot=oct_rot)
    pc.add_cyl("cab_rim", (TX, TY, 10.22), 2.18, 0.18, "STEEL", vertices=8, rot=oct_rot)
    pc.add_cyl("cab_snow", (TX, TY, 10.40), 2.04, 0.22, SNOW, vertices=8, rot=oct_rot)
    pc.add_cyl("cab_drum", (TX, TY, 10.58), 0.90, 0.34, "STEEL_DARK", vertices=14)

    # radar dish + mast
    tilt = r(52)
    c = Vector((TX + 0.45, TY - 0.35, 11.05))
    d = Vector((math.sin(tilt), 0.0, math.cos(tilt)))
    pc.add_sphere("dish", c, 1.05, "STEEL_LIGHT", segments=18, rings=8, scale=(1, 1, 0.30), rot=(0, tilt, 0))
    pc.add_torus("dish_rim", c + d * 0.02, 1.03, 0.07, "STEEL_DARK", rot=(0, tilt, 0), major_segments=18, minor_segments=6)
    rod("dish_arm", c, c + d * 0.98, 0.05, "STEEL_DARK", vertices=8)
    pc.add_sphere("dish_feed", c + d * 0.98, 0.11, "STEEL_LIGHT", segments=8, rings=5)

    mx, my = TX - 0.55, TY + 0.45
    pc.add_cyl("mast", (mx, my, 11.85), 0.075, 3.0, "STEEL_LIGHT", vertices=10)
    pc.add_cyl("mast_base", (mx, my, 10.62), 0.20, 0.55, "STEEL_DARK", vertices=10)
    pc.add_sphere("mast_beacon", (mx, my, 13.38), 0.11, "CRIMSON", segments=8, rings=5)
    for k, (zz, ww) in enumerate(((11.7, 0.85), (12.4, 0.55), (13.0, 0.36))):
        pc.add_box("mast_bar_%d" % k, (mx, my, zz), (0.06, ww, 0.06), "STEEL_LIGHT")
    pc.add_cyl("mast_side", (TX + 0.75, TY + 0.55, 11.35), 0.045, 2.0, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("mast_side_tip", (TX + 0.75, TY + 0.55, 12.40), 0.08, "CRIMSON", segments=8, rings=5)

    # ---- quonset terminal (ridge along X, snow roof)
    T0X, T0Y = -0.3, 0.85
    L, R, ZS = 7.4, 2.75, 0.35 + 2.75
    pc.add_box("term_plinth", (T0X, T0Y, 0.52), (L + 0.3, 2 * R + 0.24, 0.34), "CONCRETE_DARK", bevel=0.05)
    pc.add_box("term_wall", (T0X, T0Y, (0.62 + ZS) / 2.0), (L - 0.10, 2 * R - 0.10, ZS - 0.62), "OLIVE_DARK", bevel=0.04)
    half_tube("term_roof", T0X, T0Y, ZS, R, L, "WHITE", n=14)
    for k, hx in enumerate((-2.3, 0.0, 2.3)):
        half_tube("term_hoop_%d" % k, T0X + hx, T0Y, ZS, R + 0.035, 0.26, SNOW, n=14)
    half_tube("term_gable", T0X + L / 2.0 + 0.05, T0Y, ZS, R + 0.03, 0.24, "IVORY", n=14)
    # snow cap / drift on roof top + red edge trim
    pc.add_box("term_snow_ridge", (T0X, T0Y, ZS + R + 0.01), (L - 0.7, 0.75, 0.10), SNOW, bevel=0.04)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        pc.add_box("term_red_%d" % i, (T0X + sx * (L / 2.0 - 0.04), T0Y + sy * (R - 0.22), 1.65),
                   (0.22, 0.30, 2.55), "CRIMSON", bevel=0.02)
    pc.add_box("term_red_ridge_f", (T0X + L / 2.0 + 0.18, T0Y, ZS + R - 0.05), (0.34, 0.9, 0.20), "CRIMSON")
    # front gable door + light
    FX = T0X + L / 2.0
    pc.add_box("term_door_frame", (FX + 0.10, T0Y + 0.55, 1.62), (0.28, 1.95, 2.35), "STEEL_DARK", bevel=0.03)
    pc.add_box("term_door", (FX + 0.22, T0Y + 0.55, 1.55), (0.12, 1.65, 2.10), "BLACK")
    pc.add_box("term_door_bar", (FX + 0.30, T0Y + 0.55, 1.02), (0.07, 1.65, 0.14), "STEEL_LIGHT")
    pc.add_box("term_door_lamp", (FX + 0.24, T0Y + 0.55, 2.92), (0.14, 0.95, 0.16), "CYAN_LIGHT")
    pc.add_cyl("term_door_win", (FX + 0.16, T0Y + 0.55, 2.58), 0.34, 0.22, "GLASS", axis="X", vertices=12)
    # side windows (both long walls)
    for side, sy in ((0, 1), (1, -1)):
        for k in range(5):
            wx = T0X - 2.45 + 1.22 * k
            pc.add_box("term_winf_%d_%d" % (side, k), (wx, T0Y + sy * (R - 0.02), 1.95), (0.95, 0.14, 1.05), "STEEL_DARK")
            pc.add_box("term_wing_%d_%d" % (side, k), (wx, T0Y + sy * (R + 0.05), 1.95), (0.76, 0.10, 0.86), "BLACK")
    # short annex on left gable
    pc.add_box("annex", (T0X - L / 2.0 - 0.55, T0Y, 1.15), (1.35, 2.2, 1.45), "OLIVE_DARK", bevel=0.05)
    pc.add_box("annex_roof", (T0X - L / 2.0 - 0.55, T0Y, 1.97), (1.55, 2.45, 0.22), SNOW, bevel=0.04)
    pc.add_box("annex_win", (T0X - L / 2.0 - 0.55, T0Y - 1.12, 1.40), (0.8, 0.10, 0.55), "BLACK")

    # ---- red/white striped kiosk at tower foot
    KX, KY = -3.75, -1.75
    pc.add_box("kiosk_body", (KX, KY, 1.22), (2.0, 1.85, 1.75), "IVORY_LIGHT", bevel=0.04)
    for k in range(3):
        pc.add_box("kiosk_red_a_%d" % k, (KX - 0.55 + 0.55 * k, KY - 0.94, 1.22), (0.28, 0.08, 1.72), "CRIMSON")
        pc.add_box("kiosk_red_b_%d" % k, (KX + 1.02, KY - 0.55 + 0.55 * k, 1.22), (0.08, 0.28, 1.72), "CRIMSON")
    pc.add_box("kiosk_skirt", (KX, KY, 0.42), (2.12, 1.97, 0.18), "CRIMSON")
    pc.add_box("kiosk_win", (KX + 0.30, KY - 0.95, 1.55), (0.70, 0.06, 0.62), "BLACK")
    pc.add_box("kiosk_roof", (KX, KY, 2.24), (2.35, 2.20, 0.24), SNOW, bevel=0.05)
    pc.add_box("kiosk_roof_trim", (KX, KY, 2.10), (2.18, 2.03, 0.10), "CRIMSON")

    # ---- apron with circular landing pads
    pc.add_box("apron", (3.05, -4.5, 0.362), (8.5, 4.9, 0.04), "CONCRETE_LIGHT")
    pads = ((1.0, -4.6), (4.95, -4.6), (5.25, -0.65))
    for i, (cx, cy) in enumerate(pads):
        pc.add_cyl("pad_%d" % i, (cx, cy, 0.392), 1.50, 0.05, "CONCRETE_LIGHT", vertices=24)
        pc.add_torus("pad_ring_%d" % i, (cx, cy, 0.425), 1.32, 0.075, HAZ, major_segments=24, minor_segments=6)
        pc.add_box("pad_plane_a_%d" % i, (cx, cy, 0.435), (1.85, 0.15, 0.03), "WHITE", rot=(0, 0, r(45)))
        pc.add_box("pad_plane_b_%d" % i, (cx, cy, 0.435), (1.85, 0.15, 0.03), "WHITE", rot=(0, 0, r(-45)))
        pc.add_box("pad_plane_c_%d" % i, (cx, cy, 0.44), (0.52, 0.52, 0.03), "WHITE", rot=(0, 0, r(45)))
        pc.add_box("pad_plane_d_%d" % i, (cx, cy, 0.44), (0.95, 0.12, 0.03), "WHITE", rot=(0, 0, r(0)))
    # perimeter lights / bollards
    lights = [(6.95, 6.45), (6.95, -6.45), (-6.9, -6.5), (2.55, -3.0), (5.55, -2.55), (-0.65, -3.0), (4.0, -6.45), (6.75, -3.7), (6.9, 2.3)]
    for i, (bx, by) in enumerate(lights):
        bollard("bol_%d" % i, bx, by)
    pc.add_box("apron_haz", (3.05, -2.22, 0.40), (8.1, 0.16, 0.05), HAZ)

    # ---- rooftop flagpole (front of quonset)
    FLX, FLY = T0X + 1.85, T0Y
    FZ = ZS + R - 0.08
    pc.add_cyl("flag_foot", (FLX, FLY, FZ + 0.10), 0.18, 0.30, "STEEL_DARK", vertices=10)
    pc.add_cyl("flag_pole", (FLX, FLY, FZ + 2.30), 0.055, 4.4, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("flag_finial", (FLX, FLY, FZ + 4.56), 0.10, "GOLD", segments=10, rings=6)
    yellow_flag("ff", FLX, FLY, FZ + 3.85)

    pc.finish_asset("caairp", out_root=OUT_ROOT, preview_size=(900, 900))
    report("caairp")


# =====================================================================
# CAHOSP  Old Civilian Hospital (multi-wing concrete block + roof helipad)
# =====================================================================
def wing(tag, cx, cy, sx, sy, h, z0=0.25, mat="CONCRETE", glass="GLASS"):
    zc = z0 + h / 2.0
    pc.add_box(tag + "_body", (cx, cy, zc), (sx, sy, h), mat, bevel=0.05)
    for i, (ix, iy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        pc.add_box(tag + "_pil_%d" % i, (cx + ix * (sx / 2.0 - 0.20), cy + iy * (sy / 2.0 - 0.20), zc),
                   (0.52, 0.52, h + 0.05), "CONCRETE_LIGHT", bevel=0.02)
    top = z0 + h
    pc.add_box(tag + "_roof", (cx, cy, top + 0.07), (sx + 0.18, sy + 0.18, 0.16), "IVORY_LIGHT", bevel=0.04)
    zt = top + 0.16
    for k, (ox, oy, lx, ly) in enumerate(((0, sy / 2.0 + 0.02, sx + 0.26, 0.12), (0, -sy / 2.0 - 0.02, sx + 0.26, 0.12),
                                           (sx / 2.0 + 0.02, 0, 0.12, sy + 0.26), (-sx / 2.0 - 0.02, 0, 0.12, sy + 0.26))):
        pc.add_box(tag + "_trim_%d" % k, (cx + ox, cy + oy, zt), (lx, ly, 0.12), "CRIMSON")
    nf = int((h - 1.7) / 1.7)
    for f in range(nf):
        wz = z0 + 1.50 + f * 1.7
        pc.add_box(tag + "_wa%d" % f, (cx, cy + sy / 2.0 + 0.03, wz), (sx - 1.0, 0.10, 0.62), glass)
        pc.add_box(tag + "_wb%d" % f, (cx, cy - sy / 2.0 - 0.03, wz), (sx - 1.0, 0.10, 0.62), glass)
        pc.add_box(tag + "_wc%d" % f, (cx + sx / 2.0 + 0.03, cy, wz), (0.10, sy - 1.0, 0.62), glass)
        pc.add_box(tag + "_wd%d" % f, (cx - sx / 2.0 - 0.03, cy, wz), (0.10, sy - 1.0, 0.62), glass)
    mz = z0 + 1.10 + (h - 1.9) / 2.0
    mh = h - 1.9
    for yy in (1, -1):
        n = 3 if sx > 4.8 else 2
        for i in range(n):
            mx = cx + (i + 1) * (sx - 1.3) / (n + 1) - (sx - 1.3) / 2.0
            pc.add_box(tag + "_my%s_%d" % ("p" if yy > 0 else "n", i), (mx, cy + yy * (sy / 2.0 + 0.06), mz),
                       (0.26, 0.20, mh), "CONCRETE_LIGHT")
    for xx in (1, -1):
        n = 3 if sy > 4.8 else 2
        for i in range(n):
            my = cy + (i + 1) * (sy - 1.3) / (n + 1) - (sy - 1.3) / 2.0
            pc.add_box(tag + "_mx%s_%d" % ("p" if xx > 0 else "n", i), (cx + xx * (sx / 2.0 + 0.06), my, mz),
                       (0.20, 0.26, mh), "CONCRETE_LIGHT")
    return top


def red_dome(name, x, y, z, rad=0.42):
    pc.add_cyl(name + "_base", (x, y, z + 0.12), rad * 1.10, 0.24, "STEEL_DARK", vertices=12)
    pc.add_sphere(name, (x, y, z + 0.26), rad, "CRIMSON", segments=14, rings=7, scale=(1, 1, 0.78))


def hvac(tag, x, y, z, sx, sy, sz, mat="IVORY_LIGHT"):
    pc.add_box(tag, (x, y, z + sz / 2.0), (sx, sy, sz), mat, bevel=0.05)
    pc.add_box(tag + "_cap", (x, y, z + sz + 0.07), (sx + 0.16, sy + 0.16, 0.14), "IVORY_DARK", bevel=0.03)


def red_cross(tag, x, y, z, face="Y", s=1.0, t=0.14):
    a = 0.55 * s
    b = 1.65 * s
    if face == "Y":
        pc.add_box(tag + "_v", (x, y, z), (a, t, b), "CRIMSON")
        pc.add_box(tag + "_h", (x, y - 0.008, z), (b, t, a), "CRIMSON")
    else:
        pc.add_box(tag + "_v", (x, y, z), (t, a, b), "CRIMSON")
        pc.add_box(tag + "_h", (x + (0.008 if x > 0 else -0.008), y, z), (t, b, a), "CRIMSON")


def canopy(tag, x, y, w, d, z=2.35, front=-1):
    pc.add_box(tag + "_roof", (x, y, z), (w, d, 0.22), "IVORY_LIGHT", bevel=0.05)
    pc.add_box(tag + "_edge", (x, y + front * (d / 2.0 + 0.01), z - 0.04), (w + 0.08, 0.10, 0.24), "CRIMSON")
    for i, ix in enumerate((-1, 1)):
        pc.add_box(tag + "_post_%d" % i, (x + ix * (w / 2.0 - 0.22), y + front * (d / 2.0 - 0.20), (z + 0.25) / 2.0),
                   (0.16, 0.16, z - 0.25), "STEEL")
    pc.add_box(tag + "_snow", (x, y, z + 0.14), (w - 0.15, d - 0.15, 0.08), "WHITE")


def build_cahosp():
    pc.reset_scene()

    # ---- plinth
    pc.add_box("plinth", (0.0, 0.0, 0.125), (22.4, 13.8, 0.25), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("plinth_top", (0.0, 0.0, 0.26), (21.9, 13.3, 0.04), "CONCRETE")
    Z0 = 0.25

    # ---- wings
    t1 = wing("w1", -7.6, 2.6, 5.0, 5.2, 12.4, z0=Z0)
    t2 = wing("w2", -7.6, -2.5, 4.6, 5.2, 10.2, z0=Z0)
    t3 = wing("w3", -2.4, -1.6, 5.2, 5.6, 10.6, z0=Z0)
    t4 = wing("w4", -2.0, 3.2, 5.2, 4.0, 8.4, z0=Z0)
    t5 = wing("w5", 3.6, -2.0, 6.0, 5.6, 11.2, z0=Z0)
    t6 = wing("w6", 4.4, 2.8, 5.4, 4.4, 8.6, z0=Z0)
    t7 = wing("w7", 8.4, -0.6, 3.6, 6.2, 9.2, z0=Z0)

    # ---- roof helipad on tallest wing (w1)
    HZ = t1 + 0.23
    pc.add_cyl("heli_disc", (-7.6, 2.6, HZ + 0.09), 2.16, 0.18, "IVORY_LIGHT", vertices=24, bevel=0.03)
    pc.add_torus("heli_ring_blue", (-7.6, 2.6, HZ + 0.20), 1.88, 0.10, "ALLIED_BLUE", major_segments=24, minor_segments=6)
    pc.add_torus("heli_ring_cyan", (-7.6, 2.6, HZ + 0.21), 1.38, 0.08, "CYAN", major_segments=24, minor_segments=6)
    pc.add_cyl("heli_center", (-7.6, 2.6, HZ + 0.20), 1.30, 0.05, "ALLIED_BLUE_DARK", vertices=24)
    pc.add_box("heli_h_l", (-7.6 - 0.46, 2.6, HZ + 0.26), (0.30, 0.10, 1.34), "WHITE")
    pc.add_box("heli_h_r", (-7.6 + 0.46, 2.6, HZ + 0.26), (0.30, 0.10, 1.34), "WHITE")
    pc.add_box("heli_h_c", (-7.6, 2.6, HZ + 0.26), (0.92, 0.10, 0.28), "WHITE")
    for k, (dx, dy) in enumerate(((1.70, 1.70), (1.70, -1.70), (-1.70, 1.70), (-1.70, -1.70))):
        pc.add_box("heli_tick_%d" % k, (-7.6 + dx * 0.94, 2.6 + dy * 0.94, HZ + 0.21), (0.46, 0.46, 0.05), "CYAN_LIGHT",
                   rot=(0, 0, r(45)))

    # ---- red crosses on facades
    red_cross("cross_w3", -2.4, -1.6 - 2.8 - 0.10, 4.95, face="Y", s=1.0, t=0.16)
    red_cross("cross_w7", 8.4 + 1.8 + 0.10, -0.6, 5.05, face="X", s=0.85, t=0.16)
    red_cross("cross_w2", -7.6 - 2.3 - 0.10, -2.5, 6.3, face="X", s=0.7, t=0.14)

    # ---- entrance canopies + doors
    canopy("can_w3", -2.4, -1.6 - 2.8 - 0.95, 2.7, 1.9, z=2.45, front=-1)
    pc.add_box("door_w3", (-2.4, -1.6 - 2.8 - 0.05, 1.25), (1.5, 0.14, 1.9), "BLACK")
    pc.add_box("door_w3_lamp", (-2.4, -1.6 - 2.8 - 0.12, 2.15), (0.9, 0.10, 0.14), "CYAN_LIGHT")
    canopy("can_w2", -7.6, -2.5 - 2.6 - 0.85, 2.3, 1.7, z=2.35, front=-1)
    pc.add_box("door_w2", (-7.6, -2.5 - 2.6 - 0.05, 1.25), (1.3, 0.14, 1.9), "BLACK")
    pc.add_box("can_w5", (3.6, -2.0 - 2.8 - 0.75, 2.60), (2.4, 1.5, 0.20), "IVORY_LIGHT", bevel=0.04)
    pc.add_box("can_w5_edge", (3.6, -2.0 - 2.8 - 1.50, 2.55), (2.5, 0.10, 0.22), "CRIMSON")
    for k, ix in enumerate((-1, 1)):
        pc.add_box("can_w5_post_%d" % k, (3.6 + ix * 0.95, -2.0 - 2.8 - 1.30, 1.32), (0.16, 0.16, 2.15), "STEEL")
    pc.add_box("door_w5", (3.6, -2.0 - 2.8 - 0.05, 1.25), (1.4, 0.14, 1.9), "BLACK")
    canopy("can_w1", -7.6 - 2.5 - 0.80, 2.6, 1.7, 2.5, z=2.40, front=-1)
    pc.add_box("door_w1", (-7.6 - 2.5 - 0.05, 2.6, 1.25), (0.14, 1.4, 1.9), "BLACK")

    # ---- rooftop HVAC / vents / red domes
    hvac("hvac_w1", -5.75, 4.35, t1 + 0.15, 1.15, 0.95, 0.85)
    hvac("hvac_w5a", 2.05, -1.15, t5 + 0.15, 1.65, 1.10, 0.85)
    hvac("hvac_w5b", 5.15, -3.60, t5 + 0.15, 1.15, 0.90, 0.65, "CONCRETE_LIGHT")
    hvac("hvac_w2", -8.55, -3.45, t2 + 0.15, 1.15, 0.85, 0.75)
    hvac("hvac_w3", -3.65, -2.35, t3 + 0.15, 1.00, 0.85, 0.65)
    hvac("hvac_w6", 5.65, 3.85, t6 + 0.15, 0.95, 0.80, 0.70)
    hvac("hvac_w7", 8.75, 1.35, t7 + 0.15, 0.90, 0.85, 0.65)
    red_dome("rd_w4a", -2.85, 3.45, t4 + 0.15, 0.42)
    red_dome("rd_w4b", -1.15, 3.00, t4 + 0.15, 0.42)
    red_dome("rd_w6a", 3.55, 2.95, t6 + 0.15, 0.40)
    red_dome("rd_w6b", 2.55, 3.55, t6 + 0.15, 0.34)
    red_dome("rd_w5", 1.45, -3.35, t5 + 0.15, 0.38)
    red_dome("rd_w2", -6.85, -1.55, t2 + 0.15, 0.34)
    red_dome("rd_w7", 9.30, -2.35, t7 + 0.15, 0.34)
    # roof snow drift patches
    for i, (x, y, z, sx, sy) in enumerate(((-6.2, 1.6, t1 + 0.16, 1.9, 1.2), (3.0, -3.3, t5 + 0.16, 2.2, 1.3),
                                            (-7.9, -3.7, t2 + 0.16, 1.8, 1.1), (4.0, 3.7, t6 + 0.16, 1.8, 1.0),
                                            (8.6, -1.7, t7 + 0.16, 1.3, 1.6), (-2.0, 4.0, t4 + 0.16, 2.0, 1.0))):
        pc.add_box("roof_snow_%d" % i, (x, y, z + 0.02), (sx, sy, 0.08), "WHITE", bevel=0.04)
    # antenna on w7
    pc.add_cyl("ant_w7", (9.35, 0.85, t7 + 1.45), 0.05, 2.8, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("ant_w7_tip", (9.35, 0.85, t7 + 2.88), 0.09, "CRIMSON", segments=8, rings=5)

    # ---- flagpole with yellow flag (right side)
    FX, FY = 10.55, 5.85
    pc.add_box("flag_base", (FX, FY, 0.65), (0.7, 0.7, 1.3), "CONCRETE", bevel=0.06)
    pc.add_cyl("flag_pole", (FX, FY, 7.75), 0.085, 14.3, "STEEL_LIGHT", vertices=10)
    pc.add_sphere("flag_finial", (FX, FY, 14.95), 0.13, "GOLD", segments=10, rings=6)
    yellow_flag("hf", FX, FY, 14.0, w=1.35, h=0.78)

    # ---- snow piles on plinth
    for i, (x, y, sx, sy) in enumerate(((8.4, -6.2, 2.2, 0.8), (-10.0, -6.2, 1.8, 0.8), (10.2, -5.0, 0.9, 1.8), (-9.9, 6.1, 1.6, 0.7))):
        pc.add_box("snow_pile_%d" % i, (x, y, 0.33), (sx, sy, 0.14), "IVORY_LIGHT", bevel=0.05)

    pc.finish_asset("cahosp", out_root=OUT_ROOT)
    report("cahosp")


# =====================================================================
# CASLAB  Tech Secret Lab (round base + domed lab + red segmented arches)
# =====================================================================
def build_caslab():
    pc.reset_scene()
    SNOW = "IVORY_LIGHT"

    # ---- round snow-covered base
    pc.add_cyl("slab", (0, 0, 0.17), 5.30, 0.34, "CONCRETE_LIGHT", vertices=28, bevel=0.05)
    pc.add_cyl("slab_snow", (0, 0, 0.385), 5.02, 0.09, SNOW, vertices=28)

    # ---- stepped lower block
    pc.add_box("plinth", (0, 0, 0.70), (7.3, 6.5, 0.56), "GRIME", bevel=0.06)
    pc.add_box("base_block", (0, 0, 1.60), (6.8, 6.0, 1.44), "CONCRETE_DARK", bevel=0.05)
    for i, (ix, iy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        pc.add_box("base_pier_%d" % i, (ix * 3.08, iy * 2.72, 1.60), (0.62, 0.62, 1.44), "CONCRETE_DARK", bevel=0.03)
    pc.add_box("ledge1", (0, 0, 2.44), (7.25, 6.45, 0.22), "KHAKI", bevel=0.04)
    # snow on ledge1 (front + back + sides)
    pc.add_box("ledge1_snow_f", (0, -3.05, 2.57), (6.7, 0.52, 0.07), SNOW, bevel=0.03)
    pc.add_box("ledge1_snow_b", (0, 3.05, 2.57), (6.2, 0.52, 0.07), SNOW, bevel=0.03)
    for k, ix in enumerate((-1, 1)):
        pc.add_box("ledge1_snow_s%d" % k, (ix * 3.42, -0.7, 2.57), (0.46, 4.1, 0.07), SNOW, bevel=0.03)
    # stone band seam on base block
    pc.add_box("base_seam", (0, 0, 1.66), (6.84, 6.04, 0.10), "GRIME")

    # ---- upper block + cornice
    pc.add_box("mid_block", (0, 0.20, 3.65), (5.8, 5.2, 2.20), "CONCRETE_DARK", bevel=0.05)
    for i, (ix, iy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        pc.add_box("mid_pier_%d" % i, (ix * 2.68, 0.20 + iy * 2.38, 3.65), (0.44, 0.44, 2.20), "KHAKI", bevel=0.02)
    pc.add_box("mid_seam", (0, 0.20, 3.72), (5.84, 5.24, 0.10), "GRIME")
    pc.add_box("cornice", (0, 0.20, 4.86), (6.30, 5.70, 0.24), "KHAKI", bevel=0.04)
    pc.add_box("cornice_snow_f", (0, 0.20 - 2.57, 5.01), (5.7, 0.52, 0.07), SNOW, bevel=0.03)
    pc.add_box("cornice_snow_b", (0, 0.20 + 2.57, 5.01), (5.2, 0.52, 0.07), SNOW, bevel=0.03)
    for k, ix in enumerate((-1, 1)):
        pc.add_box("cornice_snow_s%d" % k, (ix * 2.88, 0.2, 5.01), (0.46, 4.6, 0.07), SNOW, bevel=0.03)

    # ---- blue-violet grid window on mid block (-Y front)
    GX, GZ, GY = -1.25, 3.62, 0.20 - 2.60
    pc.add_box("bw_panel", (GX, GY - 0.03, GZ), (1.72, 0.12, 1.92), "ALLIED_BLUE_LIGHT")
    pc.add_box("bw_frame_t", (GX, GY - 0.06, GZ + 1.04), (2.02, 0.18, 0.16), "KHAKI")
    pc.add_box("bw_frame_b", (GX, GY - 0.06, GZ - 1.04), (2.02, 0.18, 0.16), "KHAKI")
    pc.add_box("bw_frame_l", (GX - 0.94, GY - 0.06, GZ), (0.16, 0.18, 2.24), "KHAKI")
    pc.add_box("bw_frame_r", (GX + 0.94, GY - 0.06, GZ), (0.16, 0.18, 2.24), "KHAKI")
    for k in range(3):
        pc.add_box("bw_mv_%d" % k, (GX - 0.42 + 0.42 * k, GY - 0.105, GZ), (0.07, 0.07, 1.92), "IVORY_LIGHT")
    for k in range(4):
        pc.add_box("bw_mh_%d" % k, (GX, GY - 0.105, GZ - 0.60 + 0.40 * k), (1.72, 0.07, 0.07), "IVORY_LIGHT")

    # ---- lower blue grid door/window on base block (-Y)
    DZ, DY = 1.62, -3.03
    pc.add_box("bd_panel", (-1.75, DY, DZ), (0.98, 0.12, 1.20), "ALLIED_BLUE_LIGHT")
    pc.add_box("bd_t", (-1.75, DY - 0.04, DZ + 0.68), (1.24, 0.16, 0.14), "KHAKI")
    pc.add_box("bd_b", (-1.75, DY - 0.04, DZ - 0.68), (1.24, 0.16, 0.14), "KHAKI")
    pc.add_box("bd_l", (-1.75 - 0.57, DY - 0.04, DZ), (0.14, 0.16, 1.44), "KHAKI")
    pc.add_box("bd_r", (-1.75 + 0.57, DY - 0.04, DZ), (0.14, 0.16, 1.44), "KHAKI")
    pc.add_box("bd_mv", (-1.75, DY - 0.075, DZ), (0.07, 0.07, 1.20), "IVORY_LIGHT")
    for k in range(2):
        pc.add_box("bd_mh_%d" % k, (-1.75, DY - 0.075, DZ - 0.20 + 0.40 * k), (0.98, 0.07, 0.07), "IVORY_LIGHT")
    pc.add_box("front_step", (-1.75, -3.48, 0.58), (1.5, 0.8, 0.30), "IVORY_LIGHT", bevel=0.04)

    # ---- central dome on drum
    DCX, DCY = 0.0, 0.20
    pc.add_cyl("dome_drum", (DCX, DCY, 5.20), 2.24, 0.42, "STEEL_DARK", vertices=24, bevel=0.03)
    pc.add_sphere("dome", (DCX, DCY, 5.38), 2.10, "CONCRETE_LIGHT", segments=24, rings=12, scale=(1, 1, 0.86))
    pc.add_torus("dome_ring_lo", (DCX, DCY, 5.95), 1.93, 0.075, "STEEL_DARK", major_segments=24, minor_segments=6)
    pc.add_torus("dome_ring_hi", (DCX, DCY, 6.55), 1.42, 0.065, "STEEL_DARK", major_segments=20, minor_segments=6)
    ring_x("dome_rib_xz", (DCX, DCY, 5.40), 2.07, "STEEL_DARK", minor=0.06, maj_seg=24, plane="XZ")
    ring_x("dome_rib_yz", (DCX, DCY, 5.40), 2.07, "STEEL_DARK", minor=0.06, maj_seg=24, plane="YZ")
    pc.add_sphere("dome_top", (DCX, DCY, 7.18), 0.28, "STEEL_DARK", segments=12, rings=6)
    # violet-blue roof window on the front face of the dome
    pc.add_box("dome_win", (0.35, DCY - 1.68, 6.50), (0.82, 0.14, 0.92), "ALLIED_BLUE", rot=(r(44), 0, 0))
    pc.add_box("dome_win_f", (0.35, DCY - 1.72, 6.53), (0.98, 0.10, 0.12), "IVORY_LIGHT", rot=(r(44), 0, 0))
    pc.add_box("dome_win_c", (0.35, DCY - 1.72, 6.53), (0.12, 0.10, 1.08), "IVORY_LIGHT", rot=(r(44), 0, 0))

    # ---- red segmented arches over the dome
    def red_arch(tag, Rr, cy, a0, a1, n, tl, th, dp):
        for i in range(n):
            a = r(a0 + (a1 - a0) * (i + 0.5) / n)
            px = Rr * math.cos(a)
            pz = 5.42 + Rr * math.sin(a)
            mat = "CRIMSON" if i % 2 == 0 else "CRIMSON_LIGHT"
            if i % 5 == 4:
                mat = "CRIMSON_DARK"
            pc.add_box("%s_%d" % (tag, i), (px, cy, pz), (tl, dp, th), mat, bevel=0.05, rot=(0, math.pi / 2.0 - a, 0))

    red_arch("arch_out", 2.95, DCY - 0.18, -12, 192, 14, 0.64, 0.46, 0.52)
    red_arch("arch_in", 2.42, DCY + 0.34, 4, 176, 11, 0.56, 0.40, 0.46)
    for k, ix in enumerate((-1, 1)):
        pc.add_box("arch_foot_%d" % k, (ix * 2.88, DCY - 0.18, 4.93), (0.56, 0.66, 0.46), "STEEL_DARK", bevel=0.04)

    # ---- cylindrical tank on the right
    TX, TY = 3.55, 1.00
    pc.add_cyl("tank_base", (TX, TY, 0.56), 1.24, 0.30, "STEEL_DARK", vertices=20, bevel=0.03)
    pc.add_cyl("tank_body", (TX, TY, 1.95), 1.10, 2.52, "CONCRETE_DARK", vertices=20, bevel=0.04)
    pc.add_cyl("tank_band_lo", (TX, TY, 1.20), 1.14, 0.24, "KHAKI", vertices=20)
    pc.add_cyl("tank_band_hi", (TX, TY, 2.92), 1.14, 0.22, "IVORY_DARK", vertices=20)
    pc.add_sphere("tank_dome", (TX, TY, 3.20), 1.10, "CONCRETE_LIGHT", segments=20, rings=9, scale=(1, 1, 0.62))
    pc.add_torus("tank_dome_ring", (TX, TY, 3.24), 1.08, 0.085, "STEEL_DARK", major_segments=20, minor_segments=6)
    pc.add_cyl("tank_vent", (TX, TY, 3.94), 0.20, 0.38, "STEEL_DARK", vertices=12)
    pc.add_sphere("tank_vent_cap", (TX, TY, 4.16), 0.24, "STEEL_LIGHT", segments=12, rings=6, scale=(1, 1, 0.5))

    # ---- low front hemisphere dome with posts
    LX, LY = 1.55, -2.72
    pc.add_cyl("hd_drum", (LX, LY, 0.68), 1.62, 0.52, "CONCRETE_DARK", vertices=24, bevel=0.04)
    pc.add_sphere("hd_dome", (LX, LY, 0.92), 1.55, "CONCRETE_LIGHT", segments=24, rings=10, scale=(1, 1, 0.80))
    pc.add_torus("hd_ring", (LX, LY, 0.95), 1.56, 0.09, "STEEL_DARK", major_segments=24, minor_segments=6)
    ring_x("hd_rib_xz", (LX, LY, 0.94), 1.52, "STEEL_DARK", minor=0.055, maj_seg=24, plane="XZ")
    ring_x("hd_rib_yz", (LX, LY, 0.94), 1.52, "STEEL_DARK", minor=0.055, maj_seg=24, plane="YZ")
    pc.add_torus("hd_lat", (LX, LY, 1.56), 1.13, 0.055, "STEEL_DARK", major_segments=20, minor_segments=6)
    for i in range(10):
        a = i * 2.0 * math.pi / 10.0
        pc.add_box("hd_post_%d" % i, (LX + math.cos(a) * 1.62, LY + math.sin(a) * 1.62, 0.98), (0.20, 0.20, 0.34), SNOW,
                   bevel=0.03, rot=(0, 0, a))

    # ---- red posts on the slab, front-left (outside the building plinth)
    for i, (bx, by) in enumerate(((-4.05, -2.55), (-3.25, -3.55), (-4.30, -1.75))):
        pc.add_box("redpost_%d" % i, (bx, by, 0.86), (0.28, 0.28, 0.88), "CRIMSON", bevel=0.03)
        pc.add_box("redpost_cap_%d" % i, (bx, by, 1.33), (0.34, 0.34, 0.10), "CRIMSON_LIGHT")

    # ---- small roof vents / snow greebles
    pc.add_box("vent_a", (-2.75, -2.20, 5.14), (0.48, 0.48, 0.42), SNOW, bevel=0.04)
    pc.add_box("vent_b", (2.60, 2.40, 5.14), (0.42, 0.42, 0.38), "IVORY_DARK", bevel=0.04)
    pc.add_box("vent_c", (2.75, -2.35, 5.12), (0.36, 0.36, 0.30), SNOW, bevel=0.03)
    pc.add_box("snow_drift_a", (-3.9, 2.6, 0.50), (1.5, 1.3, 0.20), SNOW, bevel=0.06)
    pc.add_box("snow_drift_b", (3.9, -2.4, 0.48), (1.2, 1.4, 0.16), SNOW, bevel=0.06)

    # ---- flagpole rising from behind the dome
    FX, FY = -0.25, 1.50
    pc.add_cyl("flag_pole", (FX, FY, 8.25), 0.055, 6.5, "STEEL_LIGHT", vertices=8)
    pc.add_sphere("flag_finial", (FX, FY, 11.56), 0.10, "GOLD", segments=10, rings=6)
    yellow_flag("sf", FX, FY, 10.80, w=1.20, h=0.72)

    pc.finish_asset("caslab", out_root=OUT_ROOT)
    report("caslab")


if __name__ == "__main__":
    which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    builds = [("caairp", build_caairp), ("cahosp", build_cahosp), ("caslab", build_caslab)]
    for key, fn in builds:
        if not which or key in which:
            fn()
