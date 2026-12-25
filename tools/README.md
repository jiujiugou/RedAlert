# Offline tools

- `MapConverter/`: RA2 `.mpr/.yrm/.map` -> project map data. Engine-agnostic parser/converters at the root; engine adapters in subdirectories (`godot/` for Terrain3D).
- `RuleConverter/`: `rulesmd.ini` / `artmd.ini` -> project rules JSON (planned).
- `AssetSync/`: copy only the selected runtime subset from `data/ra2_assets/` into `src/desktop/assets/` (implemented).
- `build_frozen_inventory.py`: builds `data/assets/asset_inventory.json` and `docs/asset_inventory.csv`.

No gameplay code lives here.
