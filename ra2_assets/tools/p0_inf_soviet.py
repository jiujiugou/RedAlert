"""P0 Soviet infantry (static standing): s_rifleman, s_grenadier, s_rocket, s_engineer."""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

R = math.radians
UPPER_ARM = 0.29
FORE_ARM = 0.25
SHOULDER_L = (0.0, 0.222, 1.432)
SHOULDER_R = (0.0, -0.222, 1.432)


def mat_assign(ob, mat):
    ob.data.materials.append(pc.make_material(mat))
    return ob


def add_frustum(name, loc, bottom, top, height, mat, bevel=0.0, rot=(0.0, 0.0, 0.0)):
    bx, by = bottom
    tx, ty = top
    h = height / 2.0
    verts = [
        (-bx / 2, -by / 2, -h), (bx / 2, -by / 2, -h), (bx / 2, by / 2, -h), (-bx / 2, by / 2, -h),
        (-tx / 2, -ty / 2, h), (tx / 2, -ty / 2, h), (tx / 2, ty / 2, h), (-tx / 2, ty / 2, h),
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    pc.activate(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    pc.finalize(ob, bevel)
    mat_assign(ob, mat)
    return ob


def basis(p0, p1, normal=(0.0, 0.0, 1.0)):
    p0 = Vector(p0)
    p1 = Vector(p1)
    z = (p1 - p0).normalized()
    n = Vector(normal)
    y = n - n.dot(z) * z
    if y.length < 1e-4:
        n = Vector((1.0, 0.0, 0.0))
        y = n - n.dot(z) * z
    y.normalize()
    x = y.cross(z)
    e = Matrix((x, y, z)).transposed().to_euler()
    return p0, p1, x, y, z, e


def seg_cone(name, a, b, r1, r2, mat, verts=12):
    a = Vector(a)
    b = Vector(b)
    d = b - a
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized()).to_euler()
    return pc.add_cone(name, (a + b) * 0.5, r1, r2, d.length, mat, rot=rot, vertices=verts)


def seg_cyl(name, a, b, radius, mat, verts=14, bevel=0.0):
    a = Vector(a)
    b = Vector(b)
    d = b - a
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized()).to_euler()
    return pc.add_cyl(name, (a + b) * 0.5, radius, d.length, mat, rot=rot, vertices=verts, bevel=bevel)


def bar(name, p0, p1, sx, sy, mat, t0=0.0, t1=1.0, ox=0.0, oy=0.0, normal=(0.0, 0.0, 1.0), bevel=0.0):
    a, b, x, y, z, e = basis(p0, p1, normal)
    tm = (t0 + t1) * 0.5
    c = a + (b - a) * tm + x * ox + y * oy
    return pc.add_box(name, c, (sx, sy, (t1 - t0) * (b - a).length), mat, bevel, rot=e)


def solve_elbow(shoulder, target, hint, a=UPPER_ARM, b=FORE_ARM):
    s = Vector(shoulder)
    t = Vector(target)
    d = t - s
    dist = min(d.length, a + b - 0.005)
    u = d.normalized()
    t_adj = s + u * dist
    x = (dist * dist + a * a - b * b) / (2.0 * dist)
    h = math.sqrt(max(a * a - x * x, 0.0))
    hint = Vector(hint)
    perp = hint - u * hint.dot(u)
    if perp.length < 1e-5:
        perp = Vector((1.0, 0.0, 0.0)) - u * u.x
    perp.normalize()
    return s + u * x + perp * h, t_adj


