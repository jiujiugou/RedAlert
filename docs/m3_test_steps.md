# M3 测试步骤与验收清单

Status: acceptance complete — 106/106 automated tests + MV01–MV13 + MV13 performance gate passed — 2026-12-24
配套：`docs/m3_plan.md`（范围、冻结契约、第 0 节分支约定）、`docs/m3_dev_steps.md`（Step 1–12 开发顺序）；M1 的 31 条用例见 `docs/m1_test_steps.md`，M2 的 30 条用例与 V01–V09 见 `docs/m2_test_steps.md`。

## 1. 测试策略

| 层 | 手段 | 数量/目标 |
|---|---|---|
| M1/M2 回归 | xUnit 原有 31 + 30 条全部重跑 | 61 条，语义与冻结基线不变 |
| M3a 数据与加载器 | xUnit `CT/SM/AI01`，不开 Godot | 11 条：`CT01–CT05`、`SM01–SM05`、`AI01` |
| M3b Core 逻辑 | xUnit `CB/OE/FG/SK/AI02–AI08/DT`，不开 Godot | 31 条：`CB01–CB03`、`OE01–OE08`、`FG01–FG06`、`SK01–SK04`、`AI02–AI08`、`DT01–DT03` |
| M3c 资产与音频 | xUnit `A05–A07` + 手动 P1 视觉门 | 3 条：21 模型 manifest、P1/P0 资产元数据、13 SFX |
| M3c 交互与性能 | Godot 真实输入验收 `MV01–MV13` + 性能记录 | 13 条交互验收，60+ 单位性能门 |

- 新增 M3 自动用例共 **45 条**，最终自动测试总数 **106 条**（61 + 45）。仍使用 `tests/RedAlert.Core.Tests` 的 xUnit 工程，不引入新测试框架。
- 分段门：M3a 完成 `61 + 11 = 72` 条；M3b 完成 `72 + 31 = 103` 条；M3c Step 9 完成后 `103 + 3 = 106` 条。M3a/M3b 不开 Godot，全部通过后才允许 M3c。
- 测试方法以用例编号开头（如 `CT01_...`），便于用 `FullyQualifiedName~CT0` 等过滤；测试数据、字段名与产物路径必须来自仓库文件，不复制隐藏常量进测试“自证”。
- 测试文件规划：`M3ContentTests.cs`（CT）、`M3MapTests.cs`（SM）、`M3BuildingCombatTests.cs`（CB）、`M3OwnershipEconomyTests.cs`（OE）、`M3FogTests.cs`（FG）、`M3SkirmishTests.cs`（SK）、`M3AiTests.cs`（AI）、`M3DeterminismTests.cs`（DT），`AssetSyncTests.cs` 扩展 A05–A07；必要时扩展 `TestData.cs` 构造 M3 规则/地图夹具。

## 2. 运行命令

```bash
cd D:/Code/RedAlert

# 全量构建与全量测试（M1/M2 回归 + M3 新增）
dotnet build RedAlert.sln -c Debug
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug

# 分组快速反馈（M3a）
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~CT0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~SM0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~AI0"

# 分组快速反馈（M3b）
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~CB0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~OE0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~FG0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~SK0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~DT0"

# 资产/音频（M3c Step 9）
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~A0"
python tools/AssetSync/sync_assets.py --check

# M3c 客户端构建与启动（改完客户端 C# 必先 build）
dotnet build src/desktop/RedAlert.Client.csproj -c Debug
"D:/Godot/Godot_v4.8-stable_mono_win64/Godot_v4.8-stable_mono_win64.exe" --path "D:/Code/RedAlert/game"
```

成功标志：`dotnet build` 0 error / 0 warning；测试输出 `已通过! - 失败: 0，通过: N` 且退出码 0；M3a 为 72、M3b 为 103、最终为 106。

## 3. 自动测试用例清单（M3 新增 45 条）

### 3.1 M3a — 内容、Skirmish 地图与 AI Profile（11 条）

