"""P1 realistic-style 3D infantry batch D4 (12 units, Blender 5.3).

Units: BORIS, BRUTE, CCOMAND, CIVAN, CLEG, DESO, FLAKT,
       GHOST, INIT, IVAN, JUMPJET, LUNR

Conventions: 1 BU = 1 m, +X forward, +Z up, feet on Z=0, centered.
Object names follow p0_rig_common.bone_for_object() / _joint_points() and
p0_rig_smooth.is_body_part() so p0_rig_smooth.rig_asset_smooth() can bind them.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_real_inf_d4.py -- boris
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_real_inf_d4.py -- all
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc
import realistic_common as rc

D = math.radians
OUT_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p1_3d"))

# Runtime palette extension (existing modules are never edited).
pc.PALETTE.update({
    "YURI_PURPLE": (98, 58, 132),
    "YURI_DARK": (52, 32, 74),
    "YURI_MAGENTA": (162, 74, 160),
    "RAD_GREEN": (82, 206, 66),
    "RAD_DARK": (42, 96, 44),
    "CHRONO_BLUE": (58, 116, 204),
    "CHRONO_ICE": (158, 216, 244),
    "SEAL_TAN": (150, 132, 96),
    "SEAL_VEST": (52, 86, 134),
    "LEATHER_BROWN": (104, 60, 40),
    "LEATHER_DARK": (58, 36, 28),
    "FLIGHT_BLUE": (54, 96, 158),
    "SUIT_WHITE": (222, 224, 218),
    "SUIT_GREY": (130, 138, 146),
    "SUIT_DARK": (68, 72, 80),
    "GOLD_TRIM": (202, 160, 64),
    "SKIN_PALE": (206, 166, 136),
    "SKIN_MUTANT": (156, 160, 162),
    "FABRIC_RED": (154, 38, 36),
})
pc.ROUGHNESS.update({
    "YURI_PURPLE": 0.66, "YURI_DARK": 0.70, "YURI_MAGENTA": 0.62,
    "RAD_GREEN": 0.28, "RAD_DARK": 0.58, "CHRONO_BLUE": 0.46,
    "CHRONO_ICE": 0.30, "SEAL_TAN": 0.78, "SEAL_VEST": 0.64,
    "LEATHER_BROWN": 0.58, "LEATHER_DARK": 0.64, "FLIGHT_BLUE": 0.56,
    "SUIT_WHITE": 0.62, "SUIT_GREY": 0.52, "SUIT_DARK": 0.62,
    "GOLD_TRIM": 0.36, "SKIN_PALE": 0.74, "SKIN_MUTANT": 0.80,
    "FABRIC_RED": 0.72,
})
pc.METALLIC.update({
    "GOLD_TRIM": 0.65, "CHRONO_ICE": 0.25, "RAD_GREEN": 0.15,
    "SUIT_GREY": 0.22, "YURI_MAGENTA": 0.15,
})

V = Vector
SEED = 1000


def M(name, wear=0.36, rust=0.0, seed=None):
    global SEED
    if seed is None:
        SEED += 7
        seed = SEED
    return rc.make_material(name, wear=wear, seed=seed, rust=rust)


def V3(x, y, z):
    return Vector((x, y, z))


def super_ring(z, cx, rx, ry, n=20, cy=0.0, power=2.15, phase=0.0):
    pts = []
    for i in range(n):
        a = phase + i * 2.0 * math.pi / n
        ca, sa = math.cos(a), math.sin(a)
        x = cx + rx * math.copysign(abs(ca) ** (2.0 / power), ca)
        y = cy + ry * math.copysign(abs(sa) ** (2.0 / power), sa)
        pts.append((x, y, z))
    return pts


def loft(name, rings, mat, cap=True, smooth=True):
    """Skin equal-length 3D point rings (context-safe version of rc.loft)."""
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
    if isinstance(mat, str):
        mat = M(mat)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def ring_along(center, direction, rx, ry, n=14, roll=0.0):
    d = Vector(direction).normalized()
    fwd = V3(1, 0, 0)
    fwd = fwd - d * fwd.dot(d)
    if fwd.length < 1e-4:
        fwd = V3(0, 1, 0) - d * d.y
    fwd.normalize()
    side = d.cross(fwd).normalized()
    if roll:
        q = d.to_track_quat("Z", "Y") if False else None
        c, s = math.cos(roll), math.sin(roll)
        fwd, side = fwd * c + side * s, -fwd * s + side * c
    c = Vector(center)
    return [tuple(c + fwd * (rx * math.cos(i * 2 * math.pi / n))
                  + side * (ry * math.sin(i * 2 * math.pi / n))) for i in range(n)]


def limb_loft(name, p0, p1, profile, mat, n=14, roll=0.0):
    """Loft a tapered anatomical limb; profile = [(t, rx, ry), ...]."""
    p0, p1 = V(p0), V(p1)
    d = p1 - p0
    rings = [ring_along(p0 + d * t, d, rx, ry, n, roll) for t, rx, ry in profile]
    return loft(name, rings, mat)


def ball(name, loc, r, mat, scale=(1, 1, 1), seg=16, rings=9, rot=(0, 0, 0)):
    return rc.add_sphere(name, loc, r, mat, segments=seg, rings=rings,
                         scale=scale, rot=rot)


def box(name, loc, size, mat, bevel=0.012, rot=(0, 0, 0), seg=2):
    return rc.add_box(name, loc, size, mat, bevel=bevel, rot=rot, segments=seg)


def cyl(name, loc, radius, depth, mat, axis="Z", vertices=16, bevel=0.006, rot=None):
    if rot is not None and axis != "Z":
        # rot is a frame whose local X is the weapon/limb axis; remap requested
        # cylinder axis (X/Y/Z in that frame) onto Blender's native Z cylinder.
        axis_vec = V3(1, 0, 0) if axis == "X" else V3(0, 1, 0)
        R = rot.to_matrix() if hasattr(rot, "to_matrix") else Euler(rot).to_matrix()
        world_axis = R @ axis_vec
        rot = world_axis.to_track_quat("Z", "Y").to_euler()
    return rc.add_cyl(name, loc, radius, depth, mat, axis=axis, vertices=vertices,
                      bevel=bevel, rot=rot)


def rod(name, p0, p1, radius, mat, vertices=10):
    return rc.rod(name, p0, p1, radius, mat, vertices=vertices)


def pipe(name, points, radius, mat, bevel_res=3):
    return rc.pipe(name, points, radius, mat, bevel_res=bevel_res)


def wear(ob, amount=0.0025, seed=None):
    rc.weathering_noise(ob, amount=amount, seed=seed or (SEED % 9000))
    return ob


def strap(name, p0, p1, width, thick, mat, roll=0.0):
    """Beveled strap strip between two points."""
    a, b = V(p0), V(p1)
    d = b - a
    q = d.to_track_quat("X", "Z")
    ob = box(name, (a + b) * 0.5, (d.length, width, thick), mat, bevel=min(thick * 0.3, 0.006),
             rot=q.to_euler())
    if roll:
        ob.rotation_euler.rotate_axis("X", roll)
        pc.activate(ob)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


def buckle(name, loc, size, mat="STEEL_LIGHT", rot=(0, 0, 0)):
    box(name + "_frame", loc, size, mat, bevel=0.004, rot=rot)
    box(name + "_tongue", (loc[0], loc[1], loc[2] + size[2] * 0.1),
        (size[0] * 1.08, size[1] * 0.22, size[2] * 0.45), "STEEL_DARK",
        bevel=0.002, rot=rot)


def pouch(name, loc, size, mat, flap_mat=None, rot=(0, 0, 0)):
    box(name, loc, size, mat, bevel=0.012, rot=rot)
    if flap_mat:
        box(name + "_flap", (loc[0], loc[1], loc[2] + size[2] * 0.34),
            (size[0] + 0.010, size[1] + 0.010, size[2] * 0.28),
            flap_mat, bevel=0.008, rot=rot)
        ball(name + "_snap", (loc[0] + size[0] * 0.52, loc[1],
                              loc[2] + size[2] * 0.22),
             0.008, "STEEL_LIGHT", seg=8, rings=5)


# ----------------------------------------------------------------------------
# Skeleton poses
# ----------------------------------------------------------------------------
def arm_points(side, pose):
    sy = 1.0 if side == "L" else -1.0
    if pose == "rifle":
        sh = V3(0.005, sy * 0.212, 1.402)
        el = V3(0.135, sy * 0.236, 1.160)
        wr = V3(0.315, sy * 0.095, 1.048) if sy > 0 else V3(0.275, -0.075, 1.022)
    elif pose == "fists":          # BRUTE: heavy arms down and out
        sh = V3(0.000, sy * 0.262, 1.420)
        el = V3(0.035, sy * 0.345, 1.135)
        wr = V3(0.115, sy * 0.370, 0.860)
    elif pose == "heavy":          # two-handed shoulder weapon
        sh = V3(0.005, sy * 0.218, 1.405)
        el = V3(0.165, sy * 0.230, 1.225)
        wr = V3(0.310, sy * 0.095, 1.330)
    elif pose == "pistol":         # right hand extended, left near hip
        sh = V3(0.005, sy * 0.212, 1.402)
        if sy < 0:
            el, wr = V3(0.155, -0.235, 1.205), V3(0.330, -0.115, 1.215)
        else:
            el, wr = V3(0.055, 0.235, 1.145), V3(0.125, 0.195, 0.980)
    elif pose == "launcher":       # right hand at grip, left supporting tube
        sh = V3(0.005, sy * 0.215, 1.400)
        if sy > 0:
            el, wr = V3(0.165, 0.215, 1.235), V3(0.350, -0.010, 1.285)
        else:
            el, wr = V3(0.150, -0.230, 1.205), V3(0.275, -0.095, 1.205)
    else:                          # relaxed / gauntlet
        sh = V3(0.005, sy * 0.212, 1.402)
        if sy < 0:
            el, wr = V3(0.105, -0.235, 1.155), V3(0.275, -0.115, 1.065)
        else:
            el, wr = V3(0.025, 0.225, 1.135), V3(0.060, 0.210, 0.905)
    return sh, el, wr


def leg_points(side, stance="stand"):
    sy = 1.0 if side == "L" else -1.0
    if stance == "wide":
        hip = V3(0.0, sy * 0.115, 0.945)
        knee = V3(0.045 if sy > 0 else -0.045, sy * 0.145, 0.515)
        ankle = V3(0.070 if sy > 0 else -0.065, sy * 0.155, 0.145)
    else:
        hip = V3(0.0, sy * 0.102, 0.945)
        knee = V3(0.052 if sy > 0 else -0.042, sy * 0.116, 0.515)
        ankle = V3(0.072 if sy > 0 else -0.055, sy * 0.118, 0.145)
    return hip, knee, ankle


# ----------------------------------------------------------------------------
# Core anatomical builder (lofted volumes, never stacked blocks)
# ----------------------------------------------------------------------------
def build_torso(c):
    pants = M(c["pants"], 0.44)
    shirt = M(c["shirt"], 0.38)
    skin = M(c["skin"], 0.22)
    bulk = c.get("bulk", 1.0)
    hw = c.get("hip_w", 1.0)

    # pelvis (smooth body)
    rings = [super_ring(z, 0.0, rx * bulk * hw, ry * bulk * hw, 20, power=2.05)
             for z, rx, ry in [
                 (0.855, 0.095, 0.130), (0.890, 0.118, 0.160),
                 (0.945, 0.128, 0.172), (1.005, 0.122, 0.166),
                 (1.055, 0.112, 0.150), (1.090, 0.106, 0.142),
             ]]
    wear(loft("pelvis", rings, pants), 0.0022)

    # lower torso / abdomen
    rings = [super_ring(z, cx, rx * bulk, ry * bulk, 20, power=2.15)
             for z, cx, rx, ry in [
                 (1.075, 0.0, 0.106, 0.142), (1.125, 0.006, 0.113, 0.148),
                 (1.180, 0.010, 0.120, 0.158), (1.235, 0.010, 0.127, 0.168),
                 (1.260, 0.010, 0.128, 0.170),
             ]]
    wear(loft("torso_lower", rings, shirt), 0.0022)

    # chest / ribcage, tapering into a thick neck base
    rings = [super_ring(z, cx, rx * bulk, ry * bulk, 24, power=2.25)
             for z, cx, rx, ry in [
                 (1.225, 0.008, 0.126, 0.168), (1.290, 0.010, 0.142, 0.192),
                 (1.355, 0.010, 0.148, 0.212), (1.405, 0.006, 0.140, 0.218),
                 (1.435, 0.004, 0.116, 0.180), (1.462, 0.006, 0.082, 0.110),
             ]]
    wear(loft("chest", rings, shirt), 0.0025)

    # neck (smooth body)
    neck = rc.lathe("neck", [(0.056, 1.435), (0.062, 1.455), (0.058, 1.495),
                             (0.054, 1.530), (0.050, 1.548)], skin, segments=18,
                    loc=(0.012, 0.0, 0.0))
    wear(neck, 0.001)
    # collar ring
    collar_mat = M(c.get("collar", c["shirt"]), 0.35)
    rc.lathe("collar", [(0.064, 1.432), (0.088, 1.440), (0.092, 1.462),
                        (0.078, 1.472), (0.060, 1.466)], collar_mat,
             segments=22, loc=(0.010, 0.0, 0.0))


def build_arms(c):
    sleeve = M(c["shirt"], 0.38)
    glove = M(c.get("glove", c["skin"]), 0.30)
    skin = M(c["skin"], 0.22)
    bulk = c.get("bulk", 1.0)
    hand_mat = glove if c.get("gloves") else skin

    for side in ("L", "R"):
        tag = side.lower()
        sy = 1.0 if side == "L" else -1.0
        sh, el, wr = arm_points(side, c.get("pose", "rifle"))
        b = bulk if c.get("muscular_arms") else (1.0 + (bulk - 1.0) * 0.35)

        # deltoid / shoulder cap (is_body_part = True)
        sc = sh.lerp(el, 0.12)
        cap_rings = [ring_along(sc + V3(0, 0, dz), V3(0, 0, 1),
                                (0.082 if abs(dz) < 0.05 else 0.068) * b,
                                (0.088 if abs(dz) < 0.05 else 0.072) * b, 14)
                     for dz in (-0.072, -0.035, 0.0, 0.035, 0.070)]
        wear(loft("shoulder_" + tag, cap_rings, sleeve), 0.002)

        limb_loft("upperarm_" + tag, sh, el, [
            (0.00, 0.082 * b, 0.084 * b), (0.18, 0.086 * b, 0.088 * b),
            (0.45, 0.078 * b, 0.078 * b), (0.76, 0.064 * b, 0.065 * b),
            (1.00, 0.058 * b, 0.060 * b),
        ], sleeve, n=14)
        ball("elbow_" + tag, el, 0.062 * b, sleeve, seg=14, rings=8)
        limb_loft("forearm_" + tag, el, wr, [
            (0.00, 0.062 * b, 0.062 * b), (0.24, 0.068 * b, 0.065 * b),
            (0.55, 0.057 * b, 0.055 * b), (0.85, 0.044 * b, 0.043 * b),
            (1.00, 0.040 * b, 0.040 * b),
        ], sleeve, n=14)

        # cuff + hand palm + articulated fingers
        d = (wr - el).normalized()
        cuff_mat = M(c.get("cuff", c.get("glove", c["shirt"])), 0.32)
        cyl("cuff_" + tag, wr - d * 0.012, 0.046 * b, 0.044, cuff_mat,
            vertices=14, bevel=0.006, rot=d.to_track_quat("Z", "Y").to_euler())
        hc = wr + d * 0.048
        limb_loft("hand_" + tag, wr + d * 0.008, hc + d * 0.040, [
            (0.0, 0.040 * b, 0.034 * b), (0.45, 0.048 * b, 0.038 * b),
            (1.0, 0.038 * b, 0.030 * b),
        ], hand_mat, n=12)
        for k in range(4):
            off = (k - 1.5) * 0.017 * b
            fp0 = hc + d * 0.025 + V3(0, off, -0.004)
            fp1 = fp0 + d * 0.045 + V3(0, 0, -0.012)
            rod("hand_%s_finger_%d" % (tag, k), fp0, fp1, 0.009 * b, hand_mat, vertices=8)
        tp0 = hc + V3(0.005, sy * 0.035 * b, 0.014)
        rod("thumb_" + tag, tp0, tp0 + d * 0.030 + V3(0.005, -sy * 0.012, -0.010),
            0.012 * b, hand_mat, vertices=8)

        # elbow joint reinforcement to hide the limb-to-joint seam
        if c.get("muscular_arms"):
            cyl("elbow_sleeve_" + tag, el, 0.070 * b, 0.095, sleeve,
                vertices=18, bevel=0.014,
                rot=(el - sh).to_track_quat("Z", "Y").to_euler())
        # sleeve seam + elbow pad detail
        if c.get("elbow_pad"):
            ep = el + V3(0.040 * b, 0, -0.005)
            ball("elbow_pad_" + tag, ep, 0.055 * b, M(c["elbow_pad"], 0.42),
                 scale=(0.55, 0.95, 1.05), seg=12, rings=7)


def build_legs(c):
    pants = M(c["pants"], 0.44)
    boot = M(c.get("boot", "BLACK"), 0.40, rust=0.06)
    sole = M(c.get("sole", "RUBBER"), 0.50)
    cuff = M(c.get("boot_cuff", c.get("boot", "BLACK")), 0.40)
    bulk = c.get("bulk", 1.0)

    for side in ("L", "R"):
        tag = side.lower()
        hip, knee, ankle = leg_points(side, c.get("stance", "stand"))
        b = 1.0 + (bulk - 1.0) * 0.45

        limb_loft("thigh_" + tag, hip, knee, [
            (0.00, 0.112 * b, 0.102 * b), (0.18, 0.116 * b, 0.106 * b),
            (0.46, 0.104 * b, 0.096 * b), (0.78, 0.088 * b, 0.084 * b),
            (1.00, 0.078 * b, 0.076 * b),
        ], pants, n=18)
        ball("knee_" + tag, knee, 0.079 * b, pants, seg=18, rings=10)
        cyl("knee_sleeve_" + tag, knee, 0.085 * b, 0.115, pants,
            vertices=18, bevel=0.014,
            rot=(knee - hip).to_track_quat("Z", "Y").to_euler())
        limb_loft("shin_" + tag, knee, ankle, [
            (0.00, 0.078 * b, 0.076 * b), (0.24, 0.083 * b, 0.079 * b),
            (0.48, 0.075 * b, 0.072 * b), (0.78, 0.058 * b, 0.057 * b),
            (1.00, 0.052 * b, 0.051 * b),
        ], pants, n=18)

        # Sculpted combat boot: shaft + vamp + toe + heel + lugged sole
        ax, ay = ankle.x, ankle.y
        boot_rings = [super_ring(z, ax + dx, rx, ry, 16, cy=ay, power=2.2)
                      for z, dx, rx, ry in [
                          (0.048, 0.026, 0.096, 0.068), (0.078, 0.016, 0.094, 0.068),
                          (0.120, 0.008, 0.084, 0.064), (0.165, 0.000, 0.078, 0.062),
                          (0.205, 0.000, 0.076, 0.060),
                      ]]
        wear(loft("boot_upper_" + tag, boot_rings, boot), 0.002)
        ball("boot_toe_" + tag, (ax + 0.122, ay, 0.070), 0.068, boot,
             scale=(1.30, 0.98, 0.78), seg=14, rings=8)
        box("boot_sole_" + tag, (ax + 0.038, ay, 0.022), (0.300, 0.140, 0.044),
            sole, bevel=0.014)
        box("boot_heel_" + tag, (ax - 0.062, ay, 0.042), (0.080, 0.132, 0.060),
            sole, bevel=0.012)
        for k in range(4):
            box("boot_lug_%s_%d" % (tag, k),
                (ax - 0.085 + k * 0.078, ay, 0.006), (0.030, 0.136, 0.014),
                sole, bevel=0.003)
        cyl("boot_cuff_" + tag, (ax, ay, 0.198), 0.080, 0.042, cuff,
            vertices=16, bevel=0.008)
        for k in range(3):
            lz = 0.105 + k * 0.030
            rod("boot_lace_%s_%d" % (tag, k),
                (ax + 0.078, ay - 0.026, lz), (ax + 0.078, ay + 0.026, lz + 0.006),
                0.005, "STEEL_LIGHT", vertices=6)

        if c.get("kneepad"):
            kp = knee + V3(0.066, 0, 0)
            ball("kneepad_" + tag, kp, 0.072, M(c["kneepad"], 0.42),
                 scale=(0.52, 1.02, 1.12), seg=12, rings=7)
        if c.get("leg_stripe"):
            ys = ay + (0.001 if side == "L" else -0.001)
            box("leg_band_%s" % tag,
                (knee.x, ys + (0.068 if side == "L" else -0.068), 0.400),
                (0.075, 0.020, 0.055), M(c["leg_stripe"], 0.36), bevel=0.006,
                rot=(0, D(-8), 0))


def build_head(c):
    skin = M(c["skin"], 0.22)
    dark = M("BLACK", 0.28)
    # anatomical head loft
    head_rings = [super_ring(z, cx, rx, ry, 20, power=2.02)
                  for z, cx, rx, ry in [
                      (1.545, 0.036, 0.042, 0.055), (1.562, 0.040, 0.064, 0.074),
                      (1.588, 0.038, 0.082, 0.086), (1.620, 0.032, 0.092, 0.093),
                      (1.655, 0.028, 0.096, 0.097), (1.688, 0.024, 0.098, 0.099),
                      (1.722, 0.018, 0.099, 0.100), (1.755, 0.014, 0.088, 0.089),
                      (1.778, 0.012, 0.058, 0.058), (1.788, 0.012, 0.014, 0.014),
                  ]]
    wear(loft("head", head_rings, skin), 0.0012)
    ball("jaw", (0.062, 0.0, 1.585), 0.060, skin, scale=(0.92, 1.22, 0.72),
         seg=14, rings=8)
    ball("nose", (0.122, 0.0, 1.648), 0.020, skin, scale=(1.05, 0.82, 1.45),
         seg=10, rings=6)
    box("mouth", (0.118, 0.0, 1.596), (0.010, 0.044, 0.008),
        M("LEATHER_DARK", 0.3), bevel=0.002)
    for sy in (-1, 1):
        tag = "l" if sy > 0 else "r"
        ball("eye_" + tag, (0.113, sy * 0.037, 1.673), 0.012, dark,
             scale=(0.6, 1.1, 0.75), seg=10, rings=6)
        box("brow_" + tag, (0.116, sy * 0.038, 1.692), (0.014, 0.038, 0.010),
            M(c.get("hair") or "LEATHER_DARK", 0.3), bevel=0.003)
        ball("ear_" + tag, (0.024, sy * 0.097, 1.650), 0.022, skin,
             scale=(0.75, 0.55, 1.35), seg=10, rings=6)
    # hair / brow cap
    if c.get("hair") and not (c.get("helmet") or "").startswith("full"):
        hm = M(c["hair"], 0.35)
        ball("hair", (0.000, 0.0, 1.726), 0.100, hm,
             scale=(1.00, 1.00, 0.72), seg=18, rings=9)


# ----------------------------------------------------------------------------
# Common uniform gear
# ----------------------------------------------------------------------------
def add_belt(c, z=1.075):
    mat = M(c.get("belt", "LEATHER_DARK"), 0.46)
    bk = M(c.get("buckle", "STEEL_LIGHT"), 0.35, rust=0.10)
    rings = [super_ring(z + dz, 0.006, rx, ry, 22, power=2.12)
             for dz, rx, ry in [(-0.030, 0.116, 0.152), (0.0, 0.121, 0.158),
                                (0.030, 0.116, 0.152)]]
    loft("belt", rings, mat)
    buckle("buckle", (0.135, 0.0, z), (0.026, 0.078, 0.056), bk)
    for sy in (-1, 1):
        tag = "l" if sy > 0 else "r"
        pouch("pouch_" + tag, (0.028, sy * 0.170, z - 0.008),
              (0.082, 0.046, 0.112), M(c.get("pouch", "OLIVE_DARK"), 0.44),
              M(c.get("pouch_flap", c.get("pouch", "OLIVE_DARK")), 0.40))


def add_vest(c, mat_name, accent=None, shoulder_armor=False, front_plate=True):
    vm = M(mat_name, 0.40)
    am = M(accent, 0.36) if accent else vm
    if front_plate:
        rings = [super_ring(z, cx, rx, ry, 22, power=2.25)
                 for z, cx, rx, ry in [
                     (1.245, 0.012, 0.134, 0.176), (1.310, 0.014, 0.150, 0.200),
                     (1.375, 0.012, 0.155, 0.220), (1.420, 0.008, 0.144, 0.224),
                 ]]
        wear(loft("chest_vest", rings, vm), 0.002)
        box("vest_panel", (0.155, 0.0, 1.340), (0.026, 0.230, 0.175),
            vm, bevel=0.014)
        box("vest_panel_trim", (0.168, 0.0, 1.340), (0.010, 0.190, 0.024),
            am, bevel=0.004)
        for sy in (-1, 1):
            tag = "l" if sy > 0 else "r"
            box("vest_pocket_" + tag, (0.165, sy * 0.072, 1.290),
                (0.030, 0.072, 0.070), am, bevel=0.008)
    for sy in (-1, 1):
        tag = "l" if sy > 0 else "r"
        strap("vest_strap_" + tag, (0.105, sy * 0.115, 1.425),
              (-0.135, sy * 0.115, 1.260), 0.048, 0.016, am)
        buckle("vest_buckle_" + tag, (0.04, sy * 0.118, 1.375),
               (0.024, 0.052, 0.038))
        if shoulder_armor:
            sh, el, _ = arm_points(side_name(sy), c.get("pose", "rifle"))
            ball("shoulder_armor_" + tag, sh + V3(0.0, sy * 0.030, 0.018),
                 0.104, vm, scale=(1.00, 0.82, 0.58), seg=18, rings=9)
            box("shoulder_trim_" + tag, (sh.x, sh.y + sy * 0.048, sh.z + 0.056),
                (0.125, 0.065, 0.018), am, bevel=0.006)


def side_name(sy):
    return "L" if sy > 0 else "R"


def add_backpack(c, body, flap=None, accent=None, size=(0.17, 0.30, 0.34),
                 z=1.30, x=-0.215, roll_top=True):
    bm, fm = M(body, 0.44), M(flap or body, 0.38)
    am = M(accent, 0.36) if accent else fm
    sx, sy, sz = size
    box("backpack", (x, 0.0, z), (sx, sy, sz), bm, bevel=0.032)
    box("backpack_flap", (x - sx * 0.06, 0.0, z + sz * 0.40),
        (sx * 0.92, sy * 1.03, sz * 0.24), fm, bevel=0.018)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        box("backpack_pocket_" + tag, (x - 0.01, s * (sy * 0.5 + 0.022),
                                       z - 0.035),
            (sx * 0.65, 0.060, sz * 0.46), fm, bevel=0.014)
        strap("backpack_strap_" + tag,
              (x + sx * 0.40, s * 0.115, z + sz * 0.42),
              (0.115, s * 0.115, z + sz * 0.36), 0.042, 0.014, bm)
        buckle("backpack_buckle_" + tag,
               (-0.010, s * 0.118, z + sz * 0.30), (0.022, 0.048, 0.036))
    if roll_top:
        cyl("bedroll", (x, 0.0, z + sz * 0.58), 0.052, sy * 0.96,
            am, axis="Y", vertices=14, bevel=0.010)
        for s in (-1, 1):
            cyl("bedroll_strap_%s" % ("l" if s > 0 else "r"),
                (x, s * sy * 0.28, z + sz * 0.58), 0.056, 0.022,
                "LEATHER_DARK", axis="Y", vertices=12)


def add_helmet(c, style, color, rim=None, visor=None, lens=None):
    hm = M(color, 0.36, rust=0.08 if "STEEL" in color else 0.0)
    if style == "beret":
        cyl("helmet_beret_band", (0.010, 0.0, 1.740), 0.103, 0.028,
            M(rim or color, 0.38), vertices=24, bevel=0.006)
        ball("helmet_beret", (0.006, 0.010, 1.778), 0.118, hm,
             scale=(1.05, 1.08, 0.55), seg=24, rings=10, rot=(0, D(-8), D(6)))
        ball("helmet_badge", (0.115, 0.010, 1.778), 0.018,
             M("GOLD_TRIM", 0.25), scale=(0.35, 1.0, 1.0), seg=10, rings=6)
    elif style == "cap":
        prof = [(0.0, 1.735), (0.104, 1.735), (0.110, 1.760),
                (0.104, 1.800), (0.075, 1.826), (0.0, 1.834)]
        rc.lathe("helmet_cap", prof, hm, segments=26, loc=(0.012, 0.0, 0.0))
        ball("helmet_peak", (0.125, 0.0, 1.748), 0.095, M(rim or color, 0.38),
             scale=(0.72, 0.90, 0.14), seg=20, rings=8)
        box("helmet_badge", (0.115, 0.0, 1.788), (0.014, 0.036, 0.032),
            M("GOLD_TRIM", 0.25), bevel=0.004)
    elif style == "steel":
        prof = [(0.0, 1.700), (0.112, 1.700), (0.116, 1.735),
                (0.112, 1.785), (0.086, 1.818), (0.0, 1.832)]
        rc.lathe("helmet_dome", prof, hm, segments=26, loc=(0.014, 0.0, 0.0))
        rc.lathe("helmet_rim", [(0.108, 1.702), (0.122, 1.706),
                                (0.122, 1.720), (0.108, 1.722)],
                 M(rim or color, 0.42), segments=26, loc=(0.014, 0.0, 0.0))
        for s in (-1, 1):
            box("helmet_ear_%s" % ("l" if s > 0 else "r"),
                (0.012, s * 0.115, 1.672), (0.100, 0.022, 0.080),
                hm, bevel=0.008)
    elif style == "full":
        # sealed armored / space helmet
        prof = [(0.0, 1.575), (0.098, 1.580), (0.118, 1.625),
                (0.126, 1.690), (0.122, 1.755), (0.094, 1.805),
                (0.048, 1.830), (0.0, 1.838)]
        rc.lathe("helmet_shell", prof, hm, segments=28, loc=(0.014, 0.0, 0.0))
        box("helmet_collar", (0.010, 0.0, 1.556), (0.140, 0.230, 0.046),
            M(rim or color, 0.38), bevel=0.012)
        vm = M(visor or "BLACK", 0.20)
        ball("helmet_visor", (0.112, 0.0, 1.685), 0.088, vm,
             scale=(0.62, 1.05, 0.78), seg=22, rings=12)
        if lens:
            for s in (-1, 1):
                ball("helmet_lens_%s" % ("l" if s > 0 else "r"),
                     (0.162, s * 0.048, 1.685), 0.020, M(lens, 0.12),
                     scale=(0.5, 1.0, 1.0), seg=10, rings=6)
    elif style == "tactical":
        prof = [(0.0, 1.715), (0.108, 1.715), (0.114, 1.755),
                (0.102, 1.795), (0.068, 1.822), (0.0, 1.830)]
        rc.lathe("helmet_dome", prof, hm, segments=26, loc=(0.014, 0.0, 0.0))
        box("helmet_rail", (0.122, 0.0, 1.770), (0.030, 0.068, 0.022),
            M("STEEL_DARK", 0.40), bevel=0.005)
        for s in (-1, 1):
            tag = "l" if s > 0 else "r"
            box("helmet_ear_" + tag, (0.020, s * 0.112, 1.676),
                (0.085, 0.026, 0.070), M(rim or color, 0.40), bevel=0.008)
            cyl("goggle_%s" % tag, (0.118, s * 0.044, 1.700), 0.028, 0.022,
                M(visor or "GLASS", 0.20), axis="X", vertices=14, bevel=0.004)
        strap("chinstrap", (0.082, -0.090, 1.705),
              (0.070, 0.0, 1.565), 0.018, 0.008, "LEATHER_DARK")
        strap("chinstrap_r", (0.082, 0.090, 1.705),
              (0.070, 0.0, 1.565), 0.018, 0.008, "LEATHER_DARK")


def add_gasmask(c, body="SUIT_DARK", lens="RAD_GREEN"):
    bm = M(body, 0.42)
    ball("face_mask", (0.072, 0.0, 1.638), 0.086, bm,
         scale=(0.85, 1.02, 0.98), seg=18, rings=10)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("goggle_frame_%s" % tag, (0.132, s * 0.044, 1.678), 0.032, 0.022,
            M("STEEL_DARK", 0.38), axis="X", vertices=14, bevel=0.004)
        ball("goggle_lens_%s" % tag, (0.145, s * 0.044, 1.678), 0.025,
             M(lens, 0.18), scale=(0.42, 1.0, 1.0), seg=12, rings=7)
    cyl("mask_filter", (0.148, 0.0, 1.600), 0.036, 0.046,
        M("STEEL_DARK", 0.42), axis="X", vertices=14, bevel=0.006)
    for k in range(3):
        cyl("mask_filter_ring_%d" % k, (0.170 + k * 0.008, 0.0, 1.600),
            0.038 - k * 0.004, 0.006, M("STEEL_LIGHT", 0.35), axis="X", vertices=14)
    pipe("mask_hose_l", [(0.140, 0.055, 1.580), (0.100, 0.115, 1.510),
                         (-0.060, 0.140, 1.440), (-0.160, 0.120, 1.360)],
         0.016, M("RUBBER", 0.45))


# ----------------------------------------------------------------------------
# Weapons / special equipment (all named rifle_*/launcher_*/grenade_* -> hand.R)
# ----------------------------------------------------------------------------
def weapon_rifle(c, style="ak", mat="GUNMETAL", stock="WOOD", accent=None):
    gm = M(mat, 0.42, rust=0.14)
    st = M(stock, 0.44)
    am = M(accent or "STEEL_DARK", 0.40, rust=0.10)
    # weapon axis: angled slightly upward toward +X, from right hand
    o = V3(0.275, -0.070, 1.030)
    d = V3(0.985, 0.105, 0.035).normalized()
    q = d.to_track_quat("X", "Z")
    rot = q.to_euler()

    def wp(t, y=0.0, z=0.0):
        return o + q @ V3(t, y, z)

    box("rifle_receiver", wp(0.045, 0, 0.010), (0.255, 0.062, 0.092), gm,
        bevel=0.010, rot=rot)
    box("rifle_dustcover", wp(0.045, 0, 0.062), (0.230, 0.056, 0.022), am,
        bevel=0.006, rot=rot)
    cyl("rifle_barrel", wp(0.385, 0, 0.024), 0.015, 0.340, gm, axis="X",
        vertices=12, bevel=0.003, rot=rot)
    cyl("rifle_gas_tube", wp(0.300, 0, 0.058), 0.011, 0.180, am, axis="X",
        vertices=10, rot=rot)
    cyl("rifle_muzzle", wp(0.558, 0, 0.024), 0.022, 0.045, am, axis="X",
        vertices=12, bevel=0.004, rot=rot)
    box("rifle_handguard", wp(0.280, 0, 0.008), (0.175, 0.056, 0.060), st,
        bevel=0.010, rot=rot)
    for k in range(4):
        box("rifle_vent_%d" % k, wp(0.220 + k * 0.040, 0, 0.040),
            (0.014, 0.058, 0.008), "BLACK", bevel=0.002, rot=rot)
    # butt stock (angled down/back)
    box("rifle_stock", wp(-0.175, 0, -0.020), (0.230, 0.052, 0.088), st,
        bevel=0.012, rot=(rot[0], rot[1], rot[2] + D(4)))
    box("rifle_buttpad", wp(-0.292, 0, -0.030), (0.022, 0.054, 0.098),
        M("RUBBER", 0.5), bevel=0.005, rot=rot)
    box("rifle_pistolgrip", wp(-0.045, 0, -0.075), (0.042, 0.038, 0.100),
        st, bevel=0.008, rot=(rot[0], rot[1] - D(18), rot[2]))
    box("rifle_trigger_guard", wp(0.015, 0, -0.055), (0.070, 0.020, 0.020),
        am, bevel=0.003, rot=rot)
    # magazine
    if style == "ak":
        mag_rot = (rot[0], rot[1] + D(20), rot[2])
        box("rifle_magazine", wp(0.090, 0, -0.105), (0.052, 0.040, 0.155),
            am, bevel=0.008, rot=mag_rot)
        box("rifle_mag_rib", wp(0.100, 0, -0.115), (0.014, 0.044, 0.120),
            gm, bevel=0.002, rot=mag_rot)
    elif style == "drum":
        cyl("rifle_drum", wp(0.095, 0, -0.100), 0.072, 0.048, am,
            axis="Y", vertices=20, bevel=0.006, rot=rot)
    else:
        box("rifle_magazine", wp(0.105, 0, -0.110), (0.048, 0.036, 0.165),
            am, bevel=0.008, rot=(rot[0], rot[1] - D(8), rot[2]))
    # sights
    box("rifle_rear_sight", wp(-0.060, 0, 0.075), (0.030, 0.036, 0.028), am,
        bevel=0.004, rot=rot)
    box("rifle_front_sight", wp(0.500, 0, 0.062), (0.022, 0.020, 0.048), am,
        bevel=0.003, rot=rot)
    pipe("rifle_sling", [wp(-0.10, -0.030, 0.02), wp(0.05, -0.075, -0.09),
                         wp(0.22, -0.040, 0.02)], 0.006, M("LEATHER_DARK", 0.45))
    return wp, q, rot


def weapon_pistol(c, style="chrono", mat="GUNMETAL", accent="STEEL_LIGHT"):
    gm = M(mat, 0.40, rust=0.10)
    am = M(accent, 0.32)
    o = V3(0.335, -0.105, 1.215)
    d = V3(0.99, 0.08, -0.03).normalized()
    q = d.to_track_quat("X", "Z")
    rot = q.to_euler()

    def wp(t, y=0.0, z=0.0):
        return o + q @ V3(t, y, z)

    box("rifle_pistol_slide", wp(0.075, 0, 0.025), (0.190, 0.040, 0.052), gm,
        bevel=0.008, rot=rot)
    box("rifle_pistol_frame", wp(0.070, 0, -0.010), (0.150, 0.036, 0.026), am,
        bevel=0.005, rot=rot)
    box("rifle_pistol_grip", wp(-0.010, 0, -0.075), (0.045, 0.036, 0.115),
        M("LEATHER_DARK", 0.42), bevel=0.008,
        rot=(rot[0], rot[1] + D(16), rot[2]))
    cyl("rifle_pistol_barrel", wp(0.195, 0, 0.018), 0.013, 0.095, gm,
        axis="X", vertices=12, rot=rot)
    if style == "suppressed":
        cyl("rifle_suppressor", wp(0.275, 0, 0.018), 0.022, 0.165,
            M("BLACK", 0.35), axis="X", vertices=14, bevel=0.005, rot=rot)
    elif style == "chrono":
        for k in range(3):
            cyl("rifle_chrono_coil_%d" % k, wp(0.175 + k * 0.032, 0, 0.018),
                0.028, 0.010, M("CYAN_LIGHT", 0.10), axis="X", vertices=14, rot=rot)
    box("rifle_pistol_sight", wp(0.155, 0, 0.056), (0.016, 0.012, 0.014),
        M("CYAN_LIGHT", 0.1), bevel=0.002, rot=rot)
    return wp, q, rot


def weapon_heavy(c, kind="flak", body="GUNMETAL", accent="STEEL_DARK"):
    """Shoulder-supported heavy weapon (FLAKT / DESO / JUMPJET / LUNR)."""
    gm = M(body, 0.44, rust=0.18)
    am = M(accent, 0.42, rust=0.12)
    o = V3(0.095, -0.085, 1.320)
    d = V3(0.995, 0.060, 0.070).normalized()
    q = d.to_track_quat("X", "Z")
    rot = q.to_euler()

    def wp(t, y=0.0, z=0.0):
        return o + q @ V3(t, y, z)

    box("launcher_receiver", wp(0.130, 0, 0), (0.300, 0.105, 0.120), gm,
        bevel=0.018, rot=rot)
    cyl("launcher_barrel", wp(0.480, 0, 0.010), 0.042, 0.420, gm, axis="X",
        vertices=16, bevel=0.006, rot=rot)
    cyl("launcher_breech", wp(-0.055, 0, 0), 0.082, 0.160, am, axis="X",
        vertices=18, bevel=0.010, rot=rot)
    box("launcher_shroud", wp(0.390, 0, 0.010), (0.220, 0.118, 0.118), am,
        bevel=0.014, rot=rot)
    for k in range(5):
        box("launcher_vent_%d" % k, wp(0.310 + k * 0.038, 0, 0.072),
            (0.016, 0.100, 0.010), "BLACK", bevel=0.002, rot=rot)
    box("launcher_grip", wp(0.190, 0, -0.110), (0.046, 0.044, 0.125),
        M("LEATHER_DARK", 0.45), bevel=0.008, rot=rot)
    box("launcher_sight", wp(0.120, 0, 0.088), (0.085, 0.040, 0.052), am,
        bevel=0.008, rot=rot)
    cyl("launcher_muzzle", wp(0.700, 0, 0.010), 0.058, 0.055, am, axis="X",
        vertices=16, bevel=0.006, rot=rot)
    if kind == "flak":
        box("launcher_mag", wp(0.155, -0.045, -0.105),
            (0.100, 0.050, 0.155), am, bevel=0.010, rot=rot)
        for k in range(6):
            cyl("launcher_belt_%d" % k, wp(0.030 + k * 0.030, 0.068, -0.020),
                0.013, 0.036, M("GOLD_TRIM", 0.40, rust=0.16), axis="Y",
                vertices=10, rot=rot)
        rod("launcher_bipod_l", wp(0.560, 0.040, -0.020),
            wp(0.600, 0.165, -0.320), 0.012, am)
        rod("launcher_bipod_r", wp(0.560, -0.040, -0.020),
            wp(0.600, -0.165, -0.320), 0.012, am)
    elif kind == "rad":
        cyl("launcher_rad_tank", wp(0.240, 0, 0.010), 0.082, 0.230,
            M("RAD_GREEN", 0.14), axis="X", vertices=18, bevel=0.010, rot=rot)
        for k in range(3):
            cyl("launcher_rad_ring_%d" % k, wp(0.170 + k * 0.070, 0, 0.010),
                0.088, 0.012, M("STEEL_DARK", 0.42), axis="X", vertices=18, rot=rot)
        pipe("launcher_rad_hose", [wp(-0.020, 0.075, 0.050),
                                   wp(0.100, 0.130, 0.090),
                                   wp(0.240, 0.110, 0.050)], 0.016, "RUBBER")
    elif kind == "rocket":
        cyl("launcher_tube", wp(0.260, 0, 0.020), 0.062, 0.420,
            am, axis="X", vertices=18, bevel=0.008, rot=rot)
        cyl("launcher_warhead", wp(0.720, 0, 0.010), 0.048, 0.090,
            M("RAD_GREEN" if c["id"] == "DESO" else "ORANGE", 0.25),
            axis="X", vertices=14, bevel=0.006, rot=rot)
    return wp, q, rot


def add_dynamite_bundle(c, name, loc, count=3):
    bm = M("CRIMSON", 0.38)
    tm = M("GOLD_TRIM", 0.40)
    for k in range(count):
        off = (k - (count - 1) * 0.5) * 0.032
        cyl("%s_stick_%d" % (name, k), (loc[0], loc[1] + off, loc[2]),
            0.016, 0.150, bm, axis="Z", vertices=10, bevel=0.004)
    box(name + "_tie", (loc[0], loc[1], loc[2]), (0.040, count * 0.035, 0.024),
        tm, bevel=0.004)
    pipe(name + "_fuse", [loc, (loc[0] - 0.020, loc[1], loc[2] + 0.110),
                          (loc[0] - 0.075, loc[1] + 0.020, loc[2] + 0.130)],
         0.005, "KHAKI")


# ----------------------------------------------------------------------------
# 12 unit configurations
# ----------------------------------------------------------------------------
UNITS = {
    "boris": dict(
        pants="KHAKI", shirt="FABRIC_RED", skin="SKIN", belt="LEATHER_DARK",
        buckle="GOLD_TRIM", hair="LEATHER_DARK", glove="LEATHER_BROWN", gloves=True,
        pose="rifle", stance="stand",
        helmet="beret", helmet_color="CRIMSON_DARK", helmet_rim="GOLD_TRIM",
        vest_color="CRIMSON_DARK", shoulder_armor=True,
    ),
    "brute": dict(
        pants="YURI_PURPLE", shirt="SKIN_MUTANT", skin="SKIN_MUTANT",
        belt="LEATHER_DARK", buckle="STEEL_DARK", boot="LEATHER_BROWN",
        sole="RUBBER", boot_cuff="STEEL_DARK", pose="fists", stance="wide",
        bulk=1.26, hip_w=1.10, muscular_arms=True, gloves=False,
        hair=None, kneepad=None,
    ),
    "ccomand": dict(
        pants="ALLIED_BLUE_DARK", shirt="CHRONO_BLUE", skin="SKIN_PALE",
        belt="STEEL_DARK", buckle="CHRONO_ICE", glove="SUIT_WHITE", gloves=True,
        pose="rifle", helmet="full", helmet_color="FABRIC_RED",
        helmet_rim="CHRONO_ICE", helmet_visor="CHRONO_BLUE",
        helmet_lens="CYAN_LIGHT", vest_color="SUIT_WHITE", shoulder_armor=True,
    ),
    "civan": dict(
        pants="SUIT_WHITE", shirt="CHRONO_BLUE", skin="SKIN_PALE",
        belt="STEEL_DARK", buckle="STEEL_LIGHT", glove="SUIT_DARK", gloves=True,
        pose="pistol", helmet="full", helmet_color="FABRIC_RED",
        helmet_rim="SUIT_DARK", helmet_visor="CHRONO_ICE",
        helmet_lens="CYAN_LIGHT", vest_color="SUIT_DARK", shoulder_armor=True,
    ),
    "cleg": dict(
        pants="SUIT_WHITE", shirt="CHRONO_BLUE", skin="SKIN_PALE",
        belt="STEEL_DARK", buckle="CHRONO_ICE", glove="SUIT_WHITE", gloves=True,
        pose="pistol", helmet="full", helmet_color="CHRONO_BLUE",
        helmet_rim="SUIT_WHITE", helmet_visor="BLACK",
        helmet_lens="CYAN_LIGHT", vest_color="CHRONO_ICE", shoulder_armor=True,
    ),
    "deso": dict(
        pants="SUIT_DARK", shirt="SUIT_DARK", skin="SKIN",
        belt="CRIMSON_DARK", buckle="STEEL_DARK", boot="BLACK",
        glove="RUBBER", gloves=True, pose="heavy", stance="wide",
        helmet="full", helmet_color="SUIT_DARK", helmet_rim="CRIMSON_DARK",
        helmet_visor="BLACK", helmet_lens="RAD_GREEN",
        vest_color="CRIMSON_DARK", shoulder_armor=True,
    ),
    "flakt": dict(
        pants="LEATHER_BROWN", shirt="FABRIC_RED", skin="SKIN",
        belt="LEATHER_DARK", buckle="STEEL_LIGHT", hair="LEATHER_DARK",
        glove="LEATHER_DARK", gloves=True, pose="heavy",
        helmet="steel", helmet_color="STEEL_DARK", helmet_rim="STEEL",
        vest_color="STEEL_DARK", shoulder_armor=False,
    ),
    "ghost": dict(
        pants="SEAL_TAN", shirt="SEAL_TAN", skin="SKIN",
        belt="LEATHER_DARK", buckle="STEEL_LIGHT", boot="BLACK",
        glove="BLACK", gloves=True, pose="rifle",
        helmet="tactical", helmet_color="OLIVE_DARK", helmet_rim="BLACK",
        helmet_visor="GLASS", vest_color="SEAL_VEST", shoulder_armor=False,
        kneepad="BLACK", elbow_pad="BLACK",
    ),
    "init": dict(
        pants="YURI_DARK", shirt="YURI_PURPLE", skin="SKIN",
        belt="YURI_DARK", buckle="YURI_MAGENTA", hair="YURI_DARK",
        glove="YURI_DARK", gloves=True, pose="pistol",
        helmet=None, leg_stripe="YURI_MAGENTA",
        vest_color="SUIT_GREY", shoulder_armor=True,
    ),
    "ivan": dict(
        pants="BLACK", shirt="CRIMSON_LIGHT", skin="SKIN_PALE",
        belt="LEATHER_DARK", buckle="GOLD_TRIM", hair="FABRIC_RED",
        glove="LEATHER_BROWN", gloves=True, pose="pistol",
        helmet="cap", helmet_color="CRIMSON", helmet_rim="LEATHER_DARK",
        vest_color="LEATHER_BROWN", shoulder_armor=False,
        leg_stripe="IVORY_LIGHT",
    ),
    "jumpjet": dict(
        pants="SUIT_WHITE", shirt="FLIGHT_BLUE", skin="SKIN_PALE",
        belt="STEEL_DARK", buckle="STEEL_LIGHT", boot="BLACK",
        glove="SUIT_WHITE", gloves=True, pose="launcher",
        helmet="full", helmet_color="SUIT_WHITE", helmet_rim="FLIGHT_BLUE",
        helmet_visor="GOLD_TRIM", helmet_lens="CYAN_LIGHT",
        vest_color="SUIT_WHITE", shoulder_armor=True,
    ),
    "lunr": dict(
        pants="SUIT_WHITE", shirt="SUIT_GREY", skin="SKIN_PALE",
        belt="CRIMSON", buckle="STEEL_LIGHT", boot="BLACK",
        glove="SUIT_WHITE", gloves=True, pose="launcher",
        helmet="full", helmet_color="SUIT_WHITE", helmet_rim="CRIMSON",
        helmet_visor="BLACK", helmet_lens="CYAN",
        vest_color="SUIT_DARK", shoulder_armor=True,
        kneepad="CRIMSON_DARK",
    ),
}


def build_boris(c):
    add_belt(c, 1.075)
    add_vest(c, "CRIMSON_DARK", "GOLD_TRIM", shoulder_armor=True)
    # Gold epaulettes & chest decoration
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        box("epaulettes_" + tag, (0.000, s * 0.225, 1.448),
            (0.135, 0.070, 0.022), M("GOLD_TRIM", 0.28), bevel=0.006)
        for k in range(3):
            cyl("epaulette_stripe_%s_%d" % (tag, k),
                (-0.040 + k * 0.040, s * 0.225, 1.461), 0.006, 0.060,
                M("CRIMSON", 0.3), axis="Y", vertices=8)
    box("medal_bar", (0.166, 0.060, 1.382), (0.014, 0.090, 0.026),
        M("GOLD_TRIM", 0.22), bevel=0.003)
    ball("medal_star", (0.176, 0.060, 1.382), 0.016, M("GOLD_TRIM", 0.20),
         scale=(0.4, 1, 1), seg=8, rings=5)
    add_backpack(c, "LEATHER_DARK", "CRIMSON_DARK", "KHAKI",
                 size=(0.14, 0.28, 0.30), roll_top=False)
    # Orange laser designator on right shoulder (matches sprite's orange accent)
    box("designator_body", (0.015, -0.275, 1.425), (0.115, 0.055, 0.075),
        M("ORANGE", 0.30), bevel=0.010)
    cyl("designator_lens", (0.080, -0.275, 1.425), 0.024, 0.018,
        M("CYAN_LIGHT", 0.10), axis="X", vertices=12)
    weapon_rifle(c, style="drum", mat="GUNMETAL", stock="LEATHER_BROWN", accent="STEEL_DARK")


def build_brute(c):
    # Heavy mutant physique: muscle ridges, leather harness, wrist wraps, purple shorts
    muscle = M("SKIN_MUTANT", 0.50)
    shadow = M("SUIT_GREY", 0.55)
    # pronounced pectorals, traps and abdominal ridges
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        ball("pectoral_" + tag, (0.132, s * 0.080, 1.370), 0.086, muscle,
             scale=(0.62, 1.05, 0.72), seg=14, rings=8)
        ball("trapezius_" + tag, (-0.020, s * 0.115, 1.430), 0.088, muscle,
             scale=(0.90, 0.85, 0.70), seg=14, rings=8)
        box("brow_ridge_" + tag, (0.118, s * 0.038, 1.692), (0.026, 0.048, 0.022),
            shadow, bevel=0.006)
        cyl("brow_eye_" + tag, (0.130, s * 0.038, 1.670), 0.016, 0.012,
            M("CRIMSON_DARK", 0.25), axis="X", vertices=10)
    for k in range(3):
        box("ab_ridge_%d" % k, (0.144, 0.0, 1.180 + k * 0.050),
            (0.024, 0.150 - k * 0.014, 0.026), shadow, bevel=0.008)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        sh, el, wr = arm_points(side_name(s), "fists")
        ball("muscle_bicep_" + tag, sh.lerp(el, 0.45) + V3(0.035, 0, 0),
             0.072, muscle, scale=(0.72, 1.0, 1.65), seg=14, rings=8)
        ball("muscle_forearm_" + tag, el.lerp(wr, 0.35) + V3(0.032, 0, 0),
             0.068, muscle, scale=(0.68, 1.0, 1.55), seg=14, rings=8)
        cyl("wrist_wrap_" + tag, wr + V3(0, 0, 0.055), 0.066, 0.095,
            M("LEATHER_BROWN", 0.52), vertices=14, bevel=0.008)
        ball("fist_" + tag, wr + V3(0.035, 0, -0.050), 0.082, muscle,
             scale=(1.08, 0.95, 1.12), seg=14, rings=8)
        for k in range(3):
            ball("knuckle_%s_%d" % (tag, k),
                 wr + V3(0.105, (k - 1) * 0.030, -0.060), 0.020, muscle,
                 seg=8, rings=5)
        # purple shorts leg cuffs
        hip, knee, ankle = leg_points(side_name(s), "wide")
        cyl("short_hem_" + tag, hip.lerp(knee, 0.46), 0.112, 0.065,
            M("YURI_PURPLE", 0.48), vertices=16, bevel=0.010,
            rot=(knee - hip).to_track_quat("Z", "Y").to_euler())
        # heavy shin armor plates
        box("shin_guard_" + tag, (knee.x + 0.010, knee.y + s * 0.005, 0.310),
            (0.045, 0.115, 0.250), M("LEATHER_BROWN", 0.52), bevel=0.016)
        for k in range(3):
            ball("shin_rivet_%s_%d" % (tag, k),
                 (knee.x + 0.036, knee.y + s * 0.005, 0.230 + k * 0.080),
                 0.012, M("STEEL_DARK", 0.45, rust=0.2), seg=8, rings=5)
    # diagonal leather chest harness
    strap("harness_front", (0.130, 0.180, 1.410), (-0.120, -0.170, 1.120),
          0.070, 0.020, M("LEATHER_BROWN", 0.50))
    strap("harness_back", (-0.130, 0.160, 1.400), (-0.100, -0.140, 1.100),
          0.065, 0.018, M("LEATHER_BROWN", 0.50))
    buckle("harness_buckle", (0.020, -0.020, 1.275),
           (0.030, 0.082, 0.056), "STEEL_DARK")
    add_belt(c, 1.060)


def build_ccomand(c):
    add_belt(c, 1.075)
    add_vest(c, "SUIT_WHITE", "CHRONO_BLUE", shoulder_armor=True)
    # Chrono core emblem on chest
    cyl("chrono_core_ring", (0.170, 0.0, 1.348), 0.056, 0.020,
        M("CHRONO_ICE", 0.18), axis="X", vertices=20, bevel=0.004)
    cyl("chrono_core", (0.181, 0.0, 1.348), 0.040, 0.014,
        M("CYAN_LIGHT", 0.10), axis="X", vertices=18)
    box("chrono_crest", (0.014, 0.0, 1.820), (0.032, 0.045, 0.065),
        M("GOLD_TRIM", 0.25), bevel=0.006)
    add_backpack(c, "CHRONO_BLUE", "SUIT_WHITE", "CHRONO_ICE",
                 size=(0.16, 0.30, 0.32), roll_top=False)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("chrono_pack_coil_%s" % tag, (-0.230, s * 0.100, 1.300),
            0.052, 0.180, M("CHRONO_ICE", 0.20), vertices=14, bevel=0.006)
        cyl("chrono_pack_cap_%s" % tag, (-0.230, s * 0.100, 1.400),
            0.058, 0.022, M("STEEL_DARK", 0.35), vertices=14)
    weapon_rifle(c, style="mag", mat="GUNMETAL", stock="CHRONO_BLUE", accent="CHRONO_ICE")


def build_civan(c):
    add_belt(c, 1.075)
    add_vest(c, "SUIT_DARK", "FABRIC_RED", shoulder_armor=True)
    # Chrono pack + bomb satchel
    add_backpack(c, "CHRONO_BLUE", "SUIT_DARK", "CHRONO_ICE",
                 size=(0.16, 0.30, 0.32), roll_top=False)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("chrono_coil_%s" % tag, (-0.225, s * 0.110, 1.310),
            0.048, 0.170, M("CHRONO_ICE", 0.20), vertices=14, bevel=0.005)
    box("bomb_satchel", (-0.075, -0.205, 1.055), (0.140, 0.095, 0.175),
        M("LEATHER_BROWN", 0.48), bevel=0.018)
    box("bomb_satchel_flap", (-0.075, -0.205, 1.145), (0.150, 0.105, 0.045),
        M("LEATHER_DARK", 0.45), bevel=0.010)
    add_dynamite_bundle(c, "satchel_dynamite", (-0.080, -0.260, 1.215), 3)
    # Detonator in left hand
    box("grenade_detonator", (0.145, 0.190, 0.990), (0.090, 0.070, 0.055),
        M("STEEL_DARK", 0.40), bevel=0.008)
    cyl("grenade_detonator_knob", (0.145, 0.190, 1.030), 0.018, 0.030,
        M("CRIMSON", 0.35), vertices=10)
    weapon_pistol(c, style="chrono", mat="GUNMETAL", accent="CHRONO_ICE")


def build_cleg(c):
    add_belt(c, 1.075)
    add_vest(c, "CHRONO_ICE", "CHRONO_BLUE", shoulder_armor=True)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        box("leg_armor_" + tag, (0.052 if s > 0 else -0.042, s * 0.122, 0.360),
            (0.052, 0.110, 0.220), M("CHRONO_ICE", 0.30), bevel=0.014)
        box("gauntlet_" + tag, (0.095, s * 0.215, 1.060),
            (0.080, 0.080, 0.105), M("CHRONO_ICE", 0.30), bevel=0.014)
    # Chrono emitter backpack
    box("backpack", (-0.215, 0.0, 1.305), (0.175, 0.310, 0.360),
        M("CHRONO_BLUE", 0.34), bevel=0.030)
    cyl("chrono_emitter", (-0.245, 0.0, 1.420), 0.095, 0.120,
        M("CHRONO_ICE", 0.20), axis="X", vertices=20, bevel=0.012)
    ball("chrono_emitter_core", (-0.315, 0.0, 1.420), 0.060,
         M("CYAN_LIGHT", 0.10), scale=(0.5, 1, 1), seg=16, rings=8)
    for s in (-1, 1):
        rod("chrono_antenna_%s" % ("l" if s > 0 else "r"),
            (-0.220, s * 0.120, 1.480), (-0.250, s * 0.145, 1.690),
            0.009, M("STEEL_LIGHT", 0.35))
        strap("backpack_strap_%s" % ("l" if s > 0 else "r"),
              (-0.140, s * 0.115, 1.460), (0.110, s * 0.115, 1.420),
              0.046, 0.014, "CHRONO_BLUE")
    weapon_pistol(c, style="chrono", mat="CHRONO_ICE", accent="CHRONO_BLUE")


def build_deso(c):
    add_gasmask(c, "SUIT_DARK", "RAD_GREEN")
    add_belt(c, 1.075)
    add_vest(c, "CRIMSON_DARK", "SUIT_DARK", shoulder_armor=True)
    # Radiation canisters on chest & back
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("rad_canister_%s" % tag, (0.175, s * 0.085, 1.340), 0.048, 0.160,
            M("RAD_GREEN", 0.16), vertices=16, bevel=0.008)
        cyl("rad_canister_cap_%s" % tag, (0.175, s * 0.085, 1.425), 0.052, 0.024,
            M("STEEL_DARK", 0.40, rust=0.12), vertices=16)
        box("rad_thigh_plate_" + tag,
            (0.050 if s > 0 else -0.040, s * 0.125, 0.720),
            (0.055, 0.105, 0.220), M("CRIMSON_DARK", 0.44), bevel=0.014)
    box("rad_backpack", (-0.215, 0.0, 1.310), (0.185, 0.320, 0.370),
        M("SUIT_DARK", 0.48), bevel=0.030)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("rad_tank_%s" % tag, (-0.255, s * 0.105, 1.320), 0.065, 0.280,
            M("RAD_GREEN", 0.18), vertices=16, bevel=0.010)
        pipe("rad_hose_%s" % tag, [(-0.230, s * 0.120, 1.440),
                                   (-0.150, s * 0.165, 1.460),
                                   (0.040, s * 0.160, 1.400),
                                   (0.150, s * 0.100, 1.370)],
             0.016, M("RUBBER", 0.48))
    weapon_heavy(c, kind="rad", body="SUIT_DARK", accent="CRIMSON_DARK")


def build_flakt(c):
    add_belt(c, 1.075)
    add_vest(c, "STEEL_DARK", "FABRIC_RED", shoulder_armor=False)
    # Red tunic hem + ammo bandolier
    box("coat_hem", (0.000, 0.0, 0.905), (0.255, 0.355, 0.145),
        M("FABRIC_RED", 0.45), bevel=0.024)
    strap("bandolier", (0.120, 0.170, 1.420), (-0.110, -0.160, 1.120),
          0.055, 0.018, M("LEATHER_DARK", 0.48))
    for k in range(5):
        cyl("bandolier_round_%d" % k,
            (0.080 - k * 0.045, 0.120 - k * 0.062, 1.375 - k * 0.055),
            0.011, 0.042, M("GOLD_TRIM", 0.40, rust=0.14),
            axis="X", vertices=8)
    pouch("ammo_pouch_l", (0.040, 0.185, 1.045), (0.090, 0.050, 0.120),
          M("LEATHER_BROWN", 0.48), M("LEATHER_DARK", 0.44))
    weapon_heavy(c, kind="flak", body="GUNMETAL", accent="STEEL_DARK")


def build_ghost(c):
    add_belt(c, 1.075)
    add_vest(c, "SEAL_VEST", "OLIVE_DARK", shoulder_armor=False)
    # SEAL tactical vest pockets + C4 charges + diving knife
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        pouch("vest_mag_%s" % tag, (0.172, s * 0.070, 1.300),
              (0.038, 0.075, 0.105), M("OLIVE_DARK", 0.44),
              M("SEAL_TAN", 0.40))
        box("c4_block_%s" % tag, (-0.010, s * 0.165, 1.330),
            (0.075, 0.035, 0.095), M("OLIVE_DARK", 0.42), bevel=0.008)
        cyl("c4_detonator_%s" % tag, (-0.010, s * 0.185, 1.330),
            0.010, 0.010, M("CRIMSON", 0.3), axis="Y", vertices=8)
    box("knife_sheath", (0.030, -0.175, 0.950), (0.035, 0.045, 0.165),
        M("BLACK", 0.40), bevel=0.006)
    add_backpack(c, "OLIVE_DARK", "SEAL_TAN", "BLACK",
                 size=(0.15, 0.28, 0.30), roll_top=False)
    weapon_rifle(c, style="mag", mat="BLACK", stock="SEAL_TAN", accent="STEEL_DARK")
    cyl("rifle_suppressor", (0.840, 0.010, 1.090), 0.024, 0.170,
        M("BLACK", 0.32), axis="X", vertices=14, bevel=0.005)


def build_init(c):
    add_belt(c, 1.060)
    add_vest(c, "SUIT_GREY", "YURI_MAGENTA", shoulder_armor=True)
    # Psychic headband & forehead emitter
    pipe("psi_headband", [(-0.070, -0.102, 1.715), (0.030, -0.100, 1.722),
                          (0.115, 0.0, 1.720), (0.030, 0.100, 1.722),
                          (-0.070, 0.102, 1.715)], 0.014, M("YURI_MAGENTA", 0.30))
    ball("psi_gem", (0.125, 0.0, 1.720), 0.022, M("YURI_MAGENTA", 0.15),
         scale=(0.55, 1.0, 1.15), seg=12, rings=7)
    # Purple shoulder armor + psi gauntlet emitter
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        box("yuri_pauldron_" + tag, (0.000, s * 0.230, 1.420),
            (0.135, 0.095, 0.055), M("YURI_DARK", 0.40), bevel=0.014)
        cyl("psi_coil_%s" % tag, (0.205 if s < 0 else 0.095,
                                  s * 0.195, 1.120 if s < 0 else 1.080),
            0.040, 0.045, M("YURI_MAGENTA", 0.22), axis="X", vertices=14)
    weapon_pistol(c, style="chrono", mat="YURI_DARK", accent="YURI_MAGENTA")


def build_ivan(c):
    add_belt(c, 1.075)
    add_vest(c, "LEATHER_BROWN", "CRIMSON_DARK", shoulder_armor=False)
    # Goggles pushed up on red cap
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("goggle_%s" % tag, (0.115, s * 0.045, 1.790), 0.024, 0.018,
            M("GLASS", 0.22), axis="X", vertices=12, bevel=0.004)
    # Bomb satchel across back/hip + dynamite sticks
    box("bomb_satchel", (-0.090, -0.195, 1.065), (0.155, 0.105, 0.195),
        M("LEATHER_BROWN", 0.48), bevel=0.018)
    box("bomb_satchel_flap", (-0.090, -0.195, 1.165), (0.165, 0.115, 0.048),
        M("LEATHER_DARK", 0.45), bevel=0.010)
    add_dynamite_bundle(c, "satchel_dynamite", (-0.095, -0.255, 1.225), 4)
    add_dynamite_bundle(c, "chest_dynamite", (0.060, 0.175, 1.285), 3)
    # Detonator in left hand
    box("grenade_detonator", (0.145, 0.190, 0.990), (0.090, 0.070, 0.055),
        M("STEEL_DARK", 0.42), bevel=0.008)
    cyl("grenade_detonator_knob", (0.145, 0.190, 1.030), 0.018, 0.030,
        M("CRIMSON", 0.32), vertices=10)
    weapon_pistol(c, style="std", mat="GUNMETAL", accent="STEEL_LIGHT")


def build_jumpjet(c):
    add_belt(c, 1.075)
    add_vest(c, "SUIT_WHITE", "FLIGHT_BLUE", shoulder_armor=True)
    # Twin rocket-jet backpack with thrust nozzles and pressurized tanks
    box("jetpack_core", (-0.220, 0.0, 1.320), (0.155, 0.280, 0.340),
        M("FLIGHT_BLUE", 0.40), bevel=0.028)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("jetpack_tank_%s" % tag, (-0.250, s * 0.155, 1.340), 0.072, 0.340,
            M("SUIT_WHITE", 0.36, rust=0.06), vertices=18, bevel=0.010)
        cyl("jetpack_cap_%s" % tag, (-0.250, s * 0.155, 1.520), 0.076, 0.030,
            M("STEEL_DARK", 0.38), vertices=18)
        cyl("jetpack_nozzle_%s" % tag, (-0.250, s * 0.155, 1.115), 0.068, 0.105,
            M("STEEL_DARK", 0.40, rust=0.18), vertices=18, bevel=0.008)
        cyl("jetpack_glow_%s" % tag, (-0.250, s * 0.155, 1.062), 0.048, 0.012,
            M("ORANGE", 0.12), vertices=14)
        pipe("jetpack_hose_%s" % tag,
             [(-0.220, s * 0.110, 1.460), (-0.100, s * 0.160, 1.430),
              (0.060, s * 0.155, 1.360)], 0.014, M("RUBBER", 0.42))
    # Flight harness straps
    for s in (-1, 1):
        strap("flight_strap_%s" % ("l" if s > 0 else "r"),
              (-0.150, s * 0.115, 1.440), (0.120, s * 0.115, 1.280),
              0.048, 0.016, "FLIGHT_BLUE")
    weapon_heavy(c, kind="rocket", body="STEEL_DARK", accent="FLIGHT_BLUE")


def build_lunr(c):
    add_belt(c, 1.075)
    add_vest(c, "SUIT_DARK", "CRIMSON", shoulder_armor=True)
    # Soviet lunar rocket pack with twin vertical red/white canisters
    box("lunar_pack", (-0.215, 0.0, 1.315), (0.165, 0.290, 0.360),
        M("SUIT_GREY", 0.36, rust=0.06), bevel=0.028)
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        cyl("lunar_tank_%s" % tag, (-0.255, s * 0.160, 1.335), 0.070, 0.380,
            M("CRIMSON", 0.36), vertices=18, bevel=0.012)
        cyl("lunar_tank_band_%s" % tag, (-0.255, s * 0.160, 1.335), 0.074, 0.070,
            M("SUIT_WHITE", 0.34), vertices=18, bevel=0.006)
        cyl("lunar_nozzle_%s" % tag, (-0.255, s * 0.160, 1.115), 0.062, 0.080,
            M("STEEL_DARK", 0.42, rust=0.16), vertices=16, bevel=0.006)
        box("lunar_fin_%s" % tag, (-0.265, s * 0.235, 1.390),
            (0.090, 0.018, 0.240), M("CRIMSON", 0.36), bevel=0.006)
        strap("lunar_strap_%s" % tag, (-0.140, s * 0.115, 1.440),
              (0.120, s * 0.115, 1.290), 0.048, 0.016, "CRIMSON_DARK")
    # Red suit stripes + antennae
    for s in (-1, 1):
        tag = "l" if s > 0 else "r"
        box("arm_stripe_" + tag, (-0.010, s * 0.220, 1.355),
            (0.095, 0.020, 0.036), M("CRIMSON", 0.34), bevel=0.004)
    rod("lunar_antenna_l", (0.010, 0.065, 1.815), (0.005, 0.085, 1.852),
        0.006, M("CRIMSON", 0.3))
    rod("lunar_antenna_r", (0.010, -0.065, 1.815), (0.005, -0.085, 1.852),
        0.006, M("CRIMSON", 0.3))
    weapon_heavy(c, kind="rocket", body="SUIT_DARK", accent="SUIT_GREY")


BUILDERS = {
    "boris": build_boris, "brute": build_brute, "ccomand": build_ccomand,
    "civan": build_civan, "cleg": build_cleg, "deso": build_deso,
    "flakt": build_flakt, "ghost": build_ghost, "init": build_init,
    "ivan": build_ivan, "jumpjet": build_jumpjet, "lunr": build_lunr,
}


def build_asset(aid):
    c = dict(UNITS[aid])
    c["id"] = aid
    rc.reset_scene()
    build_torso(c)
    build_arms(c)
    build_legs(c)
    build_head(c)
    if c.get("helmet"):
        add_helmet(c, c["helmet"], c["helmet_color"], c.get("helmet_rim"),
                   c.get("helmet_visor"), c.get("helmet_lens"))
    BUILDERS[aid](c)
    rc.finish_asset(aid, out_root=OUT_ROOT)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    targets = list(UNITS.keys()) if (not args or "all" in args) else [a.lower() for a in args]
    for aid in targets:
        if aid not in UNITS:
            raise SystemExit("Unknown asset id: " + aid)
        print("BUILD_START", aid)
        build_asset(aid)


if __name__ == "__main__":
    main()
