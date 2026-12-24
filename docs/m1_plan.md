# M1 实施总纲（Graybox）

Status: done — 2026-12-24（M1 已验收并冻结）
上游依据：`docs/scope.md`、`docs/tech_architecture.md`、`docs/vertical_slice.md`

## 1. 目标与定位

M1 只做一件事：**用最低成本验证「纯 C# 确定性 Core + Godot 表现外壳」这套架构能承载 RTS 的核心假设**。

- 不导入任何 GLB，不接原始 RA2 规则/地图，不做 HUD、AI、音效、建造队列。
- 视觉上是灰盒：纯色方块地形、方块建筑、方块单位。
- 通过 M1 的硬门槛后，才允许进入 M2（P0 资产 + 真实规则数值 + 经济/战斗闭环）。

一句话验收：**同一串 Command 喂进 Core 跑 N 个 tick，重复两次得到逐字节一致的状态；Godot 只发命令、只画快照，不持有任何游戏规则。**

## 2. 范围

### 做

| 模块 | 内容 |
|---|---|
| `RedAlert.Core` | 网格数据模型、占用/footprint 校验、A* 寻路、固定 tick 模拟、单位移动、确定性 PRNG、状态哈希 |
| `RedAlert.Protocol` | Command / Snapshot / Event / CommandResult DTO，`IGameSession` 接口 |
| `src/desktop/` Godot 客户端 | 正交相机、屏幕射线拾取格子、灰盒地形/建筑/单位渲染、框选、右键移动、建造绿/红占位预览、固定步长累加器 |
| `tests/RedAlert.Core.Tests` | xUnit 2.9.3 测试工程 + 网格/占位/寻路/移动/确定性/协议契约测试 |

### 不做（M1 越界即视为失败）

- 631 个 GLB 导入；任何 P0/P1 美术资源
- 经济、采矿、生产队列、科技树、战斗与伤害
- 迷雾、地形高度差、水面/桥梁、悬崖分层
- 敌方 AI、多人、服务器、存档/回放文件
- 自定义 shader、动画、UI 面板、音效

## 3. 灰盒约定常量（明确标注为占位，非原版 RA2 数值）

| 常量 | M1 取值 | 说明 |
|---|---|---|
| 地图尺寸 | 64 × 64 格 | `docs/vertical_slice.md` 的 fallback 规格 |
| `CellSizeM` | `4.0f` | 仅用于灰盒渲染换算，真实值待解析原版地图后替换 |
| `TickDt` | `0.05f`（20 Hz） | 固定模拟步长，可配置 |
| 邻域 | 四邻（N/E/S/W），固定 tie-break 顺序 | 保证 A* 确定性；八邻与防穿角留到 M2 |
| 灰盒单位 | 1 × 1 格 | 大单位 footprint 留到 M2 |
| 灰盒建筑 | 2 × 2 格（建造场为 3 × 3） | 仅用于验证 footprint 校验，不宣称是原版 `Foundation=` |
| 起始状态 | 1 座建造场 + 8 个可移动方块单位 + 若干阻挡格 | M1 灰盒测试场景，与 M2 规则表无关 |

`docs/rules.md` 的工作规则「不编造 RA2 数值」在 M1 **不被违反**：以上常量全部属于灰盒调试参数，集中定义在一个 `GrayboxConstants` 静态类中并加注释，永不写入 `data/rules/`，也不在 M2 中当作原版数据复用。

## 4. 架构边界（不可突破）

```text
src/desktop/RedAlert.Client.csproj  -->  src/common/Core, src/common/Protocol
tests/RedAlert.Core.Tests    -->  src/common/Core, src/common/Protocol
src/common/Core            -->  src/common/Protocol + 仅 .NET BCL，零 Godot / ASP.NET / 第三方包
src/common/Protocol        -->  仅 .NET BCL，零 Godot / ASP.NET / 第三方包
```

运行时单向流（与 `docs/tech_architecture.md` 一致）：

```text
InputController / UI
  -> Command (MoveUnit / PlaceBuilding)
  -> IGameSession.SendCommand
      -> LocalGameSession 入队（保持到达顺序）
      -> Simulation.AdvanceOneTick 排空队列并推进固定 tick
  <- SimulationSnapshot（只读）
  <- CommandResult / SimulationEvent
MapRenderer / UnitView（按 EntityId 做 diff，只处理增/删/位置变化）
```