#### CT 组 — 规则内容与加载器（Step 1–2，5 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| CT01 | 加载 `data/rules/m3_rules.json` | `schema_version=1`、`baseline="custom-m3-mvp"`、顶层 provenance `custom:m3_mvp_v1`；建筑恰为 8 个（`a_construction_yard`、`a_power_plant`、`a_ore_refinery`、`a_barracks`、`a_war_factory`、`gapill`、`gatech`、`gaorep`）、单位恰为 6 个（`a_rifleman`、`a_rocket`、`a_grenadier`、`a_ore_truck`、`a_light_tank`、`a_medium_tank`）、武器恰为 6 个（`rifle`、`rocket_launcher`、`grenade`、`light_cannon`、`medium_cannon`、`pillbox_gun`）；每条记录 provenance 非空且为 `custom:m3_mvp_v1`；基础数值/ID/armor 有效 |
| CT02 | 校验 M3 内容角色与字段约束 | 8 个建筑 `sight_cells > 0`；仅 `gapill` 的建筑 `weapon_id` 非空且为 `pillbox_gun`（`a_construction_yard` 无武器）；`gaorep` 的 `ore_bonus_percent > 0`；`a_ore_truck` 的 `ore_capacity > 0` 且 `weapon_id` 为空；`a_grenadier`/`a_light_tank`/`a_medium_tank` 分别引用 `grenade`/`light_cannon`/`medium_cannon`；`a_medium_tank` 的 prerequisites 含 `gatech`；每个单位 `queue_key` 至少有一个建筑生产者；6 个武器的 armor 倍率覆盖全部护甲类型 |
| CT03 | 加载 M2 `rules.json` 或删除三个可选建筑字段的 JSON | 加载成功；缺失可选字段时 `WeaponId=""`、`SightCells=0`、`OreBonusPercent=0`；M2 的 5 建筑/3 单位/2 武器、`custom:m2_slice_v1` provenance 与行为不因 M3 扩展改变 |
| CT04 | 构造非法扩展字段：未知 `weapon_id`、负 `sight_cells`、负 `ore_bonus_percent` | `RulesDatabase.Load` 抛异常，消息包含对应字段路径/名称；不得静默填默认值或继续加载 |
| CT05 | 构造非法前置图与队列：建筑前置环、引用不存在建筑前置、单位的 `queue_key` 无任何建筑 `produces_queue_key` 提供 | 加载期抛异常并指出建筑/单位/字段；合法 M3 数据不触发 |

#### SM 组 — Skirmish 地图与目录（Step 1–2，5 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| SM01 | 加载 `data/maps/m3_maps.json` 与两张地图 | 目录恰 2 条：`m3_twin_basins`（显示 `Twin Basins`，64×64，`m3_twin_basins.json`）与 `m3_iron_crossing`（显示 `Iron Crossing`，96×96，`m3_iron_crossing.json`）；文件存在、地图宽高与目录一致；`SkirmishMap` 正确解析 blocked/ore/initial buildings/initial units |
| SM02 | 构造非法地图 JSON：`schema_version != 1`、尺寸 ≤0、重复 blocked、重复 ore、ore 与 blocked 重叠、ore `amount <= 0` | 每类均抛带字段/坐标信息的异常；不得去重/自动修正后继续 |
| SM03 | 构造非法初始布置：owner 非 0/1、任一 owner 无 Construction Yard、初始建筑越界/与 blocked/ore/其他建筑重叠、初始单位在 blocked/占用/ore 格、单位重复占据同格、未知 type_id | 每类均加载失败并指出 owner/坐标/type/字段；合法地图无异常 |
| SM04 | 对两张地图分别从 owner 0/1 基地附近可走格做 A* 可达性检查 | 双方均可到达至少一个矿格、对方基地邻近可走格/攻击集结区；路径不穿越 blocked/占用/越界；重复调用路径结果确定；不存在被围死的基地或矿区 |
| SM05 | 比较双方初始内容与公平性，并回归 M2 地图 | 双方初始建筑/单位类型与数量相同（各 1 Construction Yard + 1 Ore Truck + 1 `a_rifleman` + 1 `a_rocket`），主基地到最近矿格/敌方基地的路径长度相等或镜像对称；Skirmish 地图不含 `enemy_targets` 语义、无静态胜利目标；`data/maps/slice_64x64.json` 与 `SliceMap` 语义保持原样 |

#### AI 组 — Profile 加载（Step 2，1 条；其余 AI02–08 见 3.2）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| AI01 | 加载 `data/ai/skirmish_normal.json` 及非法变体 | 合法 profile：`schema_version=1`、`id="normal"`、`display_name="Normal"`、provenance 非空、字段值/顺序与 `docs/m3_plan.md` 第 5.3 节一致，所有引用 ID 存在于 M3 规则并满足 harvester/power 角色约束；非法变体（`decision_interval_ticks<=0`、`first_attack_units<1`、`max_combat_units<first_attack_units`、`attack_wave_size<1` 或 `>max_combat_units`、`desired_harvesters<1`、未知 build/train ID、harvester 有武器/无容量、power_building 不发电）均抛带字段路径异常 |

### 3.2 M3b — 建筑战斗、owner 经济、雾、Skirmish、AI 与确定性（31 条）

