# M1 开发步骤（按序执行，每步可独立验收）

Status: done — 2026-12-24（M1 已验收并冻结）
总纲与类型契约见 `docs/m1_plan.md`，测试细则见 `docs/m1_test_steps.md`。

执行原则：**测试先行，一次只做一步，每步跑完对应测试并确认 0 error / 0 warning 再进入下一步。** 禁止跨步并行写文件，禁止提前引入 M2 内容。

---

## Step 0 — 环境与 xUnit 测试工程（已完成）

**目标**：确认构建链可用，建立专业 xUnit 测试工程并验证测试发现与执行。

**产出文件（已落地）**

```text
tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj
tests/RedAlert.Core.Tests/GlobalUsings.cs
tests/RedAlert.Core.Tests/ToolchainSmoke.cs   # 工具链自检，Step 1 后可删除
tests/README.md
```

**已装包（实测联网还原成功）**

| 包 | 版本 | 作用 |
|---|---|---|
| `xunit` | 2.9.3 | 断言与 `[Fact]` / `[Theory]` |
| `xunit.runner.visualstudio` | 4.0.2 | VSTest 适配 |
| `Microsoft.NET.Test.Sdk` | 18.13.0 | `dotnet test` 宿主 |

`csproj` 设 `net10.0`、`IsPackable=false`、`IsTestProject=true`，引用 `RedAlert.Core` 与 `RedAlert.Protocol`；`GlobalUsings.cs` 保留 `global using Xunit;`。

**验证命令**

```bash
cd D:/Code/RedAlert
dotnet --version                       # 期望 10.0.201
dotnet build RedAlert.sln -c Debug
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug
```

**完成判据**：`RedAlert.sln` 构建 0/0；`dotnet test` 输出「已通过! - 失败: 0，通过: 1」并退出码 0。Step 1 起按分组写 `[Fact]` / `[Theory]` 测试类即可，无需再改工程配置。

---

## Step 1 — Protocol 契约 + MapGrid 与占用校验

**目标**：把前后端共享的 DTO 与格子数据模型定死，实现 footprint 校验。

**产出文件**

```text
src/common/Protocol/Commands.cs
src/common/Protocol/Snapshots.cs
src/common/Protocol/IGameSession.cs
src/common/Core/GrayboxConstants.cs
src/common/Core/MapGrid.cs
tests/RedAlert.Core.Tests/GridTests.cs
tests/RedAlert.Core.Tests/FootprintTests.cs
tests/RedAlert.Core.Tests/ProtocolTests.cs
```

**实现要点**

- 三个 Protocol 文件严格照 `docs/m1_plan.md` 第 5 节签名实现，不额外加字段。
- `MapGrid` 构造：`MapGrid(int width, int height, byte defaultTerrain = 0)`，全部格初始化为 `Walkable | Buildable`、`Height = 0`、`OccupantId = 0`。
- `MapCell` 用 `readonly record struct`，便于按值比较与序列化。
- `CanPlaceFootprint(GridPos origin, Footprint fp, out GridPos[] cells)` 必须同时校验：
  1. 矩形内每格 `InBounds`；
  2. 每格 `IsBuildable()`（含 `Walkable` 语义，具体以 `Buildable` 标志为准）；
  3. 每格 `OccupantId == 0`。
  - 任一不满足返回 `false`，`cells` 置空数组，不得部分写入。
- `SetOccupancy` / `ClearOccupancy` 只对已通过 `CanPlaceFootprint` 的矩形调用，写入 `OccupantId`；`ClearOccupancy` 校验 `OccupantId == ownerEntityId` 才清零，避免误清他人占用。
- 提供 `SetCellFlags(GridPos p, CellFlags flags)` 供灰盒场景布置阻挡格与矿格。

**对应测试**：G01–G06、F01–F06、C01–C03（见 `docs/m1_test_steps.md`）。

**完成判据**：上述测试全绿；`MapGrid` 源码不含任何 Godot 类型。

---

## Step 2 — A* 寻路、确定性 PRNG 与状态哈希

**目标**：实现可复现的路径搜索与状态指纹，为确定性门铺路。

**产出文件**

