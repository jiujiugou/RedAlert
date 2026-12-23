# RedAlert

Client-first RTS project in the Red Alert 2 / Yuri's Revenge style.

- Engine/client: Godot 4.8 (.NET/C#), `game/project.godot`.
- Simulation core: plain C# in `src/RedAlert.Core` (no Godot dependency).
- Shared contracts: `src/RedAlert.Protocol`.
- Offline data tools: `tools/`.
- Server: planned only, `server/README.md`.

## Phase 0 status

- [x] Git backup: `D:\Code\RedAlert_Backups\RedAlert_pre_phase0_20261224-001627`.
- [x] Project skeleton and solution.
- [x] Frozen asset inventory: `data/assets/asset_inventory.json`, `docs/asset_inventory.csv`.
- [x] Startup docs: `docs/scope.md`, `rules.md`, `tech_architecture.md`, `asset_pipeline.md`, `vertical_slice.md`.
- [ ] Raw RA2/YR rules + one map sample (needed before data-driven milestones).
- [ ] M1 graybox implementation.

## Working docs

Start with `docs/scope.md`, then `docs/tech_architecture.md`. No gameplay code exists yet.