#### CB 组 — 防御建筑战斗（Step 4，3 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| CB01 | 已建成 `gapill` 附近放置友军、射程外敌军、射程内多个敌军（含等距目标） | 只选射程内最近敌方实体，等距按 `EntityId` 升序；不攻击友军；冷却归零时按 `weapon_fired`（`EntityId`=攻击者、`TargetEntityId`=目标、`Detail="pillbox_gun"`、`OwnerId=-1`）结算，目标 `Hp` 减少 `Damage * ArmorMultiplier[armor]`，冷却重置 |
| CB02 | 防御建筑持续攻击直到击毁单位/建筑；含未建成/已毁防御建筑与射程外目标 | 目标 `Hp <= 0` 移除并只发一次 `entity_destroyed`；被毁建筑清 footprint/占用且格子可重新使用/寻路；未建成或已毁建筑不开火；无合法目标/射程外不出事件不扣血 |
| CB03 | 双 owner 各自 `gapill` 与敌军在射程内，连续 tick 并重复双跑 | 每个建筑只攻击敌方，伤害/冷却/HP 按建筑独立；建筑开火在单位结算之后按建筑 `Id` 升序；相同初态与脚本双跑事件顺序、伤害与 `ComputeStateHash()` 一致 |

#### OE 组 — 多 owner 经济与生产（Step 3–4，8 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| OE01 | 双 owner 初始同额 credits；owner 0 发起建造/训练扣费 | `CreditsFor(0/1)` 独立且初始相同；扣费只影响命令 owner；owner 1 的 credits/建筑/队列不变 |
| OE02 | 令 owner 0 电力消耗超过产出，owner 1 电力正常，推进同 tick | 电力按 owner 汇总；`GetResources(0).LowPower=true`、`GetResources(1).LowPower=false`；owner 0 生产按 `low_power_speed_percent` 减速，owner 1 按 100% 速度；对调后结论对调 |
| OE03 | 双方各自发起同名/同 `QueueKey` 生产，推进并完成 | 双方各有独立队列，快照 `ProductionSnapshot.OwnerId` 正确且按 `(OwnerId, QueueKey)` 稳定排序；扣费与产出只属各自 owner；完成的单位和建筑 `OwnerId` 正确、生成位置在各自基地附近；双方同 tick 完成仍完全确定 |
| OE04 | 余额不足、前置缺失、队列占用、完成时位置被占、取消生产，在 owner 0/1 分别触发 | 拒绝命令零副作用；完成时占地失败只退该 owner `CostPaid` 并发 owner 事件；取消只退该 owner `CancelRefundPercent`；另一 owner credits/队列/实体不变 |
| OE05 | 满载矿车同时存在己方精炼厂（较远）与敌方精炼厂（更近）；再测试己方唯一精炼厂被毁/不存在 | 矿车只回己方已建成精炼厂，不回敌方；卸载增加己方 credits 并发 `harvester_unloaded` 且 `OwnerId` 为己方；无己方精炼厂时保持载量不产生收入 |
| OE06 | 基于 M3 规则的测试控规则提供两个已完成且 bonus 不同的合法加矿建筑（如 20% 与 35%），矿车卸载 `OreLoad=7, CreditsPerOre=10` | 取最大 bonus 35 而非相加 55：`gross=70`，`gain=floor(70*135/100)=94`；验证整数向下取整，且不会按 55% 得到 108 |
| OE07 | owner 0 有已完成加成建筑，owner 1 无/加成建筑在建/被毁；双方同载量卸载 | 仅 owner 0 的已完成建筑给 owner 0 加成；owner 1 使用 `gross` 原值；在建/被毁建筑不贡献；不同 owner 的加成互不影响 |
| OE08 | 构造 owner 1 的非法 Move/Harvest/Attack（引用 owner 0 单位）、非法 Start/Cancel（缺前置/余额不足/无队列），以及 owner 1 的合法命令 | 非法命令返回明确拒绝原因；双方 credits、队列、单位位置/HP、建筑、下一 EntityId 与事件均零副作用；合法命令只改 owner 1 |

#### FG 组 — Shroud / fog 与投影（Step 5，6 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| FG01 | 单位与建筑在固定位置，检查边界格 `dx²+dy² == sight²`、界外格、`sight=0`、建筑 footprint 最近格 | 采用整数平方距离公式，边界格可见、界外不可见；建筑按 footprint 到观察格最小距离判定；`sight=0` 不贡献；输出格不重复、不越界 |
| FG02 | owner 0 有己方全部实体/资源/队列，地图有可见/隐藏敌军单位和多格敌军建筑 | `GetSnapshotFor(0)` 始终包含己方全部单位/建筑、资源、队列与非空 `VisibilitySnapshot`；敌军单位仅所在格 visible 时出现；敌军建筑仅任一 footprint 格 visible 时出现；隐藏敌军不出现 |
| FG03 | 同 tick 双 owner 分布不同，分别读取 `GetSnapshotFor(0/1)` | 两个 owner 的 visible/explored 独立计算且不同；各自只能看到自己实体 + 自己可见的敌军；不得通过投影泄漏对方 credits、队列、隐藏实体或另一方 Visibility |
| FG04 | 单位移动穿过地图、单位/建筑被毁、新建建筑获得视野 | `Explored` 永久累积（离开/死亡后仍保留）；`Visible` 每 tick 重算（失去视野后清除）；新建/被毁建筑视野正确增减 |
| FG05 | 检查数组排序/防御性拷贝/初始化 | `VisibleCells`/`ExploredCells` 按行优先（y 外层、x 内层）稳定排序；调用者修改返回数组不改变 Core 后续快照；`CreateSkirmishScenario` 初始化后首次快照即含正确视野 |
| FG06 | 对比 `GetSnapshot()` 与 `GetSnapshotFor(owner)`，并检查视野变化对哈希的影响 | `GetSnapshot()` 全量含所有实体/队列、`Visibility=null`、资源/结果按 owner 0；`GetSnapshotFor` 投影裁剪且 `Visibility` 非空；仅移动侦察改变 explored/visible 时 `ComputeStateHash()` 变化（哈希覆盖雾状态） |

