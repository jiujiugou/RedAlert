# Project Scope

Status: Phase 0 scaffold (client-first, server-later).
Last updated: 2026-12-24.

## Goal

Build a Red Alert 2 / Yuri's Revenge-style RTS, starting with a playable single-player vertical slice in Godot 4.8 (.NET/C#).
The simulation core is plain C# and must remain independent of Godot so the same core can later run on an authoritative server.

## Current baseline

- Modeled assets: **631** (P0 97, P1 126, P2 66, P3 342), frozen in `data/assets/asset_inventory.json`.
- Godot client project: `game/` (empty skeleton, no gameplay code).
- Core/Protocol projects: `src/RedAlert.Core`, `src/RedAlert.Protocol` (empty class libraries).
- Tests project: `tests/RedAlert.Core.Tests`.
- Offline tools: `tools/` (only the inventory builder exists so far).
- Original RA2/YR rules, maps and audio are **not** in this repository yet. `data/raw/` is reserved and gitignored.
- No official RA2/YR map files (`.mpr/.yrm/.map`) are present. `ra2_assets/ra2_explorer_data` is a units/sounds pages bundle, not a map pack.

## MVP scope (first vertical slice)

- One small isometric map (64x64 cells or one converted official/sample map).
- One playable faction: Allied-style slice using P0 assets as visual placeholders.
- 5 buildings: Construction Yard, Power Plant, Ore Refinery, Barracks, War Factory.
- 3 units: Rifleman, Rocket Soldier, Ore Truck.
- Core loop: place buildings -> power -> ore refinery/harvester -> income -> barracks/war factory -> produce units -> select and move -> attack a static enemy target.
- Orthographic RTS camera, cell picking, building footprint validation, grid pathfinding, simple fog or shroud placeholder.
- Deterministic simulation tick separated from render frames.

## Out of scope for the vertical slice

- Full campaign, all factions, all 631 assets at runtime.
- Naval/air/superweapons/triggers/scripts/technologies tree beyond the slice.
- Multiplayer/netcode, matchmaking, accounts, persistence.
- Server-authoritative online play.
- Final art polish, final UI, full animation set, final map production.
- Custom shaders, GI, continuous heightmap terrain, physics-based terrain.

## Milestones

- **M0 - Scaffold (done):** Git, backup, solution/project skeleton, frozen inventory, startup docs.
- **M1 - Graybox:** one map grid, orthographic camera, picking, footprints, pathfinding, movement, no art.
- **M2 - Vertical slice:** P0 models + core loop + acceptance checklist in `docs/vertical_slice.md`.
- **M3 - Content expansion:** animation, more units/buildings/maps, UI/audio/AI.
- **M4 - Server:** authoritative core over a network transport, only after M2 is stable.

## Working rules

- Do not invent RA2 rule values or map layouts; extract them from original files/docs and record provenance.
- Client never contains hidden game rules; it sends commands to `IGameSession` and renders state.
- Server must reuse `RedAlert.Core`; do not depend on Godot types.
- Freeze and review data schemas before bulk content generation.
- Keep each delegated task small and acceptance-based; do not ask an agent to "build the whole game".
- Use local/free tools only; no paid APIs.
