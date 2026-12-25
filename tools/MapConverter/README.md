# MapConverter

RA2 map conversion tools. Engine-agnostic core lives here; engine adapters live in subdirectories.

## Layout

- `ra2_map_parser.py`: RA2 `.map` parser (INI, IsoMapPack5, OverlayPack/OverlayDataPack, actors, waypoints).
- `convert_ra2_map.py`: OpenRA `map.bin` / `map.yaml` / tileset -> terrain JSON.
- `convert_ra2_campaign_maps.py`: batch convert original RA2 campaign `.map` files -> terrain JSON.
- `godot/`: Godot Terrain3D adapter (baker + showcase + scene template). Other engines can add sibling adapters later.

## Data layout

All conversion inputs/outputs live under `data/ra2_maps/`:

- `data/ra2_maps/raw/campaign/`: original campaign `.map` files.
- `data/ra2_maps/tilesets/`: RA2 tileset YAML files (`ra2_temperat.yaml`, `ra2_snow.yaml`, `ra2_urban.yaml`).
- `data/ra2_maps/converted/campaign/`: converted terrain JSON.
- `data/ra2_maps/previews/campaign/`: preview PNGs.
- `data/ra2_maps/godot/campaign/`: Godot adapter outputs (`terrain/` region `.res`, `scenes/` `.tscn`).
- `data/ra2_maps/logs/`: conversion/bake logs.

## Campaign conversion

```powershell
python tools/MapConverter/convert_ra2_campaign_maps.py `
  --input data/ra2_maps/raw/campaign `
  --tilesets data/ra2_maps/tilesets `
  --out-dir data/ra2_maps/converted/campaign `
  --preview-dir data/ra2_maps/previews/campaign
```

## Single OpenRA map conversion

```powershell
python tools/MapConverter/convert_ra2_map.py `
  --map-dir data/ra2_maps/raw/openra/tournament-2A `
  --tileset data/ra2_maps/tilesets/ra2_temperat.yaml `
  --out data/ra2_maps/converted/ra2_tournament_a.json `
  --preview data/ra2_maps/previews/ra2_tournament_a_preview.png
```