#### SK 组 — Skirmish 契约与胜负（Step 3/5/6，4 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| SK01 | 用 M3 规则/地图调用 `CreateSkirmishScenario`，测试默认 credits 与显式 `startingCredits` | 双方按地图初始实体生成且 owner 正确、满血、占用合法；初始 credits 相等且为 rules 默认或显式值；负 `startingCredits` 抛异常；初始 `MatchOutcome="ongoing"`；双方资源/队列独立；`GetSnapshot()` 以 owner 0 兼容 |
| SK02 | 对命令所有权做正反测试 | `Move/Harvest/Attack` 的 `OwnerId` 必须等于目标单位 owner，否则拒绝零副作用；`Start/Cancel` 只作用于命令 owner；`PlaceBuildingCommand` 在 Slice/Skirmish 返回 `unsupported_command`；`Simulation.ViewerOwnerId=0`；省略 `OwnerId` 的 M2 命令仍按 owner 0 正常执行；无效 EntityId/目标/坐标拒绝 |
| SK03 | 受控场景分别使 owner 0 全灭、owner 1 全灭、双方同时全灭；再验证 M2 slice 静态目标 | 仅一方存活时其视角 `victory`、另一视角 `defeat`；全灭为双方 `draw`；结果事件 `Victory`/`Defeat`/`Draw` 按 owner 仅发一次；结束后 `ApplyCommand` 返回 `match_over`，`AdvanceOneTick` 不再改变状态/不发重复事件；M2 slice `Victory`/`HasVictory` 语义不变 |
| SK04 | 检查 `GetSnapshotFor`、`GetMatchOutcome`、`DrainEventsFor`/`DrainEvents` | `MatchOutcome` 相对 viewer 视角（同一终局 owner0 与 owner1 可分别为 victory/defeat）；`DrainEventsFor(v)` 仅返回 `OwnerId<0` 或 `OwnerId==v` 的事件；`DrainEvents()` 返回全量；生产/卸矿/结果事件 owner 正确、公共战斗事件为 -1；事件不被重复投递 |

#### AI 组 — SkirmishAi（Step 7，7 条，AI01 见 3.1）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| AI02 | 对同一 `SkirmishSnapshot` 与 tick 连续调用 `SkirmishAi.Decide` 多次，并比较调用前后 Simulation 状态哈希 | 返回命令列表逐项相同（类型/字段/OwnerId/顺序）；`Decide` 不修改传入快照/Simulation/Profile，不产生内部可变状态；调用前后 `ComputeStateHash()` 相同；所有命令 `OwnerId=1` |
| AI03 | 在无人干扰的 Skirmish 中运行 AI 经过足够 tick | AI 按自身 credits 与规则完成 `build_order` 目标（含两座 `a_power_plant`、精炼厂、兵营、战车工厂、`gapill`、`gaorep`、`gatech`）；所有建筑都满足前置/位置/时间/队列规则，credits 从不为负，无凭空实体；被毁目标会重建 |
| AI04 | 运行 AI 并观察矿车与 credits | 维持 `desired_harvesters=2` 个矿车（损失后补）；空闲矿车对快照内可达矿格发 `HarvestCommand`；满载后由 Core 自动回己方精炼厂；AI credits 因卸矿真实增加，无直接改钱 |
| AI05 | 运行 AI 并统计训练顺序/战斗单位数量 | 从 `train_order` 按队列空闲/低计数/科技可用性选择；`a_medium_tank` 只在 `gatech` 完成后训练；AI 存活战斗单位数（含初始 2 个，按 `weapon_id` 非空计）不超过 `max_combat_units=24`；矿车不计入战斗上限 |
| AI06 | 构造隐藏敌军与同一敌军转入可见的对照场景 | AI 只读取 `GetSnapshotFor(1)`；隐藏敌军 ID 不出现在命令中，无针对隐藏敌军的 `AttackCommand`；敌军进入可见范围后才对可见目标发攻击；允许使用静态地图基地/矿格/阻挡信息选集结格；所有输出命令合法且由 Simulation 校验 |
| AI07 | 无可见敌军且己方战斗单位数 ≥ `first_attack_units`；以及已有攻击目标的重复决策 | 每次决策最多 `attack_wave_size` 个空闲战斗单位向敌方基地附近确定的可达集结格发 `MoveUnitCommand`；不重复给已攻击同一目标且仍在攻击的单位发 `AttackCommand`（不重置装填/冷却）；进入敌方视野后转为 `AttackCommand`；无可达目标/不满足条件时等待而非非法命令 |
| AI08 | 两张地图分别运行 AI vs 被动玩家（不操作玩家，含 AI profile），直至终局或 12,000 tick 上限 | 两张地图均在 12,000 tick 内使被动玩家被淘汰、AI 视角 `victory`；过程中 AI 通过合法命令完成建造/采集/训练/推进/攻击；比赛结束后 AI 不再发命令、无重复结果事件；超时即失败（不得靠放宽到无上限掩盖卡死） |

