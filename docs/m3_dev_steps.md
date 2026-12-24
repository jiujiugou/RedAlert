# M3 开发步骤（M3a / M3b / M3c 分段执行）

Status: acceptance complete — Step 1–12 executed — 2026-12-24
总纲、数据口径与冻结契约见 `docs/m3_plan.md`（含第 0 节分支与版本控制约定），测试与验收细则见 `docs/m3_test_steps.md`。

执行原则：**先 M3a 后 M3b 再 M3c；M3a/M3b 不开 Godot，纯 xUnit 验完规则、数据、多 owner、雾、胜负与 AI 后才进入表现层。** 每步完成后跑对应测试并确认 0 error / 0 warning；本分支所有改动不得落到 `main`。未经用户明确要求不 commit / push / merge / tag。

---

## M3a — 规格、内容数据与加载器（不开 Godot）

### Step 1 — M3a 决策门 + 内容数据冻结

**目标**：按 `docs/m3_plan.md` 第 4 节逐项确认默认路线并写入可加载的数据；不写 Core 运行时逻辑。

**决策动作（必须先做）**

1. 确认规则路线 B：新建 `data/rules/m3_rules.json`，不改 M2 `data/rules/rules.json`；`baseline="custom-m3-mvp"`，顶层与每条记录 provenance 为 `custom:m3_mvp_v1`。若用户提供自有 `rulesmd.ini`/`artmd.ini`，先按 `docs/m3_plan.md` 改走路线 A 并记录真实路径，不得混合口径。
2. 冻结 8 建筑、6 单位、6 武器 ID 与成本/时间/前置/电力/武器参数；建筑明确写 `weapon_id`、`sight_cells`、`ore_bonus_percent`，`sight_cells > 0`，只有防御建筑 `gapill` 有武器。
3. 确认 P1 资产候选 `gapill`/`gatech`/`gaorep` 与 M3c Step 9 视觉门；确认程序化动画 + 既有 FX、合成 SFX 路线。
4. 冻结两张地图尺寸 `m3_twin_basins`（64×64）、`m3_iron_crossing`（96×96）与 AI profile 字段名/初始值。
5. 所有值必须是自制值或真实提取值并如实写 provenance，不得把自制值伪称原版数值。

**产出文件**

```text
data/rules/m3_rules.json
data/maps/m3_maps.json
data/maps/m3_twin_basins.json
data/maps/m3_iron_crossing.json
data/ai/skirmish_normal.json
```

**实现要点**

- 建筑 footprint 只来自 `m3_rules.json`，不得从 `asset_inventory.json` 的 `dimensions_m` 推导。
- 地图只使用 Skirmish schema：无 `enemy_targets`、无静态胜利目标；初始双方各 1 Construction Yard + 1 Ore Truck + 2 初始战斗单位（`a_rifleman`、`a_rocket`），基地就位、互不重叠。
- 两张地图均满足：双方到最近矿格及到敌方基地/攻击集结区的路径可达；基地/矿区布局等距或镜像公平；实际坐标在本步冻结。
- AI profile 严格按 `docs/m3_plan.md` 第 5.3 节字段与初始 build/train order 写入；`build_order` 中 `a_power_plant` 出现两次表示目标数量 2。
- 地图坐标与 AI 初始值调整必须同步更新测试期望，不得在代码里硬编码兜底。

**对应测试**：`CT01–CT02`、`SM01`、`SM04–SM05`（数据先落盘，加载器在 Step 2 验证）。

**完成判据**：五份数据文件齐全、schema 与 `docs/m3_plan.md` 第 5 节一致；每条规则记录 provenance 非空且口径统一。

---

### Step 2 — M3 数据加载与加载期校验（M3a 验收门）

**目标**：Core 可强类型加载 M3 规则、Skirmish 地图/目录与 AI profile，坏数据在加载期失败并指出字段路径。

**产出文件**

```text
src/common/Core/RulesDatabase.cs       # BuildingSpec 可选字段、扩展校验
src/common/Core/SkirmishMap.cs
src/common/Core/SkirmishMapCatalog.cs
src/common/Core/SkirmishAiProfile.cs
tests/RedAlert.Core.Tests/M3ContentTests.cs
tests/RedAlert.Core.Tests/M3MapTests.cs
tests/RedAlert.Core.Tests/M3AiTests.cs     # 先落 AI01
```

**实现要点**