def build_legs(trouser="OLIVE", boot="BLACK", sole="RUBBER"):
    for tag, s, fx, yaw_deg in (("L", 1.0, 0.055, 9.0), ("R", -1.0, -0.05, -9.0)):
        fy = s * 0.135
        yaw = R(yaw_deg)
        cy, sy = math.cos(yaw), math.sin(yaw)
        hip = Vector((0.0, s * 0.105, 0.95))
        knee = Vector((fx * 0.75, fy, 0.535))
        top = Vector((fx - 0.012, fy, 0.385))
        seg_cone(f"{tag}_thigh", knee, hip, 0.09, 0.11, trouser)
        pc.add_sphere(f"{tag}_knee", knee, 0.092, trouser, segments=14, rings=8)
        seg_cone(f"{tag}_shin", top, knee, 0.082, 0.09, trouser)
        seg_cyl(f"{tag}_boot_shaft", Vector((fx - 0.012, fy, 0.10)), top, 0.081, boot, verts=14)
        pc.add_torus(f"{tag}_boot_cuff", (fx - 0.012, fy, 0.375), 0.083, 0.02, boot)
        bx, by = fx + 0.065 * cy, fy + 0.065 * sy
        pc.add_box(f"{tag}_boot_sole", (bx, by, 0.024), (0.345, 0.13, 0.048), sole, 0.018, rot=(0, 0, yaw))
        pc.add_box(f"{tag}_boot_upper", (fx + 0.055 * cy, fy + 0.055 * sy, 0.098), (0.30, 0.115, 0.105), boot, 0.03, rot=(0, 0, yaw))
        pc.add_sphere(f"{tag}_boot_toe", (fx + 0.172 * cy, fy + 0.172 * sy, 0.084), 0.058, boot, segments=14, rings=8, scale=(1.05, 0.98, 0.86))
        pc.add_box(f"{tag}_boot_heel", (fx - 0.068 * cy, fy - 0.068 * sy, 0.042), (0.075, 0.112, 0.084), sole, 0.015, rot=(0, 0, yaw))


def build_torso(coat="OLIVE_DARK", pocket_mat="OLIVE", flap_mat="OLIVE_DARK", leather="WOOD", boards=True):
    add_frustum("coat_skirt", (0.0, 0.0, 0.925), (0.37, 0.47), (0.30, 0.42), 0.25, coat, bevel=0.035)
    add_frustum("torso_low", (0.0, 0.0, 1.12), (0.285, 0.375), (0.30, 0.40), 0.20, coat, bevel=0.03)
    add_frustum("torso_chest", (0.005, 0.0, 1.33), (0.30, 0.40), (0.34, 0.48), 0.26, coat, bevel=0.045)
    pc.add_box("belt", (0.0, 0.0, 1.05), (0.335, 0.455, 0.075), leather, 0.02)
    pc.add_box("belt_buckle", (0.172, 0.0, 1.05), (0.024, 0.08, 0.062), "STEEL_LIGHT", 0.008)
    p0 = Vector((0.150, 0.0, 1.095))
    p1 = Vector((0.172, 0.0, 1.445))
    bar("placket", p0, p1, 0.05, 0.02, pocket_mat, normal=(1.0, 0.0, 0.0), bevel=0.006)
    for i, t in enumerate((0.22, 0.46, 0.70, 0.94)):
        c = p0 + (p1 - p0) * t + Vector((0.016, 0.0, 0.0))
        pc.add_cyl(f"button_{i}", c, 0.012, 0.014, "STEEL_LIGHT", axis="X", vertices=10)
    for s in (1, -1):
        pc.add_box(f"pocket_{s}", (0.158, s * 0.148, 1.262), (0.036, 0.095, 0.10), pocket_mat, 0.012, rot=(0, R(4.4), 0))
        pc.add_box(f"pocket_flap_{s}", (0.172, s * 0.148, 1.302), (0.03, 0.105, 0.042), flap_mat, 0.01, rot=(0, R(4.4), 0))
        pc.add_sphere(f"pocket_stud_{s}", (0.186, s * 0.148, 1.292), 0.011, "STEEL_LIGHT", segments=10, rings=6)
    pc.add_torus("collar", (0.0, 0.004, 1.492), 0.083, 0.034, coat, major_segments=20, minor_segments=8)
    for s in (1, -1):
        pc.add_box(f"collar_tab_{s}", (0.094, s * 0.045, 1.492), (0.04, 0.045, 0.034), "CRIMSON", 0.006, rot=(0, 0, s * R(25)))
    if boards:
        for s in (1, -1):
            pc.add_box(f"board_{s}", (0.0, s * 0.175, 1.523), (0.078, 0.135, 0.022), "CRIMSON_DARK", 0.006, rot=(R(-11 * s), 0, 0))
            pc.add_box(f"board_top_{s}", (0.0, s * 0.178, 1.537), (0.03, 0.105, 0.012), "CRIMSON_LIGHT", 0.004, rot=(R(-11 * s), 0, 0))


