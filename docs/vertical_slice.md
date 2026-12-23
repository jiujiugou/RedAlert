# Vertical Slice Definition

Status: not started. This is the acceptance target for M2.

## Goal

A single-player, graybox-first slice of a RA2-style RTS running in the Godot C# client, using the shared pure-C# core.

## Scope

- **Map:** one small map, 64x64 logical cells as fallback graybox; ideally one converted real `.mpr/.yrm` map.
- **Faction:** one Allied-style side.
- **Buildings (5):** Construction Yard, Power Plant, Ore Refinery, Barracks, War Factory (`a_construction_yard`, `a_power_plant`, `a_ore_refinery`, `a_barracks`, `a_war_factory` as P0 visual placeholders).
- **Units (3):** Rifleman, Rocket Soldier, Ore Truck (`a_rifleman`, `a_rocket`, `a_ore_truck`).
- **Target:** one static enemy building/unit target to attack.
- **Camera/input:** orthographic RTS camera pan/zoom, box or click selection, right-click move/attack, build placement preview with footprint validation.
- **Economy:** ore cells, harvester load/unload, power production/consumption, build costs and prerequisites (values from real rules data; no guessed numbers).
- **Presentation:** P0 `.glb` models + simple terrain mesh; no final animation polish.
- **Core:** fixed simulation tick independent of render rate; deterministic for a fixed command sequence.

## Core loop to prove

1. Start with Construction Yard + starting credits + a few ore cells.
2. Place Power Plant on valid footprint cells; invalid placement is rejected.
3. Place Ore Refinery; Ore Truck spawns and harvests ore automatically or by command.
4. Credits increase after harvester unloads.
5. Build Barracks; produce Rifleman and Rocket Soldier.
6. Select units, move around static blockers using cell pathfinding.
7. Attack and destroy the static target; no crash/desync in local session.

## Acceptance checklist

- [ ] Core unit tests cover: grid passability, footprint placement, A* path, harvester load/unload, production cost/prerequisite, damage/kill.
- [ ] Client runs the loop without Godot scene-tree state being the source of truth.
- [ ] Clicking a cell and issuing a command round-trips through `Command` -> `IGameSession` -> Core.
- [ ] Invalid building placement cannot consume credits or overlap occupied cells.
- [ ] Units cannot walk through buildings/blocked terrain.
- [ ] Render rate is decoupled from simulation tick; game remains stable at uncapped/60 FPS.
- [ ] 20+ units move without obvious frame drops on the target desktop.
- [ ] Save/reload is not required for M2, but world state is serializable enough to add later.
- [ ] `docs/scope.md` out-of-scope items are not pulled into the slice.

## Required inputs before M2 data work

- A user-owned RA2/YR installation or at least: `rulesmd.ini`, `artmd.ini`, one map `.mpr/.yrm/.map` (or YR map pack).
- Confirmed target edition (RA2 vs YR, vanilla vs Ares/Phobos extensions).
- Decision: desktop-only first, or Web export also required.

## Task order

1. Core map/grid structures + unit tests.
2. Godot camera/picking/grid debug view (graybox).
3. Footprint placement + occupancy.
4. Pathfinding + unit movement + fixed tick.
5. Rule/map converters and selected P0 asset sync.
6. Harvester/economy + production + combat.
7. Acceptance pass, then freeze M2 and plan content expansion.

## Out of scope for this slice

- Multiplayer/server, full campaign, triggers/scripts, naval/air/superweapons, all factions, all 631 assets, final animation, final UI/audio, advanced rendering.