- `BuildingSpec` 在参数列表末尾追加可选 `string WeaponId = ""`、`int SightCells = 0`、`int OreBonusPercent = 0`；M2 `rules.json` 缺字段时取默认值且行为不变。M3 数据显式提供全部建筑 `sight_cells`。
- 加载期扩展校验：非空 `weapon_id` 必须存在于武器表；`sight_cells`/`ore_bonus_percent` 非负；建筑前置图无环且引用存在；每个单位的 `queue_key` 至少被一座建筑 `produces_queue_key` 提供；非空武器的护甲倍率覆盖全部护甲类型；未知字段/坏值抛带字段路径的异常。
- `SkirmishMap` 解析校验严格按 `docs/m3_plan.md` 第 5.2 节：`schema_version=1`、尺寸 > 0、blocked/ore 不重复、ore 不与 blocked 重叠且 `amount > 0`、初始 owner 仅 `0/1`、每 owner 至少/恰有初始 Construction Yard、初始建筑 footprint 在界内且不与 blocked/ore/其他建筑重叠、初始单位格可走且无占用/重复/冲突（使用最终规则 footprint 与单位 spec）。
- `SkirmishMapCatalog` 读取 `m3_maps.json`，校验 2 个条目、文件存在、宽高与地图文件一致；相对路径只从仓库 `data/maps/` 解析。
- `SkirmishAiProfile` 字段与校验按 `docs/m3_plan.md` 第 5.3 节；所有引用的建筑/单位 ID 必须在规则表中存在并满足角色约束；`build_order` 允许重复。错误带字段路径。
- 所有加载器只使用 `System.Text.Json` 与 BCL，不引入 Godot/第三方包/时间/随机。

**M3a 验收门（必须全部通过才进 M3b）**

```bash
cd D:/Code/RedAlert
dotnet build RedAlert.sln -c Debug
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug
```

- 原 M1/M2 61 条用例保持全绿（含 M2 R02 的 `custom:m2_slice_v1` 口径不变）。
- M3a 新增 11 条：`CT01–CT05`、`SM01–SM05`、`AI01`；全量 **72 条**通过。
- 构建 0 error / 0 warning；边界检查 `BOUNDARY_OK` / `NO_PACKAGES_OK` 成立。

**对应测试**：`CT01–CT05`、`SM01–SM05`、`AI01`。

**完成判据**：合法 M3 数据加载成功；任一非法规则/地图/profile 加载即失败并指出字段路径；两张地图连通且公平。

---

## M3b — Core 多 owner、建筑战斗、雾、胜负与 AI（不开 Godot）

### Step 3 — 多 owner 协议、经济/生产隔离与 Skirmish 初始化

**目标**：Protocol 契约扩展落地，Core 按 owner 隔离资金、电力、生产队列、矿车/卸矿/退款，并可初始化双 owner Skirmish 场景。

**产出文件**

```text
src/common/Protocol/Commands.cs
src/common/Protocol/Snapshots.cs
src/common/Protocol/IGameSession.cs
src/common/Core/Simulation.cs
src/common/Core/EconomySystem.cs
src/common/Core/ProductionSystem.cs
src/common/Core/BuildingState.cs
src/common/Core/UnitState.cs
src/common/Core/Simulation.Skirmish.cs   # 场景初始化（可放在 Simulation.cs 分部类）
tests/RedAlert.Core.Tests/M3OwnershipEconomyTests.cs
tests/RedAlert.Core.Tests/M3SkirmishTests.cs   # 先落 SK01–SK02
```

**实现要点**

