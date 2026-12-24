# M2 实施总纲（Vertical Slice）

Status: done — M2 frozen as tag `m2` — 2026-12-24
前置：`docs/m1_plan.md` 已完成并冻结；`docs/vertical_slice.md` 为验收目标；`docs/rules.md`、`docs/asset_pipeline.md` 为数据与资产依据。

## 0. 分支与版本控制约定

- M2 的全部文档与代码只在 `feat/m2-implementation` 上推进；`main` 保持 M1 冻结基线（`m1` tag 钉在 `0088f99`），不写入 M2 产物。
- M2 三份执行文档从 `0088f99` 中移出：`main` 在 `345ec42` 删除了它们，本分支保留并继续维护。将来把本分支合回 `main` 时，会出现 modify/delete 冲突，**一律保留本分支的文档版本**，不要接受 main 的删除。
- M1 若发现 bug：从 `main` 切 `hotfix/...` 修复，合回 `main` 后再 `git merge main` 同步进本分支；不移动 `m1` tag。
- M2 验收通过后：`git switch main && git merge --no-ff feat/m2-implementation && git tag -a m2 -m "M2 vertical slice"`，再推送 `main` 与 `m2` tag。M3/M4 沿用同一模式，各自从 `main` 切 `feat/m3-...` / `feat/m4-...`。

## 1. 目标与定位

M2 把 M1 的灰盒骨架变成**第一个能玩一局、能录屏写进简历的垂直切片**：

- 一张 64×64 小地图、盟军单阵营、P0 模型外观、真实规则表驱动。
- 核心闭环：放置建造场 → 发电厂 → 矿石精炼厂/矿车采集 → 收入增长 → 兵营/战车工厂 → 生产单位 → 框选移动 → 攻击摧毁一个静态敌方目标。
- 硬约束不变：Core 纯 C# 确定性、固定 tick、客户端只发命令读快照、规则数据驱动而非硬编码。

**M2 不做**：完整 RA2、全部 631 资产、多阵营/海空军/超级武器、任务脚本、AI、音效、最终 UI 与动画、服务器联机（属 M3/M4）。

## 2. 分段结构

| 段 | 范围 | 验收方式 | 是否开 Godot |
|---|---|---|---|
| **M2a — 数据与规则核心** | 数据口径拍板、`rules.json` schema 冻结、离线转换器、Core 经济/电力/生产/战斗扩展 | 纯 xUnit，M1 的 31 条用例不退化 + M2 新增用例全绿 | 否 |
| **M2b — 资产与可玩切片** | `AssetSync` 同步 8 个 P0 GLB、Protocol 扩展、客户端接模型与 HUD、全流程验收 | xUnit 全绿 + V01–V09 交互可玩验收 | 是 |

这样切的理由：M2 最大的风险是规则表口径和 schema 设计，M2a 能在不开画面的情况下把规则闭环验干净，避免铺到画面才发现数值结构不对。

## 3. 数据口径决策门（M2a Step 1 必须拍板）

`docs/rules.md` 要求「不编造 RA2 数值，每个值记录来源文件与字段路径」，但实测现状：

- `data/raw/` 为空，仓库无 `rulesmd.ini` / `artmd.ini` / `.mpr/.yrm`；
- `ra2_explorer_data/data/entities/zh-CN/` 里**没有** 8 个 P0 占位资产对应的实体 JSON；
- `data/assets/asset_inventory.json` 中 5 座 P0 建筑 `footprint.source = pending_p0_source_mapping`（值为 `null`），3 个单位 `footprint.source = inferred_unit`（1×1 占位）。

因此**没有原版数值可以直接抄**，必须二选一，再写进 `docs/rules.md`：

