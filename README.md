# RedAlert

Client-first RTS project in the Red Alert 2 / Yuri's Revenge style.

- Engine/client: Godot 4.8 (.NET/C#), `src/desktop/project.godot`.
- Simulation core: plain C# in `src/common/Core` (no Godot dependency).
- Shared contracts: `src/common/Protocol`.
- Offline data tools: `tools/`.
- Server: planned only, `src/server/README.md` (placeholder, no implementation).
- Launch: `start_game.bat` (points to `src/desktop/project.godot`).

## Directory organization

```text
src/
  common/                 pure C# deterministic core + shared contracts
    Core/                 Simulation, World, Entities, Economy, Combat, Visibility, Ai, Rules
    Protocol/             Commands, Snapshots, IGameSession
  desktop/                Godot 4.8 client project (project.godot, scenes, scripts, assets)
  server/                 future server placeholder
data/                     rules, maps, AI profiles, frozen inventory
  ra2_assets/             frozen 631-model source root (binaries backed up separately; metadata tracked)
  ra2_maps/               RA2 map conversion data (raw/converted/godot)
  assets/                 frozen asset inventory
tools/AssetSync/          M9 pipeline: syncs 21 selected GLBs into src/desktop/assets
tests/                    xUnit test suite (106 tests)
tools/                    offline sync, SFX generation, converters
docs/                     scope, architecture, pipeline, milestone plans and acceptance
```

See `docs/tech_architecture.md` for the functional module → directory mapping.

## Phase 0 status

- [x] Git backup: `D:\Code\RedAlert_Backups\RedAlert_pre_phase0_20261224-001627`.
- [x] Project skeleton and solution.
- [x] Frozen asset inventory: `data/assets/asset_inventory.json`, `docs/asset_inventory.csv`.
- [x] Startup docs: `docs/scope.md`, `rules.md`, `tech_architecture.md`, `asset_pipeline.md`, `vertical_slice.md`.
- [ ] Raw RA2/YR rules + one map sample (not present; M2 uses route B `custom:m2_slice_v1`, see `docs/rules.md`).
- [x] M1 graybox Steps 1–5 completed and frozen: deterministic Core/Protocol, 31 tests passing, Godot graybox client verified (V01–V08).
- [x] M2 vertical slice implementation and acceptance complete: 61 automated tests pass, 0 warnings, Godot headless/windowed startup smoke clean, V01–V09 interactive acceptance passed (custom-slice data baseline); frozen as tag `m2`.
- [x] M3 single-player MVP implemented and accepted on `feat/m3-implementation`: 106 automated tests pass (M1 31 + M2 30 + M3 45), 21 runtime models, 13 deterministic synthetic SFX, 2 skirmish maps, Normal AI, shroud/fog, minimap, HUD/menu/pause/result flow, procedural presentation; Godot 0 error/warning and MV13 60+ unit performance gate passed. Merged into `main` (`5427db3`) and pushed; `m3` tag not created.

## Working docs

Start with `docs/scope.md`, then `docs/tech_architecture.md`. M1 and M2 are complete and frozen; do not add features to them. M3 is **Single-player MVP** (accepted and merged into `main` at `5427db3`); M4 is post-MVP Server/Multiplayer. Future milestones should use a feature branch and merge back to `main` only after acceptance and explicit user request.

M1 execution docs (on `main`):
- `docs/m1_plan.md` — 目标、范围、冻结类型契约、完成定义
- `docs/m1_dev_steps.md` — 分步骤开发清单与每步验收判据
- `docs/m1_test_steps.md` — xUnit 用例清单、确定性门与灰盒手动测试

M2 execution docs (M2a data/core, M2b assets/playable):
- `docs/m2_plan.md` — 第 0 节分支约定、目标、数据口径决策门、扩展类型契约、完成定义
- `docs/m2_dev_steps.md` — M2a Step 1–5 与 M2b Step 6–8 开发清单
- `docs/m2_test_steps.md` — 30 条新增用例、M1 回归门与 V01–V09 交互验收

M3 execution docs (M3a data/loader, M3b core AI/fog/skirmish, M3c assets/client/MV):
- `docs/m3_plan.md` — M3 Single-player MVP 总纲、决策默认值、数据/类型契约与完成定义
- `docs/m3_dev_steps.md` — M3a/M3b/M3c Step 1–12 开发顺序与完成判据
- `docs/m3_test_steps.md` — 45 条新增测试、确定性门、P1 视觉门、MV01–MV13 与性能验收