- Protocol 严格按 `docs/m3_plan.md` 第 6.1 节：`MoveUnitCommand`/`HarvestCommand`/`AttackCommand` 末尾追加 `int OwnerId = 0`；`IGameSession.ViewerOwnerId`；`UnitSnapshot.AttackTargetId`、`ProductionSnapshot.OwnerId`、`SimulationEvent.OwnerId/TargetEntityId`、`SimulationSnapshot.ViewerOwnerId/MatchOutcome/Visibility` 均以末尾可选参数追加，M2 构造与调用不破坏。
- `MoveUnitCommand`/`HarvestCommand`/`AttackCommand` 校验并执行 `unit.OwnerId == command.OwnerId`；`PlaceBuildingCommand` 继续仅 graybox，Slice/Skirmish 规则会话拒绝 `unsupported_command`；`StartProductionCommand`/`CancelProductionCommand` 使用 `command.OwnerId` 的 owner 状态。
- owner 隔离必须覆盖：credits、电力汇总/低电、低电减速、所有生产队列、扣费、取消退款、建筑完成退款、单位生产完成、矿车采集/自动回寻精炼厂/卸矿收入。队列按 `OwnerId` 升序再 `QueueKey` 字典序处理（M2 单 owner 顺序不变）。
- 卸矿只选择同一 owner 的已建成精炼厂；生产单位在所属 owner 的生产者附近按确定规则找生成格；生产快照带 `OwnerId` 并排序稳定。
- `Simulation` 显式实现 `IGameSession.ViewerOwnerId = 0`；`GetResources(ownerId)`、`CreditsFor(ownerId)`；`Credits` 保留为 owner 0。
- `CreateSkirmishScenario(rules, map, aiProfile = null, startingCredits = null)` 初始化双方实体、矿量、初始资源与队列；`startingCredits` 为 null 用 `rules.StartingCredits`，非 null 须 ≥ 0 且双方同值；初始 owner 数据来自地图。`aiProfile` 参数签名先随契约落地，AI 决策接入在 Step 7；Step 3–6 测试使用 `aiProfile=null`，本步不实现胜负与雾。
- 保持 M1/M2 `CreateGrayboxScenario`/`CreateSliceScenario` 语义与 `HasVictory` 不变。

**对应测试**：`OE01–OE05`、`OE08`、`SK01–SK02`。

**完成判据**：双 owner 经济/生产互不串扰；非法所有权命令零副作用；M2 原 61 条仍全绿。

---

### Step 4 — 防御建筑战斗与 Ore Purifier

**目标**：建筑武器自动开火与矿石净化收入加成进入 Core，仍按 owner 隔离且可确定性重放。

**产出文件**

```text
src/common/Core/BuildingState.cs      # WeaponId / AttackCooldown 等
src/common/Core/CombatSystem.cs
src/common/Core/EconomySystem.cs      # 卸矿加成
src/common/Core/Simulation.cs         # tick 建筑开火结算
tests/RedAlert.Core.Tests/M3BuildingCombatTests.cs
tests/RedAlert.Core.Tests/M3OwnershipEconomyTests.cs   # 补 OE06–OE07
```

**实现要点**

- 建筑建成时从 `BuildingSpec` 读取 `WeaponId`；无武器、未建成/不存在的建筑不开火。每 tick 单位结算之后按建筑 `Id` 升序结算有武器建筑。
- 自动索敌只选射程内的敌方实体（单位与建筑），不攻击友军；最近距离优先，距离相同按 `EntityId` 升序；冷却归零时按现有武器伤害 `Damage * ArmorMultiplier[target.Armor]` 开火。
- 开火发出公共事件 `SimulationEvent("weapon_fired", EntityId=攻击者, TargetEntityId=目标, Detail=weaponId, OwnerId=-1)`；目标 `Hp <= 0` 时移除、建筑清占用（footprint 可重新使用）、发一次 `entity_destroyed`；防御建筑被毁后不再开火。
- Ore Purifier 语义：`maxBonusPercent` 取同一 owner 所有已完成建筑的 `OreBonusPercent` 最大值（不叠加，仅 `gaorep` 需 >0）；卸矿 `gross = OreLoad * CreditsPerOre`，`gain = gross * (100 + maxBonusPercent) / 100` 整数向下取整；仅作用于该 owner 的卸矿，其他 owner/未建成/被毁建筑不加成；`harvester_unloaded` 的 `OwnerId` 为精炼厂 owner。
- M2 slice 无防御建筑、无 bonus 字段值（默认 0），行为保持不变。

**对应测试**：`CB01–CB03`、`OE06–OE07`。

**完成判据**：防御建筑自动开火、冷却、选敌、击毁清占用全部通过；净化器 max + floor 公式和 owner 隔离通过。

---

### Step 5 — Shroud / fog 与观察者投影/事件过滤

**目标**：每 owner 维护 visible/explored，`GetSnapshotFor(owner)` 只投影自己的实体与可见敌军；客户端无法通过快照拿到隐藏敌军。

**产出文件**

```text
src/common/Core/VisibilitySystem.cs
src/common/Core/Simulation.cs          # GetSnapshotFor / DrainEventsFor / 初始视野
tests/RedAlert.Core.Tests/M3FogTests.cs
tests/RedAlert.Core.Tests/M3SkirmishTests.cs   # 补 SK04
```

**实现要点**