def build_head(mustache=False, hair=False):
    pc.add_cyl("neck", (0.0, 0.0, 1.52), 0.062, 0.11, "SKIN", vertices=14)
    if hair:
        pc.add_sphere("hair", (-0.024, 0.0, 1.692), 0.108, "WOOD", segments=20, rings=12, scale=(0.94, 1.02, 0.98))
    pc.add_sphere("head", (0.012, 0.0, 1.685), 0.112, "SKIN", segments=24, rings=14, scale=(1.0, 0.94, 1.13))
    pc.add_sphere("jaw", (0.042, 0.0, 1.622), 0.074, "SKIN", segments=18, rings=10, scale=(0.95, 0.84, 0.70))
    pc.add_sphere("nose", (0.126, 0.0, 1.672), 0.026, "SKIN", segments=12, rings=8, scale=(1.0, 0.78, 1.25))
    for s in (1, -1):
        pc.add_sphere(f"ear_{s}", (0.004, s * 0.106, 1.683), 0.028, "SKIN", segments=10, rings=6, scale=(0.55, 0.45, 1.0))
        pc.add_box(f"eye_{s}", (0.116, s * 0.040, 1.690), (0.016, 0.030, 0.012), "BLACK", 0.0)
        pc.add_box(f"brow_{s}", (0.122, s * 0.042, 1.716), (0.018, 0.048, 0.012), "OLIVE_DARK", 0.0, rot=(s * R(10), 0, 0))
    pc.add_box("mouth", (0.114, 0.0, 1.628), (0.014, 0.055, 0.011), "CRIMSON_DARK", 0.0)
    if mustache:
        pc.add_box("mustache", (0.127, 0.0, 1.645), (0.026, 0.085, 0.022), "WOOD", 0.006)


def add_ss40_helmet(star=True):
    pc.add_sphere("helmet_dome", (0.0, 0.0, 1.765), 0.133, "OLIVE_DARK", segments=24, rings=14, scale=(1.0, 1.0, 0.82))
    pc.add_torus("helmet_rim", (0.0, 0.004, 1.735), 0.128, 0.017, "OLIVE_DARK", major_segments=24, minor_segments=8)
    if star:
        pc.add_star("helmet_star", (0.132, 0.0, 1.792), 0.042, 0.018, "CRIMSON_LIGHT", rot=(0, 0, R(-90)))


def add_goggles():
    pc.add_cyl("goggle_strap", (0.0, 0.0, 1.80), 0.132, 0.03, "BLACK", vertices=24)
    for s in (1, -1):
        pc.add_cyl(f"goggle_rim_{s}", (0.134, s * 0.048, 1.80), 0.031, 0.032, "STEEL_DARK", axis="X", vertices=16, bevel=0.006)
        pc.add_cyl(f"goggle_lens_{s}", (0.152, s * 0.048, 1.80), 0.022, 0.008, "GLASS", axis="X", vertices=16)
    pc.add_box("goggle_bridge", (0.138, 0.0, 1.80), (0.018, 0.036, 0.022), "STEEL_DARK", 0.004)


