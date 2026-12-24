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
- [ ] Raw RA2/YR rules + one map sample (not present; M2 uses route B `custom:m2_slice_v1`, see `docs/rules.md`).
- [x] M1 graybox Steps 1–5 completed and frozen: deterministic Core/Protocol, 31 tests passing, Godot graybox client verified (V01–V08).
- [x] M2 vertical slice implementation and acceptance complete: 61 automated tests pass, 0 warnings, Godot headless/windowed startup smoke clean, V01–V09 interactive acceptance passed (custom-slice data baseline); frozen as tag `m2`.

## Working docs

Start with `docs/scope.md`, then `docs/tech_architecture.md`. M1 is complete and frozen; do not add features to it. M2 work happens on `feat/m2-implementation` and merges back to `main` only after acceptance.

M1 execution docs (on `main`):
- `docs/m1_plan.md` — 目标、范围、冻结类型契约、完成定义
- `docs/m1_dev_steps.md` — 分步骤开发清单与每步验收判据
- `docs/m1_test_steps.md` — xUnit 用例清单、确定性门与灰盒手动测试

M2 execution docs (this branch; M2a data/core, M2b assets/playable):
- `docs/m2_plan.md` — 第 0 节分支约定、目标、数据口径决策门、扩展类型契约、完成定义
- `docs/m2_dev_steps.md` — M2a Step 1–5 与 M2b Step 6–8 开发清单
- `docs/m2_test_steps.md` — 30 条新增用例、M1 回归门与 V01–V09 手动验收