- 每 owner 维护 `Visible`、`Explored` 位图/数组；`Explored |= Visible`，`Visible` 每轮重算。
- 视野源：己方单位 `UnitSpec.SightCells`；己方已完成建筑按 footprint 每格到观察格的最小整数平方距离判定，半径 `sight_cells`；`sight = 0` 不贡献（M3 建筑均 >0）；不做地形/建筑遮挡（明确简化）。
- 判定公式 `dx*dx + dy*dy <= sight*sight`，输出按行优先（y 外层、x 内层）稳定排序；场景初始化填充实体后立即计算一次。
- `GetSnapshotFor(viewer)`：始终包含 viewer 全部己方单位/建筑、己方资源与生产队列、非空 `VisibilitySnapshot`；敌军单位仅当所在格 visible 时加入；敌军建筑仅当任一 footprint 格 visible 时加入；敌方资源/队列/隐藏实体不出现；数组均返回副本。
- `GetSnapshot()` 保持全量诊断与 M2 兼容（全部实体/队列、`Visibility=null`、`Resources`/`MatchOutcome` 为 owner 0 视角）。
- `DrainEventsFor(viewer)` 返回 `OwnerId < 0 || OwnerId == viewer`；`DrainEvents()` 保留全量。`GetMatchOutcome(ownerId)` 相对 owner 视角（本步仅 ongoing，Step 6 接入结果）。
- 事件 `OwnerId` 语义：公共事件 `-1`，owner 专属事件写该 owner；移动/生产/战斗结算仍保持确定顺序。

**对应测试**：`FG01–FG06`、`SK04`。

**完成判据**：不同 owner 视野独立；隐藏敌军及其信息不出现在投影；explored 持久而 visible 正确重算；排序/拷贝稳定。

---

### Step 6 — Skirmish 胜负、结束锁定与确定性哈希

**目标**：完整 Skirmish 生命周期可结束并稳定分胜负；固定 tick 顺序、结果事件与状态哈希覆盖 M3 新状态。

**产出文件**

```text
src/common/Core/Simulation.cs          # AdvanceOneTick 顺序、胜负判定、结束锁定
src/common/Core/Simulation.Skirmish.cs # CreateSkirmishScenario 完整化
src/common/Core/StateHasher.cs         # M3 状态纳入哈希
tests/RedAlert.Core.Tests/M3SkirmishTests.cs        # 补 SK03
tests/RedAlert.Core.Tests/M3DeterminismTests.cs     # 先落 DT01 / DT03
```

**实现要点**

- 固定 tick 顺序按 `docs/m3_plan.md` 第 6.2 节：递增 `_tick` → 若进行中且 AI 到期生成命令追加到玩家命令后 → FIFO 执行本 tick 待处理命令（执行时再次校验） → 推进生产 → 单位移动 → 单位结算（攻击优先、docking 其次、harvest） → 建筑自动开火 → 胜负判定/结果事件 → 重算 visible/explored。Step 7 前 AI 步骤为空操作。
- Skirmish：owner 存活建筑数与存活单位数同时为 0 即被淘汰；仅剩一个存活 owner 时其快照 `victory`、其他 `defeat`；全部为 0 为 `draw`；结果事件按 owner 各发一次 `Victory`/`Defeat`/`Draw`（`OwnerId` 为该 owner）。
- 比赛结束后 `ApplyCommand` 返回 `match_over`；`AdvanceOneTick` 不再产生任何游戏动作或重复结果事件；客户端停止推进 tick。M2 slice `IsVictoryTarget` 被毁触发 `Victory`/`HasVictory=true` 语义不变。
- `StateHasher.Compute` 纳入：按 owner 排序的 credits、建筑 `AttackCooldown`/武器状态、生产 order 的 `OwnerId`、各 owner explored/visible、比赛结果与 tick；不包含时间、随机或字典不稳定枚举。哈希对 M3 状态变化敏感且双跑一致。
- 生成 M3 全脚本回归用例（无 AI 的确定性脚本）并确保每 tick 快照/事件/哈希稳定。

**对应测试**：`SK03`、`DT01`、`DT03`。

**完成判据**：胜负/平局/结束后锁定正确，结果事件不重复；M3 状态哈希双跑逐字符一致且对关键变化敏感。

---

### Step 7 — SkirmishAi 纯决策与接入

**目标**：实现确定性、无内部可变状态、经同一 `ApplyCommand` 合法执行的 Normal AI，并接入 tick 起点。