def add_cap():
    pc.add_cyl("cap_band", (0.0, 0.0, 1.78), 0.121, 0.055, "OLIVE_DARK", vertices=24)
    pc.add_torus("cap_piping", (0.0, 0.0, 1.813), 0.126, 0.008, "CRIMSON", major_segments=24, minor_segments=6)
    pc.add_cone("cap_crown", (0.0, 0.01, 1.845), 0.123, 0.155, 0.07, "OLIVE_DARK", vertices=24)
    pc.add_cyl("cap_top", (0.0, 0.01, 1.888), 0.156, 0.022, "OLIVE_DARK", vertices=24, bevel=0.006)
    pc.add_star("cap_star", (0.134, 0.0, 1.786), 0.05, 0.026, "CRIMSON_LIGHT", rot=(0, 0, R(-90)))
    pc.add_box("cap_visor", (0.148, 0.0, 1.752), (0.10, 0.205, 0.022), "BLACK", 0.01, rot=(0, R(14), 0))


def build_arm(tag, shoulder, hand, hint, sleeve, cuff="WOOD", armband=False):
    S = Vector(shoulder)
    T0 = Vector(hand)
    E, T = solve_elbow(S, T0, hint)
    pc.add_sphere(f"{tag}_shoulder", S, 0.094, sleeve, segments=16, rings=10, scale=(1.0, 1.0, 0.95))
    seg_cone(f"{tag}_upper", S, E, 0.086, 0.072, sleeve)
    pc.add_sphere(f"{tag}_elbow", E, 0.074, sleeve, segments=14, rings=8)
    seg_cone(f"{tag}_fore", E, T, 0.072, 0.054, sleeve)
    fd = (T - E).normalized()
    seg_cyl(f"{tag}_cuff", T - fd * 0.085, T - fd * 0.03, 0.061, cuff, verts=14)
    pc.add_sphere(f"{tag}_hand", T, 0.056, "SKIN", segments=14, rings=10, scale=(1.0, 0.92, 1.06))
    pc.add_sphere(f"{tag}_thumb", T + Vector((0.03, 0.0, 0.034)), 0.027, "SKIN", segments=10, rings=6)
    if armband:
        ad = (E - S).normalized()
        m = S + (E - S) * 0.45
        seg_cyl(f"{tag}_armband", m - ad * 0.038, m + ad * 0.038, 0.088, "CRIMSON", verts=16)
    return E, T


def pouch(name, loc, size, body="RUST", flap="WOOD", rot=(0.0, 0.0, 0.0)):
    x, y, z = loc
    sx, sy, sz = size
    pc.add_box(name, (x, y, z), (sx, sy, sz), body, 0.02, rot=rot)
    pc.add_box(name + "_flap", (x + sx * 0.3, y, z + sz * 0.28), (sx * 0.5, sy * 1.07, sz * 0.42), flap, 0.012, rot=rot)
    pc.add_sphere(name + "_stud", (x + sx * 0.57, y, z + sz * 0.2), 0.012, "STEEL_LIGHT", segments=10, rings=6)


