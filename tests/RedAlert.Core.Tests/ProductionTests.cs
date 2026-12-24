using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class ProductionTests
{
    [Fact]
    public void Q01_StartPowerPlant_DeductsCostAndCreatesQueueAtZeroProgress()
    {
        var simulation = TestData.NewSlice();
        var before = simulation.GetSnapshot();

        var result = TestData.Start(simulation, "a_power_plant", new GridPos(12, 8));

        Assert.True(result.Accepted);
        Assert.Equal(before.Resources, simulation.GetSnapshot().Resources);
        Assert.Empty(simulation.GetSnapshot().ProductionQueues);

        simulation.AdvanceOneTick();

        var after = simulation.GetSnapshot();
        Assert.Equal(2200, after.Resources.Credits);
        var queue = Assert.Single(after.ProductionQueues);
        Assert.Equal("building:a_power_plant", queue.QueueKey);
        Assert.Equal("a_power_plant", queue.ItemTypeId);
        Assert.Equal(0, queue.ProgressTicks);
        Assert.Equal(60, queue.TotalTicks);
    }

    [Fact]
    public void Q02_MissingPrerequisite_RejectsWithoutSideEffects()
    {
        var simulation = TestData.NewSlice();
        var beforeHash = simulation.ComputeStateHash();
        var before = simulation.GetSnapshot();

        var result = TestData.Start(simulation, "a_barracks", new GridPos(13, 12));

        Assert.False(result.Accepted);
        Assert.Equal("missing_prerequisite", result.Reason);
        Assert.Equal(2500, simulation.Credits);
        Assert.Empty(simulation.GetSnapshot().ProductionQueues);
        Assert.Equal(beforeHash, simulation.ComputeStateHash());
        Assert.Equal(before.Resources, simulation.GetSnapshot().Resources);
        Assert.Equal(0, simulation.TickCount);
    }

    [Fact]
    public void Q03_BuildingCompletesAfterBuildTicks_AndWritesOccupancy()
    {
        var simulation = TestData.NewSlice();
        var beforeNextId = simulation.NextEntityId;
        var result = TestData.Start(simulation, "a_power_plant", new GridPos(12, 8));
        Assert.True(result.Accepted);

        simulation.AdvanceOneTick();
        Assert.Single(simulation.GetSnapshot().ProductionQueues);
        TestData.Advance(simulation, 60);

        var snapshot = simulation.GetSnapshot();
        Assert.Empty(snapshot.ProductionQueues);
        var building = Assert.Single(snapshot.Buildings, b => b.OwnerId == 0 && b.TypeId == "a_power_plant");
        Assert.Equal(beforeNextId, building.Id);
        Assert.Equal(new GridPos(12, 8), building.Origin);
        Assert.Equal(new Footprint(2, 2), building.Footprint);
        Assert.Equal(750, building.Hp);
        for (var y = 8; y <= 9; y++)
        {
            for (var x = 12; x <= 13; x++)
            {
                Assert.Equal(building.Id, simulation.Map.Get(new GridPos(x, y)).OccupantId);
            }
        }
    }

    [Fact]
    public void Q04_OccupiedTargetAtCompletion_RefundsAndRejectsWithoutOverwrite()
    {
        var simulation = TestData.NewSlice(credits: 500);
        var beforeBuildingCount = simulation.GetSnapshot().Buildings.Length;
        var result = TestData.Start(simulation, "a_power_plant", new GridPos(20, 20));
        Assert.True(result.Accepted);

        simulation.AdvanceOneTick();
        Assert.Equal(200, simulation.Credits);
        simulation.Map.SetOccupancy(new GridPos(21, 21), new Footprint(1, 1), 999);

        TestData.Advance(simulation, 60);

        var snapshot = simulation.GetSnapshot();
        Assert.Empty(snapshot.ProductionQueues);
        Assert.Equal(500, snapshot.Resources.Credits);
        Assert.Equal(beforeBuildingCount, snapshot.Buildings.Length);
        Assert.Equal(999, simulation.Map.Get(new GridPos(21, 21)).OccupantId);
        Assert.Equal(0, simulation.Map.Get(new GridPos(20, 20)).OccupantId);
        var rejected = simulation.DrainEvents().Single(e => e.Kind == "production_failed");
        Assert.Equal("building:a_power_plant", rejected.Detail);
    }

    [Fact]
    public void Q05_TrainedUnit_SpawnsOnFirstDeterministicFreeCell()
    {
        var simulation = TestData.NewSlice();
        TestData.StartAndCompleteBuilding(simulation, "a_power_plant", new GridPos(12, 8));
        TestData.StartAndCompleteBuilding(simulation, "a_barracks", new GridPos(13, 12));
        var beforeIds = simulation.GetSnapshot().Units.Select(u => u.Id).ToHashSet();

        var result = TestData.Start(simulation, "a_rifleman");
        Assert.True(result.Accepted);
        simulation.AdvanceOneTick();
        var queued = Assert.Single(simulation.GetSnapshot().ProductionQueues);
        Assert.Equal("infantry", queued.QueueKey);
        Assert.Equal(0, queued.ProgressTicks);

        TestData.Advance(simulation, 30);

        var snapshot = simulation.GetSnapshot();
        Assert.Empty(snapshot.ProductionQueues);
        var unit = Assert.Single(snapshot.Units, u => !beforeIds.Contains(u.Id));
        Assert.Equal("a_rifleman", unit.TypeId);
        Assert.Equal(0, unit.OwnerId);
        Assert.Equal(100, unit.Hp);
        Assert.Equal(100, unit.MaxHp);
        Assert.Equal(new GridPos(13, 11), unit.Cell);
        Assert.True(simulation.Map.IsWalkable(unit.Cell));
        Assert.Equal(0, simulation.Map.Get(unit.Cell).OccupantId);
    }

    [Fact]
    public void Q06_CancelProduction_RefundsConfiguredPercentAndRemovesQueue()
    {
        var simulation = TestData.NewSlice();
        Assert.True(TestData.Start(simulation, "a_power_plant", new GridPos(12, 8)).Accepted);
        simulation.AdvanceOneTick();
        TestData.Advance(simulation, 5);
        var queued = Assert.Single(simulation.GetSnapshot().ProductionQueues);
        Assert.Equal(5, queued.ProgressTicks);
        Assert.Equal(2200, simulation.Credits);

        var cancel = simulation.ApplyCommand(new CancelProductionCommand(0, queued.QueueKey));
        Assert.True(cancel.Accepted);
        Assert.Single(simulation.GetSnapshot().ProductionQueues);

        simulation.AdvanceOneTick();

        Assert.Empty(simulation.GetSnapshot().ProductionQueues);
        Assert.Equal(2350, simulation.Credits);
        TestData.Advance(simulation, 70);
        Assert.DoesNotContain(simulation.GetSnapshot().Buildings, b => b.OwnerId == 0 && b.TypeId == "a_power_plant");
    }

    [Fact]
    public void Q07_TwoQueuesProgressTogether_InDeterministicQueueKeyOrder()
    {
        var first = RunQ07();
        var second = RunQ07();

        Assert.Equal(first.Snapshots.Count, second.Snapshots.Count);
        for (var i = 0; i < first.Snapshots.Count; i++)
        {
            TestData.AssertSnapshotsEqual(first.Snapshots[i], second.Snapshots[i]);
        }

        Assert.Equal(first.Hash, second.Hash);
        var finalQueues = first.Snapshots[^1].ProductionQueues;
        Assert.Equal(2, finalQueues.Length);
        Assert.Equal("building:a_ore_refinery", finalQueues[0].QueueKey);
        Assert.Equal("building:a_power_plant", finalQueues[1].QueueKey);
        Assert.All(finalQueues, q => Assert.Equal(20, q.ProgressTicks));
    }

    private static (List<SimulationSnapshot> Snapshots, string Hash) RunQ07()
    {
        var simulation = TestData.NewSlice();
        TestData.StartAndCompleteBuilding(simulation, "a_power_plant", new GridPos(12, 8));
        var snapshots = new List<SimulationSnapshot> { simulation.GetSnapshot() };
        Assert.True(TestData.Start(simulation, "a_ore_refinery", new GridPos(8, 13)).Accepted);
        Assert.True(TestData.Start(simulation, "a_power_plant", new GridPos(16, 8)).Accepted);

        for (var i = 0; i < 21; i++)
        {
            simulation.AdvanceOneTick();
            snapshots.Add(simulation.GetSnapshot());
        }

        return (snapshots, simulation.ComputeStateHash());
    }
}