| 路线 | 条件 | 做法 | provenance 写法 |
|---|---|---|---|
| **A. 原版提取** | 用户提供自有 RA2/YR 的 `rulesmd.ini`、`artmd.ini` 与一张地图 | `tools/RuleConverter` 离线解析，P0 占位映射到真实 RA2 `RuleID` | `"rulesmd.ini:[Section]/Key"`、`"artmd.ini:Foundation="` |
| **B. 自制简化表** | 无原版文件 | 手写一份精简规则表，明确标注为自制 | `"custom:m2_slice_v1"` |

两条路线**共用同一份 `rules.json` schema 与 `RulesDatabase` 加载器**，Core 代码零差异；仅数值与 provenance 不同。混用（一部分写原版、一部分凭记忆凑）严格禁止。

同时拍板 `docs/tech_architecture.md` 的遗留决策：目标平台默认桌面单机（Godot C# 目前不能导 Web）；基线版本在无原版文件时记为 `custom-slice`，不宣称 RA2 或 YR。

**禁止把模型尺寸当 footprint**：P0 建筑实测尺寸（Blender 轴，米）为建造场 24.2×22.0、发电厂 14.075×12.0、精炼厂 20.25×16.25、兵营 12.262×10.06、战车工厂 22.0×18.4；单位步枪兵高 1.855、火箭兵高 1.855、采矿车 8.034×3.21×3.428。这些尺寸仅用于 `AssetSync` 校验渲染尺度，`docs/rules.md` 明确禁止从模型尺寸推导 `Foundation`。

## 4. 冻结的类型契约（在 M1 契约上扩展）

### `src/common/Protocol` 追加

```csharp
public sealed record StartProductionCommand(int OwnerId, string ItemTypeId) : Command;
public sealed record CancelProductionCommand(int OwnerId, string QueueKey) : Command;
public sealed record HarvestCommand(int UnitId, GridPos OreCell) : Command;
public sealed record AttackCommand(int UnitId, int TargetEntityId) : Command;

public readonly record struct ResourceSnapshot(
    int Credits, int PowerProduced, int PowerConsumed, bool LowPower);

public readonly record struct ProductionSnapshot(
    string QueueKey, string ItemTypeId, int ProgressTicks, int TotalTicks);

public sealed record SimulationEvent(
    int Tick, string Kind, int EntityId, string Detail);

public sealed record SimulationSnapshot(
    int Tick,
    int MapWidth,
    int MapHeight,
    GridPos[] BlockedCells,
    GridPos[] OreCells,
    UnitSnapshot[] Units,
    BuildingSnapshot[] Buildings,
    ProductionSnapshot[] ProductionQueues,
    ResourceSnapshot Resources);
```

`UnitSnapshot` 在 M1 基础上追加 `int OreLoad`；`BuildingSnapshot` 追加 `bool DockedHarvester`。`IGameSession` 追加 `IReadOnlyList<SimulationEvent> DrainEvents()`。

### `src/common/Core` 追加

```csharp
public sealed record UnitSpec(
    string Id, string DisplayName, int Cost, int BuildTicks, int Strength,
    int SpeedCellsPerTick, string Armor, string WeaponId,
    string[] Prerequisites, int SightCells, int OreCapacity);

public sealed record BuildingSpec(
    string Id, string DisplayName, int Cost, int BuildTicks, int Strength,
    Footprint Footprint, int PowerProduced, int PowerConsumed,
    string[] Prerequisites, string ProducesItemId, string ProducesQueueKey);

public sealed record WeaponSpec(
    string Id, int Damage, int RangeCells, int ReloadTicks,
    IReadOnlyDictionary<string, float> ArmorMultiplier, string Provenance);

public sealed class RulesDatabase
{
    public IReadOnlyDictionary<string, UnitSpec> Units { get; }
    public IReadOnlyDictionary<string, BuildingSpec> Buildings { get; }
    public IReadOnlyDictionary<string, WeaponSpec> Weapons { get; }
    public static RulesDatabase Load(string jsonPath);   // 缺字段/缺 provenance 直接抛异常
}
```

`rules.json` 顶层示意（字段名在 M2a-1 拍板后冻结，不得在 M2b 中途改名）：

