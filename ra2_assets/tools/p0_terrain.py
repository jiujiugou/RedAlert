"""Generate the 68 modular P0 terrain tiles (4m x 4m, 1 BU = 1m).

Conventions match the rest of P0:
- footprint centered at origin, +Z up, base sits on Z=0 (tile body extends below),
- flat tiles tile seamlessly at 4m spacing,
- slope tiles rise 1.2m toward their named edge (n=+Y, s=-Y, e=+X, w=-X),
- water tiles sit below Z=0, shore tiles blend grass/sand/water across one tile.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_terrain.py
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_terrain.py -- grass dirt
"""
from __future__ import annotations

import math
import os
import random
import sys

import bpy

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

SIZE = 4.0
HALF = SIZE * 0.5
DEPTH = 0.35
SLOPE_H = 1.20
CLIFF_H = 2.00

# ---------------------------------------------------------------------------
# Palette extensions (terrain only; p0_common palette is left untouched on disk)
# ---------------------------------------------------------------------------
EXTRA = {
    "T_GRASS": (98, 128, 62),
    "T_GRASS_L": (126, 152, 78),
    "T_GRASS_D": (70, 98, 46),
    "T_GRASS_DRY": (148, 146, 82),
    "T_DIRT": (132, 102, 70),
    "T_DIRT_L": (166, 132, 90),
    "T_DIRT_D": (96, 74, 50),
    "T_SAND": (196, 176, 126),
    "T_SAND_L": (222, 204, 156),
    "T_SAND_D": (158, 138, 96),
    "T_WATER_DEEP": (40, 82, 112),
    "T_WATER_DEEP_L": (64, 116, 148),
    "T_WATER_SHALLOW": (58, 112, 134),
    "T_WATER_SHALLOW_L": (96, 150, 166),
    "T_WATER_FOAM": (190, 226, 226),
    "T_ASPHALT": (72, 74, 76),
    "T_ASPHALT_L": (96, 98, 100),
    "T_ASPHALT_D": (52, 54, 56),
    "T_ROAD_LINE": (214, 198, 142),
    "T_ROAD_LINE_D": (160, 146, 104),
    "T_CONCRETE": (146, 144, 132),
    "T_CONCRETE_L": (178, 174, 160),
    "T_CONCRETE_D": (102, 100, 92),
    "T_PAVE_LINE": (78, 78, 72),
    "T_ROCK": (118, 114, 104),
    "T_ROCK_L": (152, 148, 136),
    "T_ROCK_D": (82, 80, 74),
    "T_ROCK_DD": (60, 58, 54),
    "T_ORE": (226, 176, 62),
    "T_ORE_L": (252, 216, 108),
    "T_ORE_D": (158, 112, 42),
    "T_TRUNK": (92, 68, 46),
    "T_TRUNK_L": (124, 98, 64),
    "T_LEAF": (52, 94, 48),
    "T_LEAF_L": (84, 126, 62),
    "T_LEAF_D": (36, 68, 38),
    "T_BUSH": (66, 104, 54),
    "T_FLOWER_W": (224, 218, 196),
    "T_FLOWER_Y": (232, 204, 82),
}
ROUGH_EXTRA = {
    "T_WATER_DEEP": 0.24,
    "T_WATER_DEEP_L": 0.22,
    "T_WATER_SHALLOW": 0.26,
    "T_WATER_SHALLOW_L": 0.24,
    "T_WATER_FOAM": 0.35,
    "T_ASPHALT": 0.9,
    "T_ASPHALT_L": 0.88,
    "T_ASPHALT_D": 0.92,
    "T_ROAD_LINE": 0.8,
    "T_ORE": 0.36,
    "T_ORE_L": 0.32,
    "T_ORE_D": 0.46,
    "T_LEAF": 0.86,
    "T_LEAF_L": 0.84,
    "T_LEAF_D": 0.88,
    "T_TRUNK": 0.9,
}
METAL_EXTRA = {"T_ORE": 0.28, "T_ORE_L": 0.32, "T_ORE_D": 0.2}

pc.PALETTE.update(EXTRA)
pc.ROUGHNESS.update(ROUGH_EXTRA)
pc.METALLIC.update(METAL_EXTRA)


def _register_extra():
    for name in EXTRA:
        pc.make_material(name)


# ---------------------------------------------------------------------------
# Low-level geometry helpers
# ---------------------------------------------------------------------------
def rng_for(asset_id, salt=0):
    r = random.Random()
    r.seed((sum((i + 1) * ord(c) for i, c in enumerate(asset_id)) * 7919 + salt * 104729) & 0x7FFFFFFF)
    return r


def _seg(name, x1, y1, x2, y2, z, width, height, mat, bevel=0.0):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-5:
        return None
    ang = math.atan2(dy, dx)
    return pc.add_box(name, ((x1 + x2) * 0.5, (y1 + y2) * 0.5, z + height * 0.5),
                      (length, width, height), mat, bevel=bevel, rot=(0.0, 0.0, ang))


