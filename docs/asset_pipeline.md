# Asset Pipeline

Status: frozen inventory v1; M2 runtime subset 15 frozen (tag `m2`); M3 runtime subset 21 synced and P1 visual gate passed (2026-12-24).

## Current asset state

Source root: `data/ra2_assets/`. Modeled assets: **631**.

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
Generator: `tools/build_frozen_inventory.py` (reads `data/ra2_assets/data/ra2_assets_inventory.xlsx`, manifests, entity JSON and GLB bounds; writes both outputs).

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

- Each asset directory: `data/ra2_assets/<phase>_3d/<id lowercase>/`
  - `<id>.blend`, `<id>.glb`, `preview.png`, `top.png`
  - `rig_pose.png` where a rig exists
- Units: 1 unit = 1 meter; Blender +X forward, +Z up, centered; GLB is exported Y-up for Godot.
- No `.blend1` left in asset folders.
- P1-P3 assets are low-poly/procedural; P0 baseline is handcrafted 3D.
- P1 vehicles/aircraft (40) were rebuilt 2026-12-25 from VXL voxel placeholders into P0-style hand-authored hard-surface models: see `docs/p1_real_vehicle_rebuild.md` (scripts `p1_veh_kit.py`, `p1_real_veh_{tanks,tanks2,wheel,naval,air}.py`, `p1_rig_veh_real.py`). P1 now has no VXL_RGB voxel assets.
- P2 vehicles/aircraft (47) were rebuilt 2026-12-25 from VXL voxel placeholders into P0-style hand-authored hard-surface models and rigid-rigged: see `docs/p2_real_vehicle_rebuild.md` (scripts `p2_veh_kit.py`, `p2_veh_{cars_a,cars_b,trucks,indus,naval,air_helis,air_planes}.py`, `p2_rig_veh_real.py`, `p2_audit.py`). P2 now has no VXL_RGB voxel assets; its 4 infantry keep their smooth skin (18-bone, 11-21% blended verts).

## Animation status

- All shipped `.blend/.glb` assets are static: `has_animation=false`.
- 513 assets have animation-related source metadata (SHP frames / VXL/HVA or animation media), but this is not wired into the models.
- Before animation production, choose the pipeline:
  1. retarget existing rigs + author clips in Blender; or
  2. render static 3D into 2D isometric frame sequences; or
  3. use original SHP frames directly in a 2D presentation layer.
- Do not mass-author animations until the presentation format and frame-rate/direction contract are frozen.
- **M3 decision (implemented):** M3 uses procedural presentation (movement bob/tilt, muzzle flash, recoil, building completion feedback, pooled existing explosion FX) + existing static GLBs. No skeletal animation clips are required. `AssetLoader` bakes bind-pose geometry into static merged meshes (`21/21` merged), ignoring unused glTF `Skeleton3D` nodes for runtime performance.

## Runtime audio (M3 implemented)

- No original RA2/YR audio or MIX files are present; do not extract, redistribute, or download original audio.
- `tools/generate_m3_sfx.py` deterministically synthesizes 13 short PCM WAV placeholders and writes `src/desktop/assets/audio/audio_manifest.json` with `provenance="generated:m3_sfx_v1"`.
- Shipped IDs: `ui_click`, `build_start`, `build_complete`, `unit_ready`, `rifle_shot`, `rocket_shot`, `cannon_shot`, `explosion_small`, `explosion_large`, `ore_unload`, `victory`, `defeat`, `error`.
- `AudioManager` loads all 13 streams via manifest and plays them through a fixed 12-player pool with per-frame per-ID concurrency caps.
- If user-provided licensed audio is supplied, replace mappings and record actual provenance; never use paid audio services or game-file extraction.

## Source / legal

- `data/ra2_assets/ra2_explorer_data/` is a pages-slim bundle (`contains_original_game_files=false`); it is provenance/preview data, not a complete game data set.
- Original RA2/YR INI, maps, audio and MIX files are not present. Put user-owned raw files under `data/raw/` (gitignored); never commit or redistribute original game files.
- P0-P3 are local derivative models; keep source/provenance in the inventory.

## Map and terrain gap