```json
{
  "schema_version": 1,
  "baseline": "custom-slice | ra2 | yr",
  "cell_size_m": 4.0,
  "tick_hz": 20,
  "buildings": [
    { "id": "a_construction_yard", "cost": 0, "build_ticks": 0, "strength": 1000,
      "footprint": { "width": 3, "depth": 3 }, "power_produced": 0, "power_consumed": 0,
      "prerequisites": [], "provenance": "custom:m2_slice_v1" }
  ],
  "units": [],
  "weapons": []
}
```

> 上表数值仅为字段示意，不是原版 RA2 数值，也不得直接当作定稿使用。

## 5. 文件落地清单

```text
data/rules/rules.json                  # 规则表（M2a-1 产出，带 provenance）
data/maps/slice_64x64.json             # 切片地图：地形/阻挡/矿格/出生点/静态目标
tools/RuleConverter/                   # 路线 A：INI -> rules.json；路线 B：custom 生成器
tools/AssetSync/                       # 8 个 P0 GLB + 选定地形/特效 -> src/desktop/assets + manifest
src/common/Core/
  RulesDatabase.cs
  EconomySystem.cs
  ProductionSystem.cs
  CombatSystem.cs
  Simulation.cs                        # 在 M1 骨架上扩展
src/common/Protocol/                 # 第 4 节追加 DTO
src/desktop/scripts/
  World/AssetLoader.cs                 # 按 manifest 加载 GLB，校验 Y-up 与尺度
  UI/Hud.cs                            # 资源栏、建造栏、选中信息
  Input/InputController.cs             # 追加 Attack / Harvest / 生产快捷键
tests/RedAlert.Core.Tests/
  RulesTests.cs
  EconomyTests.cs
  ProductionTests.cs
  CombatTests.cs
  AssetSyncTests.cs
docs/
  m2_plan.md
  m2_dev_steps.md
  m2_test_steps.md
```

## 6. 完成定义（DoD）

对齐 `docs/vertical_slice.md` 的 Acceptance checklist：

- [x] `dotnet build RedAlert.sln -c Debug` 0 error / 0 warning；`dotnet test` 全绿（M1 31 条 + M2 新增 ≥ 30 条）
- [x] 9 条核心闭环在客户端实测跑通（见 `docs/m2_test_steps.md` V01–V09）
- [x] 非法建造不扣费、不重叠；单位不穿建筑与阻挡格
- [x] 矿车满载回精炼厂卸货使 Credits 增加；低电影响生产速度
- [x] 生产扣费、校验前置、受建造时间约束；战斗伤害与击毁正常
- [x] 20+ 单位移动无掉帧；Core 仍无 Godot 依赖、画布状态仍由快照驱动
- [x] 每个规则值可追溯到 `rules.json` 的 provenance 字段；`data/raw/` 中原始文件未入库
- [x] `src/desktop/assets/` 只含切片子集（8 个 P0 建筑/单位 + 选定地形/特效），非 631 个

## 7. 风险与应对

| 风险 | 表现 | 应对 |
|---|---|---|
| 数据口径悬而未决 | M2a 卡在 Step 1 | 无原版文件就直接走路线 B 并改 `docs/rules.md`，不无限等 |
| P0 footprint 未定 | 建造占位与模型尺寸对不上 | 由 `rules.json` 唯一决定，禁止从 `dimensions_m` 推导 |
| glTF 轴向 | Blender Z-up 导出为 glTF Y-up，模型可能躺倒或朝错 | `AssetSync` 做一次导入并截图核验 +X 朝前/Z 向上 |
| M1 确定性被破坏 | 加经济/战斗后双跑哈希不一致 | 每步跑 M1 的 D03–D06 回归，禁止引入时间/随机全局源 |
| 范围膨胀 | 想顺手加 AI、音效、更多单位 | 一律记入 M3，不进 M2 分支 |
