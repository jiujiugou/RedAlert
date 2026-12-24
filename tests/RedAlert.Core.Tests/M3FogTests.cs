using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class M3FogTests
{
    [Fact]
    public void FG01_CircleFormulaAndFootprintDistanceBoundaries()
    {
        var map = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
            },
            new[]
            {
                ("a_rifleman", 0, 16, 16),
                ("a_ore_truck", 1, 30, 10),
            });
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 1000);
        var visibility = simulation.GetSnapshotFor(0).Visibility!.Value;
        Assert.Equal(0, visibility.OwnerId);
        var visible = visibility.VisibleCells.ToHashSet();

        Assert.Contains(new GridPos(11, 16), visible);
        Assert.Contains(new GridPos(13, 12), visible);
        Assert.Contains(new GridPos(16, 21), visible);
        Assert.DoesNotContain(new GridPos(10, 16), visible);
        Assert.DoesNotContain(new GridPos(12, 12), visible);
        Assert.DoesNotContain(new GridPos(16, 22), visible);

        Assert.Contains(new GridPos(10, 2), visible);
        Assert.DoesNotContain(new GridPos(11, 2), visible);
        Assert.DoesNotContain(new GridPos(8, 8), visible);

        Assert.Equal(visible.Count, visibility.VisibleCells.Length);
        Assert.Equal(visibility.ExploredCells.Distinct().Count(), visibility.ExploredCells.Length);
        Assert.All(visibility.VisibleCells, cell =>
        {
            Assert.InRange(cell.X, 0, 31);
            Assert.InRange(cell.Y, 0, 31);
        });
        AssertRowMajor(visibility.VisibleCells);
        AssertRowMajor(visibility.ExploredCells);

        var zeroSightRules = M3TestHelpers.MutateRules(root =>
            root["units"]!.AsArray()[0]!["sight_cells"] = 0);
        var zeroSightMap = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
            },
            new[] { ("a_rifleman", 0, 16, 16) },
            rules: zeroSightRules);
        var zeroSight = Simulation.CreateSkirmishScenario(zeroSightRules, zeroSightMap, null, 1000)
            .GetSnapshotFor(0).Visibility!.Value;
        Assert.DoesNotContain(new GridPos(16, 16), zeroSight.VisibleCells.ToHashSet());
        Assert.Contains(new GridPos(10, 2), zeroSight.VisibleCells.ToHashSet());
    }

    [Fact]
    public void FG02_ProjectedSnapshotIncludesOwnStateAndOnlyVisibleEnemies()
    {
        var map = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
                ("a_ore_refinery", 1, 10, 13),
            },
            new[]
            {
                ("a_rifleman", 0, 10, 10),
                ("a_rifleman", 1, 12, 10),
                ("a_rocket", 1, 25, 25),
            });
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 2000);
        var origin = M3TestHelpers.FindFreeOrigin(simulation, TestData.M3Rules.Buildings["a_power_plant"].Footprint);
        Assert.True(simulation.ApplyCommand(new StartProductionCommand(0, "a_power_plant", origin)).Accepted);
        simulation.AdvanceOneTick();

        var projected = simulation.GetSnapshotFor(0);
        Assert.Equal(0, projected.ViewerOwnerId);
        Assert.NotNull(projected.Visibility);
        Assert.NotEmpty(projected.Visibility!.Value.VisibleCells);
        Assert.Equal(2000 - TestData.M3Rules.Buildings["a_power_plant"].Cost, projected.Resources.Credits);
        Assert.Single(projected.ProductionQueues);
        Assert.Equal(0, projected.ProductionQueues[0].OwnerId);

        var ownUnits = projected.Units.Where(u => u.OwnerId == 0).ToArray();
        Assert.Single(ownUnits);
        Assert.Equal("a_rifleman", ownUnits[0].TypeId);
        Assert.Contains(projected.Units, u => u.OwnerId == 1 && u.Cell == new GridPos(12, 10));
        Assert.DoesNotContain(projected.Units, u => u.OwnerId == 1 && u.Cell == new GridPos(25, 25));

        var ownBuildings = projected.Buildings.Where(b => b.OwnerId == 0).ToArray();
        Assert.Single(ownBuildings);
        Assert.Equal("a_construction_yard", ownBuildings[0].TypeId);
        Assert.Contains(projected.Buildings, b => b.OwnerId == 1 && b.TypeId == "a_ore_refinery");
        Assert.DoesNotContain(projected.Buildings, b => b.OwnerId == 1 && b.TypeId == "a_construction_yard");
    }

    [Fact]
    public void FG03_OwnerVisibilityAndProjectionAreIndependent()
    {
        var map = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
            },
            new[]
            {
                ("a_rifleman", 0, 10, 10),
                ("a_rocket", 1, 20, 20),
            });
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 2000);
        Assert.True(simulation.ApplyCommand(
            new StartProductionCommand(1, "a_power_plant", new GridPos(26, 26))).Accepted);
        simulation.AdvanceOneTick();

        var view0 = simulation.GetSnapshotFor(0);
        var view1 = simulation.GetSnapshotFor(1);
        Assert.Equal(0, view0.Visibility!.Value.OwnerId);
        Assert.Equal(1, view1.Visibility!.Value.OwnerId);
        Assert.NotEqual(view0.Visibility!.Value.VisibleCells, view1.Visibility!.Value.VisibleCells);
        Assert.NotEqual(view0.Visibility!.Value.ExploredCells, view1.Visibility!.Value.ExploredCells);

        Assert.Contains(view0.Visibility!.Value.VisibleCells, c => c == new GridPos(10, 15));
        Assert.DoesNotContain(view1.Visibility!.Value.VisibleCells, c => c == new GridPos(10, 15));
        Assert.Contains(view1.Visibility!.Value.VisibleCells, c => c == new GridPos(20, 14));
        Assert.DoesNotContain(view0.Visibility!.Value.VisibleCells, c => c == new GridPos(20, 14));

        Assert.Equal(2000, view0.Resources.Credits);
        Assert.Equal(1700, view1.Resources.Credits);
        Assert.Empty(view0.ProductionQueues);
        Assert.Single(view1.ProductionQueues);
        Assert.Equal(1, view1.ProductionQueues[0].OwnerId);

        Assert.Contains(view0.Units, u => u.OwnerId == 0);
        Assert.DoesNotContain(view0.Units, u => u.OwnerId == 1);
        Assert.Contains(view1.Units, u => u.OwnerId == 1);
        Assert.DoesNotContain(view1.Units, u => u.OwnerId == 0);
        Assert.Single(view0.Buildings);
        Assert.Equal(0, view0.Buildings[0].OwnerId);
        Assert.Single(view1.Buildings);
        Assert.Equal(1, view1.Buildings[0].OwnerId);
    }

    [Fact]
    public void FG04_ExploredPersistsWhileVisibleTracksMovementAndBuildingLifecycle()
    {
        var moveMap = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
            },
            new[]
            {
                ("a_rifleman", 0, 10, 10),
                ("a_rifleman", 1, 20, 10),
            });
        var moveSim = Simulation.CreateSkirmishScenario(TestData.M3Rules, moveMap, null, 2000);
        var scoutId = moveSim.GetSnapshot().Units.Single(u => u.OwnerId == 0).Id;
        var initialVisible = moveSim.GetSnapshotFor(0).Visibility!.Value.VisibleCells.ToHashSet();
        Assert.Contains(new GridPos(10, 15), initialVisible);
        Assert.DoesNotContain(new GridPos(20, 10), initialVisible);

        Assert.True(moveSim.ApplyCommand(new MoveUnitCommand(scoutId, new GridPos(16, 10))).Accepted);
        TestData.Advance(moveSim, 6);
        var movedView = moveSim.GetSnapshotFor(0).Visibility!.Value;
        var movedVisible = movedView.VisibleCells.ToHashSet();
        var movedExplored = movedView.ExploredCells.ToHashSet();
        Assert.DoesNotContain(new GridPos(10, 15), movedVisible);
        Assert.Contains(new GridPos(10, 15), movedExplored);
        Assert.Contains(new GridPos(20, 10), movedVisible);
        Assert.Contains(moveSim.GetSnapshotFor(0).Units, u => u.OwnerId == 1);

        var buildMap = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
            },
            Array.Empty<(string, int, int, int)>());
        var buildSim = Simulation.CreateSkirmishScenario(TestData.M3Rules, buildMap, null, 2000);
        var powerOrigin = new GridPos(14, 10);
        Assert.DoesNotContain(new GridPos(19, 10), buildSim.GetSnapshotFor(0).Visibility!.Value.VisibleCells);
        TestData.StartAndCompleteBuilding(buildSim, "a_power_plant", powerOrigin);
        Assert.Contains(new GridPos(19, 10), buildSim.GetSnapshotFor(0).Visibility!.Value.VisibleCells);

        var destroyMap = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("gapill", 0, 10, 10),
                ("a_construction_yard", 1, 29, 29),
            },
            new[]
            {
                ("a_light_tank", 1, 13, 10),
                ("a_light_tank", 1, 13, 12),
            });
        var destroySim = Simulation.CreateSkirmishScenario(TestData.M3Rules, destroyMap, null, 2000);
        Assert.Contains(new GridPos(16, 10), destroySim.GetSnapshotFor(0).Visibility!.Value.VisibleCells);
        var pillbox = destroySim.GetSnapshot().Buildings.Single(b => b.TypeId == "gapill");
        var tanks = destroySim.GetSnapshot().Units.Where(u => u.OwnerId == 1).ToArray();
        foreach (var tank in tanks)
        {
            Assert.True(destroySim.ApplyCommand(new AttackCommand(tank.Id, pillbox.Id, 1)).Accepted);
        }

        TestData.AdvanceUntil(
            destroySim,
            () => !destroySim.GetSnapshot().Buildings.Any(b => b.Id == pillbox.Id),
            600,
            "Pillbox was not destroyed.");
        var afterDestroy = destroySim.GetSnapshotFor(0).Visibility!.Value;
        Assert.DoesNotContain(new GridPos(16, 10), afterDestroy.VisibleCells);
        Assert.Contains(new GridPos(16, 10), afterDestroy.ExploredCells);
    }

    [Fact]
    public void FG05_VisibilityArraysAreRowMajorDefensiveCopiesAndInitialized()
    {
        var map = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
            },
            Array.Empty<(string, int, int, int)>());
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 2000);
        var first = simulation.GetSnapshotFor(0).Visibility!.Value;
        Assert.NotEmpty(first.VisibleCells);
        Assert.NotEmpty(first.ExploredCells);
        Assert.Contains(new GridPos(2, 2), first.VisibleCells);
        AssertRowMajor(first.VisibleCells);
        AssertRowMajor(first.ExploredCells);

        var expectedVisible = first.VisibleCells.ToArray();
        var expectedExplored = first.ExploredCells.ToArray();
        Array.Clear(first.VisibleCells);
        Array.Clear(first.ExploredCells);
        Array.Clear(first.ExploredCells);
        var second = simulation.GetSnapshotFor(0).Visibility!.Value;
        Assert.Equal(expectedVisible, second.VisibleCells);
        Assert.Equal(expectedExplored, second.ExploredCells);

        var forOne = simulation.GetSnapshotFor(1).Visibility!.Value;
        Assert.Equal(1, forOne.OwnerId);
        Assert.Contains(new GridPos(29, 29), forOne.VisibleCells);
        Assert.DoesNotContain(new GridPos(2, 2), forOne.VisibleCells);
    }

    [Fact]
    public void FG06_FullSnapshotVsProjectionAndFogSensitivityInStateHash()
    {
        static Simulation Create()
        {
            var map = M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
                ("a_barracks", 1, 23, 29),
                ("a_power_plant", 1, 20, 29),
                },
                new[]
                {
                    ("a_rifleman", 0, 10, 10),
                    ("a_rifleman", 1, 26, 10),
                });
            return Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 2000);
        }

        var fullSim = Create();
        var owner0Origin = M3TestHelpers.FindFreeOrigin(
            fullSim, TestData.M3Rules.Buildings["a_power_plant"].Footprint);
        Assert.True(fullSim.ApplyCommand(
            new StartProductionCommand(0, "a_power_plant", owner0Origin)).Accepted);
        Assert.True(fullSim.ApplyCommand(new StartProductionCommand(1, "a_rifleman")).Accepted);
        fullSim.AdvanceOneTick();
        var full = fullSim.GetSnapshot();
        var projected = fullSim.GetSnapshotFor(0);
        Assert.Null(full.Visibility);
        Assert.Equal(0, full.ViewerOwnerId);
        Assert.Equal(fullSim.CreditsFor(0), full.Resources.Credits);
        Assert.Equal("ongoing", full.MatchOutcome);
        Assert.Equal(2, full.ProductionQueues.Length);
        Assert.NotNull(projected.Visibility);
        Assert.Single(projected.ProductionQueues);
        Assert.Equal(0, projected.ProductionQueues[0].OwnerId);
        Assert.True(full.Units.Length > projected.Units.Length);
        Assert.True(full.Buildings.Length > projected.Buildings.Length);

        var stationary = Create();
        var scouted = Create();
        var scoutId = scouted.GetSnapshot().Units.Single(u => u.OwnerId == 0).Id;
        Assert.True(scouted.ApplyCommand(new MoveUnitCommand(scoutId, new GridPos(14, 10))).Accepted);
        TestData.Advance(scouted, 4);
        Assert.True(scouted.ApplyCommand(new MoveUnitCommand(scoutId, new GridPos(10, 10))).Accepted);
        TestData.Advance(scouted, 4);
        TestData.Advance(stationary, 8);

        Assert.Equal(
            stationary.GetSnapshot().Units.Select(u => u with { PrevCell = u.Cell }),
            scouted.GetSnapshot().Units.Select(u => u with { PrevCell = u.Cell }));
        Assert.Equal(stationary.GetSnapshot().Buildings, scouted.GetSnapshot().Buildings);
        Assert.NotEqual(
            stationary.GetSnapshotFor(0).Visibility!.Value.ExploredCells,
            scouted.GetSnapshotFor(0).Visibility!.Value.ExploredCells);
        Assert.NotEqual(stationary.ComputeStateHash(), scouted.ComputeStateHash());
    }

    private static void AssertRowMajor(GridPos[] cells)
    {
        for (var i = 1; i < cells.Length; i++)
        {
            var previous = cells[i - 1];
            var current = cells[i];
            Assert.True(
                previous.Y < current.Y || (previous.Y == current.Y && previous.X < current.X),
                $"Cells not row-major sorted at index {i}: {previous} then {current}.");
        }
    }
}
