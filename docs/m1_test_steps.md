# M1 测试步骤与验收清单

Status: done — 2026-12-24（M1 已验收并冻结）
配套文档：`docs/m1_plan.md`（契约）、`docs/m1_dev_steps.md`（开发顺序）。

## 1. 测试策略

| 层 | 手段 | 依赖 | 目标 |
|---|---|---|---|
| Core 单元与确定性 | xUnit 2.9.3 工程 `tests/RedAlert.Core.Tests`，`dotnet test` 驱动 | xunit + xunit.runner.visualstudio + Microsoft.NET.Test.Sdk | 网格、占位、寻路、命令、固定 tick、逐字节确定性 |
| 架构边界 | 静态检查（grep / csproj 检查） | 无 | Core/Protocol 零 Godot、零 ASP.NET、零第三方包 |
| 客户端灰盒 | Godot 手动冒烟（V01–V08） | Godot 4.8 + MX330 | 相机、拾取、框选、移动、建造预览、无报错 |

**测试框架**：使用专业 xUnit（`xunit 2.9.3` + `xunit.runner.visualstudio 4.0.2` + `Microsoft.NET.Test.Sdk 18.13.0`），工程已建立并实测 `dotnet test` 可发现与执行用例。用例按分组放在对应测试类中（`GridTests` / `FootprintTests` / `PathfindingTests` / `DeterminismTests` / `ProtocolTests`），方法名带 G/F/P/D/C 编号前缀，便于 `--filter` 精准运行。

## 2. 运行命令

```bash
cd D:/Code/RedAlert

# 全量构建（含 Core / Protocol）
dotnet build RedAlert.sln -c Debug

# 全量自动测试
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug

# 按分组跑（开发时快速反馈）
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug --filter "FullyQualifiedName~G0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug --filter "FullyQualifiedName~F0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug --filter "FullyQualifiedName~P0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug --filter "FullyQualifiedName~D0"
dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug --filter "FullyQualifiedName~C0"

# 客户端构建（改完 C# 必跑，Godot 不自动编译）
dotnet build src/desktop/RedAlert.Client.csproj -c Debug
"D:/Godot/Godot_v4.8-stable_mono_win64/Godot_v4.8-stable_mono_win64.exe" --path "D:/Code/RedAlert/game"
```

成功标志：`已通过! - 失败: 0，通过: N`，进程退出码 0；失败时 VSTest 输出失败用例名、断言期望值与实际值。

## 3. 自动测试用例清单

### G 组 — MapGrid 与格子语义（Step 1）

| 编号 | 输入 | 期望 |
|---|---|---|
| G01 | 新建 64×64 网格 | Width=64、Height=64、Cells.Length=4096，每格 Walkable、Buildable、OccupantId=0 |
| G02 | `InBounds((0,0))`、`InBounds((63,63))` | 均 true |
| G03 | `InBounds((-1,0))`、`InBounds((64,0))`、`InBounds((0,64))` | 均 false |
| G04 | `Get((x,y))` 遍历全部格 | 行优先索引 `y * Width + x` 与坐标一一对应 |
| G05 | `SetCellFlags((5,5), Walkable)` 后 `IsWalkable((5,5))` / `IsBuildable((5,5))` | true / false |
| G06 | 设置 `Blocked` 与 `Water` 标志 | `IsWalkable` 为 false，`IsBuildable` 为 false |

### F 组 — Footprint 与占用（Step 1）

| 编号 | 输入 | 期望 |
|---|---|---|
| F01 | 空网格上 `CanPlaceFootprint((10,10), 2×2)` | true，`cells` 恰好 4 格且坐标正确 |
| F02 | 3×3 跨边界 `CanPlaceFootprint((62,62), 3×3)` | false，`cells` 为空数组 |
| F03 | 单格设 `Blocked` 后覆盖该格的 2×2 放置 | false，`cells` 为空数组，网格无改动 |
| F04 | `SetOccupancy((10,10), 2×2, id=7)` 后再次 `CanPlaceFootprint` 重叠区域 | false |
| F05 | 同区域 `ClearOccupancy(..., owner=7)` 后再放置 | true，4 格 OccupantId 全为 0 |
| F06 | `ClearOccupancy(..., owner=99)` 清理 id=7 的占用 | 占用保持不变（防误清） |

