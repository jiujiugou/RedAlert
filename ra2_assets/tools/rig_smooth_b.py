"""Smooth-skin P3 civilians and P1 infantry (rig_smooth_b).

Run inside Blender:
  D:/Blender/blender.exe --background --python ra2_assets/tools/rig_smooth_b.py -- [p3 ids...] [p1 ids...]

P1 assets reuse p0_rig_smooth.rig_asset_smooth with local P1 naming adapters.
P3 assets are single-mesh voxel figures: generic humanoid armature + bone-heat
auto weights, nearest-bone fallback for zero-weight vertices.
"""
from __future__ import annotations

import os
import re
import sys

import bpy
from mathutils import Vector

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_common as pc
import p0_rig_common as rc
import p0_rig_smooth as rs

P3_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p3_3d"))
P1_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p1_3d"))
P3_IDS = ("civsf", "civsfm", "civstm", "clnt", "ctech", "eins", "mumy", "pres", "rmnv", "stln")
P1_IDS = ("e1", "e2", "ggi", "engineer")

_orig_bone_for_object = rc.bone_for_object
_orig_is_body_part = rs.is_body_part


def _base(name):
    return re.sub(r"\.\d+$", "", name.lower())


# ---------------------------------------------------------------------------
# P1 naming adapters (kept local, p0 scripts untouched)
# ---------------------------------------------------------------------------
def bone_for_object_p1(name, asset_id=None):
    n = _base(name)
    side = rc._side(n)
    if n.startswith(("m60_", "carbine_", "launcher_")):
        return "hand.R"
    if asset_id == "engineer" and (n.startswith("hammer_") or n == "screwdriver"):
        return "pelvis"
    if asset_id == "ggi":
        if n.startswith("bracer"):
            return f"forearm.{side}" if side else "forearm.R"
        if n.startswith("pauldron"):
            return f"upperarm.{side}" if side else "upperarm.R"
        if n.startswith(("visor_", "face_mask", "mask_filter")):
            return "head"
        if n.startswith("back_pack"):
            return "chest"
    if n.startswith(("hardhat_", "helmet_star")):
        return "head"
    if n.startswith(("shoulder_patch", "epaulette", "shoulder_trim")) and side:
        return f"upperarm.{side}"
    if n.startswith(("handy_patch", "vest_", "small_pack", "bedroll", "jacket_")):
        return "chest"
    return _orig_bone_for_object(name, asset_id)


def is_body_part_p1(name):
    n = _base(name)
    if _orig_is_body_part(n):
        return True
    return False


def rig_asset_p1(asset_id):
    root = P1_ROOT
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    rs.is_body_part = is_body_part_p1
    rc.bone_for_object = bone_for_object_p1
    try:
        arm, body = rs.rig_asset_smooth(asset_id, root=root)
    finally:
        rs.is_body_part = _orig_is_body_part
        rc.bone_for_object = _orig_bone_for_object
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)
    return arm, body


# ---------------------------------------------------------------------------
# P3 single-mesh smooth rig
# ---------------------------------------------------------------------------
def _p3_joint_points(body):
    pts_all = [body.matrix_world @ Vector(c) for c in body.bound_box]
    mn = Vector((min(p.x for p in pts_all), min(p.y for p in pts_all), min(p.z for p in pts_all)))
    mx = Vector((max(p.x for p in pts_all), max(p.y for p in pts_all), max(p.z for p in pts_all)))
    h = max(mx.z - mn.z, 0.5)
    s = h / 1.8
    xc = (mn.x + mx.x) * 0.5
    yc = (mn.y + mx.y) * 0.5
    z0 = mn.z

    def P(x, y, z):
        return Vector((xc + x * s, yc + y * s, z0 + z * s))

    pts = {
        "pelvis": P(0, 0, 0.92),
        "spine": P(0, 0, 1.05),
        "chest": P(0, 0, 1.30),
        "neck": P(0, 0, 1.50),
        "head": P(0, 0, 1.65),
    }
    for side, sy in (("L", 1.0), ("R", -1.0)):
        pts[f"shoulder.{side}"] = P(0, sy * 0.22, 1.40)
        pts[f"elbow.{side}"] = P(0, sy * 0.33, 1.10)
        pts[f"hand.{side}"] = P(0, sy * 0.34, 0.85)
        pts[f"hip.{side}"] = P(0, sy * 0.11, 0.90)
        pts[f"knee.{side}"] = P(0, sy * 0.11, 0.50)
        pts[f"shin.{side}"] = P(0, sy * 0.11, 0.14)
        pts[f"foot.{side}"] = P(0, sy * 0.11, 0.06)
    return pts, xc


