"""Smooth-skin P3 animal assets with bbox-driven quadruped / biped armatures.

Run inside Blender:
  D:/Blender/blender.exe --background --python ra2_assets/tools/p3_rig_animals.py
  D:/Blender/blender.exe --background --python ra2_assets/tools/p3_rig_animals.py -- cow wwlf

Per asset (single low-poly voxel mesh in p3_3d/<id>/<id>.blend):
  - pick body plan: quadruped (root/spine/neck/head + 4 legs), biped humanoid
    (werewolf) or biped theropod (T-Rex);
  - joints are placed from the bounding box (forward +Y, up +Z) plus small
    per-asset silhouette fractions;
  - bind with Blender automatic weights (bone heat), fill zero-weight vertices
    with distance-based smooth weights, laplacian-smooth, prune to <=4
    influences and normalize;
  - overwrite .blend/.glb, drop .blend1, render rig_pose.png and re-open the
    saved file to verify armature/skin/weights.

Idempotent: an existing Armature / vertex groups are stripped before re-rig.
p0_common.py is imported read-only.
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

ROOT = os.path.abspath(os.path.join(TOOLS_DIR, "..", "p3_3d"))
ANIMALS = ("adog", "all", "caml", "cow", "dnoa", "dnob", "dog", "josh", "polarb", "wwlf", "yadog", "ydog")


def _quad(**kw):
    d = dict(
        kind="quad",
        pelvis_y=0.24, mid_y=0.45, chest_y=0.66,
        body_z=0.57, mid_z=0.59, chest_z=0.60,
        neck_y=0.74, neck_z=0.68, head_y=0.84, head_z=0.80,
        head_tip_y=0.97, head_tip_z=0.88,
        front_y=0.72, hind_y=0.26, hip_z=0.55, knee_z=0.29, ankle_z=0.10,
        leg_spread=0.30, foot_len=0.08, tail_drop=0.16,
    )
    d.update(kw)
    return d


def _biped(**kw):
    d = dict(
        kind="biped",
        pelvis_z=0.47, spine_z=0.58, chest_z=0.70, neck_z=0.76,
        head_z=0.82, head_tip_z=0.97,
        shoulder_x=0.14, shoulder_z=0.74,
        elbow_x=0.30, elbow_dy=0.14, elbow_z=0.60,
        wrist_x=0.24, wrist_dy=0.26, wrist_z=0.47,
        hand_x=0.22, hand_dy=0.32, hand_z=0.43,
        leg_x=0.16, leg1_y=0.36, leg2_y=0.64,
        hip_z=0.50, knee_z=0.27, ankle_z=0.075, foot_len=0.08, tail_drop=0.0,
    )
    d.update(kw)
    return d


def _theropod(**kw):
    d = dict(
        kind="theropod",
        pelvis_y=0.42, pelvis_z=0.40, mid_y=0.46, mid_z=0.47, chest_y=0.52, chest_z=0.55,
        neck_y=0.50, neck_z=0.74, head_y=0.54, head_z=0.86,
        head_tip_y=0.62, head_tip_z=0.95,
        hip_y=0.45, hip_z=0.42, knee_y=0.40, knee_z=0.25,
        ankle_y=0.36, ankle_z=0.08, foot_y=0.54, leg_x=0.22,
        arm_shoulder_x=0.28, arm_shoulder_y=0.56, arm_shoulder_z=0.53,
        arm_elbow_x=0.34, arm_elbow_y=0.64, arm_elbow_z=0.47,
        arm_hand_x=0.36, arm_hand_y=0.70, arm_hand_z=0.44,
        tail_y1=0.24, tail_z1=0.26, tail_y2=0.0, tail_z2=0.10,
    )
    d.update(kw)
    return d


SPECS = {
    "adog": _quad(body_z=0.55, mid_z=0.57, chest_z=0.58, hip_z=0.53, knee_z=0.28, ankle_z=0.09),
    "all": _quad(
        pelvis_y=0.26, mid_y=0.44, chest_y=0.62, body_z=0.48, mid_z=0.50, chest_z=0.52,
        neck_y=0.70, neck_z=0.56, head_y=0.80, head_z=0.66, head_tip_y=0.95, head_tip_z=0.74,
        front_y=0.66, hind_y=0.30, hip_z=0.46, knee_z=0.25, ankle_z=0.08,
        leg_spread=0.32, tail_drop=0.30,
    ),
    "caml": _quad(
        pelvis_y=0.30, mid_y=0.41, chest_y=0.52, body_z=0.58, mid_z=0.60, chest_z=0.62,
        neck_y=0.48, neck_z=0.64, head_y=0.42, head_z=0.84, head_tip_y=0.42, head_tip_z=0.97,
        front_y=0.70, hind_y=0.30, hip_z=0.55, knee_z=0.29, ankle_z=0.09,
    ),
    "cow": _quad(
        pelvis_y=0.22, mid_y=0.44, chest_y=0.66, body_z=0.50, mid_z=0.52, chest_z=0.54,
        neck_y=0.74, neck_z=0.56, head_y=0.84, head_z=0.72, head_tip_y=0.97, head_tip_z=0.82,
        front_y=0.80, hind_y=0.24, hip_z=0.48, knee_z=0.26, ankle_z=0.09, leg_spread=0.28,
    ),
    "dnoa": _theropod(),
    "dnob": _quad(
        pelvis_y=0.20, mid_y=0.35, chest_y=0.50, body_z=0.20, mid_z=0.21, chest_z=0.24,
        neck_y=0.47, neck_z=0.30, head_y=0.48, head_z=0.80, head_tip_y=0.56, head_tip_z=0.94,
        front_y=0.72, hind_y=0.24, hip_z=0.20, knee_z=0.11, ankle_z=0.045,
        leg_spread=0.30, foot_len=0.06, tail_drop=0.13,
    ),
    "dog": _quad(hip_z=0.52, knee_z=0.28, ankle_z=0.09, leg_spread=0.24),
    "josh": _quad(
        pelvis_y=0.28, mid_y=0.42, chest_y=0.56, body_z=0.52, mid_z=0.54, chest_z=0.56,
        neck_y=0.56, neck_z=0.64, head_y=0.54, head_z=0.80, head_tip_y=0.55, head_tip_z=0.94,
        front_y=0.68, hind_y=0.28, hip_z=0.50, knee_z=0.27, ankle_z=0.09, tail_drop=0.22,
    ),
    "polarb": _quad(
        body_z=0.55, mid_z=0.57, chest_z=0.59, hip_z=0.53, knee_z=0.28, ankle_z=0.09,
        neck_y=0.70, neck_z=0.70, head_y=0.80, head_z=0.84, head_tip_y=0.96, head_tip_z=0.92,
    ),
    "wwlf": _biped(),
    "yadog": _quad(hip_z=0.52, knee_z=0.28, ankle_z=0.09, leg_spread=0.24),
    "ydog": _quad(hip_z=0.52, knee_z=0.28, ankle_z=0.09, leg_spread=0.24),
}

POSES = {
    "quad": [
        ("neck", 16, 0, 0), ("head", -12, 0, 0),
        ("thigh_front.L", -28, 0, 0), ("shin_front.L", 36, 0, 0), ("foot_front.L", -14, 0, 0),
        ("thigh_hind.R", 22, 0, 0), ("shin_hind.R", -26, 0, 0),
        ("tail.01", 18, 0, 0), ("tail.02", 14, 0, 0),
    ],
    "biped": [
        ("spine", 6, 0, 0), ("head", 12, 0, 0),
        ("upperarm.R", -32, 0, 0), ("forearm.R", -38, 0, 0), ("upperarm.L", 22, 0, 0),
        ("thigh.L", -26, 0, 0), ("shin.L", 34, 0, 0), ("thigh.R", 14, 0, 0),
    ],
    "theropod": [
        ("neck", 18, 0, 0), ("head", -14, 0, 0),
        ("thigh.L", -28, 0, 0), ("shin.L", 38, 0, 0), ("foot.L", -18, 0, 0),
        ("tail.01", 16, 0, 0), ("tail.02", 14, 0, 0),
        ("upperarm.R", -30, 0, 0), ("forearm.R", -32, 0, 0),
    ],
}


# --------------------------------------------------------------------------- skeleton

def _quad_bones(bb, s):
    xc, y0, L, H, Wx = bb
    Y = lambda f: y0 + f * L
    Z = lambda f: f * H
    X = lambda side, spread: xc + (spread * Wx if side == "R" else -spread * Wx)
    bones = []
    add = bones.append
    add(("root", (xc, Y(0.5), 0.0), (xc, Y(0.5), Z(0.12)), None, False))
    p0 = (xc, Y(s["pelvis_y"]), Z(s["body_z"]))
    pm = (xc, Y(s["mid_y"]), Z(s["mid_z"]))
    pc_ = (xc, Y(s["chest_y"]), Z(s["chest_z"]))
    add(("spine.01", p0, pm, "root", True))
    add(("spine.02", pm, pc_, "spine.01", True))
    nb = (xc, Y(s["neck_y"]), Z(s["neck_z"]))
    hb = (xc, Y(s["head_y"]), Z(s["head_z"]))
    add(("neck", nb, hb, "spine.02", True))
    add(("head", hb, (xc, Y(s["head_tip_y"]), Z(s["head_tip_z"])), "neck", True))
    if s["tail_drop"] > 0:
        t1 = (xc, Y(s["pelvis_y"] * 0.45), Z(max(0.06, s["body_z"] - s["tail_drop"] * 0.5)))
        t2 = (xc, Y(0.0), Z(max(0.04, s["body_z"] - s["tail_drop"])))
        add(("tail.01", p0, t1, "spine.01", True))
        add(("tail.02", t1, t2, "tail.01", True))
    for pair, yf, parent in (("front", s["front_y"], "spine.02"), ("hind", s["hind_y"], "spine.01")):
        for side in ("L", "R"):
            x = X(side, s["leg_spread"])
            hip = (x, Y(yf), Z(s["hip_z"]))
            knee = (x, Y(yf - 0.02), Z(s["knee_z"]))
            ankle = (x, Y(yf - 0.03), Z(s["ankle_z"]))
            toe = (x, Y(min(0.99, yf - 0.03 + s["foot_len"])), Z(0.012))
            add((f"thigh_{pair}.{side}", hip, knee, parent, True))
            add((f"shin_{pair}.{side}", knee, ankle, f"thigh_{pair}.{side}", True))
            add((f"foot_{pair}.{side}", ankle, toe, f"shin_{pair}.{side}", True))
    return bones


def _biped_bones(bb, s):
    xc, y0, L, H, Wx = bb
    Y = lambda f: y0 + f * L
    Z = lambda f: f * H
    X = lambda side, spread: xc + (spread * Wx if side == "R" else -spread * Wx)
    bones = []
    add = bones.append
    add(("root", (xc, Y(0.5), 0.0), (xc, Y(0.5), Z(0.12)), None, False))
    p0 = (xc, Y(0.5), Z(s["pelvis_z"]))
    p1 = (xc, Y(0.5), Z(s["spine_z"]))
    p2 = (xc, Y(0.5), Z(s["chest_z"]))
    p3 = (xc, Y(0.5), Z(s["neck_z"]))
    p4 = (xc, Y(0.5), Z(s["head_z"]))
    p5 = (xc, Y(0.5), Z(s["head_tip_z"]))
    add(("pelvis", p0, p1, "root", True))
    add(("spine", p1, p2, "pelvis", True))
    add(("chest", p2, p3, "spine", True))
    add(("neck", p3, p4, "chest", True))
    add(("head", p4, p5, "neck", True))
    if s["tail_drop"] > 0:
        t1 = (xc, Y(0.40), Z(max(0.06, s["pelvis_z"] - s["tail_drop"] * 0.5)))
        t2 = (xc, Y(0.26), Z(max(0.04, s["pelvis_z"] - s["tail_drop"])))
        add(("tail.01", p0, t1, "pelvis", True))
        add(("tail.02", t1, t2, "tail.01", True))
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        sh = (X(side, s["shoulder_x"]), Y(0.52), Z(s["shoulder_z"]))
        el = (X(side, s["elbow_x"]), Y(0.50 + s["elbow_dy"] * sgn), Z(s["elbow_z"]))
        wr = (X(side, s["wrist_x"]), Y(0.50 + s["wrist_dy"] * sgn), Z(s["wrist_z"]))
        hd = (X(side, s["hand_x"]), Y(0.50 + s["hand_dy"] * sgn), Z(s["hand_z"] - 0.05))
        add((f"upperarm.{side}", sh, el, "chest", True))
        add((f"forearm.{side}", el, wr, f"upperarm.{side}", True))
        add((f"hand.{side}", wr, hd, f"forearm.{side}", True))
    for side, sgn, yf in (("L", -1.0, s["leg1_y"]), ("R", 1.0, s["leg2_y"])):
        x = X(side, s["leg_x"])
        hip = (x, Y(yf), Z(s["hip_z"]))
        knee = (x, Y(yf - 0.01 * sgn), Z(s["knee_z"]))
        ankle = (x, Y(yf - 0.01 * sgn), Z(s["ankle_z"]))
        toe = (x, Y(yf - 0.01 * sgn + s["foot_len"]), Z(0.012))
        add((f"thigh.{side}", hip, knee, "pelvis", True))
        add((f"shin.{side}", knee, ankle, f"thigh.{side}", True))
        add((f"foot.{side}", ankle, toe, f"shin.{side}", True))
    return bones


def _theropod_bones(bb, s):
    xc, y0, L, H, Wx = bb
    Y = lambda f: y0 + f * L
    Z = lambda f: f * H
    X = lambda side, spread: xc + (spread * Wx if side == "R" else -spread * Wx)
    bones = []
    add = bones.append
    add(("root", (xc, Y(0.5), 0.0), (xc, Y(0.5), Z(0.12)), None, False))
    p0 = (xc, Y(s["pelvis_y"]), Z(s["pelvis_z"]))
    pm = (xc, Y(s["mid_y"]), Z(s["mid_z"]))
    pc_ = (xc, Y(s["chest_y"]), Z(s["chest_z"]))
    add(("spine.01", p0, pm, "root", True))
    add(("spine.02", pm, pc_, "spine.01", True))
    nb = (xc, Y(s["neck_y"]), Z(s["neck_z"]))
    hb = (xc, Y(s["head_y"]), Z(s["head_z"]))
    add(("neck", nb, hb, "spine.02", True))
    add(("head", hb, (xc, Y(s["head_tip_y"]), Z(s["head_tip_z"])), "neck", True))
    t1 = (xc, Y(s["tail_y1"]), Z(s["tail_z1"]))
    t2 = (xc, Y(s["tail_y2"]), Z(s["tail_z2"]))
    add(("tail.01", p0, t1, "spine.01", True))
    add(("tail.02", t1, t2, "tail.01", True))
    for side in ("L", "R"):
        x = X(side, s["leg_x"])
        hip = (x, Y(s["hip_y"]), Z(s["hip_z"]))
        knee = (x, Y(s["knee_y"]), Z(s["knee_z"]))
        ankle = (x, Y(s["ankle_y"]), Z(s["ankle_z"]))
        toe = (x, Y(s["foot_y"]), Z(0.012))
        add((f"thigh.{side}", hip, knee, "spine.01", True))
        add((f"shin.{side}", knee, ankle, f"thigh.{side}", True))
        add((f"foot.{side}", ankle, toe, f"shin.{side}", True))
        sh = (X(side, s["arm_shoulder_x"]), Y(s["arm_shoulder_y"]), Z(s["arm_shoulder_z"]))
        el = (X(side, s["arm_elbow_x"]), Y(s["arm_elbow_y"]), Z(s["arm_elbow_z"]))
        hd = (X(side, s["arm_hand_x"]), Y(s["arm_hand_y"]), Z(s["arm_hand_z"]))
        add((f"upperarm.{side}", sh, el, "spine.02", True))
        add((f"forearm.{side}", el, hd, f"upperarm.{side}", True))
    return bones


BUILDERS = {"quad": _quad_bones, "biped": _biped_bones, "theropod": _theropod_bones}


def _make_armature(bones):
    arm_data = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    pc.activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    for name, head, tail, parent, deform in bones:
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if (b.tail - b.head).length < 0.03:
            b.tail = b.head + Vector((0.0, 0.0, 0.06))
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        b.use_deform = deform
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.show_in_front = True
    arm_data.display_type = "OCTAHEDRAL"
    return arm


# --------------------------------------------------------------------------- weights

def _dist_point_seg(p, a, b):
    ab = b - a
    d2 = ab.length_squared
    if d2 < 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / d2))
    return (p - (a + ab * t)).length


def _bone_segs(arm):
    return [(b.name, b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones if b.use_deform]


def _smooth_fallback(p, segs, k=3, power=3.0):
    ds = sorted((_dist_point_seg(p, a, b), n) for n, a, b in segs)[:k]
    eps = 1e-4
    ws = [(1.0 / ((d + eps) ** power), n) for d, n in ds]
    top = ws[0][0]
    ws = [(w, n) for w, n in ws if w >= top * 0.03]
    tot = sum(w for w, _ in ws)
    return {n: w / tot for w, n in ws}


def _prune_norm(w, limit=4, floor=0.01):
    items = sorted(((n, v) for n, v in w.items() if v > 1e-7), key=lambda kv: kv[1], reverse=True)[:limit]
    if not items:
        return {}
    top = items[0][1]
    items = [(n, v) for n, v in items if v >= top * floor]
    tot = sum(v for _, v in items)
    return {n: v / tot for n, v in items}


def _read_weights(body, deform_names):
    idx2name = {vg.index: vg.name for vg in body.vertex_groups}
    out = []
    for v in body.data.vertices:
        w = {}
        for g in v.groups:
            n = idx2name.get(g.group)
            if n in deform_names and g.weight > 1e-5:
                w[n] = w.get(n, 0.0) + g.weight
        out.append(w)
    return out


def _laplacian(weights, neighbors, alpha=0.4, iters=2):
    for _ in range(iters):
        new = []
        for vi, w in enumerate(weights):
            nb = neighbors[vi]
            if not nb:
                new.append(w)
                continue
            acc = {}
            for u in nb:
                for k, val in weights[u].items():
                    acc[k] = acc.get(k, 0.0) + val
            inv = 1.0 / len(nb)
            out = {}
            for k in set(w) | set(acc):
                out[k] = (1.0 - alpha) * w.get(k, 0.0) + alpha * acc.get(k, 0.0) * inv
            new.append(out)
        weights = new
    return weights


def _write_weights(body, weights, deform_order):
    for vg in list(body.vertex_groups):
        body.vertex_groups.remove(vg)
    used = [n for n in deform_order if any(n in w for w in weights)]
    groups = {}
    for n in used:
        groups[n] = body.vertex_groups.new(name=n)
    for vi, w in enumerate(weights):
        for n, val in w.items():
            groups[n].add([vi], val, "REPLACE")
    return used


def _bind_smooth_weights(asset_id, body, arm):
    deform_order = [b.name for b in arm.data.bones if b.use_deform]
    deform_names = set(deform_order)
    segs = _bone_segs(arm)

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    auto_exc = ""
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except Exception as exc:  # noqa: BLE001
        auto_exc = str(exc)
        print(f"AUTO_WEIGHT_EXC {asset_id}: {exc}")
        body.parent = arm
        if not any(m.type == "ARMATURE" for m in body.modifiers):
            mod = body.modifiers.new("Armature", "ARMATURE")
            mod.object = arm
    mod = next((m for m in body.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_vertex_groups = True
    body.parent = arm

    weights = _read_weights(body, deform_names)
    n = len(weights)
    zero_before = sum(1 for w in weights if not w)
    # 1) zero-weight vertices -> distance-based smooth fallback (3 nearest bones)
    points = [body.matrix_world @ v.co for v in body.data.vertices]
    for vi in range(n):
        if not weights[vi]:
            weights[vi] = _smooth_fallback(points[vi], segs)
    # 2) laplacian smoothing along mesh edges
    neighbors = [[] for _ in range(n)]
    for e in body.data.edges:
        a, b = e.vertices
        neighbors[a].append(b)
        neighbors[b].append(a)
    weights = _laplacian(weights, neighbors, alpha=0.4, iters=2)
    weights = [_prune_norm(w) for w in weights]
    blended = sum(1 for w in weights if len(w) >= 2)
    mixed = False
    # 3) if the heat solution ended up mostly rigid (e.g. disconnected voxel boxes),
    #    blend in distance-smooth weights so the skin still deforms smoothly
    if blended < 0.25 * n:
        mixed = True
        for vi in range(n):
            sw = _smooth_fallback(points[vi], segs, k=3, power=2.5)
            cur = weights[vi]
            cur = {k: 0.6 * cur.get(k, 0.0) + 0.4 * sw.get(k, 0.0) for k in set(cur) | set(sw)}
            weights[vi] = _prune_norm({k: v for k, v in cur.items() if v > 1e-5})
    used = _write_weights(body, weights, deform_order)
    stats = {}
    for w in weights:
        stats.setdefault("blended", 0)
    linked = sum(1 for w in weights if len(w) >= 2 and min(w.values()) >= 0.05)
    top = 0
    for w in weights:
        top = max(top, len(w))
    return dict(auto_exc=auto_exc, zero_before=zero_before, filled=zero_before, mixed=mixed,
                blended=sum(1 for w in weights if len(w) >= 2), linked=linked,
                max_inf=top, groups=len(used), verts=n)


# --------------------------------------------------------------------------- rig pipeline

def _clean_scene():
    for ob in list(bpy.context.scene.objects):
        if ob.type == "ARMATURE":
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    for ad in list(bpy.data.armatures):
        if ad.users == 0:
            bpy.data.armatures.remove(ad)


def _get_body(asset_id):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"{asset_id}: no mesh objects")
    for ob in meshes:
        if ob.parent is not None:
            mw = ob.matrix_world.copy()
            ob.parent = None
            ob.matrix_world = mw
        for m in list(ob.modifiers):
            if m.type == "ARMATURE":
                ob.modifiers.remove(m)
        for vg in list(ob.vertex_groups):
            ob.vertex_groups.remove(vg)
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in meshes:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active if len(meshes) > 1 else meshes[0]
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    body.name = asset_id + "_body"
    body.data.name = asset_id + "_mesh"
    return body


def _bbox(body):
    pts = [body.matrix_world @ v.co for v in body.data.vertices]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    xmin, xmax = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    zmin, zmax = min(zs), max(zs)
    xc = 0.5 * (xmin + xmax)
    L = max(y1 - y0, 1e-4)
    H = max(zmax - zmin, 1e-4)
    Wx = max(xmax - xmin, 1e-4)
    return xc, y0, L, H, Wx, zmin


def rig_asset(asset_id, root=None):
    root = root or ROOT
    asset_id = asset_id.lower()
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    glb_path = os.path.join(root, asset_id, asset_id + ".glb")
    if not os.path.isfile(blend_path):
        raise RuntimeError(f"{asset_id}: missing {blend_path}")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    pc.MATS.clear()
    _clean_scene()
    body = _get_body(asset_id)
    bb = _bbox(body)
    spec = SPECS[asset_id]
    bones = BUILDERS[spec["kind"]](bb[:5], spec)
    arm = _make_armature(bones)
    stats = _bind_smooth_weights(asset_id, body, arm)

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    backup = blend_path + "1"
    if os.path.exists(backup):
        os.remove(backup)
    print(
        f"P3_RIG_DONE {asset_id} type={spec['kind']} bones={len(arm.data.bones)} "
        f"verts={stats['verts']} groups={stats['groups']} auto_zero={stats['zero_before']} "
        f"filled={stats['filled']} blended={stats['blended']} linked={stats['linked']} "
        f"mixed={stats['mixed']} max_inf={stats['max_inf']}"
        + (f" auto_exc={stats['auto_exc']!r}" if stats["auto_exc"] else "")
    )
    ok = verify_asset(asset_id, root=root)
    if ok:
        pose_and_render(asset_id, root=root)
    return ok


def verify_asset(asset_id, root=None):
    root = root or ROOT
    asset_id = asset_id.lower()
    blend_path = os.path.join(root, asset_id, asset_id + ".blend")
    glb_path = os.path.join(root, asset_id, asset_id + ".glb")
    png_path = os.path.join(root, asset_id, "rig_pose.png")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    pc.MATS.clear()
    arm = bpy.data.objects.get("Armature")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    verts = sum(len(o.data.vertices) for o in meshes)
    deform = {b.name for b in arm.data.bones if b.use_deform} if arm else set()
    empty = 0
    over4 = 0
    blended = 0
    min_total = 1e9
    max_total = 0.0
    max_inf = 0
    for ob in meshes:
        idx2name = {vg.index: vg.name for vg in ob.vertex_groups}
        for v in ob.data.vertices:
            ws = [g.weight for g in v.groups if idx2name.get(g.group) in deform and g.weight > 1e-6]
            total = sum(ws)
            min_total = min(min_total, total)
            max_total = max(max_total, total)
            if total <= 1e-6:
                empty += 1
            if len(ws) > 4:
                over4 += 1
            max_inf = max(max_inf, len(ws))
            if len(ws) >= 2 and min(ws) >= 0.02:
                blended += 1
    bones_n = len(arm.data.bones) if arm else 0
    skinned = bool(arm) and len(meshes) == 1 and any(
        m.type == "ARMATURE" and m.object == arm for m in meshes[0].modifiers
    ) and meshes[0].parent == arm
    glb_size = os.path.getsize(glb_path) if os.path.exists(glb_path) else 0
    png_ok = os.path.exists(png_path)
    norm_ok = abs(min_total - 1.0) <= 1e-3 and abs(max_total - 1.0) <= 1e-3
    ok = skinned and glb_size > 0 and empty == 0 and over4 == 0 and norm_ok and blended > 0
    if ok and not png_ok:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        pc.MATS.clear()
        pose_and_render(asset_id, root=root)
        png_ok = os.path.exists(png_path)
    print(
        f"P3_RIG_VERIFY {asset_id} ok={ok} armature={bones_n > 0} skinned={skinned} "
        f"bones={bones_n} meshes={len(meshes)} verts={verts} "
        f"zero_weights={empty} over4={over4} max_inf={max_inf} blended={blended} "
        f"total=[{min_total:.3f},{max_total:.3f}] glb_bytes={glb_size} png={png_ok}"
    )
    return ok


def pose_and_render(asset_id, root=None):
    root = root or ROOT
    asset_id = asset_id.lower()
    scene = bpy.context.scene
    arm = bpy.data.objects.get("Armature")
    body = next((o for o in scene.objects if o.type == "MESH"), None)
    if arm is None or body is None:
        raise RuntimeError(f"{asset_id}: missing armature/mesh for render")
    spec = SPECS[asset_id]
    for name, rx, ry, rz in POSES[spec["kind"]]:
        pb = arm.pose.bones.get(name)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    bpy.context.view_layer.update()

    pts = [body.matrix_world @ v.co for v in body.data.vertices]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    center = Vector((0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))))
    max_dim = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 0.5)

    ground_mat = pc.make_material("GROUND")
    bpy.ops.mesh.primitive_plane_add(size=max(50.0, max_dim * 20.0), location=(center.x, center.y, min(zs) - 0.02))
    ground = bpy.context.active_object
    ground.name = "GROUND"
    ground.data.materials.append(ground_mat)

    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"
    cam_data.clip_start = 0.05
    cam_data.clip_end = 1000.0
    direction = Vector((1.0, 0.95, 0.62)).normalized()
    cam.location = center + direction * (max_dim * 3.0 + 10.0)
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.ortho_scale = max_dim * 1.55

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
    return path


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = [a.lower() for a in args] if args else list(ANIMALS)
    ok = 0
    failed = []
    for aid in ids:
        try:
            if rig_asset(aid):
                ok += 1
            else:
                failed.append(aid)
        except Exception as exc:  # noqa: BLE001
            import traceback
            failed.append(aid)
            print(f"P3_RIG_FAIL {aid}: {type(exc).__name__}: {exc}")
            traceback.print_exc()
    print(f"P3_RIG_SUMMARY ok={ok} failed={len(failed)} failed_ids={failed}")


if __name__ == "__main__":
    main()
