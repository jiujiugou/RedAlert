"""Rig P0 vehicles: rigid per-part skinning with wheel/turret/gun/body bones.

Run inside Blender (asset .blend must be the unrigged generated original):
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_rig_vehicle.py -- a_ranger ...

Bones are created only for parts present on each vehicle:
  root, body, wheels, tracks, turret, gun(s), mg, bed, blade, grinder, searchlight.
All parts stay rigid (1.0 weight) which is appropriate for hard-surface vehicles.
"""
from __future__ import annotations

import math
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
VEHICLES = {
    "a_ranger", "a_apc", "a_light_tank", "a_medium_tank",
    "a_ore_truck", "s_heavy_tank", "s_ore_truck",
}


def _side_token(n):
    if re.search(r"(?:^|_)l(?:_|$)", n):
        return "L"
    if re.search(r"(?:^|_)r(?:_|$)", n):
        return "R"
    return None


def vehicle_bone_for_object(name, asset_id):
    n = name.lower()

    # wheels -------------------------------------------------------------
    if asset_id == "a_ranger" and n.startswith("wheel_"):
        for p, b in (("wheel_fl_", "wheel_FL"), ("wheel_fr_", "wheel_FR"),
                     ("wheel_rl_", "wheel_RL"), ("wheel_rr_", "wheel_RR")):
            if n.startswith(p):
                return b
    if asset_id == "a_apc" and n.startswith("wheel_"):
        m = re.match(r"wheel_(\d)([lr])_", n)
        if m:
            return f"wheel_{m.group(1)}{m.group(2).upper()}"
    if asset_id in ("a_light_tank", "a_medium_tank") and n.startswith("wheel_"):
        m = re.match(r"wheel_r([lr])(\d+)_", n)
        if m:
            return f"wheel_{m.group(1).upper()}{m.group(2)}"
        m = re.match(r"wheel_sprocket_([lr])_", n)
        if m:
            return f"sprocket_{m.group(1).upper()}"
        m = re.match(r"wheel_idler_([lr])_", n)
        if m:
            return f"idler_{m.group(1).upper()}"
    if asset_id == "s_heavy_tank" and n.startswith("wheel_"):
        if n.startswith("wheel_road_"):
            m = re.search(r"_([lr])_(\d+)", n)
            if m:
                return f"wheel_road_{m.group(1).upper()}_{m.group(2)}"
        if n.startswith("wheel_idler_"):
            s = _side_token(n)
            if s:
                return f"idler_{s}"
        if n.startswith("wheel_sprocket_"):
            s = _side_token(n)
            if s:
                return f"sprocket_{s}"
    if asset_id in ("a_ore_truck", "s_ore_truck") and n.startswith("wheel_"):
        m = re.match(r"wheel_(front|rear0|rear1)_([lr])_", n)
        if m:
            return f"wheel_{m.group(1)}_{m.group(2).upper()}"

    # tracks -------------------------------------------------------------
    if n.startswith("track_l_"):
        return "track_L"
    if n.startswith("track_r_"):
        return "track_R"

    # turrets / guns -----------------------------------------------------
    if asset_id == "a_ranger" and n.startswith("turret_"):
        return "turret" if n == "turret_mg_pintle" else "gun"
    if asset_id == "a_apc" and n.startswith("turret_"):
        if n == "turret_ring":
            return "body"
        if n.startswith("turret_mg_"):
            return "gun"
        return "turret"
    if asset_id in ("a_light_tank", "a_medium_tank") and n.startswith("turret_"):
        if n == "turret_ring":
            return "body"
        if n.startswith("turret_gun_"):
            return "gun"
        return "turret"
    if asset_id == "s_heavy_tank" and n.startswith("turret_"):
        if n == "turret_ring":
            return "body"
        if n.startswith("turret_gun_"):
            s = _side_token(n)
            if s:
                return f"gun_{s}"
        if n.startswith("turret_mg_"):
            return "mg"
        return "turret"

    # ore truck bed / blade / grinder / searchlight ----------------------
    if asset_id in ("a_ore_truck", "s_ore_truck"):
        if n.startswith("body_bed_") or n.startswith("body_ore_"):
            return "bed"
    if asset_id == "a_ore_truck":
        if n.startswith(("body_blade_", "body_push_", "body_hydraulic_")):
            return "blade"
    if asset_id == "s_ore_truck":
        if n.startswith(("body_grinder_drum", "body_grinder_axle", "body_grinder_paddle_", "body_grinder_tooth_")):
            return "grinder"
        if n in ("body_searchlight", "body_searchlight_lens"):
            return "searchlight"

    return "body"


