# Vertical Slice Definition

Status: accepted and frozen in M2 (tag `m2`, 2026-12-24; route B custom-slice baseline).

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

- [x] Core unit tests cover: grid passability, footprint placement, A* path, harvester load/unload, production cost/prerequisite, damage/kill.
- [x] Client runs the loop without Godot scene-tree state being the source of truth.
- [x] Clicking a cell and issuing a command round-trips through `Command` -> `IGameSession` -> Core.
- [x] Invalid building placement cannot consume credits or overlap occupied cells.
- [x] Units cannot walk through buildings/blocked terrain.
- [x] Render rate is decoupled from simulation tick; game remains stable at uncapped/60 FPS.
- [x] 20+ units move without obvious frame drops on the target desktop.
- [x] Save/reload is not required for M2, but world state is serializable enough to add later.
- [x] `docs/scope.md` out-of-scope items are not pulled into the slice.

All checklist items were verified by the 61-test suite plus the V01–V09 in-engine interactive acceptance run (real input replay and screenshot review) on `feat/m2-implementation`.

## Data baseline

M2 used route B (custom-slice) because no user-owned RA2/YR rules or maps were present: simplified slice rules with `custom:m2_slice_v1` provenance and a 64×64 custom map. The target is desktop-first Godot C#/single-player. Route A inputs can be added later without changing Core contracts; see `docs/rules.md`.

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
