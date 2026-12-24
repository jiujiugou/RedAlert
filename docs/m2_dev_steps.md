# M2 开发步骤（M2a / M2b 分段执行）

Status: Steps 1–8 complete and frozen as tag `m2` — 2026-12-24
总纲与类型契约见 `docs/m2_plan.md`（含第 0 节分支与版本控制约定），测试细则见 `docs/m2_test_steps.md`，验收目标见 `docs/vertical_slice.md`。

执行原则：**先 M2a 后 M2b；M2a 不开 Godot、纯 xUnit 验完规则闭环才进 M2b。** 每步完成后跑对应测试并确认 0 error / 0 warning；本分支所有改动不得落到 `main`。

---

## M2a — 数据与规则核心（不开 Godot）

### Step 1 — 数据口径拍板 + schema 冻结 + 离线转换器

**目标**：消除 `docs/rules.md` 的数据缺口，产出可被 Core 加载的权威规则表与切片地图。

**决策动作（必须先做）**

1. 在路线 A（原版 `rulesmd.ini` / `artmd.ini` + 地图，放 `data/raw/`）与路线 B（自制简化表，标注 `custom:m2_slice_v1`）之间二选一。
2. 同步更新 `docs/rules.md` 的 Status、来源优先级与切片规则表，明确本项目的实际口径；勾选或说明 `README.md` 的 Raw 文件项。
3. 冻结 `rules.json` 字段名与 `schema_version = 1`（见 `docs/m2_plan.md` 第 4 节），冻结后 M2b 不得改名。

**产出文件**

```text
data/rules/rules.json
data/maps/slice_64x64.json
tools/RuleConverter/...（路线 A：INI 解析；路线 B：custom 表生成器 + 校验）
```

**实现要点**

- 切片规模严格对齐 `docs/vertical_slice.md`：5 建筑（`a_construction_yard`、`a_power_plant`、`a_ore_refinery`、`a_barracks`、`a_war_factory`）、3 单位（`a_rifleman`、`a_rocket`、`a_ore_truck`）、1 个静态敌方目标、1 种矿格。
- 每条规则值必须带 `provenance` 字段；路线 A 写 `rulesmd.ini:[Section]/Key` 等真实路径，路线 B 写 `custom:m2_slice_v1`。缺 provenance 视为数据错误。
- `footprint` 只来自 `rules.json`，**不得从 `data/assets/asset_inventory.json` 的 `dimensions_m` 推导**（文档已明确禁止）。
- `slice_64x64.json` 沿用 M1 `MapGrid` 结构，追加 `ore_cells`、出生点、静态敌方目标位置；矿格分布可复现（固定 seed 或显式坐标表）。

**对应测试**：R01–R05、A01–A02。

**完成判据**：`rules.json` 通过 schema 与 provenance 校验；`docs/rules.md` 口径已更新；地图可由 `MapGrid` 加载。

---

### Step 2 — RulesDatabase 强类型加载与校验

**目标**：Core 以强类型读取规则表，缺字段/坏值在加载期直接失败。

**产出文件**：`src/common/Core/RulesDatabase.cs`

**实现要点**

- 用 `System.Text.Json` 反序列化为 `UnitSpec` / `BuildingSpec` / `WeaponSpec`（不依赖 Godot）。
- 加载期校验：ID 唯一、Cost/BuildTicks/Strength ≥ 0、Footprint 宽高 > 0、所有 `Prerequisites` 与 `WeaponId` 存在、每条记录 provenance 非空。
- 失败抛出带字段路径的明确异常，不允许静默填默认值。

**对应测试**：R01–R05。

**完成判据**：合法表加载成功；任一非法表加载即抛异常并指出字段。

---

### Step 3 — 经济与电力系统

**目标**：矿车采集/卸货、资金变动、电力生产/消耗与低电状态进入 Core。

**产出文件**：`src/common/Core/EconomySystem.cs`，扩展 `Simulation.cs`

**实现要点**

- `OreCells` 为可消耗格：矿车抵达矿格执行 `HarvestCommand`，每 tick 按固定速率装载至 `OreCapacity`，矿格储量递减至耗尽后变为普通可走格。
- 矿车满载后寻路回最近已建成精炼厂（按 `Id` 升序打破平局），抵达后卸货，`Credits += 卸货量`，发出 `SimulationEvent("harvester_unloaded", ...)`。
- `PowerProduced` / `PowerConsumed` 由已建成建筑汇总；`PowerConsumed > PowerProduced` 时 `LowPower = true`，生产速度按规则表系数降低（系数写在 `rules.json`，不硬编码）。
- 建造/生产扣费在命令执行时校验余额，不足返回 `CommandResult(false, "insufficient_credits")`，状态零变更。

**对应测试**：E01–E07。

**完成判据**：采集→满载→回炉→加钱闭环实测通过；低电影响生产；余额不足不产生副作用。

---

### Step 4 — 生产队列与前置校验

**目标**：建筑建造流程与单位训练流程数据驱动、可取消、有明确时间成本。

**产出文件**：`src/common/Core/ProductionSystem.cs`，扩展 `Simulation.cs`

**实现要点**