- P0 terrain assets are 68 baseline tiles/props, not a complete RA2 theater tileset.
- No official map files (`.mpr/.yrm/.map`) exist in the workspace.
- To build a real map later: extract maps with XCC Mixer, inspect with FinalAlert 2, convert offline via `tools/MapConverter` to `data/maps/<map_id>/`.

## Runtime import policy

- Do not import all 631 models into Godot. `tools/AssetSync` copies only the approved runtime subset into `src/desktop/assets/` with `manifest.json` mapping `asset_id -> res://...`.
- Keep the 3D source-of-truth under `data/ra2_assets/`; `src/desktop/assets` contains selected runtime copies. `sync_assets.py --check` must reject missing, extra, or stale files.
- **M2 frozen runtime subset (15, tag `m2`):**
  - Buildings (5): `a_construction_yard`, `a_power_plant`, `a_ore_refinery`, `a_barracks`, `a_war_factory`.
  - Units (3): `a_rifleman`, `a_rocket`, `a_ore_truck`.
  - Terrain tiles (4): `t_dirt_00`, `t_grass_00`, `t_ore_00`, `t_pave_00`.
  - FX (3): `fx_explosion_small`, `fx_explosion_medium`, `fx_explosion_large`.
  - M2 `src/desktop/assets/manifest.json` baseline had `asset_count=15`.
- **M3 runtime subset (21, synced and accepted):**
  - M2 15 above, plus new P0 units `a_grenadier`, `a_light_tank`, `a_medium_tank`.
  - Plus P1 candidate buildings `gapill`, `gatech`, `gaorep`.
  - `src/desktop/assets/manifest.json` has `asset_count=21`; `sync_assets.py --check` reports `ASSET_SYNC_OK assets=21`. All three P1 buildings passed the visual gate after client-side normalization (`AssetLoader.VisualGateScales`: `gapill=1.50`, `gatech=0.90`, `gaorep=0.67`), with roster IDs, frozen GLBs/inventory unchanged.
  - P1 GLBs with embedded textures use `gltf/embedded_image_handling=3` (Embed as Uncompressed) so no extracted PNGs are written into `src/desktop/assets/models/`; the directory stays strictly 21 GLB + 21 `.import`.
- No P2/P3 assets, no full 631 runtime import, and no `dimensions_m`-derived building footprints (`footprint` comes from rules JSON).

## Known limitations

- P3 buildings are preview-image volumetric approximations, not hand-authored architectural models.
- Some P3 rigs use distance-based fallback weights (`arnd`, `adog`, `all`); `dnob` has a disconnected neck block.
- P1/P2/P3 handcrafted vs procedural assets differ in mesh detail and object hierarchy; plan normalization before rig animation.
- **P1 rig binding complete (2026-12-25)**: 27 infantry smooth-skinned (18-bone P0 skeleton; yuri/yuripr via distance fallback in `p1_rig_inf_smooth_fix.py`), 41 vehicles + 2 aircraft rigid-skinned (`p1_rig_veh_real.py`, `p1_rig_nature_real.py`); audit in `data/ra2_assets/tools/p1_rig_report_real.json`, inventory `rigged=170`.
- **P2 rebuild + rig complete (2026-12-25)**: 47 voxel vehicles/aircraft rebuilt to P0 style (7 group scripts, 2-22 rigid bones each, multi-engine propellers get one `prop_<TAG>` bone per engine) + 4 infantry smooth-skinned; `p2_audit.py` reports `PROBLEMS: 0` for all 51 non-building P2 assets, inventory rebuilt (`rigged=170`, `dimension_errors=0`).
- Static models do not contain source SHP/VXL animation; source preview frame counts are metadata only.
- Footprints for P0 buildings and 3 P2 scenario buildings are unresolved.
- P1 buildings `gapill`/`gatech`/`gaorep` retain their large source dimensions (e.g. `gatech` ~11.3×11.3×14.3 m, `gaorep` ~15.0×15.2×7.3 m); runtime scale normalization is applied in `AssetLoader.VisualGateScales` rather than modifying frozen GLBs.
- M3 runtime audio is limited to deterministic generated placeholder SFX (13 WAVs); no original music/voice/SFX is present or redistributed.
