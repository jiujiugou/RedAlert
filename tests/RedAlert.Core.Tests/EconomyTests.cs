using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class EconomyTests
{
    private static readonly GridPos NearOre = new(22, 12);

    [Fact]
    public void E01_HarvesterMovesToOreAndHarvestsUpToCapacity()
    {
        var simulation = TestData.NewSlice();
        var harvester = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_ore_truck");
        var result = simulation.ApplyCommand(new HarvestCommand(harvester.Id, NearOre));
        Assert.True(result.Accepted);

        TestData.Advance(simulation, 6);
        var movingDone = TestData.Unit(simulation, harvester.Id);
        Assert.Equal(NearOre, movingDone.Cell);
        Assert.Equal(2, movingDone.OreLoad);
        Assert.Equal(58, simulation.GetOreAmount(NearOre));

        TestData.Advance(simulation, 1);
        Assert.Equal(4, TestData.Unit(simulation, harvester.Id).OreLoad);
        Assert.Equal(56, simulation.GetOreAmount(NearOre));

        TestData.Advance(simulation, 1);
        Assert.Equal(6, TestData.Unit(simulation, harvester.Id).OreLoad);
        Assert.Equal(54, simulation.GetOreAmount(NearOre));

        TestData.AdvanceUntil(simulation, () => TestData.Unit(simulation, harvester.Id).OreLoad == 20);
        var full = TestData.Unit(simulation, harvester.Id);
        Assert.Equal(20, full.OreLoad);
        Assert.True(full.OreLoad <= 20);
        Assert.Equal(40, simulation.GetOreAmount(NearOre));
        Assert.Contains(NearOre, simulation.GetSnapshot().OreCells);
        Assert.Equal(2500, simulation.Credits);
    }

    [Fact]
    public void E02_FullHarvester_AutoReturnsToNearestRefinery_TieBrokenById()
    {
        var simulation = TestData.NewSlice();
        TestData.StartAndCompleteBuilding(simulation, "a_power_plant", new GridPos(12, 8));
        TestData.StartAndCompleteBuilding(simulation, "a_ore_refinery", new GridPos(8, 13));
        TestData.StartAndCompleteBuilding(simulation, "a_ore_refinery", new GridPos(20, 25));
        var refineries = simulation.GetSnapshot().Buildings
            .Where(b => b.TypeId == "a_ore_refinery")
            .OrderBy(b => b.Id)
            .ToArray();
        Assert.Equal(2, refineries.Length);
        simulation.DrainEvents();

        var harvester = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_ore_truck");
        Assert.True(simulation.ApplyCommand(new HarvestCommand(harvester.Id, NearOre)).Accepted);
        TestData.AdvanceUntil(simulation, () => TestData.Unit(simulation, harvester.Id).OreLoad == 20);
        Assert.True(TestData.Unit(simulation, harvester.Id).Moving);

        TestData.AdvanceUntil(simulation, () => TestData.Unit(simulation, harvester.Id).OreLoad == 0, maxTicks: 200);
        var unloaded = Assert.Single(simulation.DrainEvents(), e => e.Kind == "harvester_unloaded");
        Assert.Equal(refineries[0].Id, unloaded.EntityId);
    }

    [Fact]
    public void E03_UnloadAtRefinery_ZerosOreLoadAndCreditsOreValue()
    {
        var simulation = TestData.NewSlice();
        TestData.StartAndCompleteBuilding(simulation, "a_power_plant", new GridPos(12, 8));
        TestData.StartAndCompleteBuilding(simulation, "a_ore_refinery", new GridPos(8, 13));
        var refinery = TestData.Building(simulation, "a_ore_refinery");
        Assert.Equal(1700, simulation.Credits);
        simulation.DrainEvents();

        var harvester = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_ore_truck");
        Assert.True(simulation.ApplyCommand(new HarvestCommand(harvester.Id, NearOre)).Accepted);
        TestData.AdvanceUntil(simulation, () => simulation.Credits > 1700, maxTicks: 200);

        var after = TestData.Unit(simulation, harvester.Id);
        Assert.Equal(0, after.OreLoad);
        Assert.Equal(1900, simulation.Credits);
        var unloaded = Assert.Single(simulation.DrainEvents(), e => e.Kind == "harvester_unloaded");
        Assert.Equal(refinery.Id, unloaded.EntityId);
    }

    [Fact]
    public void E04_DepletedOreCell_BecomesOrdinaryAndYieldsNoMoreOre()
    {
        var simulation = TestData.NewSlice();
        TestData.StartAndCompleteBuilding(simulation, "a_power_plant", new GridPos(12, 8));
        TestData.StartAndCompleteBuilding(simulation, "a_ore_refinery", new GridPos(18, 14));
        Assert.Equal(1700, simulation.Credits);

        var harvester = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_ore_truck");
        Assert.True(simulation.ApplyCommand(new HarvestCommand(harvester.Id, NearOre)).Accepted);
        TestData.AdvanceUntil(
            simulation,
            () => simulation.GetOreAmount(NearOre) == 0 && simulation.Credits >= 2300,
            maxTicks: 300);

        var flags = simulation.Map.Get(NearOre).Flags;
        Assert.Equal(CellFlags.Walkable | CellFlags.Buildable, flags);
        Assert.Equal(0, simulation.GetOreAmount(NearOre));
        Assert.DoesNotContain(NearOre, simulation.GetSnapshot().OreCells);
        Assert.Equal(2300, simulation.Credits);

        TestData.Advance(simulation, 10);
        Assert.Equal(2300, simulation.Credits);
        Assert.Equal(0, TestData.Unit(simulation, harvester.Id).OreLoad);
        Assert.Equal(0, simulation.GetOreAmount(NearOre));
    }

    [Fact]
    public void E05_PowerTotals_UpdateAfterBuildingsComplete()
    {
        var simulation = TestData.NewSlice();
        Assert.Equal(new ResourceSnapshot(2500, 0, 0, false), simulation.GetSnapshot().Resources);

        TestData.StartAndCompleteBuilding(simulation, "a_power_plant", new GridPos(12, 8));
        Assert.Equal(new ResourceSnapshot(2200, 100, 0, false), simulation.GetSnapshot().Resources);

        TestData.StartAndCompleteBuilding(simulation, "a_ore_refinery", new GridPos(8, 13));
        Assert.Equal(new ResourceSnapshot(1700, 100, 30, false), simulation.GetSnapshot().Resources);
    }

    [Fact]
    public void E06_ConsumptionAboveProduction_SetsLowPowerAndSlowsQueues()
    {
        var simulation = TestData.NewSlice();
        TestData.StartAndCompleteBuilding(simulation, "a_power_plant", new GridPos(12, 8));
        TestData.StartAndCompleteBuilding(simulation, "a_ore_refinery", new GridPos(8, 13));
        TestData.StartAndCompleteBuilding(simulation, "a_barracks", new GridPos(13, 12));
        TestData.StartAndCompleteBuilding(simulation, "a_war_factory", new GridPos(14, 15));
        TestData.StartAndCompleteBuilding(simulation, "a_ore_refinery", new GridPos(18, 14));

        var resources = simulation.GetSnapshot().Resources;
        Assert.Equal(100, resources.PowerProduced);
        Assert.Equal(120, resources.PowerConsumed);
        Assert.True(resources.LowPower);
        Assert.Equal(200, simulation.Credits);

        Assert.True(TestData.Start(simulation, "a_rifleman").Accepted);
        simulation.AdvanceOneTick();
        var created = Assert.Single(simulation.GetSnapshot().ProductionQueues);
        Assert.Equal(0, created.ProgressTicks);
        TestData.Advance(simulation, 11);
        var slowed = Assert.Single(simulation.GetSnapshot().ProductionQueues);
        Assert.Equal(5, slowed.ProgressTicks);
        Assert.Equal(30, slowed.TotalTicks);
    }

    [Fact]
    public void E07_InsufficientCredits_RejectsWithoutStateChange()
    {
        var simulation = TestData.NewSlice(credits: 0);
        var before = simulation.GetSnapshot();
        var beforeHash = simulation.ComputeStateHash();
        var beforeNextId = simulation.NextEntityId;

        var result = TestData.Start(simulation, "a_power_plant", new GridPos(12, 8));

        Assert.False(result.Accepted);
        Assert.Equal("insufficient_credits", result.Reason);
        Assert.Equal(0, simulation.Credits);
        Assert.Empty(simulation.GetSnapshot().ProductionQueues);
        Assert.Equal(beforeHash, simulation.ComputeStateHash());
        Assert.Equal(beforeNextId, simulation.NextEntityId);
        Assert.Equal(0, simulation.TickCount);
        TestData.AssertSnapshotsEqual(before, simulation.GetSnapshot());
    }
}
