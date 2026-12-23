"""Rig P0 infantry .blend assets with a simple rigid humanoid armature.

Run inside Blender:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p0_rig_common.py -- a_rifleman s_rifleman

Or call rig_asset(asset_id) from a short script.

The rig uses rigid per-part weights (1.0) because the source models are
separate hard-surface pieces. One joined skinned mesh + armature is written
back to <asset_id>.blend and <asset_id>.glb; rig_pose.png is rendered as a
visual smoke test.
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

ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p0_3d"))

BONES = [
    "root", "pelvis", "spine", "chest", "neck", "head",
    "upperarm.L", "forearm.L", "hand.L",
    "upperarm.R", "forearm.R", "hand.R",
    "thigh.L", "shin.L", "foot.L",
    "thigh.R", "shin.R", "foot.R",
]


def _side(n):
    if re.search(r"(?:^|_)l(?:_|$)", n):
        return "L"
    if re.search(r"(?:^|_)r(?:_|$)", n):
        return "R"
    return None


def bone_for_object(name, asset_id=None):
    n = name.lower()
    side = _side(n)

    # asset-specific props whose body placement differs from the generic rules
    if asset_id == "a_engineer" and (n.startswith("hammer_") or n == "screwdriver"):
        return "pelvis"
    if asset_id == "a_medic" and n.startswith("satchel_"):
        return "pelvis"
    if n.startswith("wrench_"):
        return "hand.L"
    if asset_id in ("a_rocket", "s_rocket") and n.startswith("launcher_"):
        return "chest"

    # head / face / headgear ("head" as a token only: warhead, hammer_head, wrench_head are props)
    if any(k in n for k in (
        "helmet", "brow", "eye", "ear", "jaw", "nose", "mouth",
        "mustache", "chinstrap", "goggle", "hair", "face",
    )) or re.search(r"(?:^|_)head(?:_|$)", n) or n.startswith("cap_") or n == "cap":
        return "head"
    if n == "neck":
        return "neck"

    # legs / boots (before arms: boot_cuff_* contains "cuff")
    if side and any(k in n for k in ("thigh", "shin", "knee", "boot", "foot", "leg")):
        if "thigh" in n:
            return f"thigh.{side}"
        if "boot" in n or "foot" in n:
            return f"foot.{side}"
        return f"shin.{side}"

    # arms (before torso so armband/shoulder/elbow/cuff resolve correctly)
    if side and any(k in n for k in (
        "upperarm", "forearm", "hand", "thumb", "cuff", "elbow", "shoulder",
        "armband", "arm_l_", "arm_r_",
    )):
        if any(k in n for k in ("hand", "thumb", "arm_l_hand", "arm_r_hand")):
            return f"hand.{side}"
        if any(k in n for k in ("forearm", "cuff", "elbow", "arm_l_fore", "arm_r_fore")):
            return f"forearm.{side}"
        return f"upperarm.{side}"

    # belt / pelvis gear
    if any(k in n for k in (
        "pelvis", "belt", "buckle", "pouch", "canteen", "coat_skirt",
        "coat_hem", "coat_pocket", "satchel_buckle", "med_satchel",
        "ammo_pouch", "tool_pouch", "hip_",
    )):
        return "pelvis"

    # weapons and hand-held props
    if any(k in n for k in (
        "rifle_", "launcher_", "grenade_", "toolbox", "wrench", "hammer",
        "screwdriver", "medcase",
    )):
        return "hand.R"

    # torso / back / chest gear
    if any(k in n for k in (
        "torso_lower", "torso_low",
    )) and "chest" not in n:
        return "spine"
    if any(k in n for k in (
        "chest", "torso", "backpack", "pack", "bedroll", "bandolier",
        "satchel", "hivis", "placket", "button", "pocket", "board", "collar",
        "strap", "dynamite", "rocket_", "spare_rocket", "rocket_pack",
        "rocket_rack", "rocket_strap",
    )):
        return "chest"

    return "chest"


def _center(objs, candidates):
    for cand in candidates:
        for ob in objs:
            if ob.name.lower() == cand:
                pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
                return sum(pts, Vector()) / len(pts)
    for cand in candidates:
        for ob in objs:
            if cand in ob.name.lower():
                pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
                return sum(pts, Vector()) / len(pts)
    return None


def _fallback(side, part):
    y = 0.22 if side == "L" else -0.22
    if part == "shoulder":
        return Vector((0.0, y, 1.40))
    if part == "elbow":
        return Vector((0.0, y, 1.15))
    if part == "hand":
        return Vector((0.15, y, 1.0))
    if part == "hip":
        return Vector((0.0, 0.11 if side == "L" else -0.11, 0.92))
    if part == "knee":
        return Vector((0.0, 0.11 if side == "L" else -0.11, 0.52))
    if part == "foot":
        return Vector((0.0, 0.11 if side == "L" else -0.11, 0.10))
    return Vector((0, 0, 0))


def _joint_points(objs):
    pts = {}
    pts["pelvis"] = _center(objs, ["pelvis"]) or Vector((0, 0, 0.92))
    pts["spine"] = _center(objs, ["torso_lower", "torso_low"]) or Vector((0, 0, 1.05))
    pts["chest"] = _center(objs, ["chest", "torso_chest"]) or Vector((0, 0, 1.30))
    pts["neck"] = _center(objs, ["neck"]) or Vector((0, 0, 1.50))
    pts["head"] = _center(objs, ["head"]) or Vector((0, 0, 1.65))

    for side in ("L", "R"):
        low = side.lower()
        pts[f"shoulder.{side}"] = _center(objs, [f"upperarm_{low}", f"arm_{low}_upper", f"shoulder_{low}", f"arm_{low}_shoulder"]) or _fallback(side, "shoulder")
        pts[f"elbow.{side}"] = _center(objs, [f"elbow_{low}", f"arm_{low}_elbow"]) or _fallback(side, "elbow")
        pts[f"hand.{side}"] = _center(objs, [f"hand_{low}", f"arm_{low}_hand"]) or _fallback(side, "hand")
        pts[f"hip.{side}"] = _center(objs, [f"thigh_{low}", f"{low}_thigh"]) or _fallback(side, "hip")
        pts[f"knee.{side}"] = _center(objs, [f"knee_{low}", f"{low}_knee"]) or _fallback(side, "knee")
        pts[f"shin.{side}"] = _center(objs, [f"shin_{low}", f"{low}_shin"]) or _fallback(side, "knee")
        pts[f"foot.{side}"] = _center(objs, [
            f"boot_sole_{low}", f"{low}_boot_sole", f"boot_upper_{low}", f"{low}_boot_upper",
            f"boot_toe_{low}", f"{low}_boot_toe", f"boot_heel_{low}", f"{low}_boot_heel",
        ]) or _fallback(side, "foot")
    return pts


def _make_armature(pts):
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

    add("root", (0, 0, 0), (0, 0, 0.2))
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


def _pose_and_render(asset_id, root=None, strong=False):
    root = root or ROOT
    scene = bpy.context.scene
    arm = bpy.data.objects.get("Armature")
    if not arm:
        return
    angles = (
        (("upperarm.R", -45), ("forearm.R", -90), ("thigh.L", 38), ("shin.L", -65))
        if strong else
        (("upperarm.R", -38), ("forearm.R", -55), ("thigh.L", 22), ("shin.L", -25))
    )
    for name, ang in angles:
        pb = arm.pose.bones.get(name)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(ang), 0, 0)

    ground_mat = pc.make_material("GROUND")
    bpy.ops.mesh.primitive_plane_add(size=50.0, location=(0, 0, -0.02))
    ground = bpy.context.active_object
    ground.name = "GROUND"
    ground.data.materials.append(ground_mat)

    center = Vector((0.0, 0.0, 1.02))
    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"
    cam_data.clip_start = 0.05
    cam_data.clip_end = 1000.0
    direction = Vector((0.95, -1.15, 0.82)).normalized()
    cam.location = center + direction * 10.0
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.ortho_scale = 2.9

    sun_data = bpy.data.lights.new("Key", "SUN")
    sun_data.energy = 3.0
    sun = bpy.data.objects.new("Key", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50.0), 0.0, math.radians(-35.0))
    fill_data = bpy.data.lights.new("Fill", "SUN")
    fill_data.energy = 1.2
    fill = bpy.data.objects.new("Fill", fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(65.0), 0.0, math.radians(140.0))

    pc._configure_render(scene)
    path = os.path.join(root, asset_id, "rig_pose.png")
    pc._render(scene, path, 640, 640)


def render_pose(asset_id, root=None):
    root = root or ROOT
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    pc.MATS.clear()
    _pose_and_render(asset_id)


def rig_asset(asset_id, root=None):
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

    mapping = {}
    for ob in mesh_objs:
        mapping[ob.name] = bone_for_object(ob.name, asset_id)
    pts = _joint_points(mesh_objs)
    arm = _make_armature(pts)

    # rigid vertex groups (1.0) per source object, then join to one skinned mesh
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

    # clean save + export
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)

    # visual smoke test (not saved into the asset)
    _pose_and_render(asset_id)
    print(f"RIG_DONE {asset_id} bones={len(arm.data.bones)} verts={len(body.data.vertices)} groups={len(body.vertex_groups)}")
    return arm, body


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        print("Usage: blender --background --python p0_rig_common.py -- <asset_id> ...")
        return
    for aid in args:
        rig_asset(aid)


if __name__ == "__main__":
    main()