def make_surface(name, top_z, top_mats, side_mat, n=1, bottom=-DEPTH, mat_fn=None, smooth=False):
    """Closed terrain slab with a grid top surface and 4 side faces + bottom."""
    top_mats = list(top_mats)
    verts = []
    for j in range(n + 1):
        y = -HALF + SIZE * j / n
        for i in range(n + 1):
            x = -HALF + SIZE * i / n
            verts.append((x, y, top_z(x, y)))
    idx = lambda i, j: j * (n + 1) + i
    faces = []
    mids = []
    for j in range(n):
        for i in range(n):
            faces.append((idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)))
            if mat_fn is not None:
                xc = -HALF + SIZE * (i + 0.5) / n
                yc = -HALF + SIZE * (j + 0.5) / n
                mids.append(mat_fn(xc, yc))
            else:
                mids.append(0)
    side_idx = len(top_mats)
    # perimeter ring in CCW order (viewed from +Z): south -> east -> north -> west
    perim = []
    perim.extend(idx(i, 0) for i in range(n + 1))
    perim.extend(idx(n, j) for j in range(1, n + 1))
    perim.extend(idx(i, n) for i in range(n - 1, -1, -1))
    perim.extend(idx(0, j) for j in range(n - 1, 0, -1))
    bstart = len(verts)
    for ti in perim:
        x, y, _ = verts[ti]
        verts.append((x, y, bottom))
    bmap = {ti: bstart + k for k, ti in enumerate(perim)}
    for k in range(len(perim)):
        ti = perim[k]
        tj = perim[(k + 1) % len(perim)]
        bi = bmap[ti]
        bj = bmap[tj]
        faces.append((bi, bj, tj, ti))
        mids.append(side_idx)
    # bottom n-gon (reversed for -Z normal)
    faces.append(tuple(bstart + k for k in reversed(range(len(perim)))))
    mids.append(side_idx)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    for m in top_mats + [side_mat]:
        ob.data.materials.append(pc.make_material(m))
    for poly, mi in zip(ob.data.polygons, mids):
        poly.material_index = mi
    pc.finalize(ob, 0.0)
    if smooth:
        for poly in ob.data.polygons:
            if poly.material_index < side_idx:
                poly.use_smooth = True
    return ob


def flat_surface(name, top_mat, side_mat="T_DIRT_D", z=0.0, n=1):
    return make_surface(name, lambda x, y: z, [top_mat], side_mat, n=n)


def slope_surface(name, orient, mat, height=SLOPE_H):
    def top_z(x, y):
        u = {"n": y, "s": -y, "e": x, "w": -x}[orient]
        return height * max(0.0, min(1.0, (u + HALF) / SIZE))

    return make_surface(name, top_z, [mat], "T_DIRT_D", n=2)


def patch(name, x, y, z, rx, ry, mat, thick=0.0):
    """Flat irregular decal hugging the tile top (no lens edge or dark rim)."""
    rng = rng_for(name)
    n = 11
    zz = z + 0.006
    verts = [(x, y, zz)]
    for k in range(n):
        ang = math.tau * k / n
        r = 1.0 + rng.uniform(-0.24, 0.24)
        px = max(-1.96, min(1.96, x + math.cos(ang) * rx * r))
        py = max(-1.96, min(1.96, y + math.sin(ang) * ry * r))
        verts.append((px, py, zz))
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(pc.make_material(mat))
    return ob


def tuft(name, x, y, z, h, mat, rng, blades=2):
    for k in range(blades):
        ang = rng.uniform(0.0, math.tau)
        ox = rng.uniform(-0.06, 0.06)
        oy = rng.uniform(-0.06, 0.06)
        r = rng.uniform(0.045, 0.075)
        pc.add_cone(f"{name}_{k}", (x + ox, y + oy, z + h * 0.5),
                    r, 0.0, h, mat, vertices=5,
                    rot=(rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), ang))


def pebble(name, x, y, z, rng, mat="T_ROCK", scale=1.0):
    r = rng.uniform(0.055, 0.11) * scale
    pc.add_sphere(name, (x, y, z + r * 0.35), r, mat, segments=8, rings=5,
                  scale=(rng.uniform(0.8, 1.2), rng.uniform(0.7, 1.1), rng.uniform(0.45, 0.7)),
                  rot=(0.0, 0.0, rng.uniform(0.0, math.tau)))


def boulder(name, x, y, z, rng, r=0.32, mat="T_ROCK"):
    rr = r * rng.uniform(0.8, 1.2)
    sx = rng.uniform(0.85, 1.25)
    sy = rng.uniform(0.75, 1.15)
    sz = rng.uniform(0.55, 0.85)
    pc.add_sphere(name, (x, y, z + rr * sz * 0.72), rr, mat, segments=10, rings=6,
                  scale=(sx, sy, sz),
                  rot=(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0.0, math.tau)))


def flower(name, x, y, z, mat, rng):
    h = rng.uniform(0.16, 0.25)
    pc.add_cyl(f"{name}_stem", (x, y, z + h * 0.5), 0.012, h, "T_LEAF_D", vertices=6)
    pc.add_sphere(name, (x, y, z + h), 0.045, mat, segments=8, rings=5, scale=(1.0, 1.0, 0.55))


def scatter_tufts(prefix, rng, count, mat1, mat2, z_fn=lambda x, y: 0.0, area=1.55, h=(0.14, 0.30)):
    for k in range(count):
        x = rng.uniform(-area, area)
        y = rng.uniform(-area, area)
        mat = mat1 if rng.random() < 0.65 else mat2
        tuft(f"{prefix}_{k}", x, y, z_fn(x, y), rng.uniform(*h), mat, rng,
             blades=rng.choice((1, 2, 2)))


def scatter_pebbles(prefix, rng, count, z_fn=lambda x, y: 0.0, mats=("T_ROCK", "T_ROCK_D", "T_ROCK_L"), area=1.6):
    for k in range(count):
        x = rng.uniform(-area, area)
        y = rng.uniform(-area, area)
        pebble(f"{prefix}_{k}", x, y, z_fn(x, y), rng, mat=rng.choice(mats), scale=rng.uniform(0.7, 1.2))