硬约束：

1. `RedAlert.Core` 不引用 `Godot`、`Vector3`、`Node`、`Resource`、`GD.Randf()`、`DateTime.Now`、`System.Random`。
2. Core 内遍历顺序必须确定：数组下标或排序后的键，禁止依赖裸 `Dictionary` 的枚举顺序。
3. 随机性只允许来自 Core 自有 `DeterministicRandom`（xorshift32，显式 seed）。
4. 客户端绝不直接修改 `UnitState` / `MapCell`，一切变更走 `Command`。
5. 模拟由固定 tick 推进，渲染帧只做插值与累加，不把 `delta` 直接喂给模拟。

## 5. 冻结的类型契约

### `src/common/Protocol`

```csharp
public readonly record struct GridPos(int X, int Y);
public readonly record struct Footprint(int Width, int Height);

public abstract record Command;
public sealed record MoveUnitCommand(int UnitId, GridPos Target) : Command;
public sealed record PlaceBuildingCommand(int OwnerId, string BuildingTypeId, GridPos Origin) : Command;

public sealed record CommandResult(bool Accepted, string Reason = "");

public readonly record struct UnitSnapshot(
    int Id, int OwnerId, GridPos Cell, GridPos PrevCell, int Hp, int MaxHp, bool Moving);

public readonly record struct BuildingSnapshot(
    int Id, int OwnerId, string TypeId, GridPos Origin, Footprint Footprint, int Hp, int MaxHp);

public sealed record SimulationSnapshot(
    int Tick,
    int MapWidth,
    int MapHeight,
    GridPos[] BlockedCells,
    UnitSnapshot[] Units,
    BuildingSnapshot[] Buildings);

public interface IGameSession
{
    CommandResult SendCommand(Command command);
    void AdvanceTick();
    SimulationSnapshot GetSnapshot();
}
```

说明：`PrevCell` 供渲染层在两次 tick 之间插值；`BlockedCells` 是灰盒阶段把地形阻挡与建筑占用合并后的只读快照，避免客户端自己算占用。

### `src/common/Core`

```csharp
[Flags] public enum CellFlags : byte
{
    None = 0, Walkable = 1, Buildable = 2, Ore = 4,
    Water = 8, Cliff = 16, Blocked = 32
}

public readonly record struct MapCell(byte Terrain, byte Height, CellFlags Flags, int OccupantId);

public sealed class MapGrid
{
    public int Width { get; }
    public int Height { get; }
    public MapCell[] Cells { get; }
    public bool InBounds(GridPos p);
    public MapCell Get(GridPos p);
    public bool IsWalkable(GridPos p);
    public bool IsBuildable(GridPos p);
    public bool CanPlaceFootprint(GridPos origin, Footprint fp, out GridPos[] cells);
    public void SetOccupancy(GridPos origin, Footprint fp, int ownerEntityId);
    public void ClearOccupancy(GridPos origin, Footprint fp, int ownerEntityId);
}

public static class AStarPathfinder
{
    public static bool TryFindPath(MapGrid grid, GridPos start, GridPos goal, out GridPos[] path);
}

public sealed class DeterministicRandom
{
    public DeterministicRandom(uint seed);
    public uint NextUint();
}

public sealed class Simulation : IGameSession
{
    public static Simulation CreateGrayboxScenario(uint seed, int unitCount = 8);
    public int TickCount { get; }
    public int NextEntityId { get; }
    public MapGrid Map { get; }
    public CommandResult ApplyCommand(Command command);
    public void AdvanceOneTick();
    public SimulationSnapshot GetSnapshot();
    public string ComputeStateHash();   // SHA-256 over canonical byte encoding
}

public static class GrayboxConstants
{
    public const int MapWidth = 64;
    public const int MapHeight = 64;
    public const float CellSizeM = 4.0f;
    public const float TickDt = 0.05f;
    public const uint DefaultSeed = 0x5241324Du; // "RA2M"
}
```

`ComputeStateHash()` 的规范化编码规则（必须冻结，否则确定性测试无意义）：

