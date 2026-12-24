using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class M3SkirmishTests
{
    [Fact]
    public void SK01_CreateSkirmishScenarioInitializesBothOwnersAndCredits()
    {
        var defaults = Simulation.CreateSkirmishScenario(TestData.M3Rules, TestData.TwinBasins);
        Assert.Equal(TestData.M3Rules.StartingCredits, defaults.CreditsFor(0));
        Assert.Equal(TestData.M3Rules.StartingCredits, defaults.CreditsFor(1));
        Assert.Equal(0, defaults.ViewerOwnerId);
        Assert.Equal("ongoing", defaults.GetMatchOutcome(0));
        Assert.Equal("ongoing", defaults.GetMatchOutcome(1));
        Assert.Empty(defaults.GetSnapshot().ProductionQueues);
        Assert.NotNull(defaults.GetSnapshotFor(1).Visibility);

        var full = defaults.GetSnapshot();
        Assert.Equal(0, full.ViewerOwnerId);
        Assert.Null(full.Visibility);
        Assert.Equal("ongoing", full.MatchOutcome);
        Assert.Equal(defaults.CreditsFor(0), full.Resources.Credits);
        Assert.Equal(2, full.Buildings.Count(b => b.TypeId == "a_construction_yard"));
        Assert.Equal(2, full.Units.Count(u => u.TypeId == "a_ore_truck"));
        Assert.Equal(2, full.Units.Count(u => u.TypeId == "a_rifleman"));
        Assert.Equal(2, full.Units.Count(u => u.TypeId == "a_rocket"));
        Assert.All(full.Buildings, b => Assert.Equal(b.Hp, b.MaxHp));
        Assert.All(full.Units, u => Assert.Equal(u.Hp, u.MaxHp));

        Assert.Throws<ArgumentOutOfRangeException>(() =>
            Simulation.CreateSkirmishScenario(TestData.M3Rules, TestData.TwinBasins, startingCredits: -1));

        var explicitCredits = Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            TestData.TwinBasins,
            startingCredits: 1234);
        Assert.Equal(1234, explicitCredits.CreditsFor(0));
        Assert.Equal(1234, explicitCredits.CreditsFor(1));
        Assert.Equal(1234, explicitCredits.GetResources(0).Credits);
        Assert.Equal(1234, explicitCredits.GetResources(1).Credits);
        var explicitFull = explicitCredits.GetSnapshot();
        Assert.Equal(explicitFull.Tick, explicitCredits.GetSnapshotFor(0).Tick);
        Assert.Equal(
            explicitFull.Units.Where(u => u.OwnerId == 0),
            explicitCredits.GetSnapshotFor(0).Units);
        Assert.Equal(
            explicitFull.Buildings.Where(b => b.OwnerId == 0),
            explicitCredits.GetSnapshotFor(0).Buildings);
        Assert.Equal(explicitFull.Resources, explicitCredits.GetSnapshotFor(0).Resources);
    }

    [Fact]
    public void SK02_CommandOwnershipAndLegalityAreEnforced()
    {
        var map = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_ore_refinery", 0, 6, 0),
                ("a_barracks", 0, 10, 0),
                ("a_construction_yard", 1, 29, 29),
                ("a_ore_refinery", 1, 23, 29),
                ("a_power_plant", 1, 26, 29),
                ("a_barracks", 1, 20, 29),
            },
            new[]
            {
                ("a_rifleman", 0, 12, 10),
                ("a_ore_truck", 0, 8, 4),
                ("a_rifleman", 1, 20, 10),
            },
            oreCells: new[] { (4, 4, 100) });
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 2000);
        var full = simulation.GetSnapshot();
        var ownRifle = full.Units.Single(u => u.OwnerId == 0 && u.TypeId == "a_rifleman");
        var ownTruck = full.Units.Single(u => u.OwnerId == 0 && u.TypeId == "a_ore_truck");
        var enemyRifle = full.Units.Single(u => u.OwnerId == 1);

        var beforeHash = simulation.ComputeStateHash();
        Assert.Equal("invalid_owner", simulation.ApplyCommand(
            new MoveUnitCommand(ownRifle.Id, new GridPos(13, 10), 1)).Reason);
        Assert.Equal("invalid_owner", simulation.ApplyCommand(
            new HarvestCommand(ownTruck.Id, new GridPos(4, 4), 1)).Reason);
        Assert.Equal("invalid_owner", simulation.ApplyCommand(
            new AttackCommand(ownRifle.Id, enemyRifle.Id, 1)).Reason);
        Assert.Equal("no_path", simulation.ApplyCommand(
            new MoveUnitCommand(ownRifle.Id, new GridPos(-1, 0))).Reason);
        Assert.Equal("invalid_ore_target", simulation.ApplyCommand(
            new HarvestCommand(ownTruck.Id, new GridPos(10, 10))).Reason);
        Assert.Equal("unknown_target", simulation.ApplyCommand(
            new AttackCommand(ownRifle.Id, 9999)).Reason);
        Assert.Equal("friendly_target", simulation.ApplyCommand(
            new AttackCommand(ownRifle.Id, ownTruck.Id)).Reason);
        Assert.Equal("unsupported_command", simulation.ApplyCommand(
            new PlaceBuildingCommand(0, "a_power_plant", new GridPos(14, 10))).Reason);
        Assert.Equal(beforeHash, simulation.ComputeStateHash());

        Assert.True(simulation.ApplyCommand(new MoveUnitCommand(ownRifle.Id, new GridPos(13, 10))).Accepted);
        Assert.True(simulation.ApplyCommand(new HarvestCommand(ownTruck.Id, new GridPos(4, 4))).Accepted);
        Assert.True(simulation.ApplyCommand(new AttackCommand(ownRifle.Id, enemyRifle.Id)).Accepted);
        Assert.True(simulation.ApplyCommand(new StartProductionCommand(1, "a_rifleman")).Accepted);
        simulation.AdvanceOneTick();
        Assert.True(simulation.ApplyCommand(new CancelProductionCommand(1, "infantry")).Accepted);
        simulation.AdvanceOneTick();
        Assert.Equal(0, simulation.ViewerOwnerId);
        Assert.Equal(2000, simulation.CreditsFor(0));
        Assert.Equal(1950, simulation.CreditsFor(1));
        Assert.Empty(simulation.GetSnapshot().ProductionQueues);

        Assert.Equal("unsupported_command", TestData.NewSlice().ApplyCommand(
            new PlaceBuildingCommand(0, "a_power_plant", new GridPos(14, 10))).Reason);
    }

    [Fact]
    public void SK03_EliminationVictoryDefeatDrawAndEndLock()
    {
        var owner0Defeat = Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("a_construction_yard", 1, 29, 29),
                },
                new[] { ("a_rocket", 1, 4, 4) }));
        var yard0 = owner0Defeat.GetSnapshot().Buildings.Single(b => b.OwnerId == 0);
        var rocket1 = owner0Defeat.GetSnapshot().Units.Single(u => u.OwnerId == 1);
        Assert.True(owner0Defeat.ApplyCommand(new AttackCommand(rocket1.Id, yard0.Id, 1)).Accepted);
        TestData.AdvanceUntil(
            owner0Defeat,
            () => owner0Defeat.GetMatchOutcome(0) == "defeat",
            1200,
            "Owner 0 was not defeated.");
        Assert.Equal("victory", owner0Defeat.GetMatchOutcome(1));
        AssertResultLocked(owner0Defeat);

        var owner1Defeat = Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("a_construction_yard", 1, 29, 29),
                },
                new[] { ("a_rocket", 0, 27, 27) }));
        var yard1 = owner1Defeat.GetSnapshot().Buildings.Single(b => b.OwnerId == 1);
        var rocket0 = owner1Defeat.GetSnapshot().Units.Single(u => u.OwnerId == 0);
        Assert.True(owner1Defeat.ApplyCommand(new AttackCommand(rocket0.Id, yard1.Id)).Accepted);
        TestData.AdvanceUntil(
            owner1Defeat,
            () => owner1Defeat.GetMatchOutcome(1) == "defeat",
            1200,
            "Owner 1 was not defeated.");
        Assert.Equal("victory", owner1Defeat.GetMatchOutcome(0));
        AssertResultLocked(owner1Defeat);

        var draw = Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("a_construction_yard", 1, 29, 29),
                },
                new[]
                {
                    ("a_rocket", 0, 5, 5),
                    ("a_rocket", 1, 26, 26),
                }));
        var snap = draw.GetSnapshot();
        var dYard0 = snap.Buildings.Single(b => b.OwnerId == 0);
        var dYard1 = snap.Buildings.Single(b => b.OwnerId == 1);
        var dRocket0 = snap.Units.Single(u => u.OwnerId == 0);
        var dRocket1 = snap.Units.Single(u => u.OwnerId == 1);
        Assert.True(draw.ApplyCommand(new AttackCommand(dRocket0.Id, dYard1.Id)).Accepted);
        Assert.True(draw.ApplyCommand(new AttackCommand(dRocket1.Id, dYard0.Id, 1)).Accepted);
        TestData.AdvanceUntil(
            draw,
            () => !draw.GetSnapshot().Buildings.Any(),
            1200,
            "Both yards were not destroyed.");
        Assert.True(draw.ApplyCommand(new MoveUnitCommand(dRocket0.Id, new GridPos(15, 15))).Accepted);
        Assert.True(draw.ApplyCommand(new MoveUnitCommand(dRocket1.Id, new GridPos(16, 15), 1)).Accepted);
        TestData.AdvanceUntil(
            draw,
            () => draw.GetSnapshotFor(0).Units.Any(u => u.Id == dRocket1.Id) &&
                  draw.GetSnapshotFor(1).Units.Any(u => u.Id == dRocket0.Id),
            100,
            "Rockets did not reach each other.");
        Assert.True(draw.ApplyCommand(new AttackCommand(dRocket0.Id, dRocket1.Id)).Accepted);
        Assert.True(draw.ApplyCommand(new AttackCommand(dRocket1.Id, dRocket0.Id, 1)).Accepted);
        TestData.AdvanceUntil(
            draw,
            () => draw.GetMatchOutcome(0) == "draw",
            300,
            "Draw was not reached.");
        Assert.Equal("draw", draw.GetMatchOutcome(1));
        AssertResultLocked(draw);

        var slice = TestData.NewSlice();
        Assert.False(slice.HasVictory);
        Assert.Equal("ongoing", slice.GetMatchOutcome(0));
    }

    [Fact]
    public void SK04_MatchOutcomeAndViewerEventFiltering()
    {
        var map = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_ore_refinery", 0, 6, 0),
                ("a_barracks", 0, 10, 0),
                ("a_construction_yard", 1, 29, 29),
                ("gapill", 1, 25, 25),
                ("a_power_plant", 1, 26, 29),
                ("a_barracks", 1, 20, 29),
            },
            new[]
            {
                ("a_rifleman", 0, 24, 24),
                ("a_ore_truck", 0, 8, 4),
            },
            oreCells: new[] { (4, 4, 100) });
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 2000);
        var truck = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_ore_truck");
        Assert.True(simulation.ApplyCommand(new StartProductionCommand(0, "a_power_plant",
            M3TestHelpers.FindFreeOrigin(simulation, TestData.M3Rules.Buildings["a_power_plant"].Footprint))).Accepted);
        Assert.True(simulation.ApplyCommand(new StartProductionCommand(1, "a_rifleman")).Accepted);
        Assert.True(simulation.ApplyCommand(new HarvestCommand(truck.Id, new GridPos(4, 4))).Accepted);
        TestData.Advance(simulation, 140);

        var all = simulation.DrainEvents();
        var forZero = simulation.DrainEventsFor(0);
        var forOne = simulation.DrainEventsFor(1);
        Assert.Equal(all.Count(e => e.OwnerId < 0), forZero.Count(e => e.OwnerId < 0));
        Assert.Equal(all.Count(e => e.OwnerId < 0), forOne.Count(e => e.OwnerId < 0));
        Assert.Equal(all.Count(e => e.OwnerId == 0), forZero.Count(e => e.OwnerId == 0));
        Assert.Equal(all.Count(e => e.OwnerId == 1), forOne.Count(e => e.OwnerId == 1));
        Assert.All(forZero, e => Assert.True(e.OwnerId < 0 || e.OwnerId == 0));
        Assert.All(forOne, e => Assert.True(e.OwnerId < 0 || e.OwnerId == 1));
        Assert.All(all.Where(e => e.Kind == "weapon_fired"), e => Assert.Equal(-1, e.OwnerId));
        Assert.Contains(all, e => e.Kind == "production_completed" && e.OwnerId == 0);
        Assert.Contains(all, e => e.Kind == "production_completed" && e.OwnerId == 1);
        Assert.Empty(simulation.DrainEvents());
        Assert.Empty(simulation.DrainEventsFor(0));
        Assert.Empty(simulation.DrainEventsFor(1));

        var kill = Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("a_construction_yard", 1, 29, 29),
                },
                new[] { ("a_rocket", 1, 4, 4) }));
        var yard = kill.GetSnapshot().Buildings.Single(b => b.OwnerId == 0);
        var rocket = kill.GetSnapshot().Units.Single(u => u.OwnerId == 1);
        Assert.True(kill.ApplyCommand(new AttackCommand(rocket.Id, yard.Id, 1)).Accepted);
        TestData.AdvanceUntil(kill, () => kill.GetMatchOutcome(0) == "defeat", 1200);
        Assert.Equal("victory", kill.GetMatchOutcome(1));
        Assert.Equal("defeat", kill.GetSnapshotFor(0).MatchOutcome);
        Assert.Equal("victory", kill.GetSnapshotFor(1).MatchOutcome);

        var results0 = kill.DrainEventsFor(0);
        var results1 = kill.DrainEventsFor(1);
        Assert.Single(results0, e => e.Kind == "Defeat" && e.OwnerId == 0);
        Assert.DoesNotContain(results0, e => e.Kind == "Victory");
        Assert.Single(results1, e => e.Kind == "Victory" && e.OwnerId == 1);
        Assert.DoesNotContain(results1, e => e.Kind == "Defeat");
        Assert.Empty(kill.DrainEventsFor(0));
        Assert.Empty(kill.DrainEventsFor(1));
    }

    private static void AssertResultLocked(Simulation simulation)
    {
        var beforeHash = simulation.ComputeStateHash();
        var drained = simulation.DrainEvents();
        var drained0 = simulation.DrainEventsFor(0);
        var drained1 = simulation.DrainEventsFor(1);
        Assert.Equal(2, drained.Count(e => e.Kind is "Victory" or "Defeat" or "Draw"));
        Assert.Equal(2, drained0.Count(e => e.OwnerId == 0) + drained1.Count(e => e.OwnerId == 1));
        Assert.Equal("match_over", simulation.ApplyCommand(
            new MoveUnitCommand(1, new GridPos(5, 5))).Reason);
        TestData.Advance(simulation, 10);
        Assert.Equal(beforeHash, simulation.ComputeStateHash());
        Assert.Empty(simulation.DrainEvents());
        Assert.Empty(simulation.DrainEventsFor(0));
        Assert.Empty(simulation.DrainEventsFor(1));
    }
}