# ---------------------------------------------------------------------------
# Grass / dirt / sand
# ---------------------------------------------------------------------------
def build_grass(asset_id, variant):
    flat_surface("tile", "T_GRASS", "T_DIRT_D")
    rng = rng_for(asset_id)
    # subtle tonal patches
    for k in range(4):
        patch(f"grass_patch_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0,
              rng.uniform(0.45, 0.95), rng.uniform(0.35, 0.75),
              rng.choice(("T_GRASS_L", "T_GRASS_D", "T_GRASS_DRY")), thick=0.010)
    if variant == 0:
        scatter_tufts("tuft", rng, 9, "T_GRASS_L", "T_GRASS_D")
        scatter_pebbles("peb", rng, 3)
    elif variant == 1:
        scatter_tufts("tuft", rng, 13, "T_GRASS_L", "T_GRASS_D")
        for k in range(3):
            flower(f"flower_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0, "T_FLOWER_W", rng)
    elif variant == 2:
        scatter_tufts("tuft", rng, 8, "T_GRASS_DRY", "T_GRASS_D")
        for k in range(2):
            flower(f"flower_{k}", rng.uniform(-1.1, 1.1), rng.uniform(-1.1, 1.1), 0.0, "T_FLOWER_Y", rng)
    elif variant == 3:
        scatter_tufts("tuft", rng, 10, "T_GRASS_L", "T_GRASS_D")
        for k in range(3):
            boulder(f"rock_{k}", rng.uniform(-1.25, 1.25), rng.uniform(-1.25, 1.25), 0.0, rng, r=rng.uniform(0.14, 0.24))
    elif variant == 4:
        scatter_tufts("tuft", rng, 16, "T_GRASS_L", "T_GRASS")
        for k in range(2):
            flower(f"flower_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0, "T_FLOWER_W", rng)
    else:
        patch("bare_patch", rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 0.0, 0.85, 0.62, "T_DIRT", thick=0.012)
        scatter_tufts("tuft", rng, 10, "T_GRASS_L", "T_GRASS_D")
        scatter_pebbles("peb", rng, 4)


def build_dirt(asset_id, variant):
    flat_surface("tile", "T_DIRT", "T_DIRT_D")
    rng = rng_for(asset_id)
    for k in range(4):
        patch(f"dirt_patch_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0,
              rng.uniform(0.45, 0.95), rng.uniform(0.35, 0.75),
              rng.choice(("T_DIRT_L", "T_DIRT_D")), thick=0.010)
    scatter_pebbles("peb", rng, 5, mats=("T_ROCK", "T_ROCK_D", "T_ROCK_L"))
    if variant == 0:
        for k in range(4):
            x1, y1 = rng.uniform(-1.3, 1.3), rng.uniform(-1.3, 1.3)
            _seg(f"crack_{k}", x1, y1, x1 + rng.uniform(-0.6, 0.6), y1 + rng.uniform(-0.6, 0.6),
                 0.004, 0.035, 0.012, "T_DIRT_D")
    elif variant == 1:
        for k in range(3):
            boulder(f"rock_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0, rng, r=rng.uniform(0.16, 0.27))
        scatter_tufts("tuft", rng, 4, "T_GRASS_DRY", "T_GRASS_D")
    elif variant == 2:
        patch("puddle", rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), 0.0, 0.7, 0.48, "T_WATER_SHALLOW", thick=0.014)
        scatter_tufts("tuft", rng, 4, "T_GRASS_DRY", "T_GRASS_D")
    else:
        scatter_tufts("tuft", rng, 8, "T_GRASS_DRY", "T_GRASS_D")
        for k in range(2):
            x1, y1 = rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2)
            _seg(f"crack_{k}", x1, y1, x1 + rng.uniform(-0.7, 0.7), y1 + rng.uniform(-0.7, 0.7),
                 0.004, 0.03, 0.012, "T_DIRT_D")


def build_sand(asset_id, variant):
    flat_surface("tile", "T_SAND", "T_SAND_D")
    rng = rng_for(asset_id)
    # wind ripples: low elongated ridges
    for k in range(5):
        x = rng.uniform(-1.0, 1.0)
        y = -1.35 + k * 0.68 + rng.uniform(-0.12, 0.12)
        _seg(f"ripple_{k}", -1.65, y, 1.65, y + rng.uniform(-0.25, 0.25),
             0.004, rng.uniform(0.08, 0.14), 0.018, "T_SAND_L")
        _seg(f"ripple_dark_{k}", -1.6, y - 0.11, 1.6, y - 0.11 + rng.uniform(-0.2, 0.2),
             0.004, 0.04, 0.010, "T_SAND_D")
    scatter_pebbles("peb", rng, 4, mats=("T_ROCK_L", "T_ROCK", "T_CONCRETE_L"))
    if variant == 1:
        for k in range(2):
            flower(f"shell_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.01, "T_FLOWER_W", rng)
        pc.add_cyl("driftwood", (rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), 0.09), 0.065, 0.85, "T_TRUNK_L",
                   axis="X", vertices=8, rot=(0.0, 0.12, rng.uniform(0.0, 1.5)))


# ---------------------------------------------------------------------------
# Water / shore
# ---------------------------------------------------------------------------
def _wave_fn(base, amp, variant=0):
    k = math.pi / SIZE
    def fn(x, y):
        w1 = math.sin(k * (x + HALF)) * math.sin(k * (y + HALF))
        w2 = math.sin(2.0 * k * (x + HALF)) * math.sin(k * (y + HALF))
        if variant == 0:
            return base + amp * (w1 + 0.42 * w2)
        return base + amp * (0.85 * w1 - 0.35 * w2)
    return fn


def build_water(asset_id, deep, variant):
    base = -0.24 if deep else -0.12
    amp = 0.075 if deep else 0.048
    top_z = _wave_fn(base, amp, variant)
    mat = "T_WATER_DEEP" if deep else "T_WATER_SHALLOW"
    make_surface("water", top_z, [mat], "T_WATER_DEEP" if deep else "T_WATER_SHALLOW", n=14,
                 bottom=-0.55, smooth=True)
    rng = rng_for(asset_id)
    # crest streaks: thin flat-ish foam lines sitting on the wave surface
    crest_mat = "T_WATER_DEEP_L" if deep else "T_WATER_SHALLOW_L"
    for k in range(5 if deep else 7):
        x = rng.uniform(-1.25, 1.25)
        y = rng.uniform(-1.25, 1.25)
        half = rng.uniform(0.18, 0.42)
        dx = rng.uniform(-0.18, 0.18)
        z = top_z(x, y) + 0.012
        _seg(f"crest_{k}", x - half, y - dx, x + half, y + dx, z, rng.uniform(0.025, 0.055),
             0.010, "T_WATER_FOAM" if (deep and k == 0) else crest_mat)


def _shore_coord(orient, x, y):
    if orient == "n":
        return y
    if orient == "s":
        return -y
    if orient == "e":
        return x
    return -x


def build_shore(asset_id, orient):
    water_z = -0.14
    def top_z(x, y):
        u = _shore_coord(orient, x, y)
        t = max(0.0, min(1.0, (u + 0.55) / 1.10))
        return water_z + (0.0 - water_z) * t

    def mat_fn(x, y):
        u = _shore_coord(orient, x, y)
        if u >= 0.55:
            return 0
        if u <= -0.55:
            return 2
        return 1

    make_surface("shore", top_z, ["T_GRASS", "T_SAND", "T_WATER_SHALLOW"], "T_DIRT_D", n=10,
                 bottom=-0.55, mat_fn=mat_fn, smooth=False)
    rng = rng_for(asset_id)
    # foam line at the waterline (u = -0.55)
    if orient in ("n", "s"):
        y = -0.55 if orient == "n" else 0.55
        pc.add_box("foam_line", (0.0, y, water_z + 0.035), (3.55, 0.10, 0.025), "T_WATER_FOAM")
    else:
        x = -0.55 if orient == "e" else 0.55
        pc.add_box("foam_line", (x, 0.0, water_z + 0.035), (0.10, 3.55, 0.025), "T_WATER_FOAM")
    # land-side tufts and pebbles; water-side ripples
    for k in range(5):
        u = rng.uniform(0.8, 1.7)
        v = rng.uniform(-1.55, 1.55)
        if orient == "n":
            x, y = v, u
        elif orient == "s":
            x, y = v, -u
        elif orient == "e":
            x, y = u, v
        else:
            x, y = -u, v
        tuft(f"tuft_{k}", x, y, top_z(x, y), rng.uniform(0.14, 0.28),
             rng.choice(("T_GRASS_L", "T_GRASS_D")), rng)
    for k in range(3):
        u = rng.uniform(-1.65, -0.9)
        v = rng.uniform(-1.4, 1.4)
        if orient == "n":
            x, y = v, u
        elif orient == "s":
            x, y = v, -u
        elif orient == "e":
            x, y = u, v
        else:
            x, y = -u, v
        _seg(f"ripple_{k}", x - 0.25, y, x + 0.25, y, top_z(x, y) + 0.015, 0.04, 0.016, "T_WATER_SHALLOW_L")


# ---------------------------------------------------------------------------
# Road / pavement
# ---------------------------------------------------------------------------
def _road_dashed(prefix, x1, y1, x2, y2, count=4, width=0.10, mat="T_ROAD_LINE"):
    for k in range(count):
        t0 = (k + 0.12) / count
        t1 = (k + 0.72) / count
        _seg(f"{prefix}_{k}", x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0,
             x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1, 0.006, width, 0.014, mat)


def _road_corner(prefix, sx, sy):
    # connects south/north edge on X=0 to east/west edge on Y=0
    _seg(f"{prefix}_a", 0.0, sy * 1.95, 0.0, sy * 0.55, 0.006, 0.10, 0.014, "T_ROAD_LINE")
    _seg(f"{prefix}_b", 0.0, sy * 0.55, sx * 0.25, sy * 0.25, 0.006, 0.10, 0.014, "T_ROAD_LINE")
    _seg(f"{prefix}_c", sx * 0.25, sy * 0.25, sx * 0.55, 0.0, 0.006, 0.10, 0.014, "T_ROAD_LINE")
    _seg(f"{prefix}_d", sx * 0.55, 0.0, sx * 1.95, 0.0, 0.006, 0.10, 0.014, "T_ROAD_LINE")


def build_road(asset_id, kind):
    flat_surface("tile", "T_ASPHALT", "T_ROCK_D")
    rng = rng_for(asset_id)
    for k in range(4):
        patch(f"asphalt_patch_{k}", rng.uniform(-1.3, 1.3), rng.uniform(-1.3, 1.3), 0.0,
              rng.uniform(0.4, 0.9), rng.uniform(0.3, 0.7),
              rng.choice(("T_ASPHALT_L", "T_ASPHALT_D")), thick=0.008)
    for k in range(2):
        x1, y1 = rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4)
        _seg(f"crack_{k}", x1, y1, x1 + rng.uniform(-0.5, 0.5), y1 + rng.uniform(-0.5, 0.5),
             0.004, 0.03, 0.010, "T_ASPHALT_D")
    if kind == "straight_ns":
        _road_dashed("line_ns", 0.0, -1.95, 0.0, 1.95, count=5)
    elif kind == "straight_ew":
        _road_dashed("line_ew", -1.95, 0.0, 1.95, 0.0, count=5)
    elif kind == "corner_ne":
        _road_corner("corner_ne", 1, 1)
    elif kind == "corner_nw":
        _road_corner("corner_nw", -1, 1)
    elif kind == "corner_se":
        _road_corner("corner_se", 1, -1)
    elif kind == "corner_sw":
        _road_corner("corner_sw", -1, -1)
    elif kind == "t_n":
        _road_dashed("t_n_ew", -1.95, 0.0, 1.95, 0.0, count=5)
        _road_dashed("t_n_stem", 0.0, 0.0, 0.0, 1.95, count=3)
    elif kind == "t_s":
        _road_dashed("t_s_ew", -1.95, 0.0, 1.95, 0.0, count=5)
        _road_dashed("t_s_stem", 0.0, 0.0, 0.0, -1.95, count=3)
    elif kind == "t_e":
        _road_dashed("t_e_ns", 0.0, -1.95, 0.0, 1.95, count=5)
        _road_dashed("t_e_stem", 0.0, 0.0, 1.95, 0.0, count=3)
    elif kind == "t_w":
        _road_dashed("t_w_ns", 0.0, -1.95, 0.0, 1.95, count=5)
        _road_dashed("t_w_stem", 0.0, 0.0, -1.95, 0.0, count=3)
    elif kind == "cross":
        _road_dashed("cross_ns", 0.0, -1.95, 0.0, 1.95, count=5)
        _road_dashed("cross_ew", -1.95, 0.0, 1.95, 0.0, count=5)
    elif kind == "end_n":
        _seg("end_line", 0.0, 1.95, 0.0, 0.55, 0.006, 0.10, 0.014, "T_ROAD_LINE")
        pc.add_box("end_bar", (0.0, 0.52, 0.012), (1.9, 0.14, 0.016), "T_ROAD_LINE")
    # subtle road edge curbs only on straight/end tiles
    if kind in ("straight_ns", "end_n"):
        for s in (-1, 1):
            pc.add_box(f"edge_{s}", (s * 1.86, 0.0, 0.012), (0.09, 3.96, 0.024), "T_CONCRETE_D")
    elif kind == "straight_ew":
        for s in (-1, 1):
            pc.add_box(f"edge_{s}", (0.0, s * 1.86, 0.012), (3.96, 0.09, 0.024), "T_CONCRETE_D")