```text
src/common/Core/UnitState.cs
src/common/Core/BuildingState.cs
src/common/Core/AStarPathfinder.cs
src/common/Core/DeterministicRandom.cs
src/common/Core/StateHasher.cs
tests/RedAlert.Core.Tests/PathfindingTests.cs
tests/RedAlert.Core.Tests/DeterminismTests.cs
```

**实现要点**

- `AStarPathfinder.TryFindPath`：
  - 四邻，扩展顺序固定为 **N(0,-1) → E(1,0) → S(0,1) → W(-1,0)**；
  - 代价 `G = 1`，启发式曼哈顿距离 `H = |dx| + |dy|`，`F = G + H`；
  - 同 `F` 时按 `G` 小者优先，再按格索引 `y * Width + x` 小者优先（禁止用不稳定排序）；
  - 起点/终点不可走、或终点被占用时返回 `false`；
  - 返回路径**包含起点与终点**，用于渲染层插值。
- `DeterministicRandom`：xorshift32，`NextUint()` 不得使用 `System.Random` 或时间种子；同 seed 连续 1000 次输出必须完全一致。
- `StateHasher.Compute(MapGrid, int tick, IReadOnlyList<UnitState>, IReadOnlyList<BuildingState>)` 严格按 `docs/m1_plan.md` 第 5 节的规范化编码与 SHA-256 输出；实体按 `Id` 升序写出，格按行优先写出。

**对应测试**：P01–P07、D01–D02。

**完成判据**：上述测试全绿；同输入两次哈希逐字符相同。

---

## Step 3 — Simulation 固定 tick 与命令执行

**目标**：让 Core 能接收命令、按固定 tick 推进、产出只读快照。

**产出文件**

```text
src/common/Core/Simulation.cs
tests/RedAlert.Core.Tests/DeterminismTests.cs
tests/RedAlert.Core.Tests/ProtocolTests.cs
```

**实现要点**

- `Simulation : IGameSession` 内部持有 `MapGrid`、`List<UnitState>`、`List<BuildingState>`、`int _tick`、`int _nextEntityId`、`List<Command> _pendingCommands`；额外暴露只读 `TickCount`、`NextEntityId`、`Map`。
- `ApplyCommand(Command)` **不立即执行**：入队前做只读校验，非法命令立即返回 `false` 且不改变状态、不入队；合法命令只入队并返回 `Accepted`，tick 内再次校验后按入队顺序执行（保证命令执行顺序与 tick 边界确定）。M1 只处理两种命令：
  - `MoveUnitCommand`：单位存在、目标格可走且未被占用时调用 `AStarPathfinder` 求路；无路或目标非法返回 `CommandResult(false, "no_path")`；有路则在 tick 内写入单位的 `Path` 与 `Target`。
  - `PlaceBuildingCommand`：调用 `CanPlaceFootprint`；失败返回 `CommandResult(false, "invalid_footprint")`，**不产生任何状态变更**；成功则在 tick 内分配新 `Id`、写入建筑列表并 `SetOccupancy`。
- `AdvanceOneTick()` 固定顺序：
  1. `_tick++`
  2. 按入队顺序排空 `_pendingCommands`
  3. 遍历单位（按 `Id` 升序）沿路径前进一格，更新 `PrevCell` 与 `Cell`
  4. 返回，不依赖外部 `delta`
- `GetSnapshot()` 返回全只读副本（数组拷贝），不暴露内部可变引用。
- 灰盒初始场景工厂 `Simulation.CreateGrayboxScenario(uint seed, int unitCount = 8)`：64×64 网格、若干阻挡格、3×3 建造场、默认 8 个单位；客户端传 `unitCount = 24` 覆盖 20+ 单位压力场景，不改变默认确定性规则。

**对应测试**：D01–D07、C04–C05。

**完成判据**：确定性双跑测试通过；非法建造命令不产生占用与 ID 递增；无路径命令不移动单位。

---

## Step 4 — LocalGameSession 与 Godot 灰盒客户端

**目标**：把 Core 接到 Godot，实现可见、可操作的灰盒。

**产出文件**

