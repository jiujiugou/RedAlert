"""Rig P1 VXL vehicles/aircraft: rigid geometric-region skinning.

Adapted from p2_rig_vehicle.py for the P1 manifest set and p1_3d output root.
The P1 VXL assets are single merged voxel meshes without named parts, so the
rig is built from geometry regions instead of object names:
  * root / body are always created.
  * wheel_* bones for wheeled road vehicles (lower front/rear side corners).
  * track_L / track_R bones for tracked vehicles (lower side bands).
  * turret / gun bones for assets with a recognizable upper turret and barrel.
  * rotor (SCHP) / rotor_F + rotor_R (SHAD) bones for top rotor slabs.
Every vertex belongs to exactly one bone with weight 1.0 (no blending), and
the mesh itself is left intact.

Run inside Blender:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p1_rig_vehicle.py [-- id ...]

With no ids after "--" every P1 entity with model_files is processed.
"""
from __future__ import annotations

import json
import math
import os
import struct
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc

ASSETS_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, ".."))
ROOT = os.path.join(ASSETS_ROOT, "p1_3d")
MANIFEST = os.path.join(ASSETS_ROOT, "p1p2_manifest.json")
REPORT = os.path.join(TOOLS_DIR, "p1_rig_report.json")

WHEELED = {"amcv", "caos", "dtruck", "fv", "htk", "smcv", "v3"}
TRACKED = {
    "apoc", "bfrt", "cmin", "harv", "htnk", "ltnk", "mgtk", "mind",
    "mtnk", "sref", "smin", "tele", "tnkd", "ttnk", "ytnk",
}
# id -> (turret_min_w, turret_min_u, gun_min_w, gun_min_u)
# gun_min_w None means no separate gun bone for that asset.
TURRET_GUN = {
    "aegis": (0.33, 0.15, 0.36, 0.55),
    "apoc": (0.48, -2.0, 0.46, 0.22),
    "bfrt": (0.74, -2.0, 0.72, 0.20),
    "dest": (0.45, 0.00, 0.50, 0.40),
    "dred": (0.55, -0.55, None, None),
    "fv": (0.52, -2.0, 0.58, 0.30),
    "htk": (0.52, -0.35, 0.56, 0.30),
    "htnk": (0.58, -2.0, 0.56, 0.20),
    "hyd": (0.55, 0.10, None, None),
    "ltnk": (0.55, -2.0, 0.60, 0.25),
    "mgtk": (0.62, -2.0, 0.66, 0.28),
    "mind": (0.58, -2.0, None, None),
    "mtnk": (0.52, -2.0, 0.58, 0.22),
    "sref": (0.58, -2.0, 0.62, 0.25),
    "tele": (0.55, -2.0, 0.60, 0.30),
    "tnkd": (0.55, -2.0, 0.58, 0.25),
    "ttnk": (0.55, -2.0, 0.60, 0.28),
    "v3": (0.55, -2.0, 0.62, 0.30),
    "ytnk": (0.55, -2.0, 0.60, 0.25),
}
ROTOR = {"schp", "shad"}