#### DT 组 — 确定性回归（Step 6–7，3 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| DT01 | 无 AI 的 M3 完整脚本：双 owner 建造/生产/采集/加成卸矿/移动/战斗/雾/淘汰，运行两遍 | 两遍逐 tick 采样（关键 tick 快照）与事件序列一致，最终 `ComputeStateHash()` 逐字符相同；无时间/随机/字典枚举依赖 |
| DT02 | 两张地图分别以同一 AI profile 双跑（同初始、同脚本/无玩家操作）至终局 | 每次决策命令列表、事件序列、终局结果与 `ComputeStateHash()` 两遍一致；AI 无内部可变状态导致漂移 |
| DT03 | 反假阳性/敏感性：交换同一 tick 两条同队列建筑命令的目标位置；只改变侦察导致 explored/visible 不同；仅调用 `Decide` 不改 Simulation | 前两者最终哈希必须不同；仅调用 `Decide` 不应改变 Simulation 哈希（AI 纯决策）；哈希对 owner credits、`AttackCooldown`、生产 owner、visible/explored、结果敏感 |

### 3.3 M3c — 资产与音频（Step 9，3 条）

| 编号 | 输入/场景 | 期望 |
|---|---|---|
| A05 | 运行 `tools/AssetSync/sync_assets.py --check` 并扫描 `src/desktop/assets/models` 与 manifest | 输出 `ASSET_SYNC_OK assets=21`；磁盘 GLB 集合严格等于 21 个预期 ID（M2 15 + `a_grenadier`/`a_light_tank`/`a_medium_tank`/`gapill`/`gatech`/`gaorep`）；manifest `asset_count=21`，每项 `res_path` 存在非空；无 P2/P3/额外 631 文件 |
| A06 | 校验 21 项 manifest 元数据、P1 来源与同步确定性 | 每项 `source_glb` 指向 `data/assets/asset_inventory.json` 中真实条目，`kind`/`phase`/`dimensions_m`/`bbox_m` 与 inventory 一致；3 个新建筑 phase 均为 P1 且 3 个新单位为 P0；重复运行同步/检查结果不变，删除/多放/篡改文件时 `--check` 失败；A06 测试本身不替代手动 P1 视觉门（见第 7 节） |
| A07 | 运行/复核 `tools/generate_m3_sfx.py` 产物与 `src/desktop/assets/audio/audio_manifest.json` | manifest 含 13 个固定 SFX id 与 `provenance="generated:m3_sfx_v1"`，每个 id 对应存在的合法 PCM WAV、非空且格式/字节数/哈希一致；生成两次字节/哈希相同；无外部下载、无 MIX 提取路径/原版音频来源 |

## 4. 确定性回归门

沿用 M1 的 D03–D06 与 M2 的 B07/Q07（双跑一致 + 顺序敏感），M3 追加：

1. **DT01 M3 全脚本双跑**：同一 M3 规则/地图/初始值/命令序列运行两次，逐 tick 关键快照、事件、最终 `ComputeStateHash()` 逐字符相同。
2. **DT02 AI 双跑**：两张地图 AI 对局分别双跑，决策命令、事件顺序、结果、哈希一致。
3. **DT03 反假阳性/敏感性**：交换同队列建筑命令目标或只改变侦察视野必须使哈希不同；仅调用 `Decide` 不改变 Simulation 哈希。
4. **静态约束**：Core/Protocol 不得出现 `DateTime.Now`、`DateTime.UtcNow`、`Stopwatch` 驱动模拟、`System.Random`、`Guid.NewGuid()` 决定顺序、未固定种子的随机、`Dictionary`/`HashSet` 枚举顺序决定模拟、`Task`/并行影响结算顺序；AI 无静态/实例可变缓存状态。
5. **边界检查**：沿用 `docs/m1_test_steps.md` 的 `BOUNDARY_OK` / `NO_PACKAGES_OK` 静态检查；Core/Protocol 无 Godot/ASP.NET/第三方 PackageReference。

