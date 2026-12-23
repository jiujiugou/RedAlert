# Rules Baseline

Status: pending source extraction. This file defines what must be extracted and how; it intentionally contains no invented RA2 numbers.

## Source priority

1. User-owned RA2/YR installation files:
   - RA2: `rules.ini`, `art.ini`, `ra2.csf`
   - YR: `rulesmd.ini`, `artmd.ini`, `ra2md.csf`
2. Original map files from the same installation (`.mpr/.yrm/.map`, MIX map packs).
3. ModEnc / community documentation for field semantics only.
4. OpenRA / 0 A.D. as architecture references, not as vanilla RA2 rule sources.

Never guess a number from memory. Every rule row must record its source file and field path.

## Slice rule set (to fill after raw files are supplied)

The first slice uses P0 visual placeholders. Their RA2 logical IDs must be confirmed from `rulesmd.ini` / `artmd.ini`, not guessed from the P0 file names.

| P0 placeholder | Role | RA2 rule ID | Foundation | Cost | Power | HP | Prerequisite | Source |
|---|---|---|---|---|---|---|---|---|
| `a_construction_yard` | Construction Yard | TBD | pending | pending | pending | pending | pending | pending raw rules |
| `a_power_plant` | Power Plant | TBD | pending | pending | pending | pending | pending | pending raw rules |
| `a_ore_refinery` | Ore Refinery | TBD | pending | pending | pending | pending | pending | pending raw rules |
| `a_barracks` | Barracks | TBD | pending | pending | pending | pending | pending | pending raw rules |
| `a_war_factory` | War Factory | TBD | pending | pending | pending | pending | pending | pending raw rules |
| `a_rifleman` | Basic infantry | TBD | 1x1 (unit) | pending | pending | pending | pending | pending raw rules |
| `a_rocket` | Anti-armor infantry | TBD | 1x1 (unit) | pending | pending | pending | pending | pending raw rules |
| `a_ore_truck` | Harvester | TBD | 1x1 (unit) | pending | pending | pending | pending | pending raw rules |

## Required rule categories

### Buildings
- Foundation / footprint (`artmd.ini` `Foundation=`)
- Cost, strength, power, tech level, prerequisite, owner/country
- Adjacency, bib, buildup animation, cameo, `UIName`
- Placement rules: water/land, base adjacency, construction yard requirement

### Units and infantry
- Cost, strength, speed, armor, movement zone, owner
- Weapon and projectile references; range, damage, reload, warhead
- Turret/body/facing behavior; voxel/HVA animation metadata
- Harvester capacity, storage, unload behavior

### Economy
- Ore growth/spread rules, harvester capacity, refinery docking/unloading
- Power production/consumption formula and low-power behavior

### Combat and movement
- Movement zones, cell passability, crushing, slope/height rules
- Targeting, line of sight, projectile flight, friendly fire
- Fog/shroud reveal radius

### Map semantics
- Cell dimensions, height levels, terrain/overlay IDs, water/bridge flags
- Footprint rotation and building placement
- Waypoints, start positions, pre-placed structures/units
- Trigger/event/action schema (later; not required for M1 graybox)

## Data pipeline

```text
raw rulesmd.ini / artmd.ini
  -> tools/RuleConverter (offline, deterministic)
  -> data/rules/rules.json (schema_version, provenance per row)
  -> RedAlert.Core RulesDatabase
```

- Runtime never parses INI directly.
- Keep raw files in `data/raw/`; never commit original game files.
- Freeze the output schema before writing gameplay systems.
- `docs/asset_inventory.csv` and `data/assets/asset_inventory.json` already record source metadata and `art.foundation` for P1-P3 buildings; use them as cross-checks. Do not copy model dimensions into footprint.

## Open questions

- Which exact RA2/YR edition and language pack is the baseline?
- Which map sample will be the first real map?
- Do we target vanilla YR only, or include Ares/Phobos extensions later?
