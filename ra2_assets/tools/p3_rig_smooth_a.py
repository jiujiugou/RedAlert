"""Smooth-skin P3 infantry single-mesh voxel assets with a generic humanoid rig.

Run inside Blender:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p3_rig_smooth_a.py -- arnd civ1 ...

Each P3 asset is a single low-poly voxel mesh (object name 'Body' or the asset
name). Joints are placed from the mesh bounding box proportions; the mesh is
bound with automatic (bone heat) weights, limited/normalized, and only stray
zero-weight vertices fall back to the nearest deform bone. If bone heat fails
for the whole asset, a smooth proximity-partition weighting is used instead.
"""
from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc
import p0_rig_common as rc

P3_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p3_3d"))
ASSETS = (
    "arnd", "civ1", "civ2", "civ3", "civa", "civb",
    "civbbp", "civbf", "civbfm", "civbtm", "civc",
)


def _mesh_bounds(ob):
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def _joint_points(ob):
    mn, mx = _mesh_bounds(ob)
    h = mx.z - mn.z
    w = mx.y - mn.y
    cx = (mn.x + mx.x) * 0.5
    cy = (mn.y + mx.y) * 0.5
    depth = mx.x - mn.x

    def p(zf, yf=0.0, xoff=0.0):
        return Vector((cx + xoff * depth, cy + yf * w, mn.z + zf * h))

    pts = {
        "pelvis": p(0.50),
        "spine": p(0.58),
        "chest": p(0.68),
        "neck": p(0.80),
        "head": p(0.86),
        "head_top": p(1.00),
    }
    for side, s in (("L", 1.0), ("R", -1.0)):
        pts[f"shoulder.{side}"] = p(0.79, 0.27 * s)
        pts[f"elbow.{side}"] = p(0.64, 0.39 * s)
        pts[f"hand.{side}"] = p(0.49, 0.41 * s)
        pts[f"hand_end.{side}"] = p(0.42, 0.41 * s)
        pts[f"hip.{side}"] = p(0.50, 0.11 * s)
        pts[f"knee.{side}"] = p(0.28, 0.12 * s)
        pts[f"ankle.{side}"] = p(0.06, 0.12 * s)
        pts[f"toe.{side}"] = p(0.03, 0.12 * s, xoff=-0.12)
    return pts


def _make_armature(pts):
    scene = bpy.context.scene
    old = bpy.data.objects.get("Armature")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    arm_data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", arm_data)
    scene.collection.objects.link(arm)
    pc.activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add(name, head, tail, parent=None, deform=True):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if (b.tail - b.head).length < 0.03:
            b.tail = b.head + Vector((0, 0, 0.06))
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        b.use_deform = deform
        return b

    add("root", (0, 0, 0), (0, 0, 0.12), None, deform=False)
    add("pelvis", pts["pelvis"], pts["spine"], "root")
    add("spine", pts["spine"], pts["chest"], "pelvis")
    add("chest", pts["chest"], pts["neck"], "spine")
    add("neck", pts["neck"], pts["head"], "chest")
    add("head", pts["head"], pts["head_top"], "neck")
    for side in ("L", "R"):
        add(f"upperarm.{side}", pts[f"shoulder.{side}"], pts[f"elbow.{side}"], "chest")
        add(f"forearm.{side}", pts[f"elbow.{side}"], pts[f"hand.{side}"], f"upperarm.{side}")
        add(f"hand.{side}", pts[f"hand.{side}"], pts[f"hand_end.{side}"], f"forearm.{side}")
        add(f"thigh.{side}", pts[f"hip.{side}"], pts[f"knee.{side}"], "pelvis")
        add(f"shin.{side}", pts[f"knee.{side}"], pts[f"ankle.{side}"], f"thigh.{side}")
        add(f"foot.{side}", pts[f"ankle.{side}"], pts[f"toe.{side}"], f"shin.{side}")

    bpy.ops.object.mode_set(mode="OBJECT")
    arm.show_in_front = True
    arm_data.display_type = "OCTAHEDRAL"
    return arm