def build_pave(asset_id, variant):
    flat_surface("tile", "T_CONCRETE", "T_CONCRETE_D")
    rng = rng_for(asset_id)
    for k in range(3):
        patch(f"pave_patch_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0,
              rng.uniform(0.5, 0.9), rng.uniform(0.4, 0.8),
              rng.choice(("T_CONCRETE_L", "T_CONCRETE_D")), thick=0.008)
    # slab seams
    _seg("seam_x", 0.0, -1.96, 0.0, 1.96, 0.004, 0.045, 0.010, "T_PAVE_LINE")
    _seg("seam_y", -1.96, 0.0, 1.96, 0.0, 0.004, 0.045, 0.010, "T_PAVE_LINE")
    if variant == 1:
        pc.add_box("drain_frame", (0.0, 0.0, 0.018), (0.72, 0.72, 0.04), "T_ROCK_DD", bevel=0.02)
        for k in range(4):
            pc.add_box(f"drain_slot_{k}", (-0.24 + k * 0.16, 0.0, 0.042), (0.07, 0.52, 0.02), "T_ASPHALT_D")
    elif variant == 2:
        for k in range(4):
            x1, y1 = rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2)
            _seg(f"crack_{k}", x1, y1, x1 + rng.uniform(-0.7, 0.7), y1 + rng.uniform(-0.7, 0.7),
                 0.004, 0.04, 0.012, "T_PAVE_LINE")
    elif variant == 3:
        pc.add_box("hazard_line", (0.0, 1.25, 0.010), (3.3, 0.22, 0.018), "HAZARD")
        for k in range(5):
            pc.add_box(f"hazard_dash_{k}", (-1.4 + k * 0.7, 1.25, 0.020), (0.28, 0.12, 0.014), "T_ASPHALT_D")
        pc.add_box("curb", (0.0, -1.82, 0.08), (3.8, 0.22, 0.18), "T_CONCRETE_L", bevel=0.02)