**产出文件**

```text
src/common/Core/SkirmishAi.cs
src/common/Core/SkirmishAiProfile.cs   # 如需补充只读辅助
src/common/Core/Simulation.cs          # tick 起点调用 Decide 并入队
src/common/Core/Simulation.Skirmish.cs # CreateSkirmishScenario 接入 aiProfile
tests/RedAlert.Core.Tests/M3AiTests.cs        # AI02–AI08
tests/RedAlert.Core.Tests/M3DeterminismTests.cs # 补 DT02
```

**实现要点**

- `SkirmishAi(profile, rules, map, ownerId = 1)`；`IReadOnlyList<Command> Decide(SimulationSnapshot ownProjectedSnapshot, int tick)` 无内部可变状态；相同输入逐项相同输出；不读写 Simulation 私有集合、不调用 `ApplyCommand`、不持随机/时间缓存；所有返回命令 `OwnerId=1`（或构造 owner）。
- Simulation 在 tick 起点、执行本 tick 待处理命令之前，仅在比赛进行中且 `_tick % decision_interval_ticks == 0` 时调用 `Decide(GetSnapshotFor(1), tick)`（`_tick` 已自增；默认 interval=10 时首次 tick=10），把命令追加在玩家命令之后；实际执行统一经 `ApplyCommand`，支付 AI 自己 credits 并遵守前置/队列/地形/可见性。
- 决策闭环按 `docs/m3_plan.md` 第 3.4 节：
  1. 按 build_order 目标计数补建（含在建；被毁重建），低电优先补电厂，基地附近按确定扫描顺序找合法 footprint；不满足则等待。
  2. 先保 `desired_harvesters` 个矿车，再按 `max_combat_units` 上限、队列空闲与低计数从 train_order 选单位；`a_medium_tank` 必须等 `gatech` 完成；初始 2 个战斗单位计入上限。
  3. 空闲矿车发采集到快照内最近可达矿格；满载由 Core 自动回己方精炼厂。
  4. 有可见敌军时，空闲战斗单位对最近可见敌军发 `AttackCommand`（同距按 EntityId）；不重复对同一目标发令。
  5. 无可见敌军且己方战斗单位数 ≥ `first_attack_units` 时，每次最多 `attack_wave_size` 个空闲单位向敌方基地附近按固定顺序选取的可达集结格 `MoveUnitCommand`；进入视野后交由攻击规则。
- 信息边界：只能使用自己的投影快照和静态 Profile/Map（基地/阻挡/矿格静态布局）；不得读取实时隐藏敌军；不使用 `GetSnapshot()` 全量视图。
- 所有候选排序、循环与平局裁决稳定；不得使用 `Dictionary` 枚举顺序、`DateTime`、`Random`、`Guid` 或并行。

**对应测试**：`AI01`（回归）、`AI02–AI08`、`DT02`。

**完成判据**：AI 在两张地图上完成合法建造/采集/训练/推进/攻击并可在自动场景击败被动玩家；绝不超经济/无来源生成；双跑确定性一致；无隐藏信息泄露。

---

### Step 8 — M3b 验收门（冻结 Core 契约）

**执行**

```bash
cd D:/Code/RedAlert
dotnet build RedAlert.sln -c Debug
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug
```

**检查项**

- M3b 验收门通过 **103 条**：M1/M2 原 61 + M3a 11（`CT01–CT05`、`SM01–SM05`、`AI01`）+ M3b 31（`CB` 3 条、`OE` 8 条、`FG` 6 条、`SK` 4 条、`AI02–AI08` 7 条、`DT` 3 条）；构建 0 error / 0 warning；`BOUNDARY_OK` / `NO_PACKAGES_OK` 通过。
- `A05–A07` 属 M3c 资产/音频测试，由 Step 9 完成，补齐后最终 106 条（M3a 11 + M3b 31 + M3c 3）。
- 静态核对 Core/Protocol 无 Godot、无时间/非确定随机、无第三方包；AI 无状态直写；所有 AI 命令经过 `ApplyCommand`。
- `SK`/`OE`/`FG`/`CB`/`AI`/`DT` 用例覆盖契约与实际行为一致；M3 契约冻结，M3c 不得暗改字段/语义。
- 此时不开 Godot、不做 UI/音频/FX，不修改 M1/M2 冻结文档。

