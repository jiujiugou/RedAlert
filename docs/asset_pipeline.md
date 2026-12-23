# Asset Pipeline

Status: frozen inventory v1 (2026-12-24). No runtime import to `game/assets` yet.

## Current asset state

Source root: `ra2_assets/`. Modeled assets: **631**.

| Phase | Assets | Notes |
|---|---:|---|
| P0 | 97 | 3D baseline: terrain, FX, 10 buildings, 7 vehicles, 9 infantry |
| P1 | 126 | 56 buildings, 41 vehicles, 27 infantry, 2 aircraft |
| P2 | 66 | 15 buildings, 37 vehicles, 4 infantry, 10 aircraft |
| P3 | 342 | 309 buildings, 33 infantry; low-poly preview-derived assets |

By kind: building 390, vehicle 85, infantry 73, terrain 68, aircraft 12, fx 3.

## Frozen inventory

Canonical runtime data: `data/assets/asset_inventory.json` (`schema_version: 1`).
Human-friendly copy: `docs/asset_inventory.csv`.
Generator: `tools/build_frozen_inventory.py` (reads `ra2_assets/ra2_assets_inventory.xlsx`, manifests, entity JSON and GLB bounds; writes both outputs).

Per-asset fields:

- `id`, `source_id`, `phase`, `kind`, `usage`, `display_name`, `internal_name`, `original_format`
- `dimensions_m`: GLB node-transform-aware bounds, returned in Blender axes (`x` forward/width, `y` depth, `z` height); units are meters
- `bbox_m`: min/max in Blender axes
- `footprint`: `width_cells`, `depth_cells`, `source`
  - `ra2_art_foundation` (377 P1-P3 buildings): from entity `art.foundation`
  - `pending_p0_source_mapping` (10): P0 baseline buildings have no source foundation yet; do not guess
  - `missing_art_foundation` (3): P2 civilian scenario buildings with no foundation in source metadata
  - `inferred_unit` (170): 1x1 logical placeholder for units; confirm against movement/footprint rules later
  - `terrain_tile_convention` (68): 1x1 tile
  - `not_applicable` (3): FX
- `source`: entity JSON path, original archive path (if available), model/preview references, derivation type
- `has_animation` (all **false**), `source_has_animation` (513 true from source metadata), `source_animation_frames`, `source_media_kinds`
- `rigged` (167): `rig_pose.png` exists; this does **not** mean an animation clip exists
- `files`: blend/glb/preview/top/rig_pose relative paths

### Regenerate / verify

```powershell
python tools/build_frozen_inventory.py
```

Run this after adding/changing modeled assets; never hand-edit the frozen JSON/CSV.

## Output conventions

- Each asset directory: `ra2_assets/<phase>_3d/<id lowercase>/`
  - `<id>.blend`, `<id>.glb`, `preview.png`, `top.png`
  - `rig_pose.png` where a rig exists
- Units: 1 unit = 1 meter; Blender +X forward, +Z up, centered; GLB is exported Y-up for Godot.
- No `.blend1` left in asset folders.
- P1-P3 assets are low-poly/procedural; P0 baseline is handcrafted 3D.

## Animation status

- All shipped `.blend/.glb` assets are static: `has_animation=false`.
- 513 assets have animation-related source metadata (SHP frames / VXL/HVA or animation media), but this is not wired into the models.
- Before animation production, choose the pipeline:
  1. retarget existing rigs + author clips in Blender; or
  2. render static 3D into 2D isometric frame sequences; or
  3. use original SHP frames directly in a 2D presentation layer.
- Do not mass-author animations until the presentation format and frame-rate/direction contract are frozen.

## Source / legal

- `ra2_assets/ra2_explorer_data/` is a pages-slim bundle (`contains_original_game_files=false`); it is provenance/preview data, not a complete game data set.
- Original RA2/YR INI, maps, audio and MIX files are not present. Put user-owned raw files under `data/raw/` (gitignored); never commit or redistribute original game files.
- P0-P3 are local derivative models; keep source/provenance in the inventory.

## Map and terrain gap

- P0 terrain assets are 68 baseline tiles/props, not a complete RA2 theater tileset.
- No official map files (`.mpr/.yrm/.map`) exist in the workspace.
- To build a real map later: extract maps with XCC Mixer, inspect with FinalAlert 2, convert offline via `tools/MapConverter` to `data/maps/<map_id>/`.

## Runtime import policy

- Do not import all 631 models into Godot. `tools/AssetSync` (later) copies only the vertical-slice subset into `game/assets/` with a manifest mapping `asset_id -> res://...`.
- Keep the 3D source-of-truth under `ra2_assets/`; `game/assets` contains selected runtime copies.
- Initial vertical-slice set: P0 `a_construction_yard`, `a_power_plant`, `a_ore_refinery`, `a_barracks`, `a_war_factory`, `a_rifleman`, `a_rocket`, `a_ore_truck`, plus selected terrain tiles and `fx_explosion_small/medium/large`.

## Known limitations

- P3 buildings are preview-image volumetric approximations, not hand-authored architectural models.
- Some P3 rigs use distance-based fallback weights (`arnd`, `adog`, `all`); `dnob` has a disconnected neck block.
- P1/P2/P3 handcrafted vs procedural assets differ in mesh detail and object hierarchy; plan normalization before rig animation.
- Static models do not contain source SHP/VXL animation; source preview frame counts are metadata only.
- Footprints for P0 buildings and 3 P2 scenario buildings are unresolved.
