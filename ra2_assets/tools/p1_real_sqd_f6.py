"""P1 SQD Giant Squid - realistic procedural 3D master (Blender 5.3).

Organic lofted mantle with lateral fins, mottled chromatophore skin, crimson
collar band, large eyes, and ten tapering curved tentacles with sucker rows.
1 BU = 1 m, +X forward (mantle tip), +Z up, base on Z=0, footprint centered.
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
from p1_real_dlph_f6 import custom_material, loft_uv, sample_controls, ground_center

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p1_3d"))
TEX_SIZE = 256


def build_squid():
    rc.reset_scene()

    # Mottled cream/tan mantle with reddish chromatophore freckles
    rng_m = np.random.default_rng(931)
    speck = rc._value_noise(TEX_SIZE, TEX_SIZE, 26, rng_m) * 0.65 + \
            rc._value_noise(TEX_SIZE, TEX_SIZE, 56, rng_m) * 0.35

    def mantle_fn(u, v, n, streak, edge):
        dorsal = np.clip(0.5 + 0.5 * np.sin(2.0 * np.pi * v), 0.0, 1.0)
        cream = np.array([0.82, 0.77, 0.64], dtype=np.float32)
        tan = np.array([0.60, 0.48, 0.36], dtype=np.float32)
        base = cream[None, None, :] * (1 - 0.42 * dorsal[:, :, None]) + tan[None, None, :] * (0.42 * dorsal[:, :, None])
        spots = np.clip((speck - 0.50) * 4.0, 0.0, 1.0) * (0.45 + 0.55 * dorsal)
        spot_col = np.array([0.40, 0.20, 0.15], dtype=np.float32)
        col = base * (1 - 0.70 * spots[:, :, None]) + spot_col[None, None, :] * (0.70 * spots[:, :, None])
        fine = (streak - 0.35) * 0.12 + (n - 0.5) * 0.10
        return col * (1.0 + fine[:, :, None])

    # Tentacles: dark blue-black outer skin, pale olive-tan underside
    def arm_fn(u, v, n, streak, edge):
        dorsal = np.clip(0.5 + 0.5 * np.sin(2.0 * np.pi * v), 0.0, 1.0)
        tip_dark = np.clip(u * 0.65, 0.0, 0.65)
        dark = np.array([0.055, 0.065, 0.105], dtype=np.float32)
        pale = np.array([0.54, 0.50, 0.38], dtype=np.float32)
        t = np.clip((dorsal - 0.42 + tip_dark) / 0.32, 0.0, 1.0)
        t = t * t * (3.0 - 2.0 * t)
        col = pale[None, None, :] * (1 - t[:, :, None]) + dark[None, None, :] * t[:, :, None]
        mottle = (n - 0.5) * 0.22
        return col * (1.0 + mottle[:, :, None])

    MANTLE = custom_material("SQD_MANTLE", mantle_fn, rough=0.58, seed=911)
    ARM = custom_material("SQD_ARM", arm_fn, rough=0.48, seed=912)
    RED = rc.make_material("CRIMSON", wear=0.38, seed=913)
    RED_D = rc.make_material("CRIMSON_DARK", wear=0.45, seed=914)
    BLACK = rc.make_material("BLACK", wear=0.22, seed=915)
    GOLD = rc.make_material("GOLD", wear=0.25, seed=916)
    SUCKER = rc.make_material("IVORY_LIGHT", wear=0.32, seed=917)
    SUCKER_D = rc.make_material("IVORY_DARK", wear=0.35, seed=918)
    GLASS = rc.make_material("GLASS", wear=0.12, seed=919)

    # ---- muscular conical mantle with flared triangular lateral fins
    mantle_ctrl = [
        (0.25, 1.06, 0.32, 0.32),
        (0.55, 1.13, 0.52, 0.50),
        (1.00, 1.21, 0.74, 0.68),
        (1.50, 1.27, 0.86, 0.78),
        (1.95, 1.31, 0.78, 0.71),
        (2.40, 1.36, 0.53, 0.50),
        (2.78, 1.41, 0.25, 0.24),
        (3.02, 1.44, 0.015, 0.015),
    ]
    mspine = sample_controls(mantle_ctrl, 4)
    nseg = 32
    rings = []
    for x, cz, ry, rz in mspine:
        ring = []
        for i in range(nseg):
            a = 2.0 * math.pi * i / nseg
            y = ry * math.cos(a)
            z = cz + rz * math.sin(a) * (0.92 if math.sin(a) < 0 else 1.0)
            ring.append((x, y, z))
        rings.append(ring)
    mantle = loft_uv("mantle", rings, MANTLE)
    rc.weathering_noise(mantle, amount=0.006, seed=920, frequency=2.5)

    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        fin_ctrl = [
            (1.05, sy * 0.52, 1.25, 0.22, 0.060),
            (1.48, sy * 0.78, 1.36, 0.30, 0.052),
            (1.92, sy * 1.02, 1.44, 0.30, 0.042),
            (2.36, sy * 0.86, 1.47, 0.24, 0.032),
            (2.74, sy * 0.45, 1.46, 0.14, 0.020),
            (3.00, sy * 0.02, 1.44, 0.025, 0.008),
        ]
        frings = []
        for x, y, z, chord, thick in sample_controls(fin_ctrl, 4):
            ring = []
            for i in range(16):
                a = 2.0 * math.pi * i / 16
                ring.append((x + chord * math.cos(a), y, z + thick * math.sin(a)))
            frings.append(ring)
        loft_uv("mantle_fin_" + tag, frings, MANTLE)

    # ---- crimson collar band and chromatophore nodules
    collar_ctrl = [
        (0.24, 1.05, 0.335, 0.335),
        (0.38, 1.09, 0.405, 0.395),
        (0.56, 1.14, 0.505, 0.485),
        (0.68, 1.16, 0.555, 0.525),
    ]
    crings = []
    for x, cz, ry, rz in sample_controls(collar_ctrl, 3):
        ring = []
        for i in range(28):
            a = 2.0 * math.pi * i / 28
            ring.append((x, ry * math.cos(a), cz + rz * math.sin(a)))
        crings.append(ring)
    loft_uv("crimson_collar", crings, RED)
    rc.add_torus("collar_front_rim", (0.25, 0, 1.05), 0.34, 0.032,
                 RED_D, rot=(0, math.radians(90), 0), major_segments=28, minor_segments=8)
    rc.add_torus("collar_rear_rim", (0.68, 0, 1.16), 0.545, 0.030,
                 RED_D, rot=(0, math.radians(90), 0), major_segments=28, minor_segments=8)
    for i in range(12):
        a = i * math.pi / 6.0
        rc.add_sphere("collar_spot_%02d" % i, (0.46, math.cos(a) * 0.47, 1.12 + math.sin(a) * 0.45),
                      0.038, RED_D, segments=8, rings=5)

    # ---- head, eyes and horny beak
    head = rc.add_sphere("head", (0.02, 0.0, 1.02), 0.42, MANTLE,
                         segments=28, rings=16, scale=(1.05, 1.0, 0.92))
    rc.add_sphere("head_collar", (0.24, 0.0, 1.05), 0.30, RED_D,
                  segments=20, rings=10, scale=(0.55, 1.05, 1.0))
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_sphere("eye_socket_" + tag, (0.06, sy * 0.37, 1.12), 0.215,
                      RED_D, segments=20, rings=12, scale=(1.0, 0.55, 1.0))
        rc.add_sphere("eye_sclera_" + tag, (0.07, sy * 0.44, 1.12), 0.175,
                      SUCKER, segments=20, rings=12, scale=(1.0, 0.55, 1.0))
        rc.add_sphere("eye_iris_" + tag, (0.085, sy * 0.505, 1.12), 0.125,
                      GOLD, segments=20, rings=12, scale=(1.0, 0.45, 1.0))
        rc.add_sphere("eye_pupil_" + tag, (0.095, sy * 0.545, 1.12), 0.072,
                      BLACK, segments=16, rings=10, scale=(1.0, 0.40, 1.0))
        rc.add_sphere("eye_glint_" + tag, (0.14, sy * 0.575, 1.16), 0.022,
                      GLASS, segments=10, rings=6)
        rc.pipe("eye_brow_" + tag, [
            (-0.10, sy * 0.38, 1.28), (0.06, sy * 0.45, 1.32),
            (0.22, sy * 0.40, 1.25),
        ], 0.028, RED, bevel_res=3)
    rc.add_cone("beak", (-0.46, 0.0, 0.96), 0.13, 0.015, 0.26,
                BLACK, axis="X", vertices=14)
    rc.add_torus("mouth_fold", (-0.32, 0.0, 1.00), 0.22, 0.045,
                 RED_D, rot=(0, math.radians(90), 0), major_segments=20, minor_segments=8)

    # ---- eight arms + two longer feeding tentacles with sucker rows
    arm_specs = []
    for k in range(8):
        theta = -math.pi + (k + 0.5) * (2.0 * math.pi / 8.0)
        arm_specs.append((theta, 0.135, 1.0, False))
    for theta in (-0.55, 0.55):
        arm_specs.append((theta, 0.105, 1.30, True))

    for idx, (theta, base_r, lscale, is_feeder) in enumerate(arm_specs):
        ry, rz = math.sin(theta), math.cos(theta)
        phase = idx * 1.37
        wig = 0.19 * math.sin(phase)
        lift = 0.26 * math.cos(phase * 1.4)
        reach = (2.55 if is_feeder else 2.15 + 0.30 * math.cos(phase)) * lscale
        spread = 1.48 * (0.65 + 0.35 * abs(ry)) * (0.85 if is_feeder else 1.0)
        # centerline: emerge radially from mouth, arch, then drape and curl back
        raw = [
            (-0.28, ry * 0.25, 1.00 + rz * 0.24),
            (-0.44, ry * 0.62 + wig * 0.3, 1.02 + rz * 0.55 + 0.16),
            (-0.76, ry * spread * 0.85 + wig, 1.00 + rz * 0.72 + 0.28 + lift * 0.5),
            (-1.18, ry * spread * 1.20 + wig * 0.5, 0.78 + rz * 0.42 + lift),
            (-1.70, ry * spread * 1.10 - wig * 0.6, 0.40 + rz * 0.18),
            (-1.70 - reach * 0.42, ry * spread * 0.78 + wig * 1.3, 0.15),
            (-1.70 - reach * 0.72, ry * spread * 0.48 + wig * 1.8, 0.09 + (0.22 if idx % 3 == 0 else 0.0)),
        ]
        pts = [Vector(p) for p in sample_controls([tuple(p) for p in raw], 4)]
        npts = len(pts)
        # subtle organic wave along the length
        for j, p in enumerate(pts):
            t = j / max(1, npts - 1)
            p.y += 0.09 * math.sin(t * 4.0 * math.pi + phase) * t
            p.z += 0.055 * math.sin(t * 3.0 * math.pi + phase * 0.7) * t

        arings = []
        centers = []
        radii = []
        for j, c in enumerate(pts):
            t = j / max(1, npts - 1)
            rad = base_r * ((1.0 - t) ** 0.82) + 0.018
            if is_feeder and 0.72 < t < 0.94:
                rad += 0.052 * math.sin((t - 0.72) / 0.22 * math.pi)  # tentacular club
            rad = max(0.014, rad)
            c = Vector((c.x, c.y, max(c.z, rad + 0.012)))
            tangent = (pts[min(npts - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
            up = Vector((0, 0, 1))
            side = tangent.cross(up)
            if side.length < 1e-4:
                side = Vector((0, 1, 0))
            side.normalize()
            normal = side.cross(tangent).normalized()
            ring = []
            for i in range(12):
                a = 2.0 * math.pi * i / 12
                ring.append(tuple(c + side * (rad * math.cos(a)) + normal * (rad * math.sin(a))))
            arings.append(ring)
            centers.append(c)
            radii.append(rad)
        loft_uv("tentacle_%02d" % idx, arings, ARM, cap=True)

        # sucker discs along the inner/ventral face of each tentacle
        for k in range(12):
            t = 0.08 + 0.82 * k / 11.0
            j = min(npts - 1, int(t * (npts - 1)))
            c = centers[j]
            rad = radii[j]
            tangent = (centers[min(npts - 1, j + 1)] - centers[max(0, j - 1)]).normalized()
            inward = Vector((0.20, -ry * 0.40, -0.90)).normalized()
            inward = (inward - tangent * inward.dot(tangent)).normalized()
            pos = c + inward * (rad * 0.88)
            sr = max(0.017, rad * 0.50)
            rot = inward.to_track_quat("Z", "Y").to_euler()
            rc.add_sphere("sucker_%02d_%02d" % (idx, k), tuple(pos), sr,
                          SUCKER if k % 3 else SUCKER_D,
                          segments=8, rings=5, scale=(1.0, 1.0, 0.40), rot=rot)

    ground_center()
    rc.finish_asset("sqd", out_root=OUT_ROOT)


if __name__ == "__main__":
    build_squid()