### C 组 — Protocol 契约（Step 1 / Step 3）

| 编号 | 输入 | 期望 |
|---|---|---|
| C01 | 构造 `MoveUnitCommand` / `PlaceBuildingCommand` | 可被序列化为 JSON 并反序列化还原，字段相等 |
| C02 | 构造 `SimulationSnapshot` 含单位/建筑/阻挡格 | 序列化往返后数组长度与每个字段一致 |
| C03 | `CommandResult(true)` 与 `CommandResult(false, "invalid_footprint")` | Accepted/Reason 字段符合预期 |
| C04 | `IGameSession.SendCommand`（Step 3 由 `Simulation` 实现，Step 4 由 `LocalGameSession` 转发）后未调 `AdvanceTick` | 单位 `Cell` 不变、Tick 不变（命令在 tick 内执行） |
| C05 | `GetSnapshot()` 返回的数组被外部修改 | 不影响下一次 `GetSnapshot()`（只读副本） |

### P 组 — A* 寻路（Step 2）

| 编号 | 输入 | 期望 |
|---|---|---|
| P01 | 空网格 `(0,0) → (3,4)` | 有路，路径长度 8（含起终点），首尾等于起终点，相邻格曼哈顿距离恒为 1 |
| P02 | 起点 = 终点 | 有路，路径仅 1 格 |
| P03 | 中间一堵竖墙仅留一个缺口 | 路径必经缺口，不穿越 `IsWalkable=false` 格 |
| P04 | 完全封闭的目标 | 返回 false，`path` 为空数组 |
| P05 | 终点超出边界 / 终点不可走 | 返回 false |
| P06 | 同一输入连续调用 100 次 | 100 条路径逐格完全一致（无不稳定 tie-break） |
| P07 | 对称地图交换起终点 | 路径长度一致，且反向路径合法（仅验证确定性，不要求严格镜像） |

### D 组 — 固定 tick 与确定性（Step 2 / Step 3）

| 编号 | 输入 | 期望 |
|---|---|---|
| D01 | `DeterministicRandom(seed=0x5241324D)` 连续 1000 次 `NextUint()`，重置后再跑 | 两次序列逐元素一致 |
| D02 | 两个不同 seed 各取 100 次 | 序列不同 |
| D03 | 同一灰盒场景 + 空命令序列跑 200 tick，跑两遍 | `ComputeStateHash()` 逐字符相同 |
| D04 | 固定命令脚本：200 tick 内每 17 tick 发 1 条 `MoveUnitCommand`，跑两遍 | 每次 tick 的快照逐字段一致，最终哈希相同 |
| D05 | **反假阳性**：把 D04 中两条命令顺序对调 | 最终哈希**必须不同** |
| D06 | **反假阳性**：把地图任一格 `Flags` 改一位后重跑 D04 | 最终哈希**必须不同** |
| D07 | `PlaceBuildingCommand` 非法（越界/重叠/不可建） | 返回 `Accepted=false`，Tick 与 `NextEntityId` 不变，地图占用与哈希不变 |

### 确定性门（M1 硬门槛）

D03 + D04 + D05 + D06 **必须同时通过**才算过硬门槛。只通过「两次一样」不足以证明确定性——若哈希函数退化或命令未被真正执行，D05/D06 会立刻暴露。

## 4. 架构边界静态检查

```bash
cd D:/Code/RedAlert

# Core / Protocol 禁止引用 Godot 与 ASP.NET
grep -RniE "Godot|Microsoft\.AspNetCore|System\.Random|DateTime\.Now|GD\.Randf" src/common/Core src/common/Protocol || echo "BOUNDARY_OK"

# 不允许存在任何第三方 PackageReference
grep -R "PackageReference" src/common/Core/RedAlert.Core.csproj src/common/Protocol/RedAlert.Protocol.csproj || echo "NO_PACKAGES_OK"
```