**完成判据**：Core 侧 103 条全绿且边界检查通过；如失败留在 M3b 修复，不提前做表现层；Step 9 完成后增量到 106 条。

---

## M3c — 资产、客户端、表现与 MVP 验收（开 Godot）

### Step 9 — 21 资产同步、P1 视觉门与合成 SFX

**目标**：客户端只导入 21 个运行时模型，P1 三个候选通过视觉门；生成 13 个确定性 WAV 音效与 manifest。

**产出文件**

```text
tools/AssetSync/sync_assets.py           # 21 个 SELECTED_ASSET_IDS / manifest
src/desktop/assets/manifest.json                # asset_count=21
src/desktop/assets/models/*.glb                 # 严格 21 个
tools/generate_m3_sfx.py
src/desktop/assets/audio/audio_manifest.json
src/desktop/assets/audio/*.wav                  # 13 个
tests/RedAlert.Core.Tests/AssetSyncTests.cs  # A05–A07
```

**实现要点**

- `SELECTED_ASSET_IDS` 严格为：M2 15 个（5 建筑 + 3 单位 + 4 地形 + 3 FX）+ M3 新增 6 个（`a_grenadier`、`a_light_tank`、`a_medium_tank`、`gapill`、`gatech`、`gaorep`）= **21**；禁止导入 P2/P3/全 631。
- manifest 保留 `asset_count=21`、`source_inventory`、`forward_axis=+X`、`up_axis=+Y`、`unit_scale_m=1.0`，每资产记录 kind/phase/res_path/source_glb/dimensions_m/bbox_m；`--check` 校验多/漏/旧文件。
- **P1 视觉门（MANUAL，必须截图记录）**：导入后在相同镜头/比例下检查 `gapill`、`gatech`、`gaorep` 与 P0 资产；不得躺倒、悬空、尺度突兀、基础颜色/明暗不可接受。未过门则先做模型归一化；仍失败则手写 P0 风格替代模型并保留 roster ID，同时在 `docs/asset_pipeline.md`/`docs/m3_plan.md` 记录实际来源与 provenance，然后重跑 A05–A06；禁止带病进入 UI/验收。
- 新增 3 个 P0 单位模型（`a_grenadier`、`a_light_tank`、`a_medium_tank`）同样检查朝向/尺度/贴地。
- `generate_m3_sfx.py` 只生成本地确定性占位 WAV（不下载、不提取 MIX、不调用付费服务）；13 个 id 固定：`ui_click`、`build_start`、`build_complete`、`unit_ready`、`rifle_shot`、`rocket_shot`、`cannon_shot`、`explosion_small`、`explosion_large`、`ore_unload`、`victory`、`defeat`、`error`；manifest 写 `schema_version=1`、`provenance="generated:m3_sfx_v1"`、每个 id → `res://assets/audio/<id>.wav`、格式/时长/字节数/校验哈希。
- 生成器重复执行结果一致（同输入同字节）；不允许随机/时间/机器路径进入 WAV/manifest。

**对应测试**：`A05–A07`（完成 M3 全部 45 条新增、总计 106 条）；视觉门截图在 `docs/m3_test_steps.md` 验收记录中登记（或由验收文档引用留存位置）。

**完成判据**：`python tools/AssetSync/sync_assets.py --check` 输出 `ASSET_SYNC_OK assets=21`；P1/新 P0 模型过视觉门；13 SFX 文件与 manifest 可由测试校验；客户端构建/Godot 导入无 error。

---

### Step 10 — 客户端会话、主菜单、暂停/重开与结果流程

**目标**：从主菜单按地图目录启动 Skirmish，支持暂停、重开、返回菜单、结果覆盖层，清理无残留。

**产出文件**

```text
src/desktop/scripts/Session/LocalGameSession.cs
src/desktop/scripts/Bootstrap/Bootstrap.cs
src/desktop/scripts/UI/MainMenu.cs
src/desktop/scripts/UI/PauseMenu.cs
src/desktop/scripts/UI/ResultOverlay.cs
src/desktop/scripts/UI/Hud.cs          # 资源/选择/队列及后续按钮布局
src/desktop/scripts/Input/InputController.cs  # 菜单/暂停拦截与热键
```

**实现要点**

