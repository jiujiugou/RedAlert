"""从 RA2 Explorer 元数据与已核验 GLB 派生 MVP 规则表与模型资源。"""

import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MVP_DIR = os.path.join(ROOT, "godot_mvp")
MODELS_DIR = os.path.join(MVP_DIR, "assets", "models")
DATA_DIR = os.path.join(MVP_DIR, "assets", "data")
ENTITIES_DIR = os.path.join(ROOT, "ra2_explorer_data", "data", "entities", "zh-CN")

# 每个条目补齐原版 rules.ini 未包含在 Explorer 元数据中的玩法数值
# damage / range / reload / build_time / power / footprint 为 MVP 简化值
EXTRA = {
    "NACNST": {"side": "soviet", "build_time": 12.0, "power": 0, "footprint": 3.0, "produces": "building"},
    "NAPOWR": {"side": "soviet", "build_time": 5.0, "power": 150, "footprint": 2.0, "produces": None},
    "NAREFN": {"side": "soviet", "build_time": 8.0, "power": -50, "footprint": 3.0, "produces": "harvester", "refinery": True},
    "NAWEAP": {"side": "soviet", "build_time": 10.0, "power": -50, "footprint": 3.0, "produces": "vehicle"},
    "HARV": {"side": "soviet", "build_time": 8.0, "power": 0, "footprint": 2.0, "harvester": True, "cargo_max": 700},
    "HTNK": {"side": "soviet", "build_time": 7.0, "power": 0, "footprint": 2.0},
    "TESLA": {"side": "soviet", "build_time": 8.0, "power": -75, "footprint": 1.0},
    "BORIS": {"side": "soviet", "build_time": 4.0, "power": 0, "footprint": 1.0},
    "GACNST": {"side": "allied", "build_time": 12.0, "power": 0, "footprint": 3.0, "produces": "building"},
    "GAPILL": {"side": "allied", "build_time": 5.0, "power": -20, "footprint": 1.0},
    "MTNK": {"side": "allied", "build_time": 7.0, "power": 0, "footprint": 2.0},
    "TANY": {"side": "allied", "build_time": 4.0, "power": 0, "footprint": 1.0},
}

WEAPONS = {
    "120mm": {"damage": 65, "range": 7.0, "reload": 1.5, "projectile_speed": 28.0, "splash": 0.8},
    "105mm": {"damage": 50, "range": 6.5, "reload": 1.4, "projectile_speed": 30.0, "splash": 0.0},
    "20mmRapid": {"damage": 12, "range": 5.0, "reload": 0.4, "projectile_speed": 36.0, "splash": 0.0},
    "Vulcan2": {"damage": 18, "range": 6.0, "reload": 0.35, "projectile_speed": 40.0, "splash": 0.0},
    "CoilBolt": {"damage": 90, "range": 8.0, "reload": 2.2, "projectile_speed": 0.0, "splash": 0.0},
    "AKM": {"damage": 15, "range": 5.5, "reload": 0.5, "projectile_speed": 45.0, "splash": 0.0},
    "DoublePistols": {"damage": 25, "range": 5.5, "reload": 0.45, "projectile_speed": 45.0, "splash": 0.0},
}

ARMOR_MULTIPLIER = {
    "none": 1.0,
    "light": 1.0,
    "medium": 1.0,
    "heavy": 1.0,
    "wood": 1.0,
    "steel": 1.0,
    "concrete": 1.0,
    "flak": 1.0,
}


def find_glb(asset_id):
    target = asset_id.lower() + ".glb"
    for phase in ("p0_3d", "p1_3d", "p2_3d", "p3_3d"):
        path = os.path.join(ROOT, phase, asset_id.lower(), target)
        if os.path.isfile(path):
            return path
    return None


def build():
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    units = {}
    copied = []
    for asset_id, extra in EXTRA.items():
        entity_path = os.path.join(ENTITIES_DIR, asset_id + ".json")
        with open(entity_path, encoding="utf-8") as handle:
            entity = json.load(handle)
        rules = entity.get("rules", {})
        glb_src = find_glb(asset_id)
        if not glb_src:
            raise RuntimeError("GLB missing for " + asset_id)
        glb_dst = os.path.join(MODELS_DIR, asset_id.lower() + ".glb")
        shutil.copy2(glb_src, glb_dst)
        copied.append((asset_id, glb_src, os.path.getsize(glb_dst)))

        weapon = rules.get("primary")
        unit = {
            "id": asset_id,
            "display_name": entity.get("display_name", asset_id),
            "internal_name": entity.get("internal_name", ""),
            "kind": entity.get("kind", "building"),
            "side": extra["side"],
            "cost": int(entity.get("cost") or 0),
            "strength": int(entity.get("strength") or 100),
            "armor": rules.get("armor", "none"),
            "speed": float(rules.get("speed") or 0) * 1.5,
            "sight": float(rules.get("sight") or 8),
            "build_time": extra["build_time"],
            "power": extra["power"],
            "footprint": extra["footprint"],
            "weapon": weapon,
            "produces": extra.get("produces"),
            "harvester": bool(extra.get("harvester", False)),
            "refinery": bool(extra.get("refinery", False)),
            "cargo_max": int(extra.get("cargo_max", 0)),
            "prerequisite": [p for p in (rules.get("prerequisite") or "").split(",") if p],
            "model": "res://assets/models/" + asset_id.lower() + ".glb",
        }
        units[asset_id] = unit

    payload = {
        "version": 1,
        "source": "ra2_explorer_data/data/entities/zh-CN + p1_3d GLB",
        "note": "Cost/strength/armor/speed/primary/prerequisite from Explorer; damage/range/reload/build_time/power/footprint are MVP-tuned values.",
        "armor_multiplier": ARMOR_MULTIPLIER,
        "units": units,
    }
    with open(os.path.join(DATA_DIR, "units.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "weapons.json"), "w", encoding="utf-8") as handle:
        json.dump({"version": 1, "weapons": WEAPONS}, handle, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "manifest.json"), "w", encoding="utf-8") as handle:
        json.dump({
            "version": 1,
            "count": len(copied),
            "models": [{"id": i, "source": os.path.relpath(s, ROOT).replace("\\", "/"), "bytes": b} for i, s, b in copied],
        }, handle, ensure_ascii=False, indent=2)

    print("MVP_DATA_DONE units=%d weapons=%d models=%d" % (len(units), len(WEAPONS), len(copied)))


if __name__ == "__main__":
    build()
