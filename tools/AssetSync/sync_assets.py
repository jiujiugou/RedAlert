"""Sync the frozen M3 runtime asset subset and validate the full 631-entry inventory.

The 21-asset copy into src/desktop/assets/models is a derived snapshot that remains
until the runtime data pipeline can read directly from data/. The full inventory is
the single authority and can be validated with --check-inventory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parents[1]
INVENTORY_PATH = ROOT / "data" / "assets" / "asset_inventory.json"
GAME_ASSETS = ROOT / "src" / "desktop" / "assets"
MODELS_DIR = GAME_ASSETS / "models"
MANIFEST_PATH = GAME_ASSETS / "manifest.json"

SELECTED_ASSET_IDS = (
    "a_construction_yard",
    "a_power_plant",
    "a_ore_refinery",
    "a_barracks",
    "a_war_factory",
    "gapill",
    "gatech",
    "gaorep",
    "a_rifleman",
    "a_rocket",
    "a_grenadier",
    "a_ore_truck",
    "a_light_tank",
    "a_medium_tank",
    "t_dirt_00",
    "t_grass_00",
    "t_ore_00",
    "t_pave_00",
    "fx_explosion_small",
    "fx_explosion_medium",
    "fx_explosion_large",
)


def load_inventory() -> dict[str, dict]:
    data = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    return {entry["id"]: entry for entry in data["assets"]}


def build_plan() -> tuple[list[dict], dict]:
    inventory = load_inventory()
    missing = [asset_id for asset_id in SELECTED_ASSET_IDS if asset_id not in inventory]
    if missing:
        raise ValueError(f"Selected assets missing from inventory: {missing}")

    assets: list[dict] = []
    manifest_assets: dict[str, dict] = {}
    for asset_id in sorted(SELECTED_ASSET_IDS, key=lambda value: value):
        entry = inventory[asset_id]
        source_glb = ROOT / entry["files"]["glb"]
        if not source_glb.is_file() or source_glb.stat().st_size == 0:
            raise ValueError(f"Source GLB missing or empty: {source_glb}")
        with source_glb.open("rb") as handle:
            header = handle.read(4)
        if header != b"glTF":
            raise ValueError(f"Source is not a binary GLB: {source_glb}")

        target_name = f"{asset_id}.glb"
        assets.append(
            {
                "asset_id": asset_id,
                "source": source_glb,
                "target_name": target_name,
                "bytes": source_glb.read_bytes(),
            }
        )
        manifest_assets[asset_id] = {
            "asset_id": asset_id,
            "kind": entry["kind"],
            "phase": entry["phase"],
            "res_path": f"res://assets/models/{target_name}",
            "source_glb": entry["files"]["glb"],
            "dimensions_m": entry["dimensions_m"],
            "bbox_m": entry["bbox_m"],
        }

    manifest = {
        "schema_version": 1,
        "source_inventory": "data/assets/asset_inventory.json",
        "forward_axis": "+X",
        "up_axis": "+Y",
        "unit_scale_m": 1.0,
        "asset_count": len(manifest_assets),
        "assets": manifest_assets,
    }
    return assets, manifest


def sync(assets: list[dict], manifest: dict) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    expected_names = {asset["target_name"] for asset in assets}
    allowed_names = expected_names | {f"{name}.import" for name in expected_names}
    for child in MODELS_DIR.iterdir():
        if child.is_file() and child.name not in allowed_names:
            child.unlink()

    for asset in assets:
        target = MODELS_DIR / asset["target_name"]
        if not target.is_file() or target.read_bytes() != asset["bytes"]:
            target.write_bytes(asset["bytes"])

    manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    MANIFEST_PATH.write_text(manifest_text, encoding="utf-8")


def check(assets: list[dict], manifest: dict) -> list[str]:
    errors: list[str] = []
    if not MODELS_DIR.is_dir():
        errors.append("src/desktop/assets/models directory is missing")
        return errors

    expected_names = {asset["target_name"] for asset in assets}
    actual_glbs = {
        child.name
        for child in MODELS_DIR.iterdir()
        if child.is_file() and child.name.endswith(".glb")
    }
    if actual_glbs != expected_names:
        errors.append(
            f"models directory mismatch: expected {sorted(expected_names)}, got {sorted(actual_glbs)}"
        )
    allowed_names = expected_names | {f"{name}.import" for name in expected_names}
    for child in MODELS_DIR.iterdir():
        if child.is_file() and child.name not in allowed_names:
            errors.append(f"unexpected file in models directory: {child.name}")

    for asset in assets:
        path = MODELS_DIR / asset["target_name"]
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"missing or empty synced GLB: {path}")
            continue
        if path.read_bytes() != asset["bytes"]:
            errors.append(f"synced GLB differs from source: {path}")

    expected_manifest = json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if not MANIFEST_PATH.is_file():
        errors.append("src/desktop/assets/manifest.json is missing")
    elif MANIFEST_PATH.read_text(encoding="utf-8") != expected_manifest:
        errors.append("src/desktop/assets/manifest.json is stale or differs from generated manifest")

    return errors


def check_inventory() -> tuple[list[str], int]:
    """Validate every inventory entry against the source files under data/ra2_assets."""
    errors: list[str] = []
    document = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    entries = document["assets"]
    declared_total = document.get("counts", {}).get("total")
    if declared_total is not None and declared_total != len(entries):
        errors.append(f"inventory count mismatch: counts.total={declared_total}, assets={len(entries)}")

    seen: set[str] = set()
    for entry in entries:
        asset_id = entry["id"]
        if asset_id in seen:
            errors.append(f"duplicate asset id: {asset_id}")
        seen.add(asset_id)

        relative = entry.get("files", {}).get("glb")
        if not relative:
            errors.append(f"missing glb path for asset: {asset_id}")
            continue
        source = (ROOT / relative).resolve()
        if ROOT not in source.parents:
            errors.append(f"glb path escapes repository root for asset {asset_id}: {relative}")
            continue
        if not source.is_file() or source.stat().st_size == 0:
            errors.append(f"missing or empty source GLB for asset {asset_id}: {source}")
            continue
        with source.open("rb") as handle:
            if handle.read(4) != b"glTF":
                errors.append(f"source is not a binary GLB for asset {asset_id}: {source}")

    return errors, len(entries)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify outputs without writing")
    parser.add_argument("--check-inventory", action="store_true", help="verify the full 631-entry inventory")
    args = parser.parse_args(argv)

    if args.check_inventory:
        errors, count = check_inventory()
        if errors:
            for error in errors:
                print(f"ASSET_INVENTORY_ERROR: {error}", file=sys.stderr)
            return 1
        print(f"ASSET_INVENTORY_OK assets={count}")
        return 0

    assets, manifest = build_plan()
    if args.check:
        errors = check(assets, manifest)
        if errors:
            for error in errors:
                print(f"ASSET_SYNC_ERROR: {error}", file=sys.stderr)
            return 1
        print(
            "ASSET_SYNC_OK "
            f"assets={manifest['asset_count']} "
            f"manifest_sha256={hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest()}"
        )
        return 0

    sync(assets, manifest)
    print(f"ASSET_SYNC_WRITTEN assets={manifest['asset_count']} root={ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