def _make_armature_p3(pts, xc):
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
        if (b.tail - b.head).length < 0.04:
            b.tail = b.head + Vector((0, 0, 0.08))
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        return b

    add("root", (xc, 0, 0), (xc, 0, 0.2))
    add("pelvis", pts["pelvis"], pts["spine"], "root")
    add("spine", pts["spine"], pts["chest"], "pelvis")
    add("chest", pts["chest"], pts["neck"], "spine")
    add("neck", pts["neck"], pts["head"], "chest")
    add("head", pts["head"], pts["head"] + Vector((0, 0, 0.22)), "neck")
    for side in ("L", "R"):
        add(f"upperarm.{side}", pts[f"shoulder.{side}"], pts[f"elbow.{side}"], "chest")
        add(f"forearm.{side}", pts[f"elbow.{side}"], pts[f"hand.{side}"], f"upperarm.{side}")
        add(f"hand.{side}", pts[f"hand.{side}"], pts[f"hand.{side}"] + Vector((0.14, 0, 0.02)), f"forearm.{side}")
        add(f"thigh.{side}", pts[f"hip.{side}"] + Vector((0, 0, 0.05)), pts[f"knee.{side}"], "pelvis")
        add(f"shin.{side}", pts[f"knee.{side}"], pts[f"shin.{side}"], f"thigh.{side}")
        add(f"foot.{side}", pts[f"foot.{side}"], pts[f"foot.{side}"] + Vector((0.16, 0, 0.02)), f"shin.{side}")
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.show_in_front = True
    arm_data.display_type = "OCTAHEDRAL"
    return arm


def _segment_dist_sq(point, a, c):
    ab = c - a
    denom = ab.length_squared
    t = 0.0 if denom == 0 else max(0.0, min(1.0, (point - a).dot(ab) / denom))
    return (point - (a + ab * t)).length_squared


def _nearest_bone(point, arm):
    best = None
    best_d = 1e18
    for b in arm.data.bones:
        d = _segment_dist_sq(point, b.head_local, b.tail_local)
        if d < best_d:
            best_d = d
            best = b.name
    return best


def _fill_zero_weights(body, arm):
    filled = 0
    for v in body.data.vertices:
        if any(g.weight > 1e-5 for g in v.groups):
            continue
        bone = _nearest_bone(body.matrix_world @ v.co, arm)
        vg = body.vertex_groups.get(bone) or body.vertex_groups.new(name=bone)
        vg.add([v.index], 1.0, "REPLACE")
        filled += 1
    return filled


def _distance_smooth_weights(body, arm, k=2):
    deform = [b for b in arm.data.bones if b.name != "root"]
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        ds = sorted(((_segment_dist_sq(p, b.head_local, b.tail_local), b.name) for b in deform))[:k]
        ws = [(1.0 / (d + 1e-4), n) for d, n in ds]
        total = sum(w for w, _ in ws)
        for w, n in ws:
            vg = body.vertex_groups.get(n) or body.vertex_groups.new(name=n)
            vg.add([v.index], w / total, "REPLACE")


def _multi_weight_stats(body):
    multi = 0
    max_groups = 0
    for v in body.data.vertices:
        n = sum(1 for g in v.groups if g.weight > 1e-4)
        if n > 1:
            multi += 1
        max_groups = max(max_groups, n)
    return multi, max_groups