1. 依次写入小端序 `int`：TickCount、MapWidth、MapHeight。
2. 按 `y` 外层、`x` 内层的行优先顺序写入每格：Terrain(byte)、Height(byte)、Flags(byte)、OccupantId(int)。
3. 按 `Id` 升序写入每个单位：Id、OwnerId、Cell.X、Cell.Y、PrevCell.X、PrevCell.Y、Hp、Moving(byte 0/1)。
4. 按 `Id` 升序写入每座建筑：Id、OwnerId、Origin.X、Origin.Y、Footprint.Width、Footprint.Height、Hp。
5. 对字节序列做 `SHA256.HashData()`，输出小写十六进制字符串。

## 6. 文件落地清单

```text
src/common/Core/
  GrayboxConstants.cs
  MapGrid.cs
  UnitState.cs
  BuildingState.cs
  AStarPathfinder.cs
  DeterministicRandom.cs
  Simulation.cs
  StateHasher.cs
src/common/Protocol/
  Commands.cs
  Snapshots.cs
  IGameSession.cs
src/desktop/scripts/
  Session/LocalGameSession.cs
  Bootstrap/Bootstrap.cs
  Input/InputController.cs
  World/MapRenderer.cs
  World/EntityView.cs
tests/RedAlert.Core.Tests/
  RedAlert.Core.Tests.csproj      # xUnit 2.9.3 + xunit.runner.visualstudio 4.0.2 + Microsoft.NET.Test.Sdk 18.13.0
  GlobalUsings.cs                 # global using Xunit;
  GridTests.cs
  FootprintTests.cs
  PathfindingTests.cs
  DeterminismTests.cs
  ProtocolTests.cs
docs/
  m1_plan.md                      # 本文件
  m1_dev_steps.md                 # 开发步骤
  m1_test_steps.md                # 测试步骤
```

## 7. 完成定义（Definition of Done）

- [x] `dotnet build RedAlert.sln -c Debug` 0 error、0 warning
- [x] `dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug` 31 条全部通过（G01–G06、F01–F06、P01–P07、C01–C05、D01–D07，≥ 25 条）
- [x] 确定性双跑哈希一致，且命令序列不同时哈希必不同
- [x] `RedAlert.Core` / `RedAlert.Protocol` 的 `.csproj` 无任何 Godot/ASP.NET/第三方包引用，源码无 `GD.Randf` / `DateTime.Now` / `System.Random`
- [x] `dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 通过
- [x] Godot 灰盒可启动：正交相机、20+ 方块单位可框选与右键移动、建造预览绿/红校验、无控制台错误
- [x] 不使用 M2 资产与规则；冻结本文件范围后再进入 M2

## 8. 风险与应对

| 风险 | 表现 | 应对 |
|---|---|---|
| NuGet 源被重定向 | `api.nuget.org` 会 302 到 `nuget.azure.cn`，个别包拉取可能慢 | 已实测 xUnit 三个包可正常还原；若失败检查 `~/.nuget/NuGet/NuGet.Config` 与 `D:\DevCache\nuget-packages` |
| Godot 不自动编译 C# | 改完 `.cs` 运行的是旧 DLL | 固定顺序：先 `dotnet build src/desktop/RedAlert.Client.csproj`，再启动 Godot |
| `\.nuget\packages` 悬空符号链接 | NuGet 解压报 `Could not find a part of the path` | 已补建 `D:\DevCache\nuget-packages`；`global.json` 锁 SDK 10.0.201 离线构建 |
| 确定性被悄悄破坏 | 双跑哈希偶尔不同 | 每步开发都跑 `DeterminismTests`，禁止 Core 引入时间/随机全局源 |
| 范围膨胀 | 忍不住导 GLB、加经济或 HUD | M1 越界项一律记入 `docs/vertical_slice.md`，不进 M1 分支 |

## 9. 与 M2 的交接

M1 通过后冻结以下产物供 M2 直接复用：Protocol DTO 与 `IGameSession`、`MapGrid`、`AStarPathfinder`、`Simulation` 固定 tick 骨架、`LocalGameSession`、xUnit 测试工程。M2 开工前必须先拍板 `docs/rules.md` 的数据口径：提供原版 `rulesmd.ini` / `artmd.ini` / 一张 `.mpr/.yrm`，或正式改为「自制简化数值表、标注 custom」，二选一，不混用。
