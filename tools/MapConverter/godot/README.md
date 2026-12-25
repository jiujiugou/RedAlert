# Godot adapter

Godot Terrain3D adapter for the RA2 map conversion pipeline. This is an engine-specific conversion tool, not project gameplay code.

## Files

- `Ra2CampaignMapBaker.cs`: headless baker. Reads converted JSON, builds 36 Terrain3D regions, saves region `.res` files and writes `.tscn` scenes.
- `Ra2CampaignMapShowcase.cs`: runtime showcase for a baked campaign map (loads region data, trees, ore, water, camera presets, validation).
- `BakeCampaignMaps.tscn`: entry scene for the baker.
- `check_scenes.ps1`: helper to run all campaign scenes headless and summarize validation.

## Paths

The adapter expects the shared data layout under `data/ra2_maps/`:

- input JSON: `data/ra2_maps/converted/campaign/`
- baked terrain: `data/ra2_maps/godot/campaign/terrain/`
- generated scenes: `data/ra2_maps/godot/campaign/scenes/`

When running inside the Godot project, copy these adapter files into the project (or mount them under `res://`) and adjust the `JsonDir` / `DataRoot` / `SceneDir` constants in `Ra2CampaignMapBaker.cs` to the desired paths. The adapter is intentionally kept outside `src/desktop` so the project code stays untouched.

## Validation note

The project's existing `Ra2OfficialMapGenerator.Validate()` counts steep slopes outside the map rectangle (the outer seabed transition) as V8 material violations. For campaign maps with tall edges this makes V8 report violations even though the terrain materials are correct. If V8 must pass, apply the equivalent of the following change in the Godot project (not included in the project by this tool):

```csharp
float gx = (x - OriginXM) / CellM - 0.5f;
float gz = (z - OriginZM) / CellM - 0.5f;
bool inMap = gx >= -0.5f && gz >= -0.5f && gx <= GridW - 0.5f && gz <= GridH - 0.5f;
var (baseId, overlayId, _, _, _) = ControlAt(x, z, h, slope, gx, gz);
...
if (slope > 35f && h >= WaterLevelM - 0.03f && inMap)
{
    cliffTotal++;
    if (baseId == Rock) cliffRock++;
    if (baseId != Rock) violations++;
}
```
