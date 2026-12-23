"""Generate the 3 P0 explosion FX tiers: small / medium / large.

Each asset is a layered 3D VFX cluster (scorch decal, emissive fireball,
smoke puffs, sparks, flying debris, shock ring) so a game can animate the
parts by scale/opacity or use it as a static explosion marker.

Run:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_fx.py
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_fx.py -- fx_explosion_large
"""
from __future__ import annotations

import math
import os
import random
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

FX = {
    "FX_FIRE_CORE": ((255, 232, 140), 0.22, 0.0, 5.5),
    "FX_FIRE": ((255, 146, 38), 0.30, 0.0, 3.6),
    "FX_FIRE_DEEP": ((214, 72, 18), 0.42, 0.0, 2.2),
    "FX_FIRE_RED": ((146, 38, 14), 0.55, 0.0, 1.2),
    "FX_SMOKE_DARK": ((62, 58, 56), 0.96, 0.0, 0.0),
    "FX_SMOKE_MID": ((96, 90, 84), 0.96, 0.0, 0.0),
    "FX_SMOKE_LIGHT": ((134, 124, 112), 0.96, 0.0, 0.0),
    "FX_SCORCH": ((24, 22, 20), 0.98, 0.0, 0.0),
    "FX_ASH": ((58, 52, 46), 0.96, 0.0, 0.0),
    "FX_DEBRIS": ((64, 56, 48), 0.92, 0.0, 0.0),
    "FX_DEBRIS_L": ((96, 86, 72), 0.90, 0.0, 0.0),
    "FX_SPARK": ((255, 240, 166), 0.18, 0.0, 7.0),
}

TIERS = {
    "fx_explosion_small": {
        "scorch": 1.55, "fire_r": 0.86, "fire_z": 0.86, "smoke_r": 0.98, "smoke_h": 2.15,
        "smoke_n": 7, "sparks": 12, "debris": 6, "tongues": 7, "secondary": 0,
    },
    "fx_explosion_medium": {
        "scorch": 2.55, "fire_r": 1.38, "fire_z": 1.45, "smoke_r": 1.62, "smoke_h": 3.55,
        "smoke_n": 12, "sparks": 20, "debris": 10, "tongues": 10, "secondary": 2,
    },
    "fx_explosion_large": {
        "scorch": 4.05, "fire_r": 2.15, "fire_z": 2.25, "smoke_r": 2.55, "smoke_h": 5.35,
        "smoke_n": 18, "sparks": 30, "debris": 16, "tongues": 14, "secondary": 4,
    },
}
IDS = list(TIERS)


def rng_for(asset_id, salt=0):
    r = random.Random()
    r.seed((sum((i + 1) * ord(c) for i, c in enumerate(asset_id)) * 7919 + salt * 104729) & 0x7FFFFFFF)
    return r


