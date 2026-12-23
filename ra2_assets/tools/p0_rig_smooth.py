"""Smooth-skin P0 infantry assets: body uses automatic weights, gear stays rigid.

Run inside Blender (asset .blend must be the unrigged generated original):
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_rig_smooth.py -- a_rifleman ...

Workflow:
  - body parts (torso/limbs/joints) are joined and bone-heat auto-weighted;
  - head, helmet, hands, boots, weapons, belts, packs, pouches stay rigid (1.0);
  - both are joined into one skinned mesh and exported as .blend/.glb;
  - rig_pose.png is rendered as a smoke test.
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

ROOT = rc.ROOT


def is_body_part(name):
    n = name.lower()
    if n in {"pelvis", "chest", "torso_lower", "torso_low", "torso_chest", "neck"}:
        return True
    if re.fullmatch(r"(shoulder|upperarm|elbow|forearm|thigh|knee|shin)_[lr]", n):
        return True
    if re.fullmatch(r"[lr]_(thigh|knee|shin)", n):
        return True
    if re.fullmatch(r"arm_[lr]_(shoulder|upper|elbow|fore)", n):
        return True
    if n in {"coat_skirt", "coat_hem", "coat_pocket"}:
        return True
    return False


def _nearest_bone(point, arm):
    best = None
    best_d = 1e18
    for b in arm.data.bones:
        a = b.head_local
        c = b.tail_local
        ab = c - a
        denom = ab.length_squared
        t = 0.0 if denom == 0 else max(0.0, min(1.0, (point - a).dot(ab) / denom))
        d = (point - (a + ab * t)).length_squared
        if d < best_d:
            best_d = d
            best = b.name
    return best


def _fill_zero_weights(body, arm):
    filled = 0
    for v in body.data.vertices:
        if v.groups:
            continue
        bone = _nearest_bone(body.matrix_world @ v.co, arm)
        vg = body.vertex_groups.get(bone) or body.vertex_groups.new(name=bone)
        vg.add([v.index], 1.0, "REPLACE")
        filled += 1
    return filled


def _remove_empty_groups(body):
    removed = []
    for vg in list(body.vertex_groups):
        idx = vg.index
        used = any(any(g.group == idx and g.weight > 1e-5 for g in v.groups) for v in body.data.vertices)
        if not used:
            removed.append(vg.name)
            body.vertex_groups.remove(vg)
    return removed


def rig_asset_smooth(asset_id, root=None):
    root = root or ROOT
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

    pts = rc._joint_points(mesh_objs)
    arm = rc._make_armature(pts)

    body_objs = [o for o in mesh_objs if is_body_part(o.name)]
    gear_objs = [o for o in mesh_objs if not is_body_part(o.name)]
    if not body_objs:
        raise RuntimeError(f"{asset_id}: no body objects")

    # rigid single-bone groups for all gear/props
    for ob in gear_objs:
        bone = rc.bone_for_object(ob.name, asset_id)
        vg = ob.vertex_groups.new(name=bone)
        vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")

    # join deformable body pieces and auto-weight them
    bpy.ops.object.select_all(action="DESELECT")
    for ob in body_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = body_objs[0]
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = asset_id + "_body"
    body.data.name = asset_id + "_mesh"

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    # clean/normalize auto weights, fill any stray zero-weight body vertices
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    filled = _fill_zero_weights(body, arm)

    # merge rigid gear into the smooth body mesh (vertex groups merge by name)
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    for ob in gear_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.name = asset_id + "_body"
    body.data.name = asset_id + "_mesh"
    body.parent = arm
    mod = next((m for m in body.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True
    removed = _remove_empty_groups(body)

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)

    rc._pose_and_render(asset_id, root=root, strong=True)
    print(
        f"SMOOTH_DONE {asset_id} bones={len(arm.data.bones)} body_objs={len(body_objs)} "
        f"gear_objs={len(gear_objs)} filled={filled} removed_groups={removed} "
        f"verts={len(body.data.vertices)} groups={len(body.vertex_groups)}"
    )
    return arm, body


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        print("Usage: blender --background --python p0_rig_smooth.py -- <asset_id> ...")
        return
    for aid in args:
        rig_asset_smooth(aid)


if __name__ == "__main__":
    main()