def build_rifle(b0, b1):
    a, b, x, y, z, e = basis(b0, b1, (0.0, 0.0, 1.0))

    def pt(t, ox=0.0, oy=0.0):
        return a + (b - a) * t + x * ox + y * oy

    bar("rifle_receiver", b0, b1, 0.052, 0.088, "GUNMETAL", 0.33, 0.60, bevel=0.012)
    bar("rifle_stock", b0, b1, 0.044, 0.078, "WOOD", 0.07, 0.35, oy=-0.022, bevel=0.014)
    bar("rifle_butt", b0, b1, 0.052, 0.118, "STEEL_DARK", 0.03, 0.07, oy=-0.024, bevel=0.008)
    bar("rifle_band", b0, b1, 0.052, 0.088, "CRIMSON", 0.145, 0.175, oy=-0.022, bevel=0.004)
    bar("rifle_handguard", b0, b1, 0.048, 0.064, "WOOD", 0.60, 0.76, oy=0.002, bevel=0.014)
    bar("rifle_grip", pt(0.40, oy=-0.04), pt(0.36, oy=-0.145), 0.042, 0.058, "WOOD", normal=x, bevel=0.01)
    bar("rifle_mag", pt(0.50, oy=-0.03), pt(0.575, oy=-0.205), 0.075, 0.042, "GUNMETAL", normal=x, bevel=0.01)
    seg_cyl("rifle_gas", pt(0.60, oy=0.041), pt(0.86, oy=0.041), 0.013, "STEEL_DARK", verts=10)
    seg_cyl("rifle_barrel", pt(0.76), pt(0.985), 0.0135, "GUNMETAL", verts=10)
    seg_cyl("rifle_muzzle", pt(0.95), pt(1.0), 0.021, "STEEL_DARK", verts=12)
    pc.add_box("rifle_sight_front", pt(0.925, oy=0.058), (0.012, 0.06, 0.032), "STEEL_DARK", 0.004, rot=e)
    pc.add_box("rifle_sight_rear", pt(0.625, oy=0.055), (0.03, 0.04, 0.065), "STEEL", 0.008, rot=e)
    pc.add_box("rifle_bolt", pt(0.47, ox=0.032, oy=0.02), (0.022, 0.022, 0.06), "STEEL_LIGHT", 0.006, rot=e)
    pc.add_box("rifle_trigger", pt(0.39, oy=-0.062), (0.02, 0.032, 0.05), "STEEL_DARK", 0.004, rot=e)
    return pt


def build_rifleman():
    pc.reset_scene()
    coat = "OLIVE_DARK"
    build_legs("OLIVE", "BLACK")
    build_torso(coat, "OLIVE", "OLIVE_DARK", "WOOD")
    build_head(mustache=True)
    add_ss40_helmet(True)
    # backpack + bedroll + chest straps
    pc.add_box("pack", (-0.262, 0.0, 1.275), (0.19, 0.32, 0.34), "RUST", 0.045)
    pc.add_box("pack_flap", (-0.27, 0.0, 1.425), (0.20, 0.33, 0.075), "OLIVE_DARK", 0.025)
    pc.add_box("pack_pocket", (-0.36, 0.0, 1.22), (0.05, 0.20, 0.14), "WOOD", 0.02)
    pc.add_cyl("bedroll", (-0.27, 0.0, 1.50), 0.066, 0.42, "KHAKI", axis="Y", vertices=14)
    for s in (1, -1):
        pc.add_torus(f"bedroll_strap_{s}", (-0.27, s * 0.12, 1.50), 0.068, 0.012, "WOOD", rot=(R(90), 0, 0))
        pc.add_box(f"pack_strap_{s}", (0.176, s * 0.087, 1.285), (0.028, 0.05, 0.34), "WOOD", 0.008, rot=(0, R(4), 0))
        pc.add_box(f"pack_strap_buckle_{s}", (0.192, s * 0.087, 1.19), (0.022, 0.062, 0.036), "STEEL_LIGHT", 0.005)
    for s, y in ((1, 0.155), (-1, -0.16)):
        pouch(f"ammo_pouch_{s}", (0.168, y, 1.05), (0.08, 0.105, 0.14))
    pouch("ammo_pouch_hip", (0.01, -0.248, 1.05), (0.125, 0.08, 0.135))
    # rifle + arms
    b0 = Vector((0.095, -0.295, 1.035))
    b1 = Vector((0.505, 0.245, 1.555))
    pt = build_rifle(b0, b1)
    build_arm("arm_R", SHOULDER_R, pt(0.355, oy=-0.085), (0.1, -0.35, -1.0), coat, "WOOD", armband=True)
    build_arm("arm_L", SHOULDER_L, pt(0.63, oy=-0.05), (0.9, 0.5, -0.9), coat, "WOOD")
    pc.finish_asset("s_rifleman")


