"""P1 building: GAPILL Allied Pill Box, realistic procedural master (Blender 5.3).

Style anchor for the remaining P1 pending assets: revolved/lofted forms,
weathered PBR textures, panel seams, rivets, grilles and surface wear.
Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_bld_gapill.py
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

def build_gapill():
    rc.reset_scene()
    CONC = rc.make_material("CONCRETE", wear=0.65, seed=101)
    CONC_L = rc.make_material("CONCRETE_LIGHT", wear=0.60, seed=102)
    CONC_D = rc.make_material("CONCRETE_DARK", wear=0.70, seed=103)
    WHITE = rc.make_material("IVORY_LIGHT", wear=0.42, seed=104)
    WHITE2 = rc.make_material("IVORY", wear=0.48, seed=105)
    WHITE_D = rc.make_material("IVORY_DARK", wear=0.58, seed=106)
    RED = rc.make_material("CRIMSON", wear=0.45, seed=107)
    RED_L = rc.make_material("CRIMSON_LIGHT", wear=0.40, seed=108)
    RED_D = rc.make_material("CRIMSON_DARK", wear=0.55, seed=109)
    STEEL = rc.make_material("STEEL", wear=0.50, seed=110, rust=0.20)
    STEEL_L = rc.make_material("STEEL_LIGHT", wear=0.45, seed=111, rust=0.15)
    STEEL_D = rc.make_material("STEEL_DARK", wear=0.55, seed=112, rust=0.25)
    GUN = rc.make_material("GUNMETAL", wear=0.45, seed=113, rust=0.12)
    BLACK = rc.make_material("BLACK", wear=0.30, seed=114)
    HAZ = rc.make_material("HAZARD", wear=0.50, seed=115)
    CYAN = rc.make_material("CYAN_LIGHT", wear=0.10, seed=116)

    # ---- chamfered circular plinth, lathed as a single concrete profile
    plinth = rc.lathe("base_plinth", [
        (0.0, 0.0), (2.12, 0.0), (2.20, 0.06), (2.20, 0.24),
        (2.14, 0.31), (2.02, 0.33), (1.98, 0.40), (1.80, 0.42), (0.0, 0.42),
    ], CONC_D, segments=40)
    rc.weathering_noise(plinth, amount=0.006, seed=201)
    rc.lathe("base_deck", [
        (0.0, 0.40), (1.94, 0.40), (1.96, 0.44), (1.90, 0.47),
        (1.62, 0.47), (1.58, 0.50), (0.0, 0.50),
    ], CONC, segments=40)
    rc.rivet_ring("base_anchor", (0.0, 0.0), 1.76, 0.48, 24, STEEL_D, size=0.035)

    # ---- perimeter concrete barrier blocks with chamfered tops and wear
    for i in range(12):
        a = i * math.pi / 6.0
        if i == 0:
            continue
        px, py = math.cos(a) * 1.84, math.sin(a) * 1.84
        tag = "bar_%02d" % i
        blk = rc.add_box(tag, (px, py, 0.63), (0.42, 0.66, 0.34),
                         CONC_L if i % 2 == 0 else WHITE_D, bevel=0.06, rot=(0, 0, a))
        rc.weathering_noise(blk, amount=0.010, seed=300 + i)
        rc.add_box(tag + "_cap", (px, py, 0.81), (0.34, 0.58, 0.05),
                   CONC if i % 2 == 0 else CONC_D, bevel=0.015, rot=(0, 0, a))
        rc.rivet_ring(tag + "_bolt", (px, py), 0.13, 0.84, 4, STEEL_D, size=0.024)

    # ---- front step with recessed hazard treads
    rc.add_box("front_step", (2.04, 0.0, 0.14), (0.50, 1.06, 0.28), CONC_L, bevel=0.025)
    rc.add_box("front_step_lip", (2.28, 0.0, 0.28), (0.06, 1.04, 0.04), STEEL_D, bevel=0.008)
    for k in range(5):
        rc.add_box("step_tread_%d" % k, (2.00, -0.40 + 0.20 * k, 0.285),
                   (0.38, 0.09, 0.02), HAZ if k % 2 == 0 else BLACK, bevel=0.004)

    # ---- bunker drum: revolved reinforced concrete shell with painted band
    drum = rc.lathe("drum_shell", [
        (0.0, 0.46), (1.54, 0.46), (1.57, 0.52), (1.53, 0.60),
        (1.51, 1.28), (1.55, 1.33), (1.55, 1.42), (1.48, 1.46), (0.0, 1.46),
    ], WHITE2, segments=40)
    rc.weathering_noise(drum, amount=0.007, seed=401)
    rc.add_cyl("drum_red_band", (0.0, 0.0, 1.14), 1.545, 0.28, RED, vertices=40, bevel=0.012)
    rc.add_torus("drum_band_top", (0.0, 0.0, 1.29), 1.545, 0.032, RED_L, major_segments=40, minor_segments=8)
    rc.add_torus("drum_band_low", (0.0, 0.0, 0.99), 1.535, 0.024, RED_D, major_segments=40, minor_segments=8)
    rc.add_cyl("drum_collar", (0.0, 0.0, 1.44), 1.56, 0.11, STEEL_D, vertices=40, bevel=0.015)
    rc.rivet_ring("collar_bolt", (0.0, 0.0), 1.54, 1.50, 32, STEEL_L, size=0.032)

    # ---- vertical armoured ribs with gusset plates
    for i in range(1, 8):
        a = i * math.pi / 4.0
        px, py = math.cos(a) * 1.50, math.sin(a) * 1.50
        rc.add_box("drum_rib_%d" % i, (px, py, 0.92), (0.14, 0.20, 0.84),
                   STEEL_D, bevel=0.02, rot=(0, 0, a))
        rc.add_box("drum_gusset_%d" % i, (math.cos(a) * 1.49, math.sin(a) * 1.49, 0.58),
                   (0.18, 0.30, 0.18), CONC_D, bevel=0.02, rot=(0, 0, a))
        rc.add_box("drum_rib_cap_%d" % i, (px, py, 1.34), (0.18, 0.24, 0.08),
                   RED_D, bevel=0.012, rot=(0, 0, a))
        rc.add_sphere("drum_rivet_%d" % i, (math.cos(a) * 1.58, math.sin(a) * 1.58, 0.92),
                      0.038, STEEL_L, segments=8, rings=5)

    # ---- recessed front machine-gun embrasure with armoured shutter
    rc.add_box("gun_frame", (1.46, 0.0, 0.94), (0.44, 1.00, 0.58), STEEL_D, bevel=0.03)
    rc.add_box("gun_shutter", (1.66, 0.0, 0.94), (0.08, 0.80, 0.38), STEEL, bevel=0.015)
    rc.add_box("gun_slit", (1.71, 0.0, 0.94), (0.04, 0.62, 0.22), BLACK, bevel=0.005)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_cyl("gun_barrel_%s" % tag, (1.98, sy * 0.17, 0.94), 0.052, 0.54,
                   GUN, axis="X", vertices=12, bevel=0.006)
        rc.add_cyl("gun_muzzle_%s" % tag, (2.25, sy * 0.17, 0.94), 0.072, 0.07,
                   STEEL_L, axis="X", vertices=12, bevel=0.008)
        rc.add_box("gun_hinge_%s" % tag, (1.52, sy * 0.46, 0.94), (0.14, 0.10, 0.42),
                   STEEL_L, bevel=0.015)
        rc.add_box("gun_lamp_housing_%s" % tag, (1.56, sy * 0.64, 1.02), (0.18, 0.20, 0.20),
                   STEEL_D, bevel=0.015)
        rc.add_sphere("gun_lamp_%s" % tag, (1.66, sy * 0.64, 1.02), 0.07,
                      CYAN, segments=12, rings=7)
    for k in range(4):
        rc.add_box("gun_bolt_%d" % k, (1.70, -0.34 + 0.22 * k, 1.20), (0.05, 0.05, 0.04),
                   STEEL_L, bevel=0.005)

    # ---- shallow armoured dome as a revolved concrete shell with panel seams
    C = Vector((0.0, 0.0, 1.46))
    R = 1.48
    SZ = 0.52
    prof = []
    for k in range(11):
        phi = r(90.0 - 90.0 * k / 10.0)
        prof.append((max(0.0, math.sin(phi) * R), C.z + math.cos(phi) * R * SZ))
    dome = rc.lathe("dome_shell", prof, WHITE, segments=40)
    rc.weathering_noise(dome, amount=0.008, seed=501)
    rc.add_torus("dome_base_ring", (0.0, 0.0, 1.47), R * 0.99, 0.055,
                 STEEL_L, major_segments=40, minor_segments=10)

    def dome_point(phi, angle, lift=1.008):
        return C + Vector((math.cos(angle) * math.sin(phi),
                           math.sin(angle) * math.sin(phi),
                           math.cos(phi) * SZ)) * (R * lift)

    for i in range(8):
        a = i * math.pi / 4.0 + r(22.5)
        for k in range(4):
            p0 = dome_point(r(14 + 16 * k), a)
            p1 = dome_point(r(14 + 16 * (k + 1) + 1.0), a)
            rc.rod("dome_seam_%d_%d" % (i, k), p0, p1, 0.024, WHITE_D, vertices=6)
    rc.add_torus("dome_mid_ring", (0.0, 0.0, C.z + R * SZ * 0.55),
                 R * math.sqrt(1 - 0.55 ** 2), 0.025, STEEL_D, major_segments=40, minor_segments=8)

    # ---- crimson armoured hatch on the crown
    HZ = C.z + R * SZ
    rc.add_cyl("hatch_rim", (0.0, 0.0, HZ - 0.01), 0.64, 0.10, RED_D,
               vertices=8, bevel=0.015, rot=(0, 0, r(22.5)))
    rc.add_cyl("hatch_plate", (0.0, 0.0, HZ + 0.06), 0.56, 0.10, RED,
               vertices=8, bevel=0.025, rot=(0, 0, r(22.5)))
    rc.add_cyl("hatch_inset", (0.0, 0.0, HZ + 0.12), 0.40, 0.03, RED_L,
               vertices=8, bevel=0.008, rot=(0, 0, r(22.5)))
    rc.rivet_ring("hatch_bolt", (0.0, 0.0), 0.47, HZ + 0.12, 8, STEEL_D, size=0.032)

    # ---- rear service fittings: crates, vent grille and conduit pipes
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_box("ammo_box_%s" % tag, (-1.72, sy * 0.56, 0.60), (0.34, 0.42, 0.28),
                   STEEL_D, bevel=0.02, rot=(0, 0, r(12 * sy)))
        rc.add_box("ammo_lid_%s" % tag, (-1.72, sy * 0.56, 0.75), (0.36, 0.44, 0.04),
                   STEEL_L, bevel=0.008, rot=(0, 0, r(12 * sy)))
        rc.pipe("conduit_%s" % tag, [
            (-1.54, sy * 0.85, 0.54), (-1.68, sy * 0.85, 0.72),
            (-1.52, sy * 0.85, 1.02), (-1.34, sy * 0.85, 1.28),
        ], 0.026, STEEL_D)
    rc.grille("vent", (-1.62, 0.0, 1.02), (0.22, 0.52, 0.26), STEEL_D, slats=5)
    rc.ladder("access_ladder", (-1.94, 0.0, 0.30), 1.10, 0.44, STEEL_D, rungs=5)

    rc.finish_asset("gapill", out_root=OUT_ROOT)


if __name__ == "__main__":
    build_gapill()