# ---------------------------------------------------------------------------
# Rock / cliff / ore
# ---------------------------------------------------------------------------
def build_rock(asset_id, variant):
    flat_surface("tile", "T_ROCK", "T_ROCK_D")
    rng = rng_for(asset_id)
    for k in range(4):
        patch(f"rock_patch_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0,
              rng.uniform(0.45, 0.95), rng.uniform(0.35, 0.8),
              rng.choice(("T_ROCK_L", "T_ROCK_D")), thick=0.012)
    for k in range(3):
        x1, y1 = rng.uniform(-1.3, 1.3), rng.uniform(-1.3, 1.3)
        _seg(f"crack_{k}", x1, y1, x1 + rng.uniform(-0.7, 0.7), y1 + rng.uniform(-0.7, 0.7),
             0.004, 0.04, 0.014, "T_ROCK_DD")
    if variant == 0:
        scatter_pebbles("peb", rng, 8, mats=("T_ROCK_L", "T_ROCK", "T_ROCK_D"))
    elif variant == 1:
        for k in range(4):
            boulder(f"boulder_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0, rng,
                    r=rng.uniform(0.24, 0.4), mat=rng.choice(("T_ROCK", "T_ROCK_L")))
    elif variant == 2:
        for k in range(3):
            x = rng.uniform(-1.1, 1.1)
            y = rng.uniform(-1.1, 1.1)
            pc.add_box(f"slab_{k}", (x, y, 0.07), (rng.uniform(0.7, 1.3), rng.uniform(0.5, 0.9), 0.14),
                       rng.choice(("T_ROCK_L", "T_ROCK")), bevel=0.03,
                       rot=(rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(0.0, 1.5)))
    else:
        scatter_pebbles("peb", rng, 12, mats=("T_ROCK_L", "T_ROCK_D", "T_ROCK"))
        for k in range(2):
            boulder(f"boulder_{k}", rng.uniform(-1.1, 1.1), rng.uniform(-1.1, 1.1), 0.0, rng, r=0.22)