期望输出 `BOUNDARY_OK` 与 `NO_PACKAGES_OK`。

## 5. Godot 灰盒手动测试步骤（V01–V08）

前置：`dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 成功，窗口已启动，控制台 0 error / 0 warning。

| 编号 | 操作 | 期望 |
|---|---|---|
| V01 | 启动窗口 | 正交视角可见 64×64 纯色格子地形、建造场方块、若干单位方块，无黑屏无报错 |
| V02 | WASD + 滚轮 | 相机平移与缩放平滑，视角角度保持固定 |
| V03 | 左键点选一个单位 | 该单位高亮/描边，选中信息可见 |
| V04 | 左键拖拽框选多个单位 | 矩形内单位全部选中，矩形外不选 |
| V05 | 右键点击远处可走格 | 选中单位按格逐步移动，绕过阻挡格，不穿墙 |
| V06 | 按 `1` 进入建造预览，在空地移动鼠标 | 预览方块绿色；移出边界/压到占用格/阻挡格时变红 |
| V07 | 绿色位置左键放置，红色位置左键点击 | 绿色放置成功且该格变为占用；红色点击无任何反应 |
| V08 | 生成 20+ 方块单位并执行批量移动 | 移动流畅，无控制台报错，无节点泄漏迹象 |

## 6. M1 总验收清单

对应 `docs/m1_plan.md` 第 7 节：

- [x] `dotnet build RedAlert.sln -c Debug` 0 error / 0 warning
- [x] `dotnet test` 通过 ≥ 25 条（G01–G06、F01–F06、C01–C05、P01–P07、D01–D07，共 31 条）
- [x] D03/D04/D05/D06 确定性门通过
- [x] 架构边界静态检查输出 `BOUNDARY_OK` 与 `NO_PACKAGES_OK`
- [x] `dotnet build src/desktop/RedAlert.Client.csproj -c Debug` 0 error / 0 warning
- [x] V01–V08 手动检查全部通过
- [x] `git status --short` 无 GLB、无 `data/rules/` 数值文件、无 M2 越界产物

### M1 验收记录（2026-12-24）

- `dotnet build RedAlert.sln -c Debug`：0 warning / 0 error。
- `dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug`：31/31 通过，0 失败，0 跳过；D03–D07 全部通过。
- 架构边界：源码扫描 `BOUNDARY_OK`，`.csproj` 依赖检查 `NO_PACKAGES_OK`；无 GLB、无 `data/rules/` 数值文件。
- `dotnet build src/desktop/RedAlert.Client.csproj -c Debug`：0 warning / 0 error。
- Godot headless 冒烟：退出码 0；实窗手动 V01–V08 通过（相机平移/缩放、点选/框选、右键移动、建造绿/红预览与合法/非法点击、24 单位批量移动）。

## 7. 常见故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| `dotnet` 报 SDK 版本不符 | 本机默认 11.0.101 | `global.json` 锁 10.0.201，在 `D:/Code/RedAlert` 下执行即可 |
| NuGet 报 `Could not find a part of the path` | `~/.nuget/packages` 符号链接目标缺失 | 确认 `D:/DevCache/nuget-packages` 存在 |
| Godot 里跑的是旧逻辑 | Godot 不自动编译 C# | 每次改 `.cs` 后先 `dotnet build src/desktop/RedAlert.Client.csproj` 再启动 |
| 确定性测试偶发失败 | Core 引入了时间/随机全局源或依赖 Dictionary 枚举顺序 | 查 `grep` 静态检查，核对 A* tie-break 与实体排序 |
| `dotnet test` 提示未找到测试 | 测试方法漏标 `[Fact]` / `[Theory]`，或测试类非 `public` | 检查类名与方法可见性，重跑 `dotnet test` |
| NuGet 还原超时 | `api.nuget.org` 302 到 `nuget.azure.cn` | 检查网络与 `~/.nuget/NuGet/NuGet.Config`，已还原的包在本地缓存可离线复用 |