def add_hand_grenade(prefix, center):
    c = Vector(center)
    pc.add_sphere(prefix + "_body", c, 0.04, "OLIVE_DARK", segments=16, rings=10, scale=(1.0, 1.0, 1.22))
    pc.add_cyl(prefix + "_cap", c + Vector((0.0, 0.0, 0.06)), 0.017, 0.034, "STEEL_LIGHT", vertices=12)
    pc.add_box(prefix + "_lever", c + Vector((0.036, 0.0, 0.032)), (0.012, 0.024, 0.085), "STEEL", 0.004, rot=(0, R(6), 0))
    pc.add_torus(prefix + "_pin", c + Vector((-0.005, -0.036, 0.066)), 0.015, 0.0045, "GOLD", rot=(R(90), 0, 0), major_segments=12, minor_segments=6)


def build_grenadier():
    pc.reset_scene()
    coat = "OLIVE_DARK"
    build_legs("OLIVE", "BLACK")
    build_torso(coat, "OLIVE", "OLIVE_DARK", "WOOD")
    build_head()
    add_ss40_helmet(True)
    add_goggles()
    # chest star badge
    pc.add_star("chest_star", (0.176, 0.098, 1.36), 0.042, 0.02, "CRIMSON_LIGHT", rot=(0, 0, R(-90)))
    # grenade satchel on right hip
    pc.add_box("satchel", (0.015, -0.255, 1.0), (0.21, 0.115, 0.21), "RUST", 0.032)
    pc.add_box("satchel_flap", (0.015, -0.268, 1.06), (0.215, 0.125, 0.085), "WOOD", 0.02)
    pc.add_box("satchel_stripe", (0.015, -0.318, 0.93), (0.185, 0.014, 0.04), "CRIMSON", 0.004)
    pc.add_box("satchel_buckle", (0.015, -0.336, 1.035), (0.05, 0.018, 0.05), "STEEL_LIGHT", 0.005)
    # shoulder strap
    sp0 = Vector((0.180, 0.165, 1.45))
    sp1 = Vector((0.160, -0.20, 1.075))
    bar("satchel_strap", sp0, sp1, 0.065, 0.026, "WOOD", normal=(1.0, 0.0, 0.0), bevel=0.006)
    bar("satchel_strap_buckle", sp0, sp1, 0.078, 0.026, "STEEL_LIGHT", 0.55, 0.62, oy=0.016, normal=(1.0, 0.0, 0.0), bevel=0.005)
    # belt grenades
    add_hand_grenade("belt_grenade_a", (0.176, 0.085, 1.135))
    add_hand_grenade("belt_grenade_b", (0.172, 0.165, 1.125))
    # arms: right hand holds grenade ready, left hand rests on belt
    t_r = Vector((0.30, -0.262, 1.33))
    build_arm("arm_R", SHOULDER_R, t_r, (0.0, -0.5, -1.0), coat, "WOOD", armband=True)
    build_arm("arm_L", SHOULDER_L, (0.185, 0.195, 1.085), (0.1, 0.15, -1.0), coat, "WOOD")
    add_hand_grenade("grenade_hand", t_r + Vector((0.025, 0.0, 0.036)))
    pc.finish_asset("s_grenadier")