def _deform_bones(arm):
    return [b for b in arm.data.bones if b.use_deform]


def _bone_dist(arm, p):
    out = []
    for b in _deform_bones(arm):
        a = b.head_local
        ab = b.tail_local - a
        denom = ab.length_squared
        t = 0.0 if denom == 0 else max(0.0, min(1.0, (p - a).dot(ab) / denom))
        out.append(((p - (a + ab * t)).length, b.name))
    out.sort(key=lambda x: x[0])
    return out


def _delete_all_groups(body):
    for vg in list(body.vertex_groups):
        body.vertex_groups.remove(vg)


def _auto_weight(body, arm):
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        ok = True
    except Exception as exc:
        print(f"  auto_weight exception: {exc}")
        ok = False
    mod = next((m for m in body.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True
    return ok


def _partition_weights(body, arm, smooth=True):
    """Smooth proximity weights (fallback when bone heat produces nothing)."""
    _delete_all_groups(body)
    groups = {}
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        ds = _bone_dist(arm, p)
        dmin = ds[0][0]
        picked = []
        for d, name in ds[:3]:
            if not smooth:
                break
            if d <= dmin * 1.6 + 0.04:
                picked.append((name, 1.0 / ((d + 0.03) ** 2)))
        if not picked:
            picked = [(ds[0][1], 1.0)]
        total = sum(w for _, w in picked)
        for name, w in picked:
            vg = groups.get(name) or body.vertex_groups.get(name) or body.vertex_groups.new(name=name)
            groups[name] = vg
            vg.add([v.index], w / total, "REPLACE")


def _clean_normalize(body, arm, limit=4):
    """Keep weights only on deform bones, limit count, normalize, report zeros."""
    valid = {b.name for b in _deform_bones(arm)}
    gidx = {vg.index: vg.name for vg in body.vertex_groups}
    zero = []
    changed = 0
    for v in body.data.vertices:
        entries = [(g.group, g.weight) for g in v.groups if gidx.get(g.group) in valid and g.weight > 1e-6]
        entries.sort(key=lambda x: -x[1])
        keep = entries[:limit]
        total = sum(w for _, w in keep)
        if total <= 0:
            zero.append(v.index)
            continue
        keep_map = {gi: w / total for gi, w in keep}
        if len(entries) != len(keep):
            changed += 1
        for g in list(v.groups):
            if g.group not in keep_map:
                body.vertex_groups[g.group].remove([v.index])
        for gi, w in keep_map.items():
            body.vertex_groups[gi].add([v.index], w, "REPLACE")
    return zero, changed


def _fill_zero_weights(body, arm, indices):
    for idx in indices:
        p = body.matrix_world @ body.data.vertices[idx].co
        bone = _bone_dist(arm, p)[0][1]
        vg = body.vertex_groups.get(bone) or body.vertex_groups.new(name=bone)
        vg.add([idx], 1.0, "REPLACE")
    return len(indices)


def _remove_empty_groups(body):
    removed = []
    for vg in list(body.vertex_groups):
        idx = vg.index
        used = any(any(g.group == idx and g.weight > 1e-5 for g in v.groups) for v in body.data.vertices)
        if not used or vg.name not in bpy.data.objects["Armature"].data.bones:
            removed.append(vg.name)
            body.vertex_groups.remove(vg)
    return removed


def _weight_stats(body, arm):
    valid = {b.name for b in _deform_bones(arm)}
    gidx = {vg.index: vg.name for vg in body.vertex_groups}
    zero = 0
    multi = 0
    max_infl = 0
    for v in body.data.vertices:
        ws = [g.weight for g in v.groups if gidx.get(g.group) in valid and g.weight > 1e-6]
        if sum(ws) <= 1e-6:
            zero += 1
        if len(ws) >= 2:
            multi += 1
        max_infl = max(max_infl, len(ws))
    return zero, multi, max_infl


def rig_asset_p3(asset_id, root=None):
    root = root or P3_ROOT
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    glb_path = os.path.join(root, asset_id, asset_id + ".glb")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    pc.MATS.clear()
    scene = bpy.context.scene

    for o in list(scene.objects):
        if o.type == "ARMATURE":
            bpy.data.objects.remove(o, do_unlink=True)
    mesh_objs = [o for o in scene.objects if o.type == "MESH"]
    if len(mesh_objs) != 1:
        raise RuntimeError(f"{asset_id}: expected 1 mesh, got {[o.name for o in mesh_objs]}")
    body = mesh_objs[0]
    if body.parent:
        body.parent = None
    for m in list(body.modifiers):
        if m.type == "ARMATURE":
            body.modifiers.remove(m)
    _delete_all_groups(body)
    pc.activate(body)
    try:
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    except Exception as exc:
        print(f"  transform_apply skipped: {exc}")
    body.name = asset_id + "_body"
    body.data.name = asset_id + "_mesh"

    pts = _joint_points(body)
    arm = _make_armature(pts)

    mode = "auto"
    _auto_weight(body, arm)
    verts = len(body.data.vertices)
    zero_idx, rew = _clean_normalize(body, arm)
    if len(zero_idx) > max(1, int(verts * 0.5)):
        # bone heat failed for most of the mesh: smooth proximity partition
        mode = "partition-smooth"
        _partition_weights(body, arm, smooth=True)
        body.parent = arm
        zero_idx, rew = _clean_normalize(body, arm)
    filled = _fill_zero_weights(body, arm, zero_idx)
    _remove_empty_groups(body)

    body.parent = arm
    body.matrix_parent_inverse = arm.matrix_world.inverted()
    mod = next((m for m in body.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True

    zero, multi, max_infl = _weight_stats(body, arm)
    if zero or multi == 0:
        raise RuntimeError(f"{asset_id}: bad weights zero={zero} multi={multi}")

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)

    rc._pose_and_render(asset_id, root=root, strong=True)
    print(
        f"P3_SMOOTH_DONE {asset_id} mode={mode} bones={len(arm.data.bones)} verts={verts} "
        f"groups={len(body.vertex_groups)} filled={filled} multi={multi} max_infl={max_infl} "
        f"zero={zero} renamed={rew}"
    )
    return arm, body


def verify_asset(asset_id, root=None):
    root = root or P3_ROOT
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    glb_path = os.path.join(root, asset_id, asset_id + ".glb")
    png_path = os.path.join(root, asset_id, "rig_pose.png")
    backup = blend_path + "1"
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    arm = bpy.data.objects.get("Armature")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    verts = sum(len(o.data.vertices) for o in meshes)
    zero, multi, max_infl = _weight_stats(meshes[0], arm) if (arm and len(meshes) == 1) else (verts, 0, 0)
    skinned = bool(arm) and len(meshes) == 1 and any(
        m.type == "ARMATURE" and m.object == arm for m in meshes[0].modifiers
    ) and meshes[0].parent == arm
    glb_size = os.path.getsize(glb_path) if os.path.exists(glb_path) else 0
    png_ok = os.path.exists(png_path)
    backup_ok = not os.path.exists(backup)
    ok = skinned and glb_size > 0 and png_ok and backup_ok and zero == 0 and multi > 0
    print(
        f"VERIFY {asset_id} ok={ok} armature={bool(arm)} skinned={skinned} "
        f"bones={len(arm.data.bones) if arm else 0} meshes={len(meshes)} verts={verts} "
        f"zero_weights={zero} multi={multi} max_infl={max_infl} glb_bytes={glb_size} "
        f"png={png_ok} backup_clean={backup_ok}"
    )
    return ok


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = args or list(ASSETS)
    ok_all = True
    for aid in ids:
        try:
            rig_asset_p3(aid)
            ok_all = verify_asset(aid) and ok_all
        except Exception as exc:
            ok_all = False
            print(f"P3_RIG_FAIL {aid}: {exc}")
    print("P3_RIG_ALL_OK" if ok_all else "P3_RIG_HAS_FAILURES")


if __name__ == "__main__":
    main()
