# M2 测试步骤与验收清单

Status: acceptance complete and frozen as tag `m2` — 61 automated tests pass, startup smoke 0 warnings, V01–V09 interactive acceptance passed — 2026-12-24
配套：`docs/m2_plan.md`（契约与决策门、第 0 节分支约定）、`docs/m2_dev_steps.md`（开发顺序）；M1 的 31 条用例见 `docs/m1_test_steps.md`。

## 1. 测试策略

| 层 | 手段 | 目标 |
|---|---|---|
| M1 回归 | xUnit 原有 31 条用例（G/F/C/P/D 组） | 经济/生产/战斗加入后，网格、占位、寻路、固定 tick 与确定性不退化 |
| M2a 规则与闭环 | xUnit 新增 R/E/Q/B/A 组，共 30 条 | 规则表 provenance、强类型加载、经济电力、生产前置与队列、战斗击毁、资产同步 |
| M2b 可玩切片 | Godot 交互验收 V01–V09（真实输入回放 + 截图复核） | P0 模型朝向/尺度、HUD、9 条核心闭环、20+ 单位性能 |

沿用 M1 建立的 xUnit 工程，不另建测试框架。M2a 全绿后才允许进入 M2b。

## 2. 运行命令

```bash
cd D:/Code/RedAlert

# 全量构建与全量测试（含 M1 回归 + M2 新增）
dotnet build RedAlert.sln -c Debug
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug

# 按分组跑（开发时快速反馈）
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~R0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~E0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~Q0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~B0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~A0"

# 确定性回归单独跑
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug -- --filter "FullyQualifiedName~D0"

# M2b 客户端构建与启动（改完 C# 必先 build）
dotnet build src/desktop/RedAlert.Client.csproj -c Debug
"D:/Godot/Godot_v4.8-stable_mono_win64/Godot_v4.8-stable_mono_win64.exe" --path "D:/Code/RedAlert/game"
```

成功标志：`已通过! - 失败: 0，通过: N`、退出码 0。

## 3. 自动测试用例清单

### R 组 — 规则表与 RulesDatabase（Step 1–2）

| 编号 | 输入 | 期望 |
|---|---|---|
| R01 | 加载口径已拍板的 `data/rules/rules.json` | 5 建筑 + 3 单位 + ≥1 武器全部解析为强类型对象，零异常 |
| R02 | 每条建筑/单位/武器记录 | `provenance` 非空，路线 A 含 `rulesmd.ini:`/`artmd.ini:`，路线 B 为 `custom:m2_slice_v1` |
| R03 | 构造缺失 `cost` 字段的 JSON | `RulesDatabase.Load` 抛异常并包含字段路径 |
| R04 | 构造引用不存在 `Prerequisites` 或 `WeaponId` 的 JSON | 加载期抛异常 |
| R05 | 构造重复 `id` 或负 `Strength` 的 JSON | 加载期抛异常 |

### E 组 — 经济与电力（Step 3）

| 编号 | 输入 | 期望 |
|---|---|---|
| E01 | 矿车移动至矿格并连续采集 N tick | `OreLoad` 递增至 `OreCapacity`，矿格储量递减 |
| E02 | 矿车满载 | 自动寻路至最近已建成精炼厂（同距按 `Id` 升序） |
| E03 | 矿车抵达精炼厂卸货 | `OreLoad` 归零，`Credits` 增加对应金额，产生 `harvester_unloaded` 事件 |
| E04 | 矿格储量耗尽 | 该格变为普通可走格，矿车不再获得矿石 |
| E05 | 建成发电厂前后对比 | `PowerProduced` 按规则表增加；`PowerConsumed` 汇总所有建筑 |
| E06 | `PowerConsumed > PowerProduced` | `LowPower = true`，生产推进按规则系数减速 |
| E07 | 余额不足时 `StartProductionCommand` | 返回 `Accepted=false, "insufficient_credits"`，Credits、队列、占用均不变 |

### Q 组 — 生产队列与前置（Step 4）

| 编号 | 输入 | 期望 |
|---|---|---|
| Q01 | 前置已满足、余额足够时建造发电厂 | 扣费、创建 `ProductionSnapshot`，`ProgressTicks=0` |
| Q02 | 前置未满足（无建造场时造兵营） | 返回 `Accepted=false, "missing_prerequisite"`，零副作用 |
| Q03 | 队列推进 `BuildTicks` 个 tick | 建筑落成，生成 `BuildingState` 并写入 `OccupantId` |
| Q04 | 建造过程中目标格被占用 | 完成时二次校验失败：退款、发拒绝事件、不覆盖占用 |
| Q05 | 单位训练完成 | 在固定顺序找到的第一个空格生成 `UnitState` |
| Q06 | `CancelProductionCommand` | 按 `rules.json` 定义比例退款，队列移除，后续快照不含该项 |
| Q07 | 两个队列同时推进 | 按 `QueueKey` 字典序处理，双跑快照与哈希完全一致 |

### B 组 — 战斗与击毁（Step 5）