def build_rocket_launcher(l0, l1):
    a, b, x, y, z, e = basis(l0, l1, (0.0, 0.0, 1.0))

    def pt(t, ox=0.0, oy=0.0):
        return a + (b - a) * t + x * ox + y * oy

    pc.add_cyl("launcher_tube", (a + b) * 0.5, 0.075, 0.86, "OLIVE_DARK", vertices=20, rot=e)
    pc.add_cone("launcher_rear_flare", pt(-0.01), 0.092, 0.076, 0.10, "STEEL_DARK", vertices=20, rot=e)
    pc.add_cyl("launcher_rear_dark", pt(-0.062), 0.062, 0.022, "BLACK", vertices=18, rot=e)
    pc.add_cyl("launcher_band_rear", pt(0.09), 0.081, 0.055, "STEEL_DARK", vertices=20, rot=e)
    pc.add_cyl("launcher_band_front", pt(0.86), 0.081, 0.075, "CRIMSON", vertices=20, rot=e)
    pc.add_cyl("launcher_rim", pt(0.975), 0.086, 0.06, "STEEL_DARK", vertices=20, rot=e)
    pc.add_cyl("launcher_muzzle", pt(1.0), 0.062, 0.014, "BLACK", vertices=18, rot=e)
    pc.add_box("launcher_rail", pt(0.70, oy=0.084), (0.045, 0.03, 0.30), "STEEL_DARK", 0.008, rot=e)
    pc.add_box("launcher_sight_rear", pt(0.52, oy=0.092), (0.055, 0.05, 0.06), "STEEL", 0.008, rot=e)
    pc.add_box("launcher_sight_front", pt(0.90, oy=0.094), (0.02, 0.055, 0.035), "STEEL_DARK", 0.004, rot=e)
    pc.add_box("launcher_shoulder_pad", pt(0.36, oy=-0.085), (0.15, 0.045, 0.16), "WOOD", 0.015, rot=e)
    pc.add_box("launcher_grip_rear", pt(0.565, oy=-0.105), (0.045, 0.125, 0.05), "WOOD", 0.012, rot=e)
    pc.add_box("launcher_grip_front", pt(0.80, oy=-0.10), (0.045, 0.115, 0.05), "WOOD", 0.012, rot=e)
    pc.add_box("launcher_trigger_guard", pt(0.60, oy=-0.13), (0.03, 0.02, 0.10), "STEEL_DARK", 0.005, rot=e)
    return pt


def build_rocket():
    pc.reset_scene()
    coat = "OLIVE_DARK"
    build_legs("OLIVE", "BLACK")
    build_torso(coat, "OLIVE", "OLIVE_DARK", "WOOD", boards=False)
    build_head()
    add_ss40_helmet(True)
    # left shoulder board only (right carries launcher)
    pc.add_box("board_L", (0.0, 0.175, 1.523), (0.078, 0.135, 0.022), "CRIMSON_DARK", 0.006, rot=(R(-11), 0, 0))
    pc.add_box("board_top_L", (0.0, 0.178, 1.537), (0.03, 0.105, 0.012), "CRIMSON_LIGHT", 0.004, rot=(R(-11), 0, 0))
    # spare rockets on back rack
    for i, ry in enumerate((-0.085, -0.20)):
        rx = -0.248
        pc.add_cyl(f"rocket_body_{i}", (rx, ry, 1.13), 0.043, 0.44, "OLIVE_DARK", vertices=14)
        pc.add_cone(f"rocket_nose_{i}", (rx, ry, 1.405), 0.043, 0.008, 0.11, "CRIMSON_LIGHT", vertices=14)
        pc.add_cyl(f"rocket_band_{i}", (rx, ry, 1.295), 0.046, 0.045, "CRIMSON", vertices=14)
        pc.add_cyl(f"rocket_base_{i}", (rx, ry, 0.925), 0.047, 0.035, "STEEL_DARK", vertices=14)
        for k, ang in enumerate((0.0, 90.0, 180.0, 270.0)):
            fx = rx + math.cos(R(ang)) * 0.055
            fy = ry + math.sin(R(ang)) * 0.055
            pc.add_box(f"rocket_fin_{i}_{k}", (fx, fy, 0.948), (0.045, 0.012, 0.10), "STEEL_DARK", 0.0, rot=(0, 0, R(ang)))
    pc.add_box("rocket_rack", (-0.195, -0.145, 1.16), (0.035, 0.27, 0.34), "WOOD", 0.012)
    for i, zz in enumerate((1.04, 1.27)):
        pc.add_box(f"rocket_strap_{i}", (-0.248, -0.145, zz), (0.10, 0.255, 0.04), "RUST", 0.01)
    # launcher + arms
    l0 = Vector((-0.32, -0.225, 1.575))
    l1 = Vector((0.60, -0.225, 1.655))
    pt = build_rocket_launcher(l0, l1)
    build_arm("arm_R", SHOULDER_R, pt(0.80, oy=-0.115), (0.2, -0.8, -1.0), coat, "WOOD", armband=True)
    build_arm("arm_L", SHOULDER_L, pt(0.565, ox=0.05, oy=-0.105), (1.0, 0.35, -0.8), coat, "WOOD")
    pc.finish_asset("s_rocket")


