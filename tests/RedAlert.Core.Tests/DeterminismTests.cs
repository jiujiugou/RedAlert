using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class DeterminismTests
{
    private const uint ScenarioSeed = GrayboxConstants.DefaultSeed;
    private const int FixedScriptTicks = 200;
    private const int CommandInterval = 17;

    [Fact]
    public void D01_DeterministicRandom_SameSeed_ProducesSame1000Values()
    {
        const uint seed = 0x5241324Du;

        var first = NextValues(seed, 1000);
        var second = NextValues(seed, 1000);

        Assert.Equal(1000, first.Length);
        Assert.Equal(first, second);
    }

    [Fact]
    public void D02_DeterministicRandom_DifferentSeeds_ProduceDifferentSequences()
    {
        var first = NextValues(1u, 100);
        var second = NextValues(2u, 100);

        Assert.False(first.SequenceEqual(second));
    }

    [Fact]
    public void D03_Graybox_NoCommands_200Ticks_HashIsIdentical()
    {
        var first = Simulation.CreateGrayboxScenario(ScenarioSeed);
        var second = Simulation.CreateGrayboxScenario(ScenarioSeed);

        for (var i = 0; i < FixedScriptTicks; i++)
        {
            first.AdvanceOneTick();
            second.AdvanceOneTick();
        }

        Assert.Equal(FixedScriptTicks, first.TickCount);
        Assert.Equal(FixedScriptTicks, second.TickCount);
        Assert.Equal(first.ComputeStateHash(), second.ComputeStateHash());
    }

    [Fact]
    public void D04_FixedCommandScript_200Ticks_SnapshotsAndHashAreIdentical()
    {
        var first = Simulation.CreateGrayboxScenario(ScenarioSeed);
        var second = Simulation.CreateGrayboxScenario(ScenarioSeed);
        var commands = BuildD04Commands(first);

        var firstSnapshots = ExecuteD04Script(first, commands);
        var secondSnapshots = ExecuteD04Script(second, commands);

        Assert.Equal(firstSnapshots.Count, secondSnapshots.Count);
        for (var i = 0; i < firstSnapshots.Count; i++)
        {
            AssertSnapshotsEqual(firstSnapshots[i], secondSnapshots[i]);
        }

        Assert.Equal(first.ComputeStateHash(), second.ComputeStateHash());
    }

    [Fact]
    public void D05_ReversedCommandOrder_ProducesDifferentFinalHash()
    {
        var normal = Simulation.CreateGrayboxScenario(ScenarioSeed);
        var commands = BuildD04Commands(normal);
        ExecuteD04Script(normal, commands);

        var reversedCommands = commands.ToArray();
        (reversedCommands[^2], reversedCommands[^1]) = (reversedCommands[^1], reversedCommands[^2]);

        var reversed = Simulation.CreateGrayboxScenario(ScenarioSeed);
        ExecuteD04Script(reversed, reversedCommands);

        Assert.NotEqual(normal.ComputeStateHash(), reversed.ComputeStateHash());
    }

    [Fact]
    public void D06_ChangedMapFlag_ProducesDifferentFinalHash()
    {
        var normal = Simulation.CreateGrayboxScenario(ScenarioSeed);
        var commands = BuildD04Commands(normal);
        ExecuteD04Script(normal, commands);

        var changedMap = Simulation.CreateGrayboxScenario(ScenarioSeed);
        changedMap.Map.SetCellFlags(new GridPos(0, 0), CellFlags.Walkable);
        ExecuteD04Script(changedMap, commands);

        Assert.NotEqual(normal.ComputeStateHash(), changedMap.ComputeStateHash());
    }

    [Fact]
    public void D07_InvalidBuildingPlacements_AreRejectedWithoutStateChanges()
    {
        var simulation = Simulation.CreateGrayboxScenario(ScenarioSeed);
        simulation.Map.SetCellFlags(new GridPos(31, 29), CellFlags.Walkable);

        var beforeTick = simulation.TickCount;
        var beforeNextId = simulation.NextEntityId;
        var beforeHash = simulation.ComputeStateHash();
        var before = simulation.GetSnapshot();

        var invalidCommands = new Command[]
        {
            new PlaceBuildingCommand(0, "a_power_plant", new GridPos(63, 63)),
            new PlaceBuildingCommand(0, "a_power_plant", new GridPos(8, 8)),
            new PlaceBuildingCommand(0, "a_power_plant", new GridPos(31, 29)),
        };

        foreach (var command in invalidCommands)
        {
            var result = simulation.ApplyCommand(command);

            Assert.False(result.Accepted);
            Assert.Equal("invalid_footprint", result.Reason);
            Assert.Equal(beforeTick, simulation.TickCount);
            Assert.Equal(beforeNextId, simulation.NextEntityId);
            Assert.Equal(beforeHash, simulation.ComputeStateHash());

            var snapshot = simulation.GetSnapshot();
            Assert.Equal(before.BlockedCells, snapshot.BlockedCells);
            Assert.Equal(before.Buildings, snapshot.Buildings);
        }

        var valid = simulation.ApplyCommand(new PlaceBuildingCommand(0, "a_power_plant", new GridPos(15, 29)));
        Assert.True(valid.Accepted);
        Assert.Equal(beforeNextId, simulation.NextEntityId);
        Assert.Equal(beforeHash, simulation.ComputeStateHash());

        simulation.AdvanceOneTick();

        Assert.Equal(beforeNextId + 1, simulation.NextEntityId);
        Assert.Contains(simulation.GetSnapshot().Buildings, b =>
            b.Id == beforeNextId &&
            b.Origin == new GridPos(15, 29) &&
            b.Footprint == new Footprint(2, 2));
        Assert.Equal(beforeNextId, simulation.Map.Get(new GridPos(15, 29)).OccupantId);
        Assert.Equal(beforeNextId, simulation.Map.Get(new GridPos(16, 30)).OccupantId);
    }

    private static Command[] BuildD04Commands(Simulation simulation)
    {
        var units = simulation.GetSnapshot().Units;
        var commands = new Command[12];

        for (var i = 0; i < 10; i++)
        {
            var unit = units[1 + (i % 7)];
            var target = new GridPos(14 + (i * 3 % 18), 16 + (i * 5 % 12));
            commands[i] = new MoveUnitCommand(unit.Id, target);
        }

        var specialUnit = units[0];
        commands[10] = new MoveUnitCommand(specialUnit.Id, new GridPos(12, 24));
        commands[11] = new MoveUnitCommand(specialUnit.Id, new GridPos(32, 26));
        return commands;
    }

    private static List<SimulationSnapshot> ExecuteD04Script(
        Simulation simulation,
        IReadOnlyList<Command> commands)
    {
        var snapshots = new List<SimulationSnapshot>(FixedScriptTicks);
        var nextCommand = 0;

        for (var tick = 0; tick < FixedScriptTicks; tick++)
        {
            while (nextCommand < commands.Count && nextCommand * CommandInterval == tick)
            {
                var result = simulation.ApplyCommand(commands[nextCommand]);
                Assert.True(result.Accepted, $"Command {nextCommand} was rejected: {result.Reason}");
                nextCommand++;
            }

            simulation.AdvanceOneTick();
            snapshots.Add(simulation.GetSnapshot());
        }

        Assert.Equal(commands.Count, nextCommand);
        return snapshots;
    }

    private static void AssertSnapshotsEqual(SimulationSnapshot expected, SimulationSnapshot actual)
    {
        Assert.Equal(expected.Tick, actual.Tick);
        Assert.Equal(expected.MapWidth, actual.MapWidth);
        Assert.Equal(expected.MapHeight, actual.MapHeight);
        Assert.Equal(expected.BlockedCells, actual.BlockedCells);
        Assert.Equal(expected.Units, actual.Units);
        Assert.Equal(expected.Buildings, actual.Buildings);
    }

    private static uint[] NextValues(uint seed, int count)
    {
        var random = new DeterministicRandom(seed);
        var values = new uint[count];
        for (var i = 0; i < values.Length; i++)
        {
            values[i] = random.NextUint();
        }

        return values;
    }
}