def make_fx_material(name):
    if name in pc.MATS:
        return pc.MATS[name]
    rgb, rough, metal, emit = FX[name]
    lin = pc._linear(rgb)
    mat = bpy.data.materials.new("MAT_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emit > 0.0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (*lin, 1.0)
                bsdf.inputs["Emission Strength"].default_value = emit
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = (*lin, 1.0)
                bsdf.inputs["Emission Strength"].default_value = emit
    mat.diffuse_color = (*lin, 1.0)
    mat.roughness = rough
    mat.metallic = metal
    pc.MATS[name] = mat
    return mat


def register_fx():
    for name in FX:
        make_fx_material(name)


def blob(name, x, y, z, rx, ry, mat, seed, n=20, jitter=0.24):
    rng = random.Random(seed)
    verts = [(x, y, z)]
    for k in range(n):
        ang = math.tau * k / n
        r = 1.0 + rng.uniform(-jitter, jitter)
        verts.append((x + math.cos(ang) * rx * r, y + math.sin(ang) * ry * r, z))
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(make_fx_material(mat))
    return ob


def _rot_from_dir(v):
    return Vector(v).normalized().to_track_quat("Z", "Y").to_euler()


def _dir(rng, up_bias=0.35, horizontal=1.0):
    ang = rng.uniform(0.0, math.tau)
    z = rng.uniform(-0.15, 1.0) + up_bias
    v = Vector((math.cos(ang) * horizontal, math.sin(ang) * horizontal, z))
    return v.normalized()


def fire_ball(asset_id, cx, cy, cz, R, rng, salt=0):
    # bright core
    pc.add_sphere(f"fire_core_{salt}", (cx, cy, cz), R * 0.60, "FX_FIRE_CORE",
                  segments=16, rings=10, scale=(1.0, 0.95, 1.05))
    # orange mid lobes
    for k in range(6):
        d = _dir(rng, up_bias=0.15)
        pos = Vector((cx, cy, cz)) + Vector((d.x * R * 0.52, d.y * R * 0.52, d.z * R * 0.42))
        r = R * rng.uniform(0.32, 0.52)
        pc.add_sphere(f"fire_mid_{salt}_{k}", pos, r, "FX_FIRE",
                      segments=12, rings=7,
                      scale=(rng.uniform(0.85, 1.2), rng.uniform(0.8, 1.15), rng.uniform(0.8, 1.15)))
    # deep-red lobes around the lower/outer rim
    for k in range(5):
        ang = rng.uniform(0.0, math.tau)
        rad = R * rng.uniform(0.55, 0.95)
        pos = (cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, max(0.12, cz - R * rng.uniform(0.05, 0.35)))
        pc.add_sphere(f"fire_deep_{salt}_{k}", pos, R * rng.uniform(0.25, 0.42), "FX_FIRE_DEEP",
                      segments=10, rings=6, scale=(1.0, 0.9, 0.8))
    # flame tongues
    n_tongues = TIERS[asset_id]["tongues"] if salt == 0 else max(3, TIERS[asset_id]["tongues"] // 2)
    for k in range(n_tongues):
        d = _dir(rng, up_bias=0.45, horizontal=0.8)
        depth = R * rng.uniform(0.55, 1.05)
        base = Vector((cx, cy, cz)) + Vector((d.x * R * 0.38, d.y * R * 0.38, d.z * R * 0.32))
        loc = base + d * (depth * 0.5)
        mat = "FX_FIRE_CORE" if k % 3 == 0 else "FX_FIRE"
        pc.add_cone(f"flame_{salt}_{k}", loc, R * rng.uniform(0.14, 0.24), 0.015, depth, mat,
                    vertices=7, rot=_rot_from_dir(d))


def smoke_cloud(asset_id, cx, cy, cz, R, H, rng, salt=0):
    count = TIERS[asset_id]["smoke_n"] if salt == 0 else max(4, TIERS[asset_id]["smoke_n"] // 3)
    for k in range(count):
        ang = rng.uniform(0.0, math.tau)
        # most smoke drifts behind/above the fire (camera sits at +X, -Y)
        bias_x = -0.35 if k % 3 != 0 else 0.1
        bias_y = 0.25 if k % 3 != 0 else -0.05
        rad = R * rng.uniform(0.15, 0.95)
        x = cx + math.cos(ang) * rad + bias_x * R * 0.5
        y = cy + math.sin(ang) * rad + bias_y * R * 0.5
        z = cz + H * rng.uniform(0.28, 0.95)
        rr = R * rng.uniform(0.30, 0.50)
        mat = rng.choices(("FX_SMOKE_DARK", "FX_SMOKE_MID", "FX_SMOKE_LIGHT"), weights=(4, 4, 2))[0]
        pc.add_sphere(f"smoke_{salt}_{k}", (x, y, z), rr, mat, segments=11, rings=7,
                      scale=(rng.uniform(0.9, 1.3), rng.uniform(0.9, 1.25), rng.uniform(0.75, 1.05)),
                      rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0.0, math.tau)))


def sparks(asset_id, cx, cy, cz, R, rng, salt=0):
    count = TIERS[asset_id]["sparks"] if salt == 0 else max(5, TIERS[asset_id]["sparks"] // 3)
    for k in range(count):
        d = _dir(rng, up_bias=0.25, horizontal=1.0)
        dist = R * rng.uniform(0.85, 1.65)
        p = Vector((cx, cy, max(0.08, cz * 0.65))) + Vector((d.x * dist, d.y * dist, abs(d.z) * dist * 0.85))
        if k % 2 == 0:
            depth = R * rng.uniform(0.12, 0.26)
            loc = p + d * (depth * 0.5)
            pc.add_cone(f"spark_{salt}_{k}", loc, 0.025, 0.0, depth, "FX_SPARK", vertices=5,
                        rot=_rot_from_dir(d))
        else:
            pc.add_sphere(f"spark_{salt}_{k}", p, R * rng.uniform(0.025, 0.05), "FX_SPARK",
                          segments=7, rings=5)


def debris(asset_id, cx, cy, cz, R, rng, salt=0):
    count = TIERS[asset_id]["debris"] if salt == 0 else max(3, TIERS[asset_id]["debris"] // 3)
    for k in range(count):
        ang = rng.uniform(0.0, math.tau)
        dist = R * rng.uniform(0.55, 1.45)
        x = cx + math.cos(ang) * dist
        y = cy + math.sin(ang) * dist
        z = max(0.10, cz * 0.45 + rng.uniform(0.0, R * 0.95))
        s = R * rng.uniform(0.045, 0.12)
        pc.add_box(f"debris_{salt}_{k}", (x, y, z),
                   (s * rng.uniform(0.8, 1.8), s * rng.uniform(0.6, 1.3), s * rng.uniform(0.35, 0.9)),
                   rng.choice(("FX_DEBRIS", "FX_DEBRIS_L", "FX_ASH")), bevel=0.006,
                   rot=(rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(0.0, math.tau)))


def build_explosion(asset_id):
    pc.reset_scene()
    register_fx()
    t = TIERS[asset_id]
    rng = rng_for(asset_id)
    R = t["fire_r"]
    fz = t["fire_z"]
    sr = t["scorch"]

    # scorch: irregular dark outer splat + ash inner + splats
    blob("scorch_outer", 0.0, 0.0, 0.012, sr, sr * 0.94, "FX_SCORCH", 1001, n=26, jitter=0.22)
    blob("scorch_inner", 0.0, 0.0, 0.016, sr * 0.62, sr * 0.58, "FX_ASH", 1002, n=20, jitter=0.28)
    for k in range(5):
        ang = rng.uniform(0.0, math.tau)
        dist = sr * rng.uniform(0.65, 1.05)
        blob(f"scorch_splat_{k}", math.cos(ang) * dist, math.sin(ang) * dist, 0.010,
             sr * rng.uniform(0.12, 0.25), sr * rng.uniform(0.1, 0.2), "FX_SCORCH", 1100 + k, n=12, jitter=0.35)

    # ground shock ring (single thin ring; dust puffs read better than a second hoop)
    pc.add_torus("shock_ring", (0.0, 0.0, 0.035), sr * 0.74, max(0.018, sr * 0.012),
                 "FX_FIRE_DEEP", major_segments=40, minor_segments=6)
    for k in range(6):
        ang = math.tau * k / 6 + rng.uniform(-0.2, 0.2)
        dist = sr * rng.uniform(0.78, 1.0)
        rr = sr * rng.uniform(0.10, 0.18)
        pc.add_sphere(f"ground_dust_{k}", (math.cos(ang) * dist, math.sin(ang) * dist, rr * 0.45),
                      rr, "FX_SMOKE_MID", segments=9, rings=6,
                      scale=(rng.uniform(1.0, 1.4), rng.uniform(0.8, 1.1), 0.65))

    # main fireball
    fire_ball(asset_id, 0.0, 0.0, fz, R, rng, salt=0)
    # secondary fireballs for medium/large
    for k in range(t["secondary"]):
        ang = rng.uniform(0.0, math.tau)
        dist = sr * rng.uniform(0.35, 0.72)
        cx, cy = math.cos(ang) * dist, math.sin(ang) * dist
        rr = R * rng.uniform(0.32, 0.5)
        fire_ball(asset_id, cx, cy, rr * rng.uniform(0.65, 1.0), rr, rng, salt=k + 1)

    smoke_cloud(asset_id, 0.0, 0.0, fz, t["smoke_r"], t["smoke_h"], rng, salt=0)
    sparks(asset_id, 0.0, 0.0, fz, R, rng, salt=0)
    debris(asset_id, 0.0, 0.0, fz, R, rng, salt=0)

    pc.finish_asset(asset_id, preview_size=(800, 600), top_size=(640, 640), ground_z=-0.05)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    selected = [i for i in IDS if not args or i in args or any(i.endswith(a) for a in args)]
    print(f"FX_START {len(selected)}")
    for aid in selected:
        build_explosion(aid)
        print(f"FX_DONE {aid}")
    print("FX_ALL_DONE")


if __name__ == "__main__":
    main()