def _cliff_xy(orient, u, v):
    if orient == "n":
        return u, v
    if orient == "s":
        return u, -v
    if orient == "e":
        return v, u
    return -v, u


def _cliff_box(name, orient, u, v, z, u_len, v_len, h, mat, bevel=0.0):
    x, y = _cliff_xy(orient, u, v)
    if orient in ("n", "s"):
        size = (u_len, v_len, h)
    else:
        size = (v_len, u_len, h)
    return pc.add_box(name, (x, y, z), size, mat, bevel=bevel)


def build_cliff(asset_id, orient):
    # low half at z=0, high half at z=CLIFF_H, vertical rock face at v=0
    _cliff_box("low_block", orient, 0.0, -1.0, -DEPTH * 0.5, 4.0, 2.0, DEPTH, "T_ROCK", bevel=0.0)
    _cliff_box("high_block", orient, 0.0, 1.0, (CLIFF_H - DEPTH) * 0.5, 4.0, 2.0, CLIFF_H + DEPTH,
               "T_ROCK", bevel=0.0)
    # strata ledges on the vertical face
    for k, z in enumerate((0.38, 0.82, 1.28, 1.72)):
        _cliff_box(f"strata_{k}", orient, 0.0, 0.0, z, 3.84, 0.16, 0.15,
                   "T_ROCK_L" if k % 2 == 0 else "T_ROCK_D", bevel=0.015)
    # vertical cracks
    rng = rng_for(asset_id)
    for k in range(3):
        u = rng.uniform(-1.4, 1.4)
        _cliff_box(f"face_crack_{k}", orient, u, 0.0, CLIFF_H * 0.5, 0.07, 0.18, CLIFF_H * 0.78,
                   "T_ROCK_DD")
    # top plateau chunks and a little grass so the high side reads as terrain
    for k in range(2):
        u = rng.uniform(-1.0, 1.0)
        v = rng.uniform(0.55, 1.45)
        x, y = _cliff_xy(orient, u, v)
        patch(f"top_grass_{k}", x, y, CLIFF_H, rng.uniform(0.45, 0.75), rng.uniform(0.3, 0.5),
              rng.choice(("T_GRASS", "T_GRASS_D")), thick=0.0)
    for k in range(3):
        u = rng.uniform(-1.4, 1.4)
        v = rng.uniform(0.45, 1.55)
        x, y = _cliff_xy(orient, u, v)
        boulder(f"top_rock_{k}", x, y, CLIFF_H, rng, r=rng.uniform(0.18, 0.3),
                mat=rng.choice(("T_ROCK", "T_ROCK_L")))
    for k in range(4):
        u = rng.uniform(-1.5, 1.5)
        v = rng.uniform(0.35, 1.6)
        x, y = _cliff_xy(orient, u, v)
        tuft(f"top_tuft_{k}", x, y, CLIFF_H, rng.uniform(0.14, 0.28),
             rng.choice(("T_GRASS_L", "T_GRASS_D")), rng)
    # low ground debris and tufts
    for k in range(3):
        u = rng.uniform(-1.5, 1.5)
        v = rng.uniform(-1.6, -0.35)
        x, y = _cliff_xy(orient, u, v)
        pebble(f"low_peb_{k}", x, y, 0.0, rng, mat=rng.choice(("T_ROCK", "T_ROCK_L")))
    for k in range(3):
        u = rng.uniform(-1.5, 1.5)
        v = rng.uniform(-1.5, -0.5)
        x, y = _cliff_xy(orient, u, v)
        tuft(f"low_tuft_{k}", x, y, 0.0, rng.uniform(0.14, 0.26),
             rng.choice(("T_GRASS_L", "T_GRASS_D")), rng)


def build_ore(asset_id, variant):
    base = "T_GRASS" if variant in (0, 2) else "T_DIRT"
    flat_surface("tile", base, "T_DIRT_D")
    rng = rng_for(asset_id)
    # ore-stained ground patches
    for k in range(3):
        patch(f"ore_patch_{k}", rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), 0.0,
              rng.uniform(0.5, 0.95), rng.uniform(0.4, 0.8), "T_ORE_D", thick=0.012)
    clusters = [(rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9)) for _ in range(3 + (variant % 2))]
    count = 0
    for ci, (cx, cy) in enumerate(clusters):
        n = 5 + variant
        for k in range(n):
            ang = rng.uniform(0.0, math.tau)
            rad = rng.uniform(0.0, 0.42)
            x = max(-1.55, min(1.55, cx + math.cos(ang) * rad))
            y = max(-1.55, min(1.55, cy + math.sin(ang) * rad))
            h = rng.uniform(0.3, 0.72)
            r = rng.uniform(0.09, 0.17)
            mat = rng.choice(("T_ORE", "T_ORE_L", "T_ORE_D"))
            pc.add_cone(f"crystal_{count}", (x, y, 0.0 + h * 0.42), r, 0.015, h, mat,
                        vertices=6, rot=(rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28),
                                         rng.uniform(0.0, math.tau)))
            count += 1
    for k in range(4):
        x = rng.uniform(-1.3, 1.3)
        y = rng.uniform(-1.3, 1.3)
        pebble(f"nugget_{k}", x, y, 0.0, rng, mat=rng.choice(("T_ORE", "T_ORE_L")), scale=0.9)
    if variant in (0, 2):
        scatter_tufts("tuft", rng, 4, "T_GRASS_L", "T_GRASS_D")
    else:
        scatter_pebbles("peb", rng, 3)


