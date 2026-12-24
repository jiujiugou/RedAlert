# Rules Baseline

Status: frozen for M2 — route B adopted 2026-12-24 (`custom:m2_slice_v1`).

The workspace has no user-owned RA2/YR `rulesmd.ini`, `artmd.ini`, or map sample under `data/raw/` (directory is empty; only `.gitkeep`). Per `docs/m2_plan.md` section 3, M2 therefore uses the **self-authored simplified rule table** route. Every value in `data/rules/rules.json` is marked with provenance `custom:m2_slice_v1`. These values are **not vanilla RA2/YR numbers** and must never be presented as such.

`baseline` is `custom-slice`; this project does not claim RA2/YR parity for M2.

## Source priority (future real-data route remains available)

1. User-owned RA2/YR installation files (`rules.ini`, `art.ini`, `rulesmd.ini`, `artmd.ini`, CSF files) placed under gitignored `data/raw/`.
2. Original map files from the same installation (`.mpr/.yrm/.map`, MIX map packs).
3. ModEnc / community documentation for field semantics only.
4. OpenRA / 0 A.D. as architecture references, not as vanilla RA2 rule sources.

Never guess a number from memory. If the project later switches to the original-data route, every rule row must record its source file and field path (for example `rulesmd.ini:[AMCV]/Strength`). Switching routes requires a new `schema_version` or provenance migration, not a silent mix.

## M2 slice rule set (custom simplified table)

Source: `data/rules/rules.json`, `baseline=custom-slice`, `schema_version=1`, provenance `custom:m2_slice_v1` on every building/unit/weapon row. Footprint values come only from `footprint` in `rules.json`; they are not derived from `dimensions_m` in `data/assets/asset_inventory.json`.

| Item id | Role | Cost | Build ticks | Strength | Footprint | Power (prod/use) | Prerequisite | Source |
|---|---|---:|---:|---:|---|---|---|---|
| `a_construction_yard` | Construction Yard | 500 | 60 | 1500 | 3×3 | 0 / 0 | — | `custom:m2_slice_v1` |
| `a_power_plant` | Power Plant | 300 | 60 | 750 | 2×2 | 100 / 0 | `a_construction_yard` | `custom:m2_slice_v1` |
| `a_ore_refinery` | Ore Refinery | 500 | 80 | 900 | 3×2 | 0 / 30 | `a_power_plant` | `custom:m2_slice_v1` |
| `a_barracks` | Barracks | 300 | 50 | 600 | 2×2 | 0 / 20 | `a_power_plant` | `custom:m2_slice_v1` |
| `a_war_factory` | War Factory | 700 | 90 | 1000 | 3×2 | 0 / 40 | `a_ore_refinery`, `a_barracks` | `custom:m2_slice_v1` |
| `a_rifleman` | Basic infantry | 100 | 30 | 100 | 1×1 (unit) | — | `a_barracks` | `custom:m2_slice_v1` |
| `a_rocket` | Anti-armor infantry | 200 | 40 | 80 | 1×1 (unit) | — | `a_barracks` | `custom:m2_slice_v1` |
| `a_ore_truck` | Harvester | 400 | 60 | 200 | 1×1 (unit) | — | `a_ore_refinery` | `custom:m2_slice_v1` |

Tuning values (also `custom:m2_slice_v1`): starting credits 2500; low-power production speed 50%; cancellation refund 50%; harvest rate 2 ore/tick; ore value 10 credits/ore; harvester capacity 20 ore.

Weapons (custom placeholders, not RA2 values):

| Weapon id | Damage | Range (cells) | Reload (ticks) | Armor multipliers |
|---|---:|---:|---:|---|
| `rifle` | 20 | 4 | 10 | none 1.0, infantry 1.0, vehicle 0.5, building 0.25 |
| `rocket_launcher` | 50 | 6 | 20 | none 1.0, infantry 0.6, vehicle 1.0, building 1.0 |

## Required rule categories for future real data

- Buildings: foundation/footprint, cost, strength, power, tech level, prerequisite, owner/country, placement rules.
- Units and infantry: cost, strength, speed, armor, movement zone, owner, weapon references, harvester capacity/storage.
- Economy: ore growth/spread, harvester load/unload, power formula and low-power behavior.
- Combat/movement: movement zones, passability, targeting, projectile/range, armor/warhead modifiers, fog.
- Map semantics: cell dimensions, terrain/overlay flags, footprints, spawns, triggers.

## Data pipeline

```text
route A: data/raw/rulesmd.ini + artmd.ini
  -> tools/RuleConverter (offline, deterministic)
  -> data/rules/rules.json (schema_version, provenance per row)
route B (current M2): hand-authored custom table
  -> data/rules/rules.json with provenance custom:m2_slice_v1
  -> RedAlert.Core.RulesDatabase
  -> data/maps/slice_64x64.json -> RedAlert.Core.SliceMap
```

- Runtime never parses INI directly.
- Keep raw files in `data/raw/`; never commit original game files.
- `docs/asset_inventory.csv` / `data/assets/asset_inventory.json` record source metadata. Do not copy model dimensions into footprints.

## Open questions

- If the project later moves beyond the custom slice, which exact RA2/YR edition and language pack will be the baseline?
- Which real map sample will replace `slice_64x64.json` for a future milestone?
- Vanilla YR only, or Ares/Phobos extensions later?
