# Technical Architecture

Status: Phase 0 decisions. No gameplay code yet.

## Core decision

**Client-first, server-later, shared pure-C# simulation core.**

```text
RedAlert.Game (Godot C# client)  -> RedAlert.Core, RedAlert.Protocol
RedAlert.Server (future ASP.NET) -> RedAlert.Core, RedAlert.Protocol
RedAlert.Tools                   -> RedAlert.Core, RedAlert.Protocol (optional)
RedAlert.Core                    -> no Godot, no ASP.NET
RedAlert.Protocol                -> no Godot, no ASP.NET
```

- Single-player: `LocalGameSession` runs `RedAlert.Core` inside the client process.
- Online later: `RemoteGameSession` sends the same commands to an authoritative server running the same core.
- The client is a presentation shell: input, camera, models, UI, audio. It does not own rules or pathfinding.
- The server does not exist yet; `server/README.md` is only a placeholder.

## Repository map

```text
RedAlert.sln                 Core + Protocol (Godot project stays separate)
docs/                        scope/rules/architecture/pipeline/vertical slice
src/RedAlert.Core/           pure C# map, simulation, orders, rules, pathfinding
src/RedAlert.Protocol/       shared command/snapshot/event DTOs
game/                        Godot 4.8 C# client project
  project.godot
  RedAlert.Client.csproj     references Core + Protocol
  scenes/Main.tscn           empty Node3D skeleton
  scenes/World, scenes/UI
  scripts/Bootstrap, World, Input, UI, Session
  assets/                    selected runtime assets only
server/                      future server placeholder
tools/                       offline converters and asset sync
tests/RedAlert.Core.Tests/   placeholder; test project created in code phase
data/raw/                    original files, gitignored
data/maps/                   converted map data
data/rules/                  converted rules data
data/assets/                 frozen asset inventory
ra2_assets/                  existing modeling outputs and local derived data
```

The Godot project is intentionally not in `RedAlert.sln`; open `game/project.godot` in Godot. The solution builds Core/Protocol. The test project is created in the code phase.

## Runtime flow

```text
InputController / UI
  -> Command (Move, Attack, PlaceBuilding, StartProduction, ...)
  -> IGameSession.SendCommand
      LocalGameSession  -> Core simulation tick
      RemoteGameSession -> network -> server Core
  <- Snapshot / SimulationEvent
Presentation (MapRenderer, UnitView, BuildingView, HUD)
  -> read-only view of state
```

Rules:
- UI never mutates a `UnitState` directly.
- Every player action is a serializable command.
- Core uses plain IDs and value types (`int`, structs, arrays), not Godot `Node`, `Vector3`, `Resource`.
- Fixed simulation tick; rendering interpolates between states. Do not tie simulation speed to frame rate.
- Determinism is a goal for replay/tests; lockstep/netcode is deferred.

## Map model

Use a **2D logical cell grid + 3D orthographic presentation**, not a physics terrain or NavMesh.

Logical data (Core):
- `MapGrid`: width, height, cell array/chunks
- Per cell: terrain id, height level, passability flags, overlay, occupant/footprint owner
- Buildings: footprint, owner, state; units: cell position, path, order state
- Separate layers: fog/shroud, waypoints, pre-placed objects, triggers (later)

Presentation data (Godot):
- `Camera3D` with `ProjectionType = Orthogonal`, fixed yaw/pitch/zoom.
- Terrain chunks (16x16 or 32x32 cells) merged with `ArrayMesh`/`SurfaceTool`; one `MeshInstance3D` per chunk, not per cell.
- Repeated props/ore/trees via `MultiMeshInstance3D`; texture atlas/material batching.
- Picking: screen ray -> logical ground plane -> cell; avoid per-cell physics bodies.
- Height/cliffs are discrete cell features first; continuous terrain heightmaps (e.g. Terrain3D) are out of scope for RA2-style maps.

Intermediate map format (proposal, freeze before coding):

```json
{
  "schema_version": 1,
  "map_id": "sample",
  "width": 64,
  "height": 64,
  "cell_size_m": 4.0,
  "cells": [
    {"x": 0, "y": 0, "terrain": "grass", "height": 0, "flags": ["walkable"]}
  ],
  "buildings": [],
  "units": [],
  "waypoints": []
}
```

`cell_size_m` and exact height encoding must come from real map data; the example above is a schema placeholder, not a project decision.

## Pathfinding and placement

- Grid A* (Godot `AStarGrid2D` may be used behind a Core interface, but the preferred reference implementation lives in pure Core and is unit-tested).
- Building placement validates footprint cells, terrain, occupancy, and base adjacency.
- Units: 1x1 logical cell first; larger units use clearance/footprint rules later.
- Dynamic obstacles and building occupancy update the grid; path requests are queued per tick.
- Large-scale performance (thousands of units) is deferred: add path caching/hierarchical search/flow fields only after profiling.

## Rendering and assets

- Existing `.glb` files are imported per selected slice asset, not all 631 at once.
- `.glb` is glTF Y-up; model source convention is Blender Z-up; check orientation and scale at import.
- Prefer one merged mesh per terrain chunk; use MultiMesh for repeated props.
- Shader work is deferred; start with simple materials and flat colors.
- Asset inventory is frozen at `data/assets/asset_inventory.json`; import sync is a later tool (`tools/AssetSync`).

## Server later (dependencies only, no code now)

- ASP.NET Core project under `server/RedAlert.Server`.
- Hosts authoritative `RedAlert.Core`; receives commands, advances fixed tick, broadcasts snapshots/events.
- Transport: WebSocket/SignalR or gRPC chosen after client protocol shape is stable.
- Protocol DTOs live in `RedAlert.Protocol`; no transport-specific types in Core.
- Auth/lobby/persistence/matchmaking are server-phase concerns.

## Non-goals / anti-patterns

- No per-cell or per-unit Godot nodes for simulation state.
- No Godot physics for unit movement or terrain collision.
- No `NavigationServer3D` NavMesh as the primary RA2 pathfinder.
- No runtime parsing of raw `.mpr/.yrm` or INI files; convert offline.
- No server code before the local vertical slice is stable.
- No premature ECS, networking, shader or terrain-system work.

## Open decisions

- Godot target platform: desktop only first; confirm if Web export is required (Godot .NET Web has limitations).
- Exact cell size, projection angle and map chunk size after a real map sample is parsed.
- Fixed tick rate for simulation (choose after prototype; keep it configurable).
- Whether Core pathfinding wraps `AStarGrid2D` or is fully custom; keep the interface in Core either way.