# ---------------------------------------------------------------------------
# Trees / bushes / rock props
# ---------------------------------------------------------------------------
def _tree_base(asset_id):
    flat_surface("tile", "T_GRASS", "T_DIRT_D")
    rng = rng_for(asset_id)
    for k in range(3):
        patch(f"grass_patch_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0,
              rng.uniform(0.45, 0.9), rng.uniform(0.35, 0.7),
              rng.choice(("T_GRASS_L", "T_GRASS_D")), thick=0.010)
    return rng


def _pine(x, y, h=3.6, scale=1.0, tag="pine"):
    trunk_h = 1.55 * scale
    pc.add_cyl(f"{tag}_trunk", (x, y, trunk_h * 0.5), 0.16 * scale, trunk_h, "T_TRUNK", vertices=10, bevel=0.02)
    layers = [(1.05, 1.55, 1.65), (0.82, 1.35, 2.42), (0.56, 1.15, 3.10)]
    for i, (r, hh, z) in enumerate(layers):
        pc.add_cone(f"{tag}_canopy_{i}", (x, y, z * scale), r * scale, 0.015, hh * scale,
                    "T_LEAF" if i != 1 else "T_LEAF_L", vertices=11,
                    rot=(0.0, 0.0, (i * 0.5) % math.tau))
    pc.add_cone(f"{tag}_tip", (x, y, 3.62 * scale), 0.28 * scale, 0.0, 0.5 * scale, "T_LEAF_L", vertices=8)


def _broadleaf(x, y, scale=1.0, tag="leaf", light=False):
    trunk_h = 1.9 * scale
    pc.add_cyl(f"{tag}_trunk", (x, y, trunk_h * 0.5), 0.19 * scale, trunk_h, "T_TRUNK", vertices=10, bevel=0.025)
    main = "T_LEAF_L" if light else "T_LEAF"
    alt = "T_LEAF" if light else "T_LEAF_D"
    lobes = [
        (0.0, 0.0, 2.65, 0.95, main),
        (0.55, 0.15, 2.35, 0.72, alt),
        (-0.5, 0.2, 2.3, 0.7, alt),
        (0.05, -0.5, 2.45, 0.68, main),
        (0.1, 0.45, 3.1, 0.66, main),
    ]
    for i, (ox, oy, z, r, mat) in enumerate(lobes):
        pc.add_sphere(f"{tag}_lobe_{i}", (x + ox * scale, y + oy * scale, z * scale), r * scale, mat,
                      segments=12, rings=7, scale=(1.0, 1.0, 0.88))


def build_tree(asset_id, variant):
    rng = _tree_base(asset_id)
    if variant == 0:
        _pine(0.0, 0.0, scale=1.05, tag="pine")
        scatter_tufts("tuft", rng, 6, "T_GRASS_L", "T_GRASS_D")
        scatter_pebbles("peb", rng, 2)
    elif variant == 1:
        _broadleaf(0.0, 0.0, scale=1.05, tag="leaf")
        scatter_tufts("tuft", rng, 7, "T_GRASS_L", "T_GRASS_D")
        for k in range(2):
            flower(f"flower_{k}", rng.uniform(-1.3, 1.3), rng.uniform(-1.3, 1.3), 0.0, "T_FLOWER_W", rng)
    elif variant == 2:
        _pine(-0.65, 0.45, scale=0.85, tag="pine_a")
        _pine(0.7, -0.5, scale=0.7, tag="pine_b")
        scatter_tufts("tuft", rng, 6, "T_GRASS_L", "T_GRASS_D")
    else:
        _broadleaf(0.0, 0.0, scale=0.95, tag="leaf_light", light=True)
        scatter_tufts("tuft", rng, 8, "T_GRASS_L", "T_GRASS_D")
        for k in range(3):
            flower(f"flower_{k}", rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0,
                   rng.choice(("T_FLOWER_W", "T_FLOWER_Y")), rng)


def build_bush(asset_id, variant):
    rng = _tree_base(asset_id)
    centers = [(-0.55, 0.25, 0.48), (0.1, -0.15, 0.58), (0.65, 0.35, 0.42), (-0.1, 0.65, 0.38)]
    if variant == 1:
        centers.append((0.5, -0.65, 0.34))
    for i, (x, y, r) in enumerate(centers):
        pc.add_sphere(f"bush_{i}", (x, y, r * 0.72), r, "T_BUSH" if i % 2 == 0 else "T_LEAF",
                      segments=12, rings=7, scale=(1.15, 1.0, 0.8))
    for k in range(3 if variant == 0 else 5):
        x = rng.uniform(-0.9, 0.9)
        y = rng.uniform(-0.9, 0.9)
        flower(f"flower_{k}", x, y, 0.42, "T_FLOWER_W" if k % 2 == 0 else "T_FLOWER_Y", rng)
    scatter_tufts("tuft", rng, 6, "T_GRASS_L", "T_GRASS_D")


def build_rockprop(asset_id, variant):
    rng = _tree_base(asset_id)
    if variant == 0:
        boulder("big_rock", 0.0, 0.0, 0.0, rng, r=0.78, mat="T_ROCK")
        boulder("rock_a", 0.85, 0.45, 0.0, rng, r=0.46, mat="T_ROCK_L")
        boulder("rock_b", -0.7, -0.55, 0.0, rng, r=0.4, mat="T_ROCK_D")
        scatter_pebbles("peb", rng, 6, mats=("T_ROCK_L", "T_ROCK", "T_ROCK_D"))
    else:
        boulder("big_rock", -0.35, 0.2, 0.0, rng, r=0.62, mat="T_ROCK_L")
        boulder("rock_a", 0.65, -0.5, 0.0, rng, r=0.52, mat="T_ROCK")
        boulder("rock_b", 0.5, 0.85, 0.0, rng, r=0.34, mat="T_ROCK_D")
        boulder("rock_c", -0.9, -0.7, 0.0, rng, r=0.3, mat="T_ROCK")
        scatter_pebbles("peb", rng, 5, mats=("T_ROCK_L", "T_ROCK", "T_ROCK_D"))
    scatter_tufts("tuft", rng, 5, "T_GRASS_L", "T_GRASS_D")


