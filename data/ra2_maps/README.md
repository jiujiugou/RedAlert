# RA2 map conversion data

- `raw/campaign/`: original RA2 campaign `.map` files (allied/sov/trainin).
- `raw/campaign_maps.rar`: original archive.
- `tilesets/`: RA2 tileset YAML files (`ra2_temperat.yaml`, `ra2_snow.yaml`, `ra2_urban.yaml`).
- `converted/campaign/`: converted terrain JSON (`ra2_<map>.json`).
- `previews/campaign/`: preview PNGs.
- `godot/campaign/terrain/`: baked Terrain3D region `.res` files per map.
- `godot/campaign/scenes/`: generated Godot `.tscn` scenes per map.
- `logs/`: conversion/bake logs.

Tools: `tools/MapConverter/` (engine-agnostic) and `tools/MapConverter/godot/` (Godot adapter).
