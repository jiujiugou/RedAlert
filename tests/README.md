# Tests

`RedAlert.Core.Tests` 是 xUnit 测试工程，覆盖 `RedAlert.Core` 与 `RedAlert.Protocol`。

- 框架：`xunit 2.9.3`、`xunit.runner.visualstudio 4.0.2`、`Microsoft.NET.Test.Sdk 18.13.0`
- 运行：`dotnet test tests/RedAlert.Core.Tests/RedAlert.Core.Tests.csproj -c Debug`
- 用例规划与执行步骤见 `docs/m1_test_steps.md`

已落地：`GridTests`（G01–G06）、`FootprintTests`（F01–F06）、`ProtocolTests`（C01–C05）、`PathfindingTests`（P01–P07）、`DeterminismTests`（D01–D07）；共 31 条，全部通过。