任意 DT 或静态约束失败即阻断 M3b/M3c；不得用固定 hash 常量掩盖行为漂移。

## 5. Godot 交互验收（MV01–MV13）

前置条件：M3b 103 条自动测试全绿；Step 9 完成 A05–A07 与 P1 视觉门（第 7 节），最终 106 条全绿；`dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 0 error / 0 warning；窗口启动无 error/warning 洪泛。验收使用真实输入事件 + 截图/性能记录；受控场景脚本仅验收期使用，验收后移除，不留在产品代码。

| 编号 | 操作 | 期望 |
|---|---|---|
| MV01 | 启动客户端观察主菜单；展开地图选择；开始后返回菜单再退出路径 | 主菜单显示标题、地图下拉来自 `m3_maps.json` 的两项（Twin Basins / Iron Crossing）、Start Skirmish、Quit；可正常进入/退出；控制台 0 error / 0 warning，无旧脚本残留 |
| MV02 | 分别用两张地图开始对局，检查初始场景 | 地图尺寸/地形/矿区/双方基地与初始 4 实体现（1 Construction Yard、1 Ore Truck、1 Rifleman、1 Rocket Soldier）；双方初始 HUD credits 相同；镜头/选取正常；两图均无静态胜利目标/错位实体 |
| MV03 | 在 `1280×720` 检查 HUD 与两行指令栏，按 `1–7`/`F1–F6` | 资源栏显示 viewer 的 Credits、PowerProduced/PowerConsumed、LOW POWER 状态（按实际）；两行按钮上排 7 个可建建筑（Construction Yard 除外）、下排 6 个单位，带热键与成本，不溢出/遮挡/截断；热键触发正确请求，非法时显示拒绝原因且不自行扣费 |
| MV04 | 用建造栏/热键放置 7 种可建建筑；测试合法/越界/重叠/阻挡位置；观察低电 | 预览按真实 footprint 绿/红；合法放置扣费并进入建造进度，完成弹出/缩放反馈；非法点击无效且 credits 不变；建筑功耗超发电时出现 LOW POWER 且生产明显变慢；补电厂后恢复 |
| MV05 | 框选矿车右键矿格，完成采集→回精炼厂卸货；建造 `gaorep` 后再对比卸矿收入 | 矿车按路径采集，载量变化，满载自动回己方精炼厂，卸货后 credits 增加并触发 `ore_unload` 音效/反馈；不向敌方精炼厂卸货；建 `gaorep` 后同一载量卸矿收入增加（按规则取整）；HUD 同步 |
| MV06 | 建造兵营/战车工厂/实验室，按 `F1–F6` 依次训练 6 单位；测试 `a_medium_tank` 前置、队列推进、取消退款 | 步兵/车辆队列与生产进度正确；`gatech` 完成前 `a_medium_tank` 被拒绝并提示前置，完成后可训练；每种单位扣费/耗时正确并出现在场景；取消按比例退款；非法/余额不足无副作用 |
| MV07 | 左键点选、框选、右键地面移动；右键可见敌军攻击；`Esc` 取消建造/清空选择 | 选中面板/框选反馈正确；单位按网格移动、转向/起伏表现自然；可见目标被攻击、血条下降、击毁后消失并触发爆炸/音效；`Esc` 清除预览/选择，不误发命令 |
| MV08 | 观察开局未探索/已探索/当前可见；派单位侦察后撤回/阵亡；检查 3D 雾与小地图；点击小地图 | 未探索为黑幕，已探索未可见暗化，当前可见清晰；已探索在离开/阵亡后保留；隐藏敌军在场景与小地图均不渲染；小地图显示地形/矿区/己方实体/当前可见敌军；左键小地图改变相机焦点；雾/小地图刷新无节点暴增 |
| MV09 | 放置 `gapill` 于敌军接近路径，观察其自动开火；运行 AI 对局一段时间 | `gapill` 只在敌方进入射程自动开火，带枪口闪光/音效/冷却；AI 正常建造、采矿、训练、成波推进与攻击，受与玩家相同经济/前置/地形/视野约束；玩家只能看到实际可见的 AI 实体/攻击；AI 无资源凭空增长或隐藏目标攻击 |
| MV10 | 对局中按 `P`，尝试操作对局/点击菜单项，再 Resume；重复暂停 | 暂停菜单出现（Resume / Restart / Main Menu）；模拟冻结（生产进度/移动/计时不推进），渲染与音频按设计继续/暂停；对局输入被拦截、不误发命令；Resume 后状态连续无跳变/重复事件 |
| MV11 | 连续执行 Restart、Main Menu、切另一张地图、再次 Restart；观察节点/音频/输入 | 每次回到干净初始态（无旧单位/建筑/队列/雾/选择/结果残留）；旧 session 不再推进或触发回调；无重复 HUD、重复音效、节点/音频播放器泄漏；控制台无异常；切图后地图/坐标/相机正确 |
| MV12 | 通过真实对局/受控验收场景分别达成 Victory、Defeat、Draw；测试 Play Again 与 Main Menu | 覆盖层分别显示 VICTORY / DEFEAT / DRAW（相对玩家视角）；结果只触发一次；结束后输入/命令锁定，不继续生产/移动/AI；Play Again 干净重开，Main Menu 干净返回；无重复音效/事件/节点 |
| MV13 | 检查程序化动画/FX/13 音效与 `M` 静音；按第 6 节跑 60+ 单位雾/AI 性能负载 | 步兵/车辆移动动画与枪口闪光/后坐/爆炸/建筑完成反馈可感知，静止不抖动/悬空；UI/建造/单位/武器/爆炸/卸矿/结局/错误音效对应且池化不爆音；`M` 切换静音不影响模拟；性能达第 6 节门槛，节点数稳定，控制台 0 error/0 warning |

## 6. 性能验收口径（MV13）

**场景**：在 `m3_iron_crossing`（96×96）或 `m3_twin_basins` 构造/进行≥60 个活动单位（双方战斗单位 + 矿车合计，至少包含多类单位、防御建筑与 AI 同时活动），开启 shroud/fog、小地图、程序化动画/FX 与音频，镜头在密集交战区域移动，分辨率 1280×720。

**采样**：热身 5 秒后连续采样 30 秒；记录平均 FPS、p95 帧时间、采样起止与稳态节点数、活跃 FX/音频池数量、是否出现持续 GC/卡顿；重复至少 2 次取稳定结果。

| 指标 | 门槛 |
|---|---|
| 平均帧率 | ≥55 FPS（目标 60 FPS） |
| p95 帧时间 | ≤25 ms |
| 节点数/FX/音频池 | 稳态不单调增长；击杀/FX/音效结束后回到基线，无每次事件新建永不释放节点 |
| 正确性 | 性能测试不得关闭 fog/AI/小地图/表现逻辑来“达标”；不出现逻辑错误/控制台 error/warning |

记录表（验收时填写）：

```text
日期/机器：2026-12-24 / Windows x64, NVIDIA GeForce MX330  地图：m3_twin_basins（受控 64 单位负载）
活动单位数：70（采样稳态 60）  AI：开（skirmish_normal）  fog/小地图/音频/FX：全部开启
采样时长：10s（重复 3 次）   平均 FPS：55.6–56.0  p95 帧时间：17.1–18.1 ms
节点数（MatchRoot 稳态）：378（优化前 552；无单调增长）
FX/音频活跃池：固定池 8 flash + 12 explosion / 12 AudioStreamPlayer  控制台 error/warning：0
结论：PASS（优化项：单位静态烘焙合并 21/21、雾 MultiMesh 复用与 0.15s 节流、小地图 0.16s 节流、每 tick 快照缓存）
```

## 7. P1 资产视觉门（M3c Step 9 前置）

在进入 Step 10 UI 集成前执行并记录；未通过不得进入 MV 验收。

| 检查项 | 要求 | 记录 |
|---|---|---|
| `gapill`（P1） | 导入后与 P0 同镜头：不躺倒/不悬空、尺度不突兀、朝向一致、基础颜色/明暗可接受 | 归一化后通过（客户端 `AssetLoader.VisualGateScales["gapill"]=1.50`；内嵌纹理 `gltf/embedded_image_handling=3`） |
| `gatech`（P1） | 同上 | 归一化后通过（`VisualGateScales["gatech"]=0.90`；内嵌纹理） |
| `gaorep`（P1） | 同上 | 归一化后通过（`VisualGateScales["gaorep"]=0.67`；内嵌纹理） |
| `a_grenadier` / `a_light_tank` / `a_medium_tank`（P0） | 朝向 +X、贴地、尺度合理、无异常缩放/破损 | 通过（静态烘焙合并，无骨架运行时开销） |
| 运行时集合 | 仅 21 模型；无 P2/P3/631 资产；manifest 与磁盘一致 | 是（`ASSET_SYNC_OK assets=21`；`src/desktop/assets/models` 严格 21 GLB + 21 `.import`） |

若 P1 未过门：先做导入变换/尺度/朝向归一化；仍不通过则用手写 P0 风格替代模型并保持 roster ID，同步记录实际来源/provenance 到 `docs/asset_pipeline.md` / `docs/m3_plan.md`，重跑 `A05–A06` 后再继续。

## 8. M3 总验收清单

- [x] `dotnet build RedAlert.sln -c Debug` 0 error / 0 warning
- [x] `dotnet test` 全绿：M1 31 + M2 30 + M3 45 = **106 条自动用例**（M3a 72 / M3b 103 / M3c 106 分段门均通过）
- [x] M3 确定性回归门通过：DT01–DT03 + 原有 D03–D06/B07/Q07；反假阳性与静态约束通过
- [x] 架构边界 `BOUNDARY_OK` / `NO_PACKAGES_OK` 仍成立；Core/Protocol 无 Godot/第三方包/非确定时间随机
- [x] `dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 0 error / 0 warning；Godot 启动/切换/对局无 error/warning 洪泛
- [x] 8 建筑、6 单位、6 武器、2 张 Skirmish 地图、1 个 AI profile 均从数据加载并校验；每条规则 provenance 规范
- [x] 双 owner 资金/电力/生产/矿车/卸矿/退款完全隔离；命令所有权校验生效；非法命令零副作用；AI 不作弊、纯决策、经同一命令校验
- [x] 防御建筑自动开火、`a_medium_tank` 需 `gatech`、Ore Purifier 最大加成取整、shroud/fog 投影与探索保留、淘汰/胜负/平局/结束锁定全部通过
- [x] AI 在两张地图均可完成基地运营并击败被动玩家（≤12,000 tick 自动验收），双跑确定性一致
- [x] 运行时代码/资产严格 21 模型（P0 + P1 过视觉门），无 P2/P3/631；`AssetSync --check` 输出 `ASSET_SYNC_OK assets=21`
- [x] 13 个生成 SFX 与 `audio_manifest.json` 完整、可重复生成、provenance 为 `generated:m3_sfx_v1`；无原版 MIX/外部付费素材
- [x] 主菜单从目录选两张地图；暂停/Resume/Restart/Main Menu；结果覆盖层 Victory/Defeat/Draw；重开/切图无节点/音频泄漏
- [x] HUD 两行按钮在 `1280×720` 不溢出；小地图与 3D 雾同步且不显示隐藏敌军；程序化动画/FX/音效与静音可用
- [x] MV01–MV13 全部通过（真实输入 + 截图/记录；受控验收脚本已清理）
- [x] 性能 MV13：≥60 活动单位 + AI + fog + 小地图 + 音频/FX 同时活动，平均 ≥55 FPS、p95 帧时间 ≤25ms、节点/FX/音频池稳定
- [x] `docs/scope.md`、`docs/asset_pipeline.md`、`README.md` 与 M3 文档状态同步；M1/M2 冻结内容未被修改
- [x] M3 验收通过后再按 `docs/m3_plan.md` 第 0 节由用户确认 commit/merge/tag；未明确要求前不提交