- `LocalGameSession`：`ViewerOwnerId = 0`；提供从 `SkirmishMapCatalog` 创建 `CreateSkirmishScenario`（含 `skirmish_normal.json` AI）的方法；`SendCommand` 拒绝 `command.OwnerId != ViewerOwnerId`（`invalid_owner`，零副作用）；`GetSnapshot`/`DrainEvents` 只向界面暴露 viewer 投影/过滤事件。
- 启动态：`MainMenu` 从 `m3_maps.json` / 目录填充地图下拉（两个显示名），含 Start Skirmish、Quit；选择地图后创建 session 并加载对应地图；不硬编码地图列表。
- 对局态：paused 时不调用 `AdvanceTick`，只继续渲染；`P` 切换暂停菜单（Resume / Restart / Main Menu）；暂停/菜单时禁用对局输入并拦截鼠标。
- 结果态：由快照 `MatchOutcome` 与 `Victory`/`Defeat`/`Draw` 事件双重驱动显示 VICTORY/DEFEAT/DRAW；停止推进；覆盖层 Play Again / Main Menu；结果不重复触发。
- 重开/返回主菜单：彻底释放旧 `MatchRoot`、视图节点、FX/音频播放器、事件连接；不残留旧 session 的 tick/更新/回调；连续多次 Restart/切图/回菜单无节点/内存/音频泄漏。
- 保持本地命令只经 `IGameSession` 发出，客户端不预扣费、不自行判定胜负或规则。