def _obj_center(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return sum(pts, Vector()) / len(pts)


def _group_center(objs):
    if not objs:
        return Vector((0, 0, 0))
    return sum((_obj_center(o) for o in objs), Vector()) / len(objs)


def _group_bounds(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for ob in objs:
        for c in ob.bound_box:
            p = ob.matrix_world @ Vector(c)
            mins.x = min(mins.x, p.x); mins.y = min(mins.y, p.y); mins.z = min(mins.z, p.z)
            maxs.x = max(maxs.x, p.x); maxs.y = max(maxs.y, p.y); maxs.z = max(maxs.z, p.z)
    return mins, maxs


def _named_center(objs, names):
    by_name = {o.name.lower(): o for o in objs}
    for nm in names:
        ob = by_name.get(nm.lower())
        if ob:
            return _obj_center(ob)
    return None


def _make_vehicle_armature(asset_id, mesh_objs, mapping):
    scene = bpy.context.scene
    arm_data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", arm_data)
    scene.collection.objects.link(arm)
    pc.activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    groups = {}
    for ob in mesh_objs:
        groups.setdefault(mapping[ob.name], []).append(ob)

    all_mins, all_maxs = _group_bounds(mesh_objs)
    center_all = (all_mins + all_maxs) * 0.5

    def add(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if (b.tail - b.head).length < 0.05:
            b.tail = b.head + Vector((0, 0, 0.12))
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        return b

    add("root", (0, 0, 0), (0, 0, 0.25))
    add("body", center_all, center_all + Vector((0, 0, 0.55)), "root")

    order = (["turret"] if "turret" in groups else []) + [
        b for b in groups if b not in ("body", "root", "turret")
    ]
    for bone in order:
        objs = groups[bone]
        c = _group_center(objs)
        parent = "body"

        if bone.startswith(("wheel_", "sprocket_", "idler_")):
            add(bone, c + Vector((0, -0.10, 0)), c + Vector((0, 0.10, 0)), "body")
        elif bone in ("track_L", "track_R"):
            add(bone, c + Vector((-0.30, 0, 0)), c + Vector((0.30, 0, 0)), "body")
        elif bone == "turret":
            add(bone, c, c + Vector((0, 0, 0.36)), "body")
        elif bone in ("gun", "gun_L", "gun_R", "mg"):
            if bone == "mg":
                pivot = _named_center(objs, ["turret_mg_body", "turret_mg_post", "turret_mg_receiver", "turret_mg_yoke"])
                tail_len = 0.45
            elif bone == "gun_L":
                pivot = _named_center(objs, ["turret_gun_sleeve_L", "turret_gun_collar_L", "turret_mantlet"])
                tail_len = 0.9
            elif bone == "gun_R":
                pivot = _named_center(objs, ["turret_gun_sleeve_R", "turret_gun_collar_R", "turret_mantlet"])
                tail_len = 0.9
            else:
                pivot = _named_center(objs, [
                    "turret_mg_yoke", "turret_mg_receiver", "turret_mantlet", "turret_gun_sleeve",
                ])
                tail_len = 0.8
            pivot = pivot or c
            add(bone, pivot, pivot + Vector((tail_len, 0, 0)), "turret")
        elif bone == "bed":
            mins, maxs = _group_bounds(objs)
            pivot = Vector((mins.x, (mins.y + maxs.y) * 0.5, (mins.z + maxs.z) * 0.5))
            add(bone, pivot, pivot + Vector((0, 0.35, 0)), "body")
        elif bone == "blade":
            add(bone, c + Vector((0, -0.16, 0)), c + Vector((0, 0.16, 0)), "body")
        elif bone == "grinder":
            add(bone, c + Vector((0, -0.14, 0)), c + Vector((0, 0.14, 0)), "body")
        elif bone == "searchlight":
            add(bone, c + Vector((-0.15, 0, 0)), c + Vector((0.15, 0, 0)), "body")
        else:
            add(bone, c, c + Vector((0, 0, 0.25)), "body")

    bpy.ops.object.mode_set(mode="OBJECT")
    arm.show_in_front = True
    arm_data.display_type = "OCTAHEDRAL"
    return arm


def _pose_and_render(asset_id, root):
    scene = bpy.context.scene
    arm = bpy.data.objects.get("Armature")
    if not arm:
        return
    # turret yaw
    pb = arm.pose.bones.get("turret")
    if pb:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, math.radians(24), 0)
    # gun pitch (bone points along +X, local X is the pitch axis)
    for name, ang in (("gun", -12), ("gun_L", -10), ("gun_R", -10), ("mg", -12)):
        pb = arm.pose.bones.get(name)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(ang), 0, 0)
    # wheel spin around axle (local Y)
    for pb in arm.pose.bones:
        if pb.name.startswith(("wheel_", "sprocket_", "idler_")):
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0, math.radians(35), 0)
    # bed dump, blade lift, grinder spin
    for name, ang in (("bed", 16), ("blade", -10), ("grinder", 45)):
        pb = arm.pose.bones.get(name)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0, math.radians(ang), 0)

    mins, maxs = pc._mesh_bounds()
    cam, center, dims, max_dim = pc._setup_preview(scene, mins, maxs)
    cam.data.ortho_scale = max(cam.data.ortho_scale * 1.12, 3.5)
    pc._configure_render(scene)
    path = os.path.join(root, asset_id, "rig_pose.png")
    pc._render(scene, path, 800, 600)


def rig_vehicle(asset_id, root=None):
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

    mapping = {ob.name: vehicle_bone_for_object(ob.name, asset_id) for ob in mesh_objs}
    arm = _make_vehicle_armature(asset_id, mesh_objs, mapping)

    for ob in mesh_objs:
        bone = mapping[ob.name]
        vg = ob.vertex_groups.new(name=bone)
        vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")

    bpy.ops.object.select_all(action="DESELECT")
    for ob in mesh_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = asset_id + "_body"
    body.data.name = asset_id + "_mesh"
    body.parent = arm
    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)

    _pose_and_render(asset_id, root)
    bone_counts = {}
    for b in mapping.values():
        bone_counts[b] = bone_counts.get(b, 0) + 1
    print(f"VEH_DONE {asset_id} bones={len(arm.data.bones)} verts={len(body.data.vertices)} groups={len(body.vertex_groups)} map={bone_counts}")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        print("Usage: blender --background --python p0_rig_vehicle.py -- <asset_id> ...")
        return
    for aid in args:
        rig_vehicle(aid)


if __name__ == "__main__":
    main()