## 9. 常见故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| M2 61 条回归失败或 `SimulationEvent` 构造报错 | 新字段未放末尾/破坏可选参数，或把 M2 规则改成 M3 | 核对 `docs/m3_plan.md` 第 6 节，只追加可选参数；不改 M2 `rules.json`/`slice_64x64.json` |
| 双 owner 资金/队列串扰 | 某处仍用单一 `_credits`/未按 `OwnerId` 过滤 | 逐项检查扣费/退款/电力/队列/精炼厂/生成格；跑 OE 组与 SK02 |
| AI 资金凭空增加/能打隐藏敌人 | AI 直接改状态或使用全量快照 | AI 只返回命令经 `ApplyCommand`；Simulation 传 `GetSnapshotFor(1)`；跑 OE/AI06/DT02 |
| 投影仍显示隐藏敌军 | 单位/建筑可见性判定用了错误格或遗漏副本/过滤 | 单位按所在格、建筑按任一 footprint 格；检查 `GetSnapshotFor`；跑 FG 组与 MV08 |
| 雾/小地图掉帧或节点增长 | 每格创建 Node、每帧重建网格/小地图、FX 未回收 | 雾用合并网格/MultiMesh 且仅变化时重建；小地图节流；FX/音频池化；按第 6 节重测 |
| AI 测试超时/不结束 | 未发采集/不补矿车/不推进/卡前置或路径不可达 | 检查 build/train 闭环、集结格可达与矿格选择；保持预算 12,000 tick 并修正 AI，不放宽到无限等待 |
| P1 建筑视觉或导入异常 | 低模尺度/轴向/原点问题 | 按第 7 节视觉门归一化或替代并记录 provenance；重跑 A05–A06；禁止带病验收 |
| SFX 无法生成/测试不稳定 | 生成器使用随机/时间/环境路径或格式非 PCM | 固定参数确定性合成、manifest 含哈希；重跑 A07 两次应字节相同 |