**对应测试/验收**：`MV01–MV02`、`MV10–MV12`；`dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 以及窗口启动 0 error/0 warning。

**完成判据**：两图均可从菜单启动；暂停冻结且可恢复；Restart/返回菜单/切图干净；三种结果在受控场景正确显示且结束后输入锁定。

---

### Step 11 — 对局 HUD、输入、小地图、雾渲染、程序化表现与音频

**目标**：玩家可用鼠标/热键完成 M3 全部操作；雾/小地图正确；程序化动画/反馈与 13 音效可用且池化。

**产出文件**

```text
src/desktop/scripts/UI/Hud.cs
src/desktop/scripts/UI/Minimap.cs
src/desktop/scripts/World/FogOverlay.cs
src/desktop/scripts/World/MapRenderer.cs
src/desktop/scripts/World/EntityView.cs
src/desktop/scripts/World/AssetLoader.cs
src/desktop/scripts/Input/InputController.cs
src/desktop/scripts/Audio/AudioManager.cs
src/desktop/scripts/Session/LocalGameSession.cs
```

**实现要点**

- 两行 HUD 指令栏适配 `1280×720`：上排 7 个可建建筑按钮（Construction Yard 除外）+ `1–7` 热键，下排 6 个单位按钮 + `F1–F6`；显示当前成本/可用状态；不得溢出或遮挡；资源栏显示 viewer 的 Credits、PowerProduced/PowerConsumed、LOW POWER、选中信息与队列进度。
- 输入：左键点选/框选；右键移动/采集/攻击；建造放置预览按真实 footprint 绿/红；`Esc` 取消建造/清空选择；`P` 暂停；`M` 静音；菜单/暂停/结果层拦截输入。Core 拒绝命令时显示原因，不自行改状态。
- 小地图：`Minimap` 绘制地形/阻挡、矿格、己方建筑/单位、当前可见敌军、未探索/已探索未可见遮罩；隐藏敌军不得画出；左键点击小地图移动相机焦点；重绘节流，不每帧重建节点。
- 3D fog：`FogOverlay` 依据 `VisibilitySnapshot` 显示未探索黑幕与已探索暗化；使用合并网格或 MultiMesh，禁止每格一个 Node；仅可见性变化时重建。`GetSnapshot`/投影数据中的 `BlockedCells`/`OreCells` 全图透传仅用于渲染，由 fog 遮罩覆盖，不宣称 M4 级按观察者裁剪。
- 程序化动画/反馈：移动单位按位移方向朝前；步兵轻微上下起伏，车辆轻微俯仰/侧倾，静止稳定直立贴地；`weapon_fired` 触发可见攻击者枪口闪光/后坐；`entity_destroyed` 生成既有 `fx_explosion_small/medium/large` 临时实例（单位 small，车辆/建筑按规模 medium/large）并回收；建筑完成短暂弹出/缩放反馈；无骨骼 clip 要求。
- 音频：`AudioManager` 读取 `audio_manifest.json`，加载 13 WAV；监听 UI/`SimulationEvent` 映射音效（射击、爆炸、生产完成、卸矿、胜利/失败、拒绝等）；池化 `AudioStreamPlayer`，限制同帧同 id 并发，节点数量固定；`M` 只切客户端静音，不影响 Core/哈希。
- 渲染与逻辑分离：Godot 仅消费快照/事件/投影，不读取 Core 私有状态；不因渲染动画改变模拟状态。

**对应测试/验收**：`MV03–MV09`、`MV13`（表现/音频部分）；设备/场景交互记录见 `docs/m3_test_steps.md`。

**完成判据**：7 个可建建筑 + 6 个单位全部可由热键/鼠标操作；雾/小地图正确隐藏敌军；FX/音频可感知且池化无泄漏；1280×720 HUD 可用。

---

### Step 12 — 性能优化、MV01–MV13 验收与 M3 冻结

**目标**：完成性能/稳定性验收，全部自动测试 + 交互验收 + 文档状态一致后冻结 M3。

**执行**

```bash
cd D:/Code/RedAlert
dotnet build RedAlert.sln -c Debug
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug
dotnet build src/desktop/RedAlert.Client.csproj -c Debug
"D:/Godot/Godot_v4.8-stable_mono_win64/Godot_v4.8-stable_mono_win64.exe" --path "D:/Code/RedAlert/game"
```

**性能与优化（MV13 口径）**

- 负载：≥60 个活动单位（双方战斗 + 矿车），AI 同时运行、视野更新、fog/小地图/音频/FX 同时活动，镜头在密集区移动。
- 采样：稳定后记录连续帧时间（建议 5s 热身 + 30s 采样，记录平均 FPS、p95 帧时间、起止/稳态节点数、FX/音频活跃池数量）。
- 门槛：平均 ≥55 FPS，p95 帧时间 ≤25ms（目标 60 FPS）；节点数稳态不单调增长，击杀/FX/音频后回到基线。
- 优化方向：雾合并/仅在可见性变化时重建；小地图重绘节流/缓存；FX/音频池复用；避免每帧新建节点/材质/查询；必要时缓存地图不变渲染块。不得以跳过 fog/AI/表现或降低逻辑正确性换性能。

**最终验收与冻结**

1. 按 `docs/m3_test_steps.md` 跑完 106 条自动测试、确定性门、边界检查、A05–A07 资产/音频测试。
2. 逐条完成 `MV01–MV13` 真实输入验收（受控场景/验收脚本仅测试期使用，验收后移除，不留在产品代码）。
3. 检查 `git status --short` 无越界 P2/P3/631 资产、无临时验收脚本、无 M4 功能；`docs/scope.md`、`docs/asset_pipeline.md`、`README.md` 与 M3 文档状态同步。
4. 将 `docs/m3_plan.md`、本文件、`docs/m3_test_steps.md` 状态更新为 acceptance complete；勾选 DoD/验收清单。
5. **只有用户明确要求时**才按 `docs/m3_plan.md` 第 0 节提交/合并/tag（先确认 `git status`/diff，保持 M1/M2 冻结语义，必要时用 `git -c http.proxy= ...` 绕过本机代理 TLS 问题）。

**完成判据**：DoD 全部勾选；106 条测试 0 error/0 warning 全绿；Godot 构建/运行 0 error/warning；MV01–MV13 全部通过；M3 冻结后不再追加新内容。

---

## 禁止事项（每步适用）

- 不修改 M2 `data/rules/rules.json`、`data/maps/slice_64x64.json`、`docs/vertical_slice.md` 及 M1/M2 冻结文档的完成语义；不动已发布 tag。
- 不在 Core/Protocol 引入 Godot、ASP.NET、第三方包、`DateTime.Now`、非确定随机或依赖字典枚举顺序；不在代码中硬编码规则/成本/前置/伤害。
- 不做 AI 作弊或状态直写；所有玩家/AI 命令统一通过 `Validate`/`ApplyCommand`；非法命令零副作用。
- 不导入 P2/P3 或全量 631 模型；不从 `dimensions_m` 推导 footprint；不把 P1 资产带病带入验收。
- 不从 MIX 提取/分发原版音频，不调用付费模型/图像/音频 API，不使用付费加速档；合成音效和程序化动画默认路线足够，骨骼 clip 不阻塞 MVP。
- 不因表现层需求暗改 M3b 冻结契约；不把高级战争迷雾（LoS/遮挡/按观察者地图裁剪）、第二阵营、联机、存档/回放等 M3 Non-goals 混入。
- 未经用户明确要求不 commit / push / merge / tag；验收脚本与临时调试钩子不得进入产品代码。