def rig_asset_p3(asset_id):
    root = P3_ROOT
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    glb_path = os.path.join(root, asset_id, asset_id + ".glb")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    pc.MATS.clear()
    scene = bpy.context.scene

    mesh_objs = [o for o in scene.objects if o.type == "MESH"]
    if not mesh_objs:
        raise RuntimeError(f"{asset_id}: no mesh objects")
    if bpy.data.objects.get("Armature"):
        raise RuntimeError(f"{asset_id}: already rigged")

    if len(mesh_objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in mesh_objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = mesh_objs[0]
        bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    if body is None or body.type != "MESH":
        body = [o for o in scene.objects if o.type == "MESH"][0]

    pts, xc = _p3_joint_points(body)
    arm = _make_armature_p3(pts, xc)

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except RuntimeError as exc:
        print(f"P3_AUTO_WARN {asset_id}: {exc}")

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    filled = _fill_zero_weights(body, arm)

    multi, _ = _multi_weight_stats(body)
    if multi == 0:
        for vg in list(body.vertex_groups):
            body.vertex_groups.remove(vg)
        _distance_smooth_weights(body, arm, k=2)
        print(f"P3_DIST_FALLBACK {asset_id}")

    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    filled2 = _fill_zero_weights(body, arm)
    filled += filled2

    if body.parent != arm:
        body.parent = arm
    mod = next((m for m in body.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True
    body.name = asset_id + "_body"
    body.data.name = asset_id + "_mesh"

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)

    rc._pose_and_render(asset_id, root=root, strong=True)
    multi, max_groups = _multi_weight_stats(body)
    print(
        f"P3_SMOOTH_DONE {asset_id} bones={len(arm.data.bones)} verts={len(body.data.vertices)} "
        f"groups={len(body.vertex_groups)} filled={filled} multi={multi} max_groups={max_groups}"
    )
    return arm, body


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------
def verify_asset(asset_id, root):
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    glb_path = os.path.join(root, asset_id, asset_id + ".glb")
    png_path = os.path.join(root, asset_id, "rig_pose.png")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm = bpy.data.objects.get("Armature")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    verts = sum(len(o.data.vertices) for o in meshes)
    empty = 0
    multi = 0
    min_total = 1e9
    for ob in meshes:
        valid = {vg.index for vg in ob.vertex_groups if arm and vg.name in arm.data.bones}
        for v in ob.data.vertices:
            ws = [g.weight for g in v.groups if g.group in valid and g.weight > 1e-6]
            total = sum(ws)
            min_total = min(min_total, total)
            if total <= 1e-6:
                empty += 1
            if len(ws) > 1:
                multi += 1
    skinned = bool(arm) and len(meshes) == 1 and any(
        m.type == "ARMATURE" and m.object == arm for m in meshes[0].modifiers
    ) and meshes[0].parent == arm
    glb_size = os.path.getsize(glb_path) if os.path.exists(glb_path) else 0
    png_ok = os.path.exists(png_path)
    ok = skinned and glb_size > 0 and png_ok and empty == 0 and multi > 0
    print(
        f"VERIFY {asset_id} ok={ok} armature={bool(arm)} skinned={skinned} "
        f"bones={len(arm.data.bones) if arm else 0} meshes={len(meshes)} verts={verts} "
        f"empty={empty} multi={multi} min_total={min_total:.3f} glb={glb_size} png={png_ok}"
    )
    return ok


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        args = list(P3_IDS) + list(P1_IDS)
    ok_all = True
    success = 0
    for aid in args:
        aid_l = aid.lower()
        try:
            if aid_l in P3_IDS:
                rig_asset_p3(aid_l)
                root = P3_ROOT
            elif aid_l in P1_IDS:
                rig_asset_p1(aid_l)
                root = P1_ROOT
            else:
                print(f"RIG_UNKNOWN {aid}")
                ok_all = False
                continue
            ok = verify_asset(aid_l, root)
            if ok:
                success += 1
            ok_all = ok_all and ok
        except Exception as exc:
            ok_all = False
            print(f"RIG_FAIL {aid_l}: {exc}")
    print(f"RIG_B_SUMMARY success={success} total={len(args)} all_ok={ok_all}")


if __name__ == "__main__":
    main()