```text
src/desktop/scripts/Session/LocalGameSession.cs
src/desktop/scripts/Bootstrap/Bootstrap.cs
src/desktop/scripts/Input/InputController.cs
src/desktop/scripts/World/MapRenderer.cs
src/desktop/scripts/World/EntityView.cs
src/desktop/scenes/Main.tscn
src/desktop/project.godot（如需要注册脚本入口）
```

**实现要点**

- `LocalGameSession : IGameSession`：包装 `Simulation`，`SendCommand` 直接转发；`AdvanceTick` 调 `AdvanceOneTick`；`GetSnapshot` 调 `GetSnapshot`。不含任何 Godot 依赖也可以，放在 `src/desktop/scripts/Session/` 作为客户端会话适配层。
- `Bootstrap` 持有 `LocalGameSession` 单例与 `float _accumulator`，在 `_Process(double delta)` 中：
  ```csharp
  _accumulator += (float)delta;
  while (_accumulator >= GrayboxConstants.TickDt)
  {
      _session.AdvanceTick();
      _accumulator -= GrayboxConstants.TickDt;
  }
  ```
  设最大每帧追赶步数（如 5）防止卡顿后雪崩，超出部分丢弃并输出一次警告。
- `InputController`：
  - `Camera3D` 设 `Orthogonal`，固定 yaw/pitch，WASD 平移、滚轮改 `Size`；
  - 屏幕点 → 射线与 `y = 0` 平面求交 → `GridPos((int)(x / CellSizeM), (int)(z / CellSizeM))`；
  - 左键点选/拖拽框选：把单位格坐标 `UnprojectPosition` 到屏幕判矩形包含，维护 `HashSet<int> _selectedIds`；
  - 右键对选中单位发 `MoveUnitCommand`；
  - `1` 键进入建造预览模式，移动鼠标更新绿/红占位方块（用 `MapGrid.CanPlaceFootprint` 的等价只读判断：查 `Snapshot.BlockedCells`），左键发 `PlaceBuildingCommand`，ESC 取消。
- `MapRenderer`：16×16 chunk 合并 `ArrayMesh`（纯色材质），一个 chunk 一个 `MeshInstance3D`，禁止每格一个节点；阻挡/占用格用 `MultiMeshInstance3D` 显示。
- `EntityView`：维护 `Dictionary<int, Node3D>`，每渲染帧读 `GetSnapshot()` 做 diff（新增实例化、删除 `QueueFree`、位置按 `PrevCell → Cell` 与 accumulator 比例插值），**绝不把状态写回 Core**。
- 客户端所有脚本引用 `RedAlert.Core` / `RedAlert.Protocol` 只用于调用与读取，不改 Core。

**验证命令**

```bash
cd D:/Code/RedAlert
dotnet build src/desktop/RedAlert.Client.csproj -c Debug
"D:/Godot/Godot_v4.8-stable_mono_win64/Godot_v4.8-stable_mono_win64.exe" --path "D:/Code/RedAlert/game"
```

**完成判据**：Godot 窗口启动无报错；相机可动、方块地形与建筑/单位可见；框选与右键移动生效；非法建造预览显示红色且不扣状态。

---

## Step 5 — M1 验收与冻结

**目标**：按 `docs/m1_plan.md` 第 7 节逐条验收，冻结 M1 产物。

**执行**

1. 运行 `docs/m1_test_steps.md` 中全部自动测试与手动灰盒检查项。
2. 检查越界：`git status --short` 与源码搜索，确认无 GLB、无 M2 规则数值、无 Godot 类型渗入 Core。
3. 在 `docs/m1_plan.md` 勾选 DoD，状态改为 `done`。
4. 在 `README.md` 更新进度，注明 M1 冻结、M2 待拍板 `docs/rules.md` 数据口径。

**完成判据**：DoD 全勾；进入 M2 前不再往 M1 追加功能。

---

## 禁止事项（每步都适用）

- 不把 `godot_mvp` 的 C# 代码拷进 `src/desktop/`（那版以节点树为状态源，与架构冲突）。
- 不在 Core 使用 `GD.Randf()`、`DateTime.Now`、`System.Random`、Godot 物理或 `AStarGrid2D`。
- 不导出或导入 631 个 GLB；不写经济、生产、战斗、AI、HUD、音效。
- 不因「先把画面做出来」而跳过 Step 1–3 的测试先行步骤。