# ---------------------------------------------------------------------------
# Tile list / dispatch
# ---------------------------------------------------------------------------
TILE_IDS = (
    [f"t_grass_{i:02d}" for i in range(6)] +
    [f"t_grass_slope_{o}" for o in ("n", "e", "s", "w")] +
    [f"t_dirt_{i:02d}" for i in range(4)] +
    [f"t_dirt_slope_{o}" for o in ("n", "e", "s", "w")] +
    [f"t_sand_{i:02d}" for i in range(2)] +
    [f"t_sand_slope_{o}" for o in ("n", "e", "s", "w")] +
    ["t_water_deep_00", "t_water_deep_01", "t_water_shallow_00", "t_water_shallow_01"] +
    [f"t_shore_{o}" for o in ("n", "e", "s", "w")] +
    ["t_road_straight_ns", "t_road_straight_ew",
     "t_road_corner_ne", "t_road_corner_nw", "t_road_corner_se", "t_road_corner_sw",
     "t_road_t_n", "t_road_t_s", "t_road_t_e", "t_road_t_w", "t_road_cross", "t_road_end_n"] +
    [f"t_pave_{i:02d}" for i in range(4)] +
    [f"t_rock_{i:02d}" for i in range(4)] +
    [f"t_cliff_{o}" for o in ("n", "e", "s", "w")] +
    [f"t_ore_{i:02d}" for i in range(4)] +
    [f"t_tree_{i:02d}" for i in range(4)] +
    ["t_bush_00", "t_bush_01", "t_rockprop_00", "t_rockprop_01"]
)
assert len(TILE_IDS) == 68, len(TILE_IDS)


def build_tile(asset_id):
    pc.reset_scene()
    _register_extra()
    low_ground = False
    if asset_id.startswith("t_grass_slope_"):
        slope_surface("tile", asset_id.rsplit("_", 1)[1], "T_GRASS")
    elif asset_id.startswith("t_grass_"):
        build_grass(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_dirt_slope_"):
        slope_surface("tile", asset_id.rsplit("_", 1)[1], "T_DIRT")
        rng = rng_for(asset_id)
        orient = asset_id.rsplit("_", 1)[1]
        def zfn(x, y, o=orient):
            u = {"n": y, "s": -y, "e": x, "w": -x}[o]
            return SLOPE_H * max(0.0, min(1.0, (u + HALF) / SIZE))
        scatter_pebbles("peb", rng, 4, z_fn=zfn)
    elif asset_id.startswith("t_dirt_"):
        build_dirt(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_sand_slope_"):
        orient = asset_id.rsplit("_", 1)[1]
        slope_surface("tile", orient, "T_SAND")
        rng = rng_for(asset_id)
        def zfn(x, y, o=orient):
            u = {"n": y, "s": -y, "e": x, "w": -x}[o]
            return SLOPE_H * max(0.0, min(1.0, (u + HALF) / SIZE))
        for k in range(3):
            y0 = -1.2 + k * 1.1
            x1, x2 = -1.4, 1.4
            _seg(f"ripple_{k}", x1, y0, x2, y0 + 0.2, 0.004, 0.08, 0.016, "T_SAND_L")
        scatter_pebbles("peb", rng, 3, z_fn=zfn, mats=("T_ROCK_L", "T_SAND_D"))
    elif asset_id.startswith("t_sand_"):
        build_sand(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_water_deep_"):
        build_water(asset_id, True, int(asset_id.rsplit("_", 1)[1]))
        low_ground = True
    elif asset_id.startswith("t_water_shallow_"):
        build_water(asset_id, False, int(asset_id.rsplit("_", 1)[1]))
        low_ground = True
    elif asset_id.startswith("t_shore_"):
        build_shore(asset_id, asset_id.rsplit("_", 1)[1])
        low_ground = True
    elif asset_id.startswith("t_road_"):
        build_road(asset_id, asset_id[len("t_road_"):])
    elif asset_id.startswith("t_pave_"):
        build_pave(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_rock_"):
        build_rock(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_cliff_"):
        build_cliff(asset_id, asset_id.rsplit("_", 1)[1])
    elif asset_id.startswith("t_ore_"):
        build_ore(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_tree_"):
        build_tree(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_bush_"):
        build_bush(asset_id, int(asset_id.rsplit("_", 1)[1]))
    elif asset_id.startswith("t_rockprop_"):
        build_rockprop(asset_id, int(asset_id.rsplit("_", 1)[1]))
    else:
        raise ValueError("unknown tile: " + asset_id)
    pc.finish_asset(asset_id, preview_size=(640, 480), top_size=(512, 512),
                    ground_z=-0.60 if low_ground else -0.45)


def main():
    args = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    if args:
        selected = []
        for tid in TILE_IDS:
            if tid in args or any(tid.startswith(a) or a in tid for a in args):
                selected.append(tid)
    else:
        selected = list(TILE_IDS)
    print(f"TERRAIN_START {len(selected)} tiles")
    for i, tid in enumerate(selected, 1):
        build_tile(tid)
        print(f"TERRAIN_PROGRESS {i}/{len(selected)} {tid}")
    print(f"TERRAIN_ALL_DONE {len(selected)}")


if __name__ == "__main__":
    main()