- `StartProductionCommand` 按 `ItemTypeId` 查 `RulesDatabase`：校验前置建筑已建成、余额足够、队列未满；通过则扣费并创建 `ProductionSnapshot(QueueKey, ItemTypeId, 0, BuildTicks)`。
- 每 tick 推进所有队列（按 `QueueKey` 字典序，保证确定）；`LowPower` 时按规则系数减速。
- 建筑完成时在 `Origin` 调用 M1 的 `CanPlaceFootprint` 再校验一次（防止建造期间被占用），通过后 `SetOccupancy` 并生成 `BuildingState`；失败则退款并发出拒绝事件。
- 单位完成时在建造场/兵营/战车工厂附近找第一个可走空格生成 `UnitState`（搜索顺序固定，保证确定）。
- `CancelProductionCommand` 按规则退还部分或全部费用（比例在 `rules.json` 中定义）。

**对应测试**：Q01–Q07。

**完成判据**：扣费、前置、建造时间、占位二次校验、取消退款全部通过；非法命令零副作用。

---

### Step 5 — 战斗与击毁 + M2a 验收门

**目标**：单位可攻击静态目标并造成基于武器/护甲的伤害，击毁后释放占用。

**产出文件**：`src/common/Core/CombatSystem.cs`，扩展 `Simulation.cs`

**实现要点**

- `AttackCommand` 校验目标存在、非友军、在射程内；不在射程则先寻路至射程内再开火。
- 每 tick 按 `ReloadTicks` 计时开火，伤害 = `Damage * ArmorMultiplier[target.Armor]`，扣减 `Hp`；`Hp <= 0` 时移除实体、建筑调用 `ClearOccupancy`、发出 `SimulationEvent("entity_destroyed", ...)`。
- 固定 tick 内结算顺序确定：先按 `Id` 升序处理移动，再按 `Id` 升序处理开火。
- 击毁静态敌方目标触发 `Victory` 事件（胜负条件的最小实现）。

**M2a 验收门（必须全部通过才进 M2b）**

```bash
cd D:/Code/RedAlert
dotnet build RedAlert.sln -c Debug
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug
```

- M1 的 31 条用例**全部不退化**（尤其 D03–D06 确定性门）
- M2 的 R/E/Q/B 组用例全部通过
- 静态检查 `BOUNDARY_OK` / `NO_PACKAGES_OK`（同 `docs/m1_test_steps.md` 第 4 节）

---

## M2b — 资产与可玩切片

### Step 6 — AssetSync 同步切片资产

**目标**：只把切片需要的模型复制进客户端，并核验轴向与尺度。

**产出文件**：`tools/AssetSync/...`、`src/desktop/assets/manifest.json`、`src/desktop/assets/models/...`

**实现要点**

- 同步清单严格取自 `docs/asset_pipeline.md` 第 84 行：8 个 P0 建筑/单位（5 建筑 + 3 单位）、选定地形瓦片、`fx_explosion_small/medium/large`。**禁止全量复制 631 个**。
- 生成 `manifest.json`：`asset_id -> res://assets/models/<id>.glb` 与预期尺寸（来自冻结清单 `dimensions_m`）。
- 导入 Godot 后抽检：模型 +X 朝前、地面贴合 y=0、1 BU = 1 m；若出现躺倒或缩放异常，先修导入变换再进 Step 7。

**对应测试**：A03–A04、V01。

**完成判据**：manifest 与磁盘文件一一对应；8 个模型方向/尺度正确；无越界资产。

---

### Step 7 — Protocol 扩展 + 客户端接模型与 HUD

**目标**：把 M2a 的规则能力暴露给玩家操作。

**产出文件**：`src/common/Protocol/` 追加 DTO、`src/desktop/scripts/World/AssetLoader.cs`、`src/desktop/scripts/UI/Hud.cs`，扩展 `InputController.cs` / `EntityView.cs` / `LocalGameSession.cs`

**实现要点**

- `LocalGameSession.DrainEvents()` 转发 Core 事件；`EntityView` 按新 Snapshot 字段渲染 `OreCells`、矿车载量、生产进度、建筑血条与低电提示。
- `InputController` 追加：右键矿格发 `HarvestCommand`、右键敌方单位/目标发 `AttackCommand`、建造栏与训练快捷键发 `StartProductionCommand`、ESC 取消建造/选择。
- 建造预览使用 `rules.json` 的真实 `Footprint` 与 `MapGrid.CanPlaceFootprint`，绿/红反馈；不合法时点击无效。
- `Hud.cs` 显示 `Credits`、`PowerProduced / PowerConsumed`（低电高亮）、当前选中对象信息与生产队列进度。
- 客户端仍不持有任何规则：费用、前置、建造时间、伤害全部来自 Core 快照与命令结果。

**对应测试**：V02–V08。

**完成判据**：9 条核心闭环全部可在窗口内操作完成，控制台 0 error / 0 warning。

---

### Step 8 — M2 整体验收与冻结

**执行**

1. 按 `docs/m2_test_steps.md` 跑完全部自动测试与 V01–V09 交互检查。
2. 按 `docs/vertical_slice.md` 的 Acceptance checklist 逐条勾选。
3. 检查越界：`git status --short` 无 M3/M4 产物，`src/desktop/assets/` 只有切片子集。
4. 将 `docs/m2_plan.md` 状态改为 `done`，`README.md` 更新里程碑；启动 M3 内容扩展规划。

**完成判据**：DoD 全勾；M2 冻结后不再追加新单位/新阵营。

---

## 禁止事项（每步适用）

- 不在 `rules.json` 冻结前写经济/生产/战斗代码，不把数值硬编码进 Core。
- 不把 `dimensions_m` 当 `Footprint`；不导入 631 个 GLB；不做 AI、音效、动画、服务器。
- 不改变 M1 的确定性约束：Core 禁止 `GD.Randf` / `DateTime.Now` / `System.Random` / 裸 Dictionary 枚举顺序。
