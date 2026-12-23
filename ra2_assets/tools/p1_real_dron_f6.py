"""P1 DRON Soviet Terror Drone - realistic procedural 3D master (Blender 5.3).

Spider-like robotic assault drone: curved crimson armoured dome, sensor visor,
front drill and twin pincers, four articulated 3-joint legs with hydraulics,
hoses, fasteners and weathering. 1 BU = 1 m, +X forward, +Z up, Z=0 base.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import realistic_common as rc

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
r = math.radians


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


def build_dron():
    rc.reset_scene()
    RED = rc.make_material("CRIMSON", wear=0.42, seed=701)
    RED_L = rc.make_material("CRIMSON_LIGHT", wear=0.36, seed=702)
    RED_D = rc.make_material("CRIMSON_DARK", wear=0.50, seed=703)
    STEEL = rc.make_material("STEEL", wear=0.48, seed=704, rust=0.18)
    STEEL_L = rc.make_material("STEEL_LIGHT", wear=0.40, seed=705, rust=0.12)
    STEEL_D = rc.make_material("STEEL_DARK", wear=0.55, seed=706, rust=0.24)
    GUN = rc.make_material("GUNMETAL", wear=0.45, seed=707, rust=0.15)
    BLACK = rc.make_material("BLACK", wear=0.30, seed=708)
    RUBBER = rc.make_material("RUBBER", wear=0.40, seed=709)
    HAZ = rc.make_material("HAZARD", wear=0.45, seed=710)
    CYAN = rc.make_material("CYAN_LIGHT", wear=0.08, seed=711)
    ORANGE = rc.make_material("ORANGE", wear=0.12, seed=712)

    # ---- revolved lower chassis pan (octagonal flanged belly)
    pan = rc.lathe("chassis_pan", [
        (0.0, 0.20), (0.28, 0.20), (0.36, 0.24), (0.43, 0.30),
        (0.46, 0.37), (0.44, 0.42), (0.38, 0.44), (0.0, 0.44),
    ], STEEL_D, segments=32)
    rc.weathering_noise(pan, amount=0.004, seed=801)
    rc.add_cyl("chassis_rim", (0.0, 0.0, 0.44), 0.45, 0.075, STEEL,
               vertices=32, bevel=0.014)
    rc.rivet_ring("chassis_bolt", (0.0, 0.0), 0.425, 0.482, 20, STEEL_L, size=0.022)
    rc.add_cyl("belly_skid", (0.0, 0.0, 0.185), 0.22, 0.045, GUN,
               vertices=16, bevel=0.012)
    rc.add_torus("belly_skid_ring", (0.0, 0.0, 0.215), 0.21, 0.025,
                 STEEL_L, major_segments=24, minor_segments=8)

    # ---- curved crimson armoured dome with central black sensor cowl
    dome = rc.lathe("armour_dome", [
        (0.0, 0.47), (0.40, 0.47), (0.425, 0.51), (0.415, 0.58),
        (0.385, 0.66), (0.330, 0.73), (0.250, 0.79), (0.155, 0.825),
        (0.0, 0.835),
    ], RED, segments=36)
    rc.weathering_noise(dome, amount=0.004, seed=802, frequency=3.2)
    rc.add_cyl("dome_collar", (0.0, 0.0, 0.49), 0.435, 0.045, RED_D,
               vertices=32, bevel=0.010)
    rc.add_torus("dome_seam_ring", (0.0, 0.0, 0.66), 0.386, 0.018,
                 STEEL_D, major_segments=36, minor_segments=8)
    rc.add_cyl("sensor_cowl", (0.0, 0.0, 0.83), 0.22, 0.075, BLACK,
               vertices=24, bevel=0.018)
    rc.add_sphere("sensor_cap", (0.0, 0.0, 0.86), 0.175, GUN,
                  segments=24, rings=12, scale=(1.15, 1.0, 0.48))
    rc.add_torus("sensor_cap_rim", (0.0, 0.0, 0.875), 0.175, 0.020,
                 STEEL_L, major_segments=24, minor_segments=8)
    rc.rivet_ring("sensor_bolt", (0.0, 0.0), 0.205, 0.875, 12, STEEL_L, size=0.017)

    # radial armour plate ribs over the dome
    for i in range(8):
        a = i * math.pi / 4.0 + r(22.5)
        ca, sa = math.cos(a), math.sin(a)
        rc.pipe("dome_rib_%02d" % i, [
            (ca * 0.415, sa * 0.415, 0.51),
            (ca * 0.400, sa * 0.400, 0.61),
            (ca * 0.340, sa * 0.340, 0.72),
            (ca * 0.235, sa * 0.235, 0.80),
        ], 0.018, RED_D, bevel_res=3)
        rc.add_sphere("dome_rivet_%02d" % i, (ca * 0.428, sa * 0.428, 0.54),
                      0.020, STEEL_L, segments=8, rings=5)
    # rear cooling grilles and hazard panel
    rc.grille("rear_vent", (-0.43, 0.0, 0.57), (0.10, 0.40, 0.22), STEEL_D, slats=5)
    rc.add_box("hazard_plate", (-0.20, 0.0, 0.855), (0.22, 0.16, 0.025),
               HAZ, bevel=0.006, rot=(0, 0, r(15)))
    rc.add_cyl("beacon_base", (0.0, 0.0, 0.925), 0.065, 0.045, STEEL_D,
               vertices=12, bevel=0.008)
    rc.add_sphere("beacon", (0.0, 0.0, 0.970), 0.052, ORANGE, segments=14, rings=8)

    # ---- front sensor visor, optics and antennae
    rc.add_box("visor_frame", (0.39, 0.0, 0.58), (0.16, 0.44, 0.20),
               STEEL_D, bevel=0.025, rot=(0, r(-8), 0))
    rc.add_box("visor_glass", (0.475, 0.0, 0.585), (0.035, 0.36, 0.13),
               BLACK, bevel=0.008, rot=(0, r(-8), 0))
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_sphere("optic_ring_%s" % tag, (0.49, sy * 0.115, 0.59),
                      0.055, STEEL_L, segments=14, rings=8, scale=(0.55, 1.0, 1.0))
        rc.add_sphere("optic_%s" % tag, (0.515, sy * 0.115, 0.59),
                      0.038, CYAN, segments=14, rings=8, scale=(0.55, 1.0, 1.0))
        # forward antenna / pincer feeler
        rc.pipe("antenna_%s" % tag, [
            (0.30, sy * 0.30, 0.72), (0.42, sy * 0.32, 0.88),
            (0.46, sy * 0.28, 1.02), (0.44, sy * 0.22, 1.10),
        ], 0.015, STEEL_D, bevel_res=3)
        rc.add_sphere("antenna_tip_%s" % tag, (0.44, sy * 0.22, 1.10),
                      0.022, RED_L, segments=10, rings=6)

    # ---- central rotary drill assembly
    rc.add_cyl("drill_mount", (0.48, 0.0, 0.40), 0.14, 0.18, STEEL_D,
               axis="X", vertices=20, bevel=0.012)
    rc.add_cyl("drill_collar", (0.58, 0.0, 0.40), 0.115, 0.06, STEEL_L,
               axis="X", vertices=20, bevel=0.010)
    rc.add_cone("drill_bit", (0.82, 0.0, 0.40), 0.105, 0.012, 0.44,
                STEEL_L, axis="X", vertices=20)
    spiral = []
    for k in range(37):
        t = k / 36.0
        ang = t * 7.0 * math.pi
        rad = 0.105 * (1.0 - t) + 0.012
        spiral.append((0.60 + 0.44 * t, math.cos(ang) * rad, 0.40 + math.sin(ang) * rad))
    rc.pipe("drill_flute", spiral, 0.011, STEEL_D, bevel_res=2)

    # twin forward gripping claws
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_cyl("claw_hinge_%s" % tag, (0.36, sy * 0.30, 0.39), 0.075, 0.10,
                   GUN, axis="Y", vertices=12, bevel=0.008)
        rc.pipe("claw_arm_%s" % tag, [
            (0.40, sy * 0.32, 0.39), (0.60, sy * 0.36, 0.35),
            (0.76, sy * 0.26, 0.32), (0.82, sy * 0.16, 0.33),
        ], 0.032, STEEL_D, bevel_res=3)
        rc.add_cone("claw_tip_%s" % tag, (0.86, sy * 0.14, 0.33), 0.034, 0.006,
                    0.15, STEEL_L, axis="X", vertices=10,
                    rot=(0, -r(32), -sy * r(22)))

    # ---- four articulated spider legs (front/rear x 2 sides)
    for sy in (-1, 1):
        stag = "P" if sy > 0 else "N"
        for ix, (hx, fx, kx, fy, ky, fz) in enumerate([
            (0.20, 0.44, 0.30, 1.04, 0.92, 0.78),
            (-0.22, -0.50, -0.34, 1.06, 0.88, 0.76),
        ]):
            tag = "%s%d" % (stag, ix + 1)
            hip = Vector((hx, sy * 0.40, 0.50))
            knee = Vector((kx, sy * ky, fz))
            ankle = Vector((fx, sy * fy, 0.14))
            foot = Vector((fx + (0.08 if ix == 0 else -0.08), sy * (fy + 0.06), 0.015))

            # hip rotator housing + ball
            rc.add_cyl("hip_housing_" + tag, (hx, sy * 0.40, 0.50), 0.105, 0.16,
                       STEEL_D, axis="Y", vertices=16, bevel=0.012)
            rc.add_torus("hip_collar_" + tag, (hx, sy * 0.48, 0.50), 0.095, 0.020,
                         STEEL_L, rot=(r(90), 0, 0), major_segments=16, minor_segments=6)
            rc.add_sphere("hip_ball_" + tag, hip + Vector((0, sy * 0.10, 0.0)),
                          0.085, GUN, segments=16, rings=10)

            # femur: inner steel rod + armored upper sleeve + hydraulic piston
            p_hip = hip + Vector((0, sy * 0.10, 0.0))
            rc.rod("femur_core_" + tag, p_hip, knee, 0.046, STEEL_D, vertices=12)
            a = p_hip + (knee - p_hip) * 0.12
            b = p_hip + (knee - p_hip) * 0.82
            rc.rod("femur_armour_" + tag, a, b, 0.068, RED_D, vertices=12, bevel_cap=True)
            piston_a = p_hip + Vector((0.0, 0.0, 0.11))
            piston_b = knee + Vector((0.0, 0.0, 0.06))
            rc.rod("femur_piston_" + tag, piston_a, piston_b, 0.020, STEEL_L, vertices=10)
            rc.rod("femur_piston_sleeve_" + tag, piston_a,
                   piston_a + (piston_b - piston_a) * 0.55, 0.032, GUN, vertices=10)
            # hydraulic hose
            rc.pipe("leg_hose_" + tag, [
                tuple(p_hip + Vector((0.0, 0.0, 0.14))),
                tuple(p_hip.lerp(knee, 0.45) + Vector((0.0, 0.0, 0.18))),
                tuple(knee + Vector((0.0, 0.0, 0.10))),
            ], 0.014, RUBBER, bevel_res=3)

            # knee joint + cap
            rc.add_sphere("knee_ball_" + tag, knee, 0.078, GUN, segments=16, rings=10)
            rc.add_cyl("knee_pin_" + tag, knee, 0.042, 0.18, STEEL_L,
                       axis="X", vertices=12, bevel=0.008)
            for sx in (-1, 1):
                rc.add_sphere("knee_bolt_" + tag + ("P" if sx > 0 else "N"),
                              knee + Vector((sx * 0.095, 0, 0)), 0.022,
                              STEEL_L, segments=8, rings=5)

            # tibia: tapered segment + lower piston + ankle + claw foot
            rc.rod("tibia_core_" + tag, knee, ankle, 0.040, STEEL_D, vertices=12)
            s = knee + (ankle - knee) * 0.16
            e = knee + (ankle - knee) * 0.66
            rc.rod("tibia_armour_" + tag, s, e, 0.058, STEEL, vertices=12, bevel_cap=True)
            rc.rod("tibia_rod_" + tag, knee + Vector((0, -sy * 0.05, -0.02)),
                   ankle + Vector((0, -sy * 0.03, 0.04)), 0.017, STEEL_L, vertices=8)
            rc.add_sphere("ankle_" + tag, ankle, 0.048, GUN, segments=12, rings=8)
            rc.rod("foot_claw_" + tag, ankle, foot, 0.032, STEEL_D, vertices=10)
            rc.add_cone("foot_tip_" + tag, foot, 0.032, 0.004, 0.09,
                        STEEL_L, axis="Z", vertices=10,
                        rot=(sy * r(18), 0, 0))
            # small hazard stripe band on femur
            rc.add_torus("femur_band_" + tag, tuple(p_hip.lerp(knee, 0.52)),
                         0.068, 0.012, HAZ, major_segments=12, minor_segments=6)

    ground_center()
    rc.finish_asset("dron", out_root=OUT_ROOT)


if __name__ == "__main__":
    build_dron()