def p1_asset_ids():
    with open(MANIFEST, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    items = data.get("items", data) if isinstance(data, dict) else data
    ids = []
    for ent in items:
        if ent.get("phase") != "P1":
            continue
        if not ent.get("model_files"):
            continue
        aid = str(ent.get("id", "")).strip().lower()
        if aid and aid not in ids:
            ids.append(aid)
    return ids


def _coords(ob):
    mw = ob.matrix_world
    return [mw @ v.co for v in ob.data.vertices]


def _bounds(points):
    mins = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    maxs = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return mins, maxs


def classify_vertices(aid, coords, mins, maxs):
    """Return a bone name per vertex using normalized geometric regions."""
    dims = maxs - mins
    cx, cy, zmin = (mins.x + maxs.x) * 0.5, (mins.y + maxs.y) * 0.5, mins.z
    hx = max(dims.x * 0.5, 1e-6)
    hy = max(dims.y * 0.5, 1e-6)
    hz = max(dims.z, 1e-6)

    labels = ["body"] * len(coords)

    def u(p):
        return (p.x - cx) / hx

    def v(p):
        return (p.y - cy) / hy

    def w(p):
        return (p.z - zmin) / hz

    if aid in WHEELED:
        zones = {
            "wheel_FL": lambda p: 0.28 <= u(p) <= 0.88 and v(p) >= 0.52,
            "wheel_FR": lambda p: 0.28 <= u(p) <= 0.88 and v(p) <= -0.52,
            "wheel_RL": lambda p: -0.88 <= u(p) <= -0.28 and v(p) >= 0.52,
            "wheel_RR": lambda p: -0.88 <= u(p) <= -0.28 and v(p) <= -0.52,
        }
        for bone, test in zones.items():
            idxs = [i for i, p in enumerate(coords) if w(p) <= 0.32 and test(p)]
            if len(idxs) >= 6:
                for i in idxs:
                    labels[i] = bone

    if aid in TRACKED:
        for bone, test in (
            ("track_L", lambda p: v(p) >= 0.50),
            ("track_R", lambda p: v(p) <= -0.50),
        ):
            idxs = [i for i, p in enumerate(coords) if w(p) <= 0.34 and test(p)]
            if len(idxs) >= 6:
                for i in idxs:
                    labels[i] = bone

    if aid in TURRET_GUN:
        tw, tu, gw, gu = TURRET_GUN[aid]
        for i, p in enumerate(coords):
            wp = w(p)
            if wp >= tw and u(p) >= tu:
                labels[i] = "turret"
        if gw is not None:
            for i, p in enumerate(coords):
                if w(p) >= gw and u(p) >= gu:
                    labels[i] = "gun"

    if aid == "schp":
        for i, p in enumerate(coords):
            if w(p) >= 0.85:
                labels[i] = "rotor"
    elif aid == "shad":
        for i, p in enumerate(coords):
            wp, up, vp = w(p), u(p), abs(v(p))
            if wp >= 0.86 and up <= 0.05 and not (up <= -0.72 and vp <= 0.18):
                labels[i] = "rotor_R"
            elif up >= 0.05 and wp >= 0.76 and not (wp > 0.81 and vp < 0.16):
                labels[i] = "rotor_F"

    return labels


def _region_points(coords, idxs):
    return [coords[i] for i in idxs]


def _group_center(points):
    return sum(points, Vector()) / max(len(points), 1)


def _make_armature(aid, coords, labels, mins, maxs):
    dims = maxs - mins

    groups = {}
    for i, bone in enumerate(labels):
        groups.setdefault(bone, []).append(i)

    scene = bpy.context.scene
    arm_data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", arm_data)
    scene.collection.objects.link(arm)
    pc.activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if (b.tail - b.head).length < 0.05:
            b.tail = b.head + Vector((0, 0, 0.12))
        if parent and parent in eb:
            b.parent = eb[parent]
            b.use_connect = False
        return b

    add("root", (0, 0, 0), (0, 0, 0.25))
    body_center = (mins + maxs) * 0.5
    add("body", body_center, body_center + Vector((0, 0, 0.55)), "root")

    order = sorted(groups.keys(), key=lambda n: (n in ("body", "root"), n))
    if "turret" in order:
        order.remove("turret")
        order.insert(0, "turret")

    for bone in order:
        if bone in ("body", "root"):
            continue
        pts = _region_points(coords, groups[bone])
        if not pts:
            continue
        c = _group_center(pts)
        rmin, rmax = _bounds(pts)

        if bone.startswith("wheel_"):
            add(bone, c, c + Vector((0, 0.30, 0)), "body")
        elif bone in ("track_L", "track_R"):
            add(bone, c + Vector((-0.30, 0, 0)), c + Vector((0.30, 0, 0)), "body")
        elif bone == "turret":
            head = Vector((c.x, c.y, rmin.z))
            add(bone, head, head + Vector((0, 0, max(0.30, dims.z * 0.22))), "body")
        elif bone == "gun":
            x_cut = rmin.x + max((rmax.x - rmin.x) * 0.25, 1e-4)
            rear = [p for p in pts if p.x <= x_cut] or pts
            pivot = _group_center(rear)
            parent = "turret" if "turret" in eb else "body"
            add(bone, pivot, pivot + Vector((max(0.50, dims.x * 0.30), 0, 0)), parent)
        elif bone.startswith("rotor"):
            head = Vector((c.x, c.y, (rmin.z + rmax.z) * 0.5))
            add(bone, head, head + Vector((0, 0, max(0.25, dims.z * 0.12))), "body")
        else:
            add(bone, c, c + Vector((0, 0, 0.25)), "body")

    bpy.ops.object.mode_set(mode="OBJECT")
    arm.show_in_front = True
    arm_data.display_type = "OCTAHEDRAL"
    arm.name = "Armature"
    return arm, groups


def _clear_previous_rig(mesh_objs):
    for ob in list(bpy.data.objects):
        if ob.type == "ARMATURE":
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in mesh_objs:
        for mod in list(ob.modifiers):
            if mod.type == "ARMATURE":
                ob.modifiers.remove(mod)
        for vg in list(ob.vertex_groups):
            ob.vertex_groups.remove(vg)
        if ob.parent and ob.parent.type == "ARMATURE":
            ob.parent = None


def _validate_weights(arm, mesh_ob):
    bone_names = {b.name for b in arm.data.bones}
    zero = 0
    non_rigid = 0
    bad_group = 0
    per_bone = {}
    for v in mesh_ob.data.vertices:
        entries = [(mesh_ob.vertex_groups[g.group].name, g.weight) for g in v.groups if g.weight > 0.0]
        if not entries:
            zero += 1
            continue
        if len(entries) != 1 or abs(entries[0][1] - 1.0) > 1e-6:
            non_rigid += 1
        name = entries[0][0]
        if name not in bone_names:
            bad_group += 1
        per_bone[name] = per_bone.get(name, 0) + 1
    return {
        "zero_weight": zero,
        "non_rigid": non_rigid,
        "bad_group": bad_group,
        "per_bone": per_bone,
    }


def _check_glb(path):
    with open(path, "rb") as fh:
        blob = fh.read()
    magic, version, length = struct.unpack_from("<4sII", blob, 0)
    if magic != b"glTF" or version != 2:
        raise RuntimeError("bad glTF header")
    chunk_len, chunk_type = struct.unpack_from("<I4s", blob, 12)
    if chunk_type != b"JSON":
        raise RuntimeError("missing glTF JSON chunk")
    doc = json.loads(blob[20:20 + chunk_len].decode("utf-8"))
    skins = doc.get("skins") or []
    prims = [p for m in doc.get("meshes", []) for p in m.get("primitives", [])]
    skinned = bool(prims) and all("JOINTS_0" in p.get("attributes", {}) and "WEIGHTS_0" in p.get("attributes", {}) for p in prims)
    joints = sum(len(s.get("joints", [])) for s in skins)
    return {"skins": len(skins), "joints": joints, "primitives": len(prims), "skinned": skinned}


def _pose_and_render(aid, root):
    scene = bpy.context.scene
    arm = bpy.data.objects.get("Armature")
    if not arm:
        raise RuntimeError(f"{aid}: armature missing before render")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        if pb.name == "turret":
            pb.rotation_euler = (0, 0, math.radians(24))
        elif pb.name == "gun":
            pb.rotation_euler = (math.radians(-12), 0, 0)
        elif pb.name.startswith("wheel_"):
            pb.rotation_euler = (0, math.radians(18), 0)
        elif pb.name.startswith("rotor"):
            pb.rotation_euler = (0, 0, math.radians(30))

    mins, maxs = pc._mesh_bounds()
    cam, center, dims, max_dim = pc._setup_preview(scene, mins, maxs)
    cam.data.ortho_scale = max(cam.data.ortho_scale * 1.12, 3.5)
    pc._configure_render(scene)
    path = os.path.join(root, aid, "rig_pose.png")
    pc._render(scene, path, 800, 600)


def rig_vehicle(aid, root=None):
    root = root or ROOT
    aid = aid.lower()
    blend_path = os.path.join(root, aid, aid + ".blend")
    glb_path = os.path.join(root, aid, aid + ".glb")
    if not os.path.isfile(blend_path):
        raise RuntimeError(f"{aid}: missing {blend_path}")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    pc.MATS.clear()
    scene = bpy.context.scene

    mesh_objs = [o for o in scene.objects if o.type == "MESH"]
    if len(mesh_objs) != 1:
        raise RuntimeError(f"{aid}: expected single merged mesh, found {len(mesh_objs)}")
    mesh_ob = mesh_objs[0]
    _clear_previous_rig(mesh_objs)

    coords = _coords(mesh_ob)
    if not coords:
        raise RuntimeError(f"{aid}: mesh has no vertices")
    mins, maxs = _bounds(coords)

    labels = classify_vertices(aid, coords, mins, maxs)
    arm, groups = _make_armature(aid, coords, labels, mins, maxs)

    for bone, idxs in groups.items():
        vg = mesh_ob.vertex_groups.new(name=bone)
        vg.add(idxs, 1.0, "REPLACE")

    mesh_ob.name = aid + "_body"
    mesh_ob.data.name = aid + "_mesh"
    mesh_ob.parent = arm
    mod = mesh_ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True

    check = _validate_weights(arm, mesh_ob)
    if check["zero_weight"] or check["non_rigid"] or check["bad_group"]:
        raise RuntimeError(f"{aid}: weight validation failed {check}")
    if not {"root", "body"} <= {b.name for b in arm.data.bones}:
        raise RuntimeError(f"{aid}: missing root/body bones")
    if sum(check["per_bone"].values()) != len(mesh_ob.data.vertices):
        raise RuntimeError(f"{aid}: weighted vertex count mismatch")

    os.makedirs(os.path.dirname(blend_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)

    glb_info = _check_glb(glb_path)
    if not glb_info["skins"] or not glb_info["skinned"]:
        raise RuntimeError(f"{aid}: glTF skin validation failed {glb_info}")

    _pose_and_render(aid, root)
    dist = {k: len(v) for k, v in groups.items()}
    print(
        f"P1RIG_DONE {aid} bones={len(arm.data.bones)} verts={len(mesh_ob.data.vertices)} "
        f"groups={len(mesh_ob.vertex_groups)} zero_weight=0 non_rigid=0 glb={glb_info} dist={dist}"
    )
    return {
        "id": aid,
        "bones": len(arm.data.bones),
        "bone_names": [b.name for b in arm.data.bones],
        "verts": len(mesh_ob.data.vertices),
        "dist": dist,
        "glb": glb_info,
    }


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = [a.strip().lower() for a in args if a.strip()] or p1_asset_ids()
    ok, failed, results = [], [], []
    for aid in ids:
        try:
            results.append(rig_vehicle(aid))
            ok.append(aid)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            print(f"P1RIG_FAIL {aid} error={exc}")
            failed.append((aid, str(exc)))
    summary = {
        "total": len(ids),
        "ok": len(ok),
        "fail": len(failed),
        "failed": [{"id": a, "error": e} for a, e in failed],
        "results": results,
    }
    try:
        with open(REPORT, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)
    except Exception as exc:
        print(f"P1RIG_REPORT_FAIL {exc}")
    print(f"P1RIG_SUMMARY total={len(ids)} ok={len(ok)} fail={len(failed)} failed={failed}")


if __name__ == "__main__":
    main()