| 编号 | 输入 | 期望 |
|---|---|---|
| B01 | 单位在射程内对静态目标发 `AttackCommand` | 经过 `ReloadTicks` 后目标 `Hp` 按 `Damage * ArmorMultiplier` 减少 |
| B02 | 目标不在射程 | 单位先寻路至射程内再开火，不隔空伤害 |
| B03 | 不同护甲类型对同一武器 | 伤害按 `ArmorMultiplier` 区分，结果符合 `rules.json` |
| B04 | 目标 `Hp <= 0` | 目标移除；若为建筑则 `ClearOccupancy`；发 `entity_destroyed` 事件 |
| B05 | 击毁静态敌方目标 | 产生 `Victory` 事件 |
| B06 | 对友军发 `AttackCommand` | 拒绝（或按规则不加伤害），不得自行扣血 |
| B07 | 完整战斗序列跑两遍 | 每 tick 快照逐字段一致，`ComputeStateHash()` 逐字符相同 |

### A 组 — 资产与地图同步（Step 1 / Step 6）

| 编号 | 输入 | 期望 |
|---|---|---|
| A01 | 读取 `data/maps/slice_64x64.json` | `MapGrid` 尺寸 64×64，矿格/阻挡/出生点与目标坐标一致 |
| A02 | 规则表 footprint 与地图校验 | 所有建筑的 `Footprint` 与 `dimensions_m` 无推导关系，来源为 `rules.json` |
| A03 | 运行 `tools/AssetSync` | `src/desktop/assets/models/` 仅含切片子集（5 建筑 + 3 单位 + 选定地形/特效），无 631 全量文件 |
| A04 | 校验 `src/desktop/assets/manifest.json` | 每个 `asset_id` 对应的 `.glb` 存在且非空，预期尺寸与冻结清单一致 |

## 4. 确定性回归门（M2a 必过）

沿用 `docs/m1_test_steps.md` 第 3 节的 D03 + D04 + D05 + D06 四条，并追加：

- **M2 完整脚本双跑**：创建建造场 → 发电厂 → 精炼厂 → 矿车采集回炉 → 兵营 → 训练单位 → 攻击静态目标，跑 600 tick，重复两次 `ComputeStateHash()` 逐字符相同。
- **反假阳性**：对调两条 `StartProductionCommand` 顺序，最终哈希必须不同。

## 5. Godot 灰盒/切片交互测试（V01–V09）

前置：`dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 成功、窗口启动、控制台 0 error / 0 warning。

| 编号 | 操作 | 期望 |
|---|---|---|
| V01 | 启动窗口观察 8 个 P0 模型 | 建造场/发电厂/精炼厂/兵营/战车工厂与 3 单位正确加载，+X 朝前、贴地、无躺倒或异常缩放 |
| V02 | 检查 HUD 资源栏 | `Credits`、`PowerProduced / PowerConsumed` 与 Core 快照一致 |
| V03 | 建造栏放置发电厂 | 预览按 `rules.json` 的真实 footprint 显示绿/红；合法点击后扣费并进入生产进度 |
| V04 | 非法位置点击（越界/重叠/阻挡） | 预览红色、点击无效、Credits 不变 |
| V05 | 低电状态观察 | 电力消耗超产出时 HUD 提示低电，生产进度明显变慢 |
| V06 | 框选矿车，右键金色矿格 | 矿车前往采集，载量变化；满载后自动回精炼厂卸货，Credits 增加 |
| V07 | 建造兵营并训练步枪兵/火箭兵 | 前置校验生效、扣费、按建造时间产出，新单位可在场景中找到 |
| V08 | 选中作战单位，右键静态敌方目标 | 单位靠近并开火，目标血条下降直至摧毁，出现胜利提示 |
| V09 | 生成 20+ 单位并批量移动 | 移动流畅无掉帧，控制台无报错、无节点泄漏迹象 |

验收方式（2026-12-24）：在 Godot 窗口内通过真实输入事件回放执行 V01–V09 并逐张复核截图；临时验收脚本已移除，不进入产品代码。

## 6. M2 总验收清单

- [x] `dotnet build RedAlert.sln -c Debug` 0 error / 0 warning
- [x] `dotnet test` 全绿：M1 31 条 + M2 30 条 = **61 条自动用例**
- [x] M2 确定性回归门（含 600 tick 完整闭环双跑 + 反假阳性）通过
- [x] 架构边界静态检查 `BOUNDARY_OK` / `NO_PACKAGES_OK` 仍成立
- [x] `dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 0 error / 0 warning
- [x] V01–V09 交互验收全部通过（21 单位批量移动平均 60.1 FPS，节点 267→267）
- [x] `docs/rules.md` 口径已更新，每条规则值可追溯 provenance
- [x] `src/desktop/assets/` 仅含切片子集；`git status --short` 无 M3/M4 越界产物
- [x] `docs/vertical_slice.md` Acceptance checklist 逐条勾选完毕

## 7. 常见故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| 规则表加载报字段路径错误 | JSON 字段名与 `RulesDatabase` 不一致，或漏 provenance | 按异常指出的路径修 `rules.json`，不要改 Core 静默兜底 |
| 建筑落成时二次校验失败 | 建造期间该格被占用 | 属预期保护行为；检查退款事件与并发命令序列 |
| GLB 模型躺倒或朝错 | Blender Z-up → glTF Y-up 导入变换 | 在 `AssetLoader` 统一修正旋转，重跑 V01 核验 |
| 加经济/战斗后确定性失败 | 引入了时间/随机全局源或不稳定排序 | 跑 `--filter "FullyQualifiedName~D0"` 定位，核对队列与实体排序 |
| 低电无效果 | 减速系数未在 `rules.json` 定义 | 补规则字段并在 `ProductionSystem` 按表读取，勿硬编码 |
