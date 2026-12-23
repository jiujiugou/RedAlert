"""Smooth-skin P2 infantry assets (pentgen, slav, ssrv, vladimir).

Run inside Blender:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p2_rig_smooth.py -- pentgen slav ssrv vladimir

Reuses p0_rig_smooth.rig_asset_smooth with P2 naming adaptations kept local to
this script (p0 scripts are not modified).
"""
from __future__ import annotations

import os
import re
import sys

import bpy

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import p0_rig_common as rc
import p0_rig_smooth as rs

P2_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p2_3d"))
ASSETS = ("pentgen", "slav", "ssrv", "vladimir")


def _base(name):
    return re.sub(r"\.\d+$", "", name.lower())


def is_body_part_p2(name):
    n = _base(name)
    if n in {
        "pelvis", "chest", "torso_lower", "torso_low", "torso_chest", "neck",
        "coat_skirt", "coat_hem", "coat_pocket", "tunic_hem",
        "pec", "rib", "abs", "sternum",
    }:
        return True
    if re.fullmatch(r"(shoulder|upperarm|elbow|forearm|thigh|knee|shin)_[lr]", n):
        return True
    if re.fullmatch(r"[lr]_(thigh|knee|shin)", n):
        return True
    if re.fullmatch(r"arm_[lr]_(shoulder|upper|elbow|fore)", n):
        return True
    return False


def bone_for_object_p2(name, asset_id=None):
    n = _base(name)
    side = rc._side(n)

    if n.startswith("shovel") or n.startswith("pistol"):
        return "hand.R"
    if n.startswith("wrist_shackle"):
        return f"forearm.{side}" if side else "forearm.R"
    if n.startswith("boot_shaft") and side:
        return f"shin.{side}"
    if n.startswith("holster") or n.startswith("loincloth") or n.startswith("rag_hip"):
        return "pelvis"
    if n.startswith("beard") or n.startswith("sideburn") or n.startswith("sunglasses") \
            or n.startswith("glasses") or n == "lens":
        return "head"
    return _orig_bone_for_object(name, asset_id)


_orig_bone_for_object = rc.bone_for_object
rs.is_body_part = is_body_part_p2
rc.bone_for_object = bone_for_object_p2


def rig_asset_p2(asset_id, root=None):
    root = root or P2_ROOT
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    arm, body = rs.rig_asset_smooth(asset_id, root=root)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)
    return arm, body


def verify_asset(asset_id, root=None):
    root = root or P2_ROOT
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    glb_path = os.path.join(root, asset_id, asset_id + ".glb")
    png_path = os.path.join(root, asset_id, "rig_pose.png")
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    arm = bpy.data.objects.get("Armature")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    verts = sum(len(o.data.vertices) for o in meshes)
    empty = 0
    min_total = 1e9
    for ob in meshes:
        valid_groups = {vg.index for vg in ob.vertex_groups if vg.name in arm.data.bones} if arm else set()
        for v in ob.data.vertices:
            total = sum(g.weight for g in v.groups if g.group in valid_groups and g.weight > 1e-6)
            min_total = min(min_total, total)
            if total <= 1e-6:
                empty += 1
    skinned = bool(arm) and len(meshes) == 1 and any(
        m.type == "ARMATURE" and m.object == arm for m in meshes[0].modifiers
    ) and meshes[0].parent == arm
    glb_size = os.path.getsize(glb_path) if os.path.exists(glb_path) else 0
    png_ok = os.path.exists(png_path)
    ok = skinned and glb_size > 0 and png_ok and empty == 0
    print(
        f"VERIFY {asset_id} ok={ok} armature={bool(arm)} skinned={skinned} "
        f"bones={len(arm.data.bones) if arm else 0} meshes={len(meshes)} verts={verts} "
        f"empty_weights={empty} min_total={min_total:.3f} glb_bytes={glb_size} png={png_ok}"
    )
    return ok


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        print("Usage: blender --background --python p2_rig_smooth.py -- <asset_id> ...")
        return
    ok_all = True
    for aid in args:
        try:
            rig_asset_p2(aid)
            ok_all = verify_asset(aid) and ok_all
        except Exception as exc:
            ok_all = False
            print(f"P2_RIG_FAIL {aid}: {exc}")
    print("P2_RIG_ALL_OK" if ok_all else "P2_RIG_HAS_FAILURES")


if __name__ == "__main__":
    main()