def build_engineer():
    pc.reset_scene()
    coat = "RUST"
    build_legs("OLIVE_DARK", "BLACK")
    build_torso(coat, coat, "WOOD", "WOOD")
    build_head(mustache=True, hair=True)
    add_cap()
    # tool pouches on belt
    for s, y in ((1, 0.13), (-1, -0.125)):
        pouch(f"tool_pouch_{s}", (0.168, y, 1.045), (0.08, 0.105, 0.145), body="WOOD", flap="RUST")
    pouch("tool_pouch_hip", (0.01, -0.248, 1.04), (0.125, 0.08, 0.14), body="WOOD", flap="RUST")
    # cohesion: small wrench tucked on belt-front right
    pc.add_box("belt_tool_handle", (0.198, -0.075, 1.085), (0.022, 0.028, 0.11), "STEEL", 0.006, rot=(0, R(8), 0))
    pc.add_box("belt_tool_jaw", (0.214, -0.075, 1.152), (0.03, 0.055, 0.045), "STEEL_LIGHT", 0.008, rot=(0, R(8), 0))
    # toolbox carried in right hand
    tx, ty, tz = 0.075, -0.328, 0.735
    pc.add_box("toolbox", (tx, ty, tz), (0.36, 0.16, 0.19), "CRIMSON_DARK", 0.025)
    pc.add_box("toolbox_seam", (tx, ty, 0.795), (0.366, 0.166, 0.022), "STEEL_DARK", 0.006)
    pc.add_box("toolbox_trim", (tx, ty, 0.648), (0.366, 0.166, 0.022), "STEEL_DARK", 0.006)
    for s in (1, -1):
        pc.add_box(f"toolbox_latch_{s}", (tx + s * 0.11, ty - 0.084, 0.792), (0.045, 0.014, 0.055), "STEEL_LIGHT", 0.005)
        pc.add_box(f"toolbox_post_{s}", (tx + s * 0.065, ty, 0.856), (0.024, 0.032, 0.06), "GUNMETAL", 0.006)
    pc.add_box("toolbox_handle", (tx, ty, 0.892), (0.16, 0.034, 0.03), "GUNMETAL", 0.008)
    # big wrench carried in left hand
    wx, wy = 0.165, 0.365
    pc.add_box("wrench_handle", (wx, wy, 1.0), (0.026, 0.042, 0.36), "STEEL", 0.008)
    pc.add_box("wrench_head", (wx, wy, 1.195), (0.04, 0.10, 0.05), "STEEL_LIGHT", 0.01)
    for s in (1, -1):
        pc.add_box(f"wrench_jaw_{s}", (wx, wy + s * 0.036, 1.243), (0.04, 0.028, 0.075), "STEEL_LIGHT", 0.008)
    pc.add_sphere("wrench_pommel", (wx, wy, 0.82), 0.03, "STEEL", segments=10, rings=6, scale=(0.8, 1.1, 0.8))
    # arms hanging, carrying tools
    build_arm("arm_R", SHOULDER_R, (tx, ty + 0.004, 0.905), (0.05, -0.6, -1.0), coat, "WOOD", armband=True)
    build_arm("arm_L", SHOULDER_L, (0.16, 0.36, 0.995), (0.1, 0.5, -1.0), coat, "WOOD")
    pc.finish_asset("s_engineer")


def main():
    build_rifleman()
    build_grenadier()
    build_rocket()
    build_engineer()


if __name__ == "__main__":
    main()
