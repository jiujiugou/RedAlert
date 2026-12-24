using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class M3DeterminismTests
{
    [Fact]
    public void DT01_FullM3ScriptIsDeterministicAcrossTwoRuns()
    {
        var first = RunFullScript();
        var second = RunFullScript();
        Assert.Equal(first.Samples.Count, second.Samples.Count);
        for (var i = 0; i < first.Samples.Count; i++)
        {
            Assert.Equal(first.Samples[i].Tick, second.Samples[i].Tick);
            Assert.Equal(first.Samples[i].Hash, second.Samples[i].Hash);
            AssertSnapshotsEqual(first.Samples[i].Full, second.Samples[i].Full);
            AssertSnapshotsEqual(first.Samples[i].View0, second.Samples[i].View0);
            AssertSnapshotsEqual(first.Samples[i].View1, second.Samples[i].View1);
        }

        Assert.Equal(first.Events, second.Events);
        Assert.NotEqual(first.Samples[0].Hash, first.Samples[^1].Hash);
        Assert.Contains(first.Events, e => e.Kind == "production_completed" && e.OwnerId == 0);
        Assert.Contains(first.Events, e => e.Kind == "harvester_unloaded" && e.OwnerId == 0);
        Assert.Contains(first.Events, e => e.Kind == "weapon_fired");
        Assert.Contains(first.Samples[^1].Full.Buildings, b => b.TypeId == "gaorep" && b.OwnerId == 0);

        var eliminationFirst = RunEliminationScript();
        var eliminationSecond = RunEliminationScript();
        Assert.Equal(eliminationFirst, eliminationSecond);
    }

    [Fact]
    public void DT02_BothMapsWithAiProduceIdenticalDecisionsEventsAndHash()
    {
        foreach (var mapId in new[] { "m3_twin_basins", "m3_iron_crossing" })
        {
            var first = RunAiScenario(mapId);
            var second = RunAiScenario(mapId);
            Assert.Equal(first.Decisions, second.Decisions);
            Assert.Equal(first.Events, second.Events);
            Assert.Equal(first.Outcome0, second.Outcome0);
            Assert.Equal(first.Outcome1, second.Outcome1);
            Assert.Equal(first.Hash, second.Hash);
            Assert.Equal("victory", first.Outcome1);
            Assert.Equal("defeat", first.Outcome0);
        }
    }

    [Fact]
    public void DT03_HashSensitivityAndPureAiDecision()
    {
        var swappedA = CreateSensitivitySimulation();
        var swappedB = CreateSensitivitySimulation();
        var powerFootprint = TestData.M3Rules.Buildings["a_power_plant"].Footprint;
        var originA = new GridPos(3, 3);
        var originB = new GridPos(26, 3);
        Assert.True(swappedA.Map.CanPlaceFootprint(originA, powerFootprint, out _));
        Assert.True(swappedA.Map.CanPlaceFootprint(originB, powerFootprint, out _));
        Assert.True(swappedA.ApplyCommand(new StartProductionCommand(0, "a_power_plant", originA)).Accepted);
        Assert.True(swappedA.ApplyCommand(new StartProductionCommand(1, "a_power_plant", originB)).Accepted);
        Assert.True(swappedB.ApplyCommand(new StartProductionCommand(0, "a_power_plant", originB)).Accepted);
        Assert.True(swappedB.ApplyCommand(new StartProductionCommand(1, "a_power_plant", originA)).Accepted);
        TestData.Advance(swappedA, 80);
        TestData.Advance(swappedB, 80);
        Assert.NotEqual(swappedA.ComputeStateHash(), swappedB.ComputeStateHash());

        var reconStationary = CreateSensitivitySimulation();
        var reconScout = CreateSensitivitySimulation();
        var scout = reconScout.GetSnapshot().Units.Single(u => u.OwnerId == 0 && u.TypeId == "a_rifleman");
        Assert.True(reconScout.ApplyCommand(new MoveUnitCommand(scout.Id, new GridPos(15, 10))).Accepted);
        TestData.Advance(reconScout, 5);
        Assert.True(reconScout.ApplyCommand(new MoveUnitCommand(scout.Id, scout.Cell with { X = 10 })).Accepted);
        TestData.Advance(reconScout, 5);
        TestData.Advance(reconStationary, 10);
        Assert.Equal(
            reconStationary.GetSnapshot().Units.Select(u => u with { PrevCell = u.Cell }),
            reconScout.GetSnapshot().Units.Select(u => u with { PrevCell = u.Cell }));
        Assert.NotEqual(
            reconStationary.GetSnapshotFor(0).Visibility!.Value.ExploredCells,
            reconScout.GetSnapshotFor(0).Visibility!.Value.ExploredCells);
        Assert.NotEqual(reconStationary.ComputeStateHash(), reconScout.ComputeStateHash());

        var aiSim = TestData.NewSkirmish(aiProfile: TestData.M3AiProfile);
        var ai = new SkirmishAi(TestData.M3AiProfile, TestData.M3Rules, TestData.TwinBasins, 1);
        var beforeAi = aiSim.ComputeStateHash();
        var commands = ai.Decide(aiSim.GetSnapshotFor(1), 10);
        Assert.NotEmpty(commands);
        Assert.Equal(beforeAi, aiSim.ComputeStateHash());

        var creditsA = CreateSensitivitySimulation();
        var creditsB = CreateSensitivitySimulation();
        Assert.True(creditsB.ApplyCommand(new StartProductionCommand(0, "a_rifleman")).Accepted);
        creditsB.AdvanceOneTick();
        Assert.NotEqual(creditsA.ComputeStateHash(), creditsB.ComputeStateHash());

        var ownerA = CreateSensitivitySimulation();
        var ownerB = CreateSensitivitySimulation();
        Assert.True(ownerA.ApplyCommand(new StartProductionCommand(0, "a_rifleman")).Accepted);
        Assert.True(ownerB.ApplyCommand(new StartProductionCommand(1, "a_rifleman")).Accepted);
        ownerA.AdvanceOneTick();
        ownerB.AdvanceOneTick();
        Assert.NotEqual(ownerA.ComputeStateHash(), ownerB.ComputeStateHash());

        var cooldownBase = Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("gapill", 0, 10, 10),
                    ("a_construction_yard", 1, 29, 29),
                },
                new[] { ("a_rifleman", 1, 14, 10) }));
        var cooldownAfter = Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("gapill", 0, 10, 10),
                    ("a_construction_yard", 1, 29, 29),
                },
                new[] { ("a_rifleman", 1, 14, 10) }));
        var enemy = cooldownAfter.GetSnapshot().Units.Single(u => u.OwnerId == 1);
        var pillbox = cooldownAfter.GetSnapshot().Buildings.Single(b => b.TypeId == "gapill");
        Assert.True(cooldownAfter.ApplyCommand(new AttackCommand(enemy.Id, pillbox.Id, 1)).Accepted);
        cooldownBase.AdvanceOneTick();
        cooldownAfter.AdvanceOneTick();
        Assert.NotEqual(cooldownBase.ComputeStateHash(), cooldownAfter.ComputeStateHash());
    }

    private static Simulation CreateSensitivitySimulation()
    {
        return Simulation.CreateSkirmishScenario(
            TestData.M3Rules,
            M3TestHelpers.OpenMap(
                32,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("a_barracks", 0, 6, 0),
                    ("a_construction_yard", 1, 29, 29),
                    ("a_barracks", 1, 23, 29),
                },
                new[]
                {
                    ("a_rifleman", 0, 10, 10),
                    ("a_rifleman", 1, 20, 10),
                }),
            null,
            2000);
    }

    private static GridPos FindOriginAfter(Simulation simulation, Footprint footprint, GridPos after)
    {
        for (var y = after.Y; y < simulation.Map.Height; y++)
        {
            for (var x = after.X; x < simulation.Map.Width; x++)
            {
                var origin = new GridPos(x, y);
                if (origin == after) continue;
                if (simulation.Map.CanPlaceFootprint(origin, footprint, out _)) return origin;
            }
        }

        throw new InvalidOperationException("No further free origin found.");
    }

    private static RunSamples RunFullScript()
    {
        var simulation = Simulation.CreateSkirmishScenario(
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
                    ("a_ore_truck", 0, 8, 4),
                    ("a_rifleman", 0, 10, 10),
                    ("a_rocket", 0, 12, 10),
                    ("a_ore_truck", 1, 23, 27),
                    ("a_rifleman", 1, 20, 10),
                    ("a_rocket", 1, 18, 10),
                },
                new[] { (4, 4, 200), (27, 27, 200) }),
            null,
            2500);

        var samples = new List<(int Tick, string Hash, SimulationSnapshot Full,
            SimulationSnapshot View0, SimulationSnapshot View1)>();
        var events = new List<SimulationEvent>();
        var keyTicks = new HashSet<int> { 0, 1, 20, 65, 100, 150, 205, 260, 420 };

        AssertCommand(simulation, new StartProductionCommand(0, "a_power_plant", new GridPos(6, 0)));
        AssertCommand(simulation, new StartProductionCommand(1, "a_power_plant", new GridPos(23, 29)));
        var units = simulation.GetSnapshot().Units;
        var rifle0Id = units.Single(u => u.OwnerId == 0 && u.TypeId == "a_rifleman").Id;
        var rocket0Id = units.Single(u => u.OwnerId == 0 && u.TypeId == "a_rocket").Id;
        var rifle1Id = units.Single(u => u.OwnerId == 1 && u.TypeId == "a_rifleman").Id;
        var rocket1Id = units.Single(u => u.OwnerId == 1 && u.TypeId == "a_rocket").Id;
        AssertCommand(simulation, new HarvestCommand(
            units.Single(u => u.OwnerId == 0 && u.TypeId == "a_ore_truck").Id, new GridPos(4, 4)));
        AssertCommand(simulation, new HarvestCommand(
            units.Single(u => u.OwnerId == 1 && u.TypeId == "a_ore_truck").Id, new GridPos(27, 27), 1));
        AssertCommand(simulation, new MoveUnitCommand(
            units.Single(u => u.OwnerId == 0 && u.TypeId == "a_rifleman").Id, new GridPos(14, 10)));
        AssertCommand(simulation, new MoveUnitCommand(
            units.Single(u => u.OwnerId == 1 && u.TypeId == "a_rifleman").Id, new GridPos(16, 10), 1));

        for (var tick = 1; tick <= 420; tick++)
        {
            simulation.AdvanceOneTick();
            if (tick == 65)
            {
                AssertCommand(simulation, new StartProductionCommand(0, "a_ore_refinery", new GridPos(6, 3)));
                AssertCommand(simulation, new StartProductionCommand(1, "a_ore_refinery", new GridPos(23, 26)));
            }
            else if (tick == 150)
            {
                AssertCommand(simulation, new StartProductionCommand(0, "gaorep", new GridPos(10, 3)));
                AssertCommand(simulation, new StartProductionCommand(0, "a_barracks", new GridPos(10, 6)));
                AssertCommand(simulation, new StartProductionCommand(1, "a_barracks", new GridPos(20, 29)));
            }
            else if (tick == 205)
            {
                AssertCommand(simulation, new StartProductionCommand(0, "a_rifleman"));
                AssertCommand(simulation, new StartProductionCommand(1, "a_rifleman"));
                AssertCommand(simulation, new AttackCommand(rocket0Id, rifle1Id));
            }
            else if (tick == 260)
            {
                AssertCommand(simulation, new AttackCommand(rifle0Id, rocket1Id));
            }

            events.AddRange(simulation.DrainEvents());
            if (keyTicks.Contains(tick))
            {
                samples.Add((tick, simulation.ComputeStateHash(),
                    simulation.GetSnapshot(), simulation.GetSnapshotFor(0), simulation.GetSnapshotFor(1)));
            }
        }

        return new RunSamples(samples, events);
    }

    private static string RunEliminationScript()
    {
        var simulation = Simulation.CreateSkirmishScenario(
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
        var yard = simulation.GetSnapshot().Buildings.Single(b => b.OwnerId == 0);
        var rocket = simulation.GetSnapshot().Units.Single(u => u.OwnerId == 1);
        AssertCommand(simulation, new AttackCommand(rocket.Id, yard.Id, 1));
        for (var i = 0; i < 1200 && simulation.GetMatchOutcome(0) == "ongoing"; i++)
        {
            simulation.AdvanceOneTick();
        }

        Assert.Equal("defeat", simulation.GetMatchOutcome(0));
        simulation.DrainEvents();
        return simulation.ComputeStateHash();
    }

    private static AiRunSamples RunAiScenario(string mapId)
    {
        var simulation = TestData.NewSkirmish(mapId, TestData.M3AiProfile);
        var map = TestData.M3Catalog.GetMap(mapId);
        var ai = new SkirmishAi(TestData.M3AiProfile, TestData.M3Rules, map, 1);
        var decisions = new List<string>();
        var events = new List<SimulationEvent>();

        for (var i = 0; i < 12000 && simulation.GetMatchOutcome(1) == "ongoing"; i++)
        {
            if ((simulation.TickCount + 1) % TestData.M3AiProfile.DecisionIntervalTicks == 0)
            {
                foreach (var command in ai.Decide(simulation.GetSnapshotFor(1), simulation.TickCount + 1))
                {
                    decisions.Add(Describe(command));
                }
            }

            simulation.AdvanceOneTick();
            events.AddRange(simulation.DrainEvents());
            events.AddRange(simulation.DrainEventsFor(0));
            events.AddRange(simulation.DrainEventsFor(1));
        }

        return new AiRunSamples(
            decisions,
            events,
            simulation.GetMatchOutcome(0),
            simulation.GetMatchOutcome(1),
            simulation.ComputeStateHash());
    }

    private static string Describe(Command command) => command switch
    {
        MoveUnitCommand c => $"move:{c.OwnerId}:{c.UnitId}:{c.Target.X},{c.Target.Y}",
        HarvestCommand c => $"harvest:{c.OwnerId}:{c.UnitId}:{c.OreCell.X},{c.OreCell.Y}",
        AttackCommand c => $"attack:{c.OwnerId}:{c.UnitId}:{c.TargetEntityId}",
        StartProductionCommand c =>
            $"start:{c.OwnerId}:{c.ItemTypeId}:{c.Origin?.X ?? -1},{c.Origin?.Y ?? -1}",
        CancelProductionCommand c => $"cancel:{c.OwnerId}:{c.QueueKey}",
        _ => $"other:{command.GetType().Name}",
    };

    private static void AssertCommand(Simulation simulation, Command command)
    {
        var result = simulation.ApplyCommand(command);
        Assert.True(result.Accepted, $"Command {Describe(command)} rejected: {result.Reason}");
    }

    private static void AssertSnapshotsEqual(SimulationSnapshot expected, SimulationSnapshot actual)
    {
        Assert.Equal(expected.Tick, actual.Tick);
        Assert.Equal(expected.MapWidth, actual.MapWidth);
        Assert.Equal(expected.MapHeight, actual.MapHeight);
        Assert.Equal(expected.BlockedCells, actual.BlockedCells);
        Assert.Equal(expected.OreCells, actual.OreCells);
        Assert.Equal(expected.Units, actual.Units);
        Assert.Equal(expected.Buildings, actual.Buildings);
        Assert.Equal(expected.ProductionQueues, actual.ProductionQueues);
        Assert.Equal(expected.Resources, actual.Resources);
        Assert.Equal(expected.ViewerOwnerId, actual.ViewerOwnerId);
        Assert.Equal(expected.MatchOutcome, actual.MatchOutcome);
        Assert.Equal(expected.Visibility?.OwnerId, actual.Visibility?.OwnerId);
        Assert.Equal(expected.Visibility?.VisibleCells, actual.Visibility?.VisibleCells);
        Assert.Equal(expected.Visibility?.ExploredCells, actual.Visibility?.ExploredCells);
    }

    private sealed record RunSamples(
        List<(int Tick, string Hash, SimulationSnapshot Full, SimulationSnapshot View0, SimulationSnapshot View1)> Samples,
        List<SimulationEvent> Events);

    private sealed record AiRunSamples(
        List<string> Decisions,
        List<SimulationEvent> Events,
        string Outcome0,
        string Outcome1,
        string Hash);
}
