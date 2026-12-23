"""P3 CAWASH13 civilian office complex - realistic procedural 3D master (Blender 5.3).

Weathered modernist three-storey block with vertical fluted colonnade, recessed
window grids, corrugated central gabled roof, sunken roof courts, terracotta
courtyard plaza, circular blue pools, entrance portico and antenna masts.
1 BU = 1 m, +X forward (entrance), +Z up, base on Z=0, footprint centered.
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
from p1_real_dlph_f6 import custom_material, ground_center

OUT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p3_3d"))
TEX_SIZE = 256
r = math.radians


def custom_weathered(name, base_rgb, wear=0.45, rough=0.82, seed=101):
    base = np.array(base_rgb, dtype=np.float32)
    return custom_material(
        name,
        lambda u, v, n, streak, edge: base[None, None, :] * (
            1.0 - (np.clip((n - 0.44) * 1.4 + streak * 0.35 + edge, 0, 1) * wear * 0.45)[:, :, None]
        ),
        rough=rough, seed=seed,
    )


def window_unit(name, center, w, h, axis="X", depth=0.10, frame_mat=None, glass_mat=None):
    """Recessed window with stone surround, glass pane and projecting sill."""
    x, y, z = center
    if axis == "X":
        size_f = (depth, w + 0.16, h + 0.16)
        size_g = (depth + 0.02, w, h)
        size_s = (depth + 0.18, w + 0.26, 0.09)
        sill = (x + 0.08, y, z - h * 0.5 - 0.10)
        bar = (x + 0.06, y, z + 0.02)
        bar_size = (0.05, w, 0.045)
    else:
        size_f = (w + 0.16, depth, h + 0.16)
        size_g = (w, depth + 0.02, h)
        size_s = (w + 0.26, depth + 0.18, 0.09)
        sill = (x, y + (0.08 if y > 0 else -0.08), z - h * 0.5 - 0.10)
        bar = (x, y + (0.06 if y > 0 else -0.06), z + 0.02)
        bar_size = (w, 0.05, 0.045)
    rc.add_box(name + "_frame", center, size_f, frame_mat, bevel=0.0)
    rc.add_box(name + "_glass", center, size_g, glass_mat, bevel=0.0)
    rc.add_box(name + "_sill", sill, size_s, frame_mat, bevel=0.0)
    rc.add_box(name + "_mullion", bar, bar_size, frame_mat, bevel=0.0)


def build_cawash13():
    rc.reset_scene()
    CONC = rc.make_material("CONCRETE", wear=0.62, seed=1101)
    CONC_L = rc.make_material("CONCRETE_LIGHT", wear=0.58, seed=1102)
    CONC_D = rc.make_material("CONCRETE_DARK", wear=0.68, seed=1103)
    IVORY = rc.make_material("IVORY", wear=0.50, seed=1104)
    IVORY_L = rc.make_material("IVORY_LIGHT", wear=0.42, seed=1105)
    IVORY_D = rc.make_material("IVORY_DARK", wear=0.58, seed=1106)
    KHAKI = rc.make_material("KHAKI", wear=0.60, seed=1107)
    STEEL = rc.make_material("STEEL", wear=0.55, seed=1108, rust=0.18)
    STEEL_L = rc.make_material("STEEL_LIGHT", wear=0.48, seed=1109, rust=0.12)
    STEEL_D = rc.make_material("STEEL_DARK", wear=0.55, seed=1110, rust=0.20)
    GLASS = rc.make_material("GLASS", wear=0.28, seed=1111)
    BLACK = rc.make_material("BLACK", wear=0.35, seed=1112)
    RED_D = rc.make_material("CRIMSON_DARK", wear=0.50, seed=1113)
    HAZ = rc.make_material("HAZARD", wear=0.45, seed=1114)
    TERRACOTTA = custom_weathered("PLAZA_PINK", (0.76, 0.48, 0.44), wear=0.65, rough=0.88, seed=1115)
    WATER = custom_weathered("POOL_BLUE", (0.34, 0.45, 0.78), wear=0.14, rough=0.24, seed=1116)

    # ---- terracotta courtyard plaza with dark curb and drainage joints
    plaza = rc.add_box("plaza_slab", (1.0, 0.0, 0.11), (24.0, 20.0, 0.22),
                       TERRACOTTA, bevel=0.05)
    rc.weathering_noise(plaza, amount=0.007, seed=1201, frequency=1.4)
    for sy in (-1, 1):
        rc.add_box("curb_y_%s" % ("P" if sy > 0 else "N"), (1.0, sy * 9.95, 0.13),
                   (24.2, 0.18, 0.26), CONC_D, bevel=0.0)
    rc.add_box("curb_front", (12.95, 0.0, 0.13), (0.18, 20.1, 0.26), CONC_D, bevel=0.0)
    rc.add_box("curb_rear", (-10.95, 0.0, 0.13), (0.18, 20.1, 0.26), CONC_D, bevel=0.0)
    # paving score lines
    for k in range(6):
        rc.add_box("pave_joint_%d" % k, (6.5 + k * 1.0, 0.0, 0.222),
                   (0.035, 17.0, 0.014), CONC_D, bevel=0.0)

    # ---- two circular blue pools at the front plaza corners
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        px, py = 9.2, sy * 6.4
        rc.lathe("pool_terrace_" + tag, [
            (0.0, 0.22), (2.05, 0.22), (2.12, 0.28), (2.12, 0.38),
            (2.02, 0.44), (1.72, 0.44), (1.68, 0.34), (0.0, 0.34),
        ], IVORY_L, segments=36, loc=(px, py, 0.0))
        rc.add_cyl("pool_water_" + tag, (px, py, 0.38), 1.66, 0.04,
                   WATER, vertices=36, bevel=0.0)
        rc.add_torus("pool_rim_" + tag, (px, py, 0.445), 1.82, 0.085,
                     IVORY, major_segments=36, minor_segments=8)
        rc.add_cyl("pool_fountain_" + tag, (px, py, 0.47), 0.24, 0.12,
                   IVORY_D, vertices=16, bevel=0.015)
        rc.add_sphere("pool_nozzle_" + tag, (px, py, 0.55), 0.09,
                      STEEL_L, segments=12, rings=6, scale=(1, 1, 0.6))
        # planter balls around the pool terrace
        for i in range(8):
            a = i * math.pi / 4.0
            rc.add_sphere("pool_bollard_%s_%d" % (tag, i),
                          (px + math.cos(a) * 2.32, py + math.sin(a) * 2.32, 0.38),
                          0.11, IVORY_D, segments=8, rings=5)

    # central square stepped pedestal / sculpture base
    rc.add_box("pedestal_low", (8.0, 0.0, 0.37), (2.2, 2.2, 0.30), IVORY_L, bevel=0.04)
    rc.add_box("pedestal_mid", (8.0, 0.0, 0.60), (1.55, 1.55, 0.20), IVORY, bevel=0.03)
    rc.add_cyl("pedestal_cap", (8.0, 0.0, 0.76), 0.46, 0.14, CONC_L,
               vertices=16, bevel=0.02)
    rc.add_sphere("pedestal_orb", (8.0, 0.0, 0.92), 0.24, STEEL_L, segments=16, rings=10)

    # ---- main three-storey concrete building shell
    # x: -9.0 .. +3.6 (12.6 m), y: -7.2 .. +7.2 (14.4 m), z: 0.22 .. 9.4
    body = rc.add_box("main_mass", (-2.7, 0.0, 4.82), (12.6, 14.4, 9.20),
                      KHAKI, bevel=0.08)
    rc.weathering_noise(body, amount=0.008, seed=1202, frequency=1.1)
    # horizontal floor bands and cornices
    for z in (0.32, 3.25, 6.25, 9.25):
        rc.add_box("floor_band_%d" % int(z * 10), (-2.7, 0.0, z),
                   (12.9, 14.7, 0.22), IVORY_D if z < 9.0 else IVORY_L, bevel=0.03)
    rc.add_box("roof_parapet_front", (3.62, 0.0, 9.68), (0.30, 14.7, 0.72),
               IVORY, bevel=0.03)
    rc.add_box("roof_parapet_rear", (-9.02, 0.0, 9.68), (0.30, 14.7, 0.72),
               IVORY, bevel=0.03)
    for sy in (-1, 1):
        rc.add_box("roof_parapet_side_%s" % ("P" if sy > 0 else "N"),
                   (-2.7, sy * 7.22, 9.68), (12.9, 0.30, 0.72), IVORY, bevel=0.03)
        rc.add_box("parapet_cap_%s" % ("P" if sy > 0 else "N"),
                   (-2.7, sy * 7.22, 10.08), (13.1, 0.42, 0.10), CONC_L, bevel=0.02)

    # ---- front (+X) facade: central entrance bay flanked by window grids
    floors_z = (1.78, 4.78, 7.78)
    for fz in floors_z:
        for col, wy in enumerate((-6.05, -4.65, -3.25, 3.25, 4.65, 6.05)):
            window_unit("win_front_%d_%d" % (int(fz), col), (3.66, wy, fz),
                        0.92, 1.85, axis="X", frame_mat=IVORY, glass_mat=GLASS)
    # side -Y facade: window grid on the front half, fluted colonnade on the rear half
    for fz in floors_z:
        for col, wx in enumerate((-2.35, -0.50, 1.35, 2.85)):
            window_unit("win_south_%d_%d" % (int(fz), col), (wx, -7.26, fz),
                        1.05, 1.85, axis="Y", frame_mat=IVORY, glass_mat=GLASS)
    # rear -X facade: window grid
    for fz in floors_z:
        for col, wy in enumerate((-5.6, -3.8, -2.0, 0.0, 2.0, 3.8, 5.6)):
            window_unit("win_rear_%d_%d" % (int(fz), col), (-9.06, wy, fz),
                        1.05, 1.85, axis="X", frame_mat=IVORY_D, glass_mat=GLASS)

    # ---- +Y wing: vertical fluted concrete colonnade with recessed glazing
    for col, wx in enumerate((-8.45, -7.15, -5.85, -4.55, -3.25, -1.95, -0.65, 0.65, 1.95, 3.25)):
        rc.add_box("rib_pilaster_%02d" % col, (wx, 7.34, 4.92),
                   (0.36, 0.52, 9.05), CONC_L, bevel=0.04)
        rc.add_box("rib_cap_%02d" % col, (wx, 7.36, 9.32),
                   (0.48, 0.62, 0.22), IVORY_L, bevel=0.02)
        rc.add_box("rib_base_%02d" % col, (wx, 7.36, 0.44),
                   (0.48, 0.62, 0.26), CONC_D, bevel=0.02)
        # narrow vertical glazing strip between ribs
        if col < 9:
            rc.add_box("rib_glass_%02d" % col, (wx + 0.65, 7.25, 4.90),
                       (0.72, 0.08, 8.55), BLACK, bevel=0.0)
            for fz in floors_z:
                rc.add_box("rib_mullion_%02d_%d" % (col, int(fz)),
                           (wx + 0.65, 7.31, fz + 1.05), (0.76, 0.10, 0.10),
                           IVORY, bevel=0.0)
    # vertical fluted colonnade on the -Y (visible left) wing
    for col in range(9):
        wx = -8.55 + col * 0.70
        rc.add_box("south_pilaster_%02d" % col, (wx, -7.34, 4.92),
                   (0.30, 0.50, 9.05), CONC_L, bevel=0.03)
        rc.add_box("south_pilaster_cap_%02d" % col, (wx, -7.36, 9.32),
                   (0.40, 0.60, 0.20), IVORY_L, bevel=0.0)
        rc.add_box("south_pilaster_base_%02d" % col, (wx, -7.36, 0.44),
                   (0.40, 0.60, 0.24), CONC_D, bevel=0.0)
        if col < 8:
            rc.add_box("south_glazing_%02d" % col, (wx + 0.35, -7.25, 4.90),
                       (0.48, 0.08, 8.55), BLACK, bevel=0.0)
            for fz in floors_z:
                rc.add_box("south_mullion_%02d_%d" % (col, int(fz)),
                           (wx + 0.35, -7.31, fz + 1.05), (0.52, 0.10, 0.10),
                           IVORY, bevel=0.0)
    # vertical narrow windows on the front-left corner bay
    for col, wy in enumerate((1.6, 2.4)):
        rc.add_box("corner_fin_%d" % col, (3.72, wy, 4.92),
                   (0.32, 0.30, 8.9), CONC_L, bevel=0.03)

    # ---- entrance portico with broad steps, columns and glazed doors
    for k in range(5):
        rc.add_box("entry_step_%d" % k, (5.65 + k * 0.42, 0.0, 0.30 + k * 0.18),
                   (0.46, 5.0 - k * 0.10, 0.20), IVORY_L, bevel=0.015)
    rc.add_box("entry_landing", (4.35, 0.0, 1.16), (1.80, 4.6, 0.22),
               IVORY_L, bevel=0.025)
    for sy in (-1, 1):
        rc.add_box("portico_wall_%s" % ("P" if sy > 0 else "N"),
                   (4.45, sy * 2.25, 2.35), (1.50, 0.28, 2.40),
                   IVORY, bevel=0.025)
        rc.add_cyl("portico_col_%s" % ("P" if sy > 0 else "N"),
                   (5.15, sy * 2.05, 2.55), 0.16, 2.75, CONC_L,
                   vertices=16, bevel=0.02)
        rc.add_box("portico_col_cap_%s" % ("P" if sy > 0 else "N"),
                   (5.15, sy * 2.05, 3.96), (0.44, 0.44, 0.16),
                   IVORY_L, bevel=0.015)
    rc.add_box("portico_canopy", (4.65, 0.0, 4.12), (2.10, 5.10, 0.34),
               IVORY_L, bevel=0.04)
    rc.add_box("portico_canopy_trim", (5.72, 0.0, 4.12), (0.10, 5.24, 0.22),
               CONC_D, bevel=0.01)
    rc.add_box("entry_door_frame", (3.80, 0.0, 2.40), (0.20, 3.20, 2.45),
               STEEL_D, bevel=0.02)
    for sy in (-1, 1):
        rc.add_box("entry_door_%s" % ("P" if sy > 0 else "N"),
                   (3.92, sy * 0.76, 2.35), (0.06, 1.38, 2.15),
                   GLASS, bevel=0.0)
        rc.add_box("entry_handle_%s" % ("P" if sy > 0 else "N"),
                   (3.97, sy * 0.16, 2.15), (0.05, 0.06, 0.42),
                   STEEL_L, bevel=0.005)
    rc.add_box("entry_transom", (3.92, 0.0, 3.56), (0.06, 3.02, 0.22),
               GLASS, bevel=0.0)

    # ---- central corrugated gabled roof running along X
    roof_x0, roof_x1 = -7.8, 1.6
    roof_len = roof_x1 - roof_x0
    roof_cx = (roof_x0 + roof_x1) * 0.5
    half_span = 2.85
    eave_z, ridge_z = 9.95, 11.75
    slope_len = math.hypot(half_span, ridge_z - eave_z)
    pitch = math.atan2(ridge_z - eave_z, half_span)
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        rc.add_box("roof_slab_" + tag, (roof_cx, sy * half_span * 0.5, (eave_z + ridge_z) * 0.5),
                   (roof_len, slope_len, 0.16), STEEL_L,
                   bevel=0.015, rot=(sy * pitch, 0, 0))
        # parallel corrugation ribs across the slope
        for k in range(24):
            rx = roof_x0 + 0.22 + k * (roof_len - 0.44) / 23.0
            rc.add_box("roof_rib_%s_%02d" % (tag, k),
                       (rx, sy * half_span * 0.5, (eave_z + ridge_z) * 0.5 + 0.11),
                       (0.095, slope_len * 0.98, 0.095), IVORY_L,
                       bevel=0.0, rot=(sy * pitch, 0, 0))
        rc.add_box("roof_gutter_" + tag, (roof_cx, sy * half_span, eave_z - 0.02),
                   (roof_len + 0.08, 0.14, 0.14), STEEL_D, bevel=0.015)
    rc.add_box("roof_ridge_cap", (roof_cx, 0.0, ridge_z + 0.06),
               (roof_len + 0.10, 0.28, 0.16), IVORY_L, bevel=0.02)
    rc.add_box("roof_gable_front", (roof_x1 + 0.02, 0.0, 10.62),
               (0.18, 5.70, 1.35), IVORY, bevel=0.02)
    rc.add_box("roof_gable_rear", (roof_x0 - 0.02, 0.0, 10.62),
               (0.18, 5.70, 1.35), IVORY, bevel=0.02)

    # ---- two sunken roof courtyards / skylight wells flanking the gable roof
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        wy = sy * 5.05
        rc.add_box("court_floor_" + tag, (-3.0, wy, 9.62), (8.0, 3.60, 0.18),
                   CONC_D, bevel=0.02)
        rc.add_box("court_skylight_" + tag, (-3.0, wy, 9.76), (3.20, 2.20, 0.10),
                   GLASS, bevel=0.01)
        for k in range(4):
            rc.add_box("court_sky_bar_%s_%d" % (tag, k),
                       (-4.0 + k * 0.68, wy, 9.82), (0.07, 2.22, 0.05),
                       STEEL_D, bevel=0.0)
        for sx in (-1, 1):
            rc.add_box("court_wall_x_%s_%s" % (tag, "P" if sx > 0 else "N"),
                       (-3.0 + sx * 4.05, wy, 9.98), (0.24, 3.70, 0.62),
                       IVORY, bevel=0.02)
        rc.add_box("court_wall_inner_" + tag, (-3.0, sy * 3.10, 9.98),
                   (8.2, 0.24, 0.62), IVORY, bevel=0.02)
        rc.add_box("court_wall_outer_" + tag, (-3.0, sy * 7.02, 9.98),
                   (8.2, 0.24, 0.62), IVORY, bevel=0.02)
    # rooftop mechanical housing and dark red vent
    rc.add_box("roof_mech", (-6.8, -5.1, 10.25), (1.30, 1.10, 0.85),
               STEEL_D, bevel=0.03)
    rc.add_box("roof_vent_stack", (-1.0, -4.6, 10.75), (0.36, 0.36, 1.30),
               RED_D, bevel=0.02)
    rc.add_box("roof_vent_cap", (-1.0, -4.6, 11.42), (0.48, 0.48, 0.10),
               BLACK, bevel=0.01)
    rc.grille("roof_duct", (-6.0, 5.0, 10.15), (0.70, 0.50, 0.50), STEEL_D, slats=4)

    # ---- antenna masts and perimeter bollards on the plaza
    for sy in (-1, 1):
        tag = "P" if sy > 0 else "N"
        ax, ay = 11.5, sy * 8.4
        rc.add_box("mast_base_" + tag, (ax, ay, 0.40), (0.58, 0.58, 0.36),
                   IVORY_L, bevel=0.03)
        rc.add_cyl("mast_" + tag, (ax, ay, 3.45), 0.045, 6.0, STEEL_D,
                   vertices=10, bevel=0.0)
        for k in range(3):
            rc.rod("mast_cross_%s_%d" % (tag, k),
                   (ax - 0.24, ay, 4.4 + k * 0.75),
                   (ax + 0.24, ay, 4.4 + k * 0.75), 0.014, STEEL_L, vertices=6)
        rc.add_sphere("mast_tip_" + tag, (ax, ay, 6.48), 0.055,
                      HAZ, segments=10, rings=6)
        for k in range(4):
            rc.add_cyl("plaza_bollard_%s_%d" % (tag, k),
                       (6.0 + k * 1.5, sy * 8.8, 0.52), 0.10, 0.55,
                       IVORY_D, vertices=10, bevel=0.015)

    ground_center()
    rc.finish_asset("cawash13", out_root=OUT_ROOT)


if __name__ == "__main__":
    build_cawash13()
