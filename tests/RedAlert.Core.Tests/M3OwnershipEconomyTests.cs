using System.Text.Json.Nodes;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class M3OwnershipEconomyTests
{
    [Fact]
    public void OE01_CreditsAndQueuesAreIsolatedPerOwner()
    {
        var simulation = TestData.NewSkirmish(startingCredits: 2000);
        Assert.Equal(2000, simulation.CreditsFor(0));
        Assert.Equal(2000, simulation.CreditsFor(1));
        var owner1Before = simulation.GetSnapshot().Buildings.Where(b => b.OwnerId == 1).ToArray();

        var origin = M3TestHelpers.FindFreeOrigin(
            simulation,
            TestData.M3Rules.Buildings["a_power_plant"].Footprint);
        var result = simulation.ApplyCommand(new StartProductionCommand(0, "a_power_plant", origin));
        Assert.True(result.Accepted, result.Reason);
        simulation.AdvanceOneTick();

        Assert.Equal(1700, simulation.CreditsFor(0));
        Assert.Equal(2000, simulation.CreditsFor(1));
        var queues = simulation.GetSnapshot().ProductionQueues;
        var queue = Assert.Single(queues);
        Assert.Equal(0, queue.OwnerId);
        Assert.Equal("building:a_power_plant", queue.QueueKey);
        Assert.Equal(owner1Before, simulation.GetSnapshot().Buildings.Where(b => b.OwnerId == 1).ToArray());
    }

    [Fact]
    public void OE02_PowerAndLowPowerSpeedArePerOwner()
    {
        static SkirmishMap Map(bool owner0HasPower, bool owner1HasPower)
        {
            var buildings = new List<(string, int, int, int)>
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_barracks", 0, 6, 0),
                ("a_construction_yard", 1, 29, 29),
                ("a_barracks", 1, 23, 29),
            };
            if (owner0HasPower) buildings.Add(("a_power_plant", 0, 10, 0));
            if (owner1HasPower) buildings.Add(("a_power_plant", 1, 26, 26));
            return M3TestHelpers.OpenMap(32, 32, buildings, Array.Empty<(string, int, int, int)>());
        }

        var first = Simulation.CreateSkirmishScenario(TestData.M3Rules, Map(false, true), null, 1000);
        Assert.True(first.ApplyCommand(new StartProductionCommand(0, "a_rifleman")).Accepted);
        Assert.True(first.ApplyCommand(new StartProductionCommand(1, "a_rifleman")).Accepted);
        TestData.Advance(first, 10);

        Assert.True(first.GetResources(0).LowPower);
        Assert.False(first.GetResources(1).LowPower);
        var queues = first.GetSnapshot().ProductionQueues;
        var q0 = queues.Single(q => q.OwnerId == 0);
        var q1 = queues.Single(q => q.OwnerId == 1);
        Assert.True(q0.ProgressTicks < q1.ProgressTicks);

        var swapped = Simulation.CreateSkirmishScenario(TestData.M3Rules, Map(true, false), null, 1000);
        Assert.True(swapped.ApplyCommand(new StartProductionCommand(0, "a_rifleman")).Accepted);
        Assert.True(swapped.ApplyCommand(new StartProductionCommand(1, "a_rifleman")).Accepted);
        TestData.Advance(swapped, 10);

        Assert.False(swapped.GetResources(0).LowPower);
        Assert.True(swapped.GetResources(1).LowPower);
        var swappedQueues = swapped.GetSnapshot().ProductionQueues;
        Assert.True(swappedQueues.Single(q => q.OwnerId == 0).ProgressTicks >
                    swappedQueues.Single(q => q.OwnerId == 1).ProgressTicks);
    }

    [Fact]
    public void OE03_SameQueueProductionAndCompletedUnitsAreOwnerIsolated()
    {
        var map = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_barracks", 0, 6, 0),
                ("a_construction_yard", 1, 29, 29),
                ("a_barracks", 1, 23, 29),
            },
            Array.Empty<(string, int, int, int)>());
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 1000);
        Assert.True(simulation.ApplyCommand(new StartProductionCommand(0, "a_rifleman")).Accepted);
        Assert.True(simulation.ApplyCommand(new StartProductionCommand(1, "a_rifleman")).Accepted);
        simulation.AdvanceOneTick();

        var queues = simulation.GetSnapshot().ProductionQueues;
        Assert.Equal(2, queues.Length);
        Assert.Equal(new[] { 0, 1 }, queues.Select(q => q.OwnerId).ToArray());
        Assert.All(queues, q => Assert.Equal("infantry", q.QueueKey));
        Assert.Equal(900, simulation.CreditsFor(0));
        Assert.Equal(900, simulation.CreditsFor(1));

        TestData.AdvanceUntil(simulation, () => simulation.GetSnapshot().ProductionQueues.Length == 0, 100);
        var snapshot = simulation.GetSnapshot();
        var unit0 = snapshot.Units.Single(u => u.OwnerId == 0);
        var unit1 = snapshot.Units.Single(u => u.OwnerId == 1);
        Assert.Equal("a_rifleman", unit0.TypeId);
        Assert.Equal("a_rifleman", unit1.TypeId);
        Assert.True(DistanceToFootprint(unit0.Cell, snapshot.Buildings.Single(b => b.OwnerId == 0 && b.TypeId == "a_barracks")) <= 2);
        Assert.True(DistanceToFootprint(unit1.Cell, snapshot.Buildings.Single(b => b.OwnerId == 1 && b.TypeId == "a_barracks")) <= 2);

        var owner0Events = simulation.DrainEventsFor(0);
        var owner1Events = simulation.DrainEventsFor(1);
        Assert.Contains(owner0Events, e => e.Kind == "production_completed" && e.OwnerId == 0 && e.Detail == "a_rifleman");
        Assert.DoesNotContain(owner0Events, e => e.Kind == "production_completed" && e.OwnerId == 1);
        Assert.Contains(owner1Events, e => e.Kind == "production_completed" && e.OwnerId == 1 && e.Detail == "a_rifleman");
        Assert.DoesNotContain(owner1Events, e => e.Kind == "production_completed" && e.OwnerId == 0);
    }

    [Fact]
    public void OE04_RejectionsRefundAndFailureAreIsolatedPerOwner()
    {
        var poor = TestData.NewSkirmish(startingCredits: 0);
        var poorBefore = poor.ComputeStateHash();
        var powerOrigin = TestData.M3Rules.Buildings["a_power_plant"].Footprint;
        var origin0 = M3TestHelpers.FindFreeOrigin(poor, powerOrigin);
        var origin1 = FindOriginNear(poor.Map, powerOrigin, 500, 500);
        Assert.Equal("insufficient_credits",
            poor.ApplyCommand(new StartProductionCommand(0, "a_power_plant", origin0)).Reason);
        Assert.False(poor.ApplyCommand(new StartProductionCommand(1, "a_power_plant", origin1)).Accepted);
        Assert.Equal(poorBefore, poor.ComputeStateHash());
        Assert.Equal(0, poor.CreditsFor(0));
        Assert.Equal(0, poor.CreditsFor(1));

        var sim = TestData.NewSkirmish(startingCredits: 1000);
        var beforeMissing = sim.ComputeStateHash();
        var barracksFootprint = TestData.M3Rules.Buildings["a_barracks"].Footprint;
        var b0 = M3TestHelpers.FindFreeOrigin(sim, barracksFootprint);
        var b1 = FindOriginNear(sim.Map, barracksFootprint, 500, 500);
        Assert.Equal("missing_prerequisite",
            sim.ApplyCommand(new StartProductionCommand(0, "a_barracks", b0)).Reason);
        Assert.Equal("missing_prerequisite",
            sim.ApplyCommand(new StartProductionCommand(1, "a_barracks", b1)).Reason);
        Assert.Equal(beforeMissing, sim.ComputeStateHash());

        var p0 = M3TestHelpers.FindFreeOrigin(sim, powerOrigin);
        Assert.True(sim.ApplyCommand(new StartProductionCommand(0, "a_power_plant", p0)).Accepted);
        sim.AdvanceOneTick();
        var afterFirst = sim.ComputeStateHash();
        var p0b = FindOriginNear(sim.Map, powerOrigin, 500, 500, (p0.X, p0.Y));
        Assert.Equal("queue_full",
            sim.ApplyCommand(new StartProductionCommand(0, "a_power_plant", p0b)).Reason);
        Assert.Equal(afterFirst, sim.ComputeStateHash());
        Assert.Equal(700, sim.CreditsFor(0));

        var p1 = FindOriginNear(sim.Map, powerOrigin, 500, 500, (p0.X, p0.Y));
        Assert.True(sim.ApplyCommand(new StartProductionCommand(1, "a_power_plant", p1)).Accepted);
        sim.AdvanceOneTick();
        Assert.Equal(700, sim.CreditsFor(1));
        TestData.Advance(sim, 4);
        sim.DrainEventsFor(0);
        sim.DrainEventsFor(1);
        Assert.True(sim.ApplyCommand(new CancelProductionCommand(0, "building:a_power_plant")).Accepted);
        sim.AdvanceOneTick();

        Assert.Equal(850, sim.CreditsFor(0));
        Assert.Equal(700, sim.CreditsFor(1));
        var queuesAfterCancel = sim.GetSnapshot().ProductionQueues;
        Assert.DoesNotContain(queuesAfterCancel, q => q.OwnerId == 0);
        Assert.Contains(queuesAfterCancel, q => q.OwnerId == 1 && q.QueueKey == "building:a_power_plant");
        Assert.Contains(sim.DrainEventsFor(0), e => e.Kind == "production_cancelled" && e.OwnerId == 0);
        Assert.DoesNotContain(sim.DrainEventsFor(1), e => e.Kind == "production_cancelled");

        var refundMap = M3TestHelpers.OpenMap(
            32,
            32,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 29, 29),
            },
            Array.Empty<(string, int, int, int)>());
        var refundSim = Simulation.CreateSkirmishScenario(TestData.M3Rules, refundMap, null, 1000);
        var blockedOrigin = new GridPos(10, 10);
        Assert.True(refundSim.ApplyCommand(new StartProductionCommand(1, "a_power_plant", blockedOrigin)).Accepted);
        refundSim.AdvanceOneTick();
        refundSim.Map.SetOccupancy(blockedOrigin, new Footprint(1, 1), 999);
        TestData.AdvanceUntil(
            refundSim,
            () => !refundSim.GetSnapshot().ProductionQueues.Any(q => q.OwnerId == 1),
            100);

        Assert.Equal(1000, refundSim.CreditsFor(1));
        Assert.Equal(1000, refundSim.CreditsFor(0));
        Assert.Contains(refundSim.DrainEventsFor(1), e => e.Kind == "production_failed" && e.OwnerId == 1);
        Assert.DoesNotContain(refundSim.DrainEventsFor(0), e => e.Kind == "production_failed");
        Assert.Equal(999, refundSim.Map.Get(blockedOrigin).OccupantId);
    }

    [Fact]
    public void OE05_HarvesterOnlyUsesOwnCompletedRefinery()
    {
        var ownMap = M3TestHelpers.OpenMap(
            40,
            40,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_ore_refinery", 0, 30, 10),
                ("a_construction_yard", 1, 37, 37),
                ("a_ore_refinery", 1, 20, 14),
            },
            new[] { ("a_ore_truck", 0, 20, 11) },
            new[] { (20, 10, 50) });
        var sim = Simulation.CreateSkirmishScenario(TestData.M3Rules, ownMap, null, 1000);
        var full = sim.GetSnapshot();
        var truck = full.Units.Single(u => u.OwnerId == 0 && u.TypeId == "a_ore_truck");
        var ownRefinery = full.Buildings.Single(b => b.OwnerId == 0 && b.TypeId == "a_ore_refinery");
        var enemyRefinery = full.Buildings.Single(b => b.OwnerId == 1 && b.TypeId == "a_ore_refinery");
        Assert.True(sim.ApplyCommand(new HarvestCommand(truck.Id, new GridPos(20, 10), 0)).Accepted);
        TestData.AdvanceUntil(sim, () => sim.CreditsFor(0) > 1000, 500);

        Assert.Equal(1200, sim.CreditsFor(0));
        Assert.Equal(1000, sim.CreditsFor(1));
        var unload = Assert.Single(sim.DrainEvents(), e => e.Kind == "harvester_unloaded");
        Assert.Equal(ownRefinery.Id, unload.EntityId);
        Assert.NotEqual(enemyRefinery.Id, unload.EntityId);
        Assert.Equal(0, unload.OwnerId);

        var noRefineryMap = M3TestHelpers.OpenMap(
            40,
            40,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_construction_yard", 1, 37, 37),
                ("a_ore_refinery", 1, 20, 14),
            },
            new[] { ("a_ore_truck", 0, 20, 11) },
            new[] { (20, 10, 50) });
        var noRefinery = Simulation.CreateSkirmishScenario(TestData.M3Rules, noRefineryMap, null, 1000);
        var truck2 = noRefinery.GetSnapshot().Units.Single(u => u.OwnerId == 0);
        Assert.True(noRefinery.ApplyCommand(new HarvestCommand(truck2.Id, new GridPos(20, 10), 0)).Accepted);
        TestData.AdvanceUntil(noRefinery, () => noRefinery.GetSnapshot().Units.Single(u => u.Id == truck2.Id).OreLoad == 20, 100);
        TestData.Advance(noRefinery, 80);
        var after = noRefinery.GetSnapshot();
        Assert.Equal(20, after.Units.Single(u => u.Id == truck2.Id).OreLoad);
        Assert.Equal(1000, noRefinery.CreditsFor(0));
        Assert.DoesNotContain(noRefinery.DrainEvents(), e => e.Kind == "harvester_unloaded");
    }

    [Fact]
    public void OE06_OrePurifierUsesMaximumBonusAndFloorsIncome()
    {
        var rules = M3TestHelpers.MutateRules(root =>
        {
            var buildings = root["buildings"]!.AsArray();
            buildings.Add(PurifierSpec("test_purifier_20", 20));
            buildings.Add(PurifierSpec("test_purifier_35", 35));
        });
        var map = M3TestHelpers.OpenMap(
            40,
            40,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_ore_refinery", 0, 30, 10),
                ("test_purifier_20", 0, 15, 5),
                ("test_purifier_35", 0, 16, 5),
                ("a_construction_yard", 1, 37, 37),
            },
            new[] { ("a_ore_truck", 0, 20, 11) },
            new[] { (20, 10, 7) },
            rules: rules);
        var simulation = Simulation.CreateSkirmishScenario(rules, map, null, 1000);
        var truck = simulation.GetSnapshot().Units.Single(u => u.OwnerId == 0);
        Assert.True(simulation.ApplyCommand(new HarvestCommand(truck.Id, new GridPos(20, 10), 0)).Accepted);
        TestData.AdvanceUntil(simulation, () => simulation.CreditsFor(0) > 1000, 300);

        Assert.Equal(1094, simulation.CreditsFor(0));
        Assert.NotEqual(1108, simulation.CreditsFor(0));
    }

    [Fact]
    public void OE07_OreBonusDoesNotCrossOwners()
    {
        var map = M3TestHelpers.OpenMap(
            48,
            40,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("a_ore_refinery", 0, 20, 10),
                ("gaorep", 0, 25, 10),
                ("a_construction_yard", 1, 45, 37),
                ("a_ore_refinery", 1, 20, 20),
            },
            new[]
            {
                ("a_ore_truck", 0, 15, 10),
                ("a_ore_truck", 1, 15, 20),
            },
            new[]
            {
                (14, 10, 7),
                (14, 20, 7),
            });
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 1000);
        var full = simulation.GetSnapshot();
        var truck0 = full.Units.Single(u => u.OwnerId == 0);
        var truck1 = full.Units.Single(u => u.OwnerId == 1);
        Assert.True(simulation.ApplyCommand(new HarvestCommand(truck0.Id, new GridPos(14, 10), 0)).Accepted);
        Assert.True(simulation.ApplyCommand(new HarvestCommand(truck1.Id, new GridPos(14, 20), 1)).Accepted);
        TestData.AdvanceUntil(
            simulation,
            () => simulation.CreditsFor(0) > 1000 && simulation.CreditsFor(1) > 1000,
            400);

        Assert.Equal(1087, simulation.CreditsFor(0));
        Assert.Equal(1070, simulation.CreditsFor(1));
    }

    [Fact]
    public void OE08_InvalidCommandsHaveZeroSideEffectsAndValidCommandsStayOwnerLocal()
    {
        var simulation = TestData.NewSkirmish(startingCredits: 1000);
        var snapshot = simulation.GetSnapshot();
        var owner0Rifle = snapshot.Units.First(u => u.OwnerId == 0 && u.TypeId == "a_rifleman");
        var owner0Truck = snapshot.Units.First(u => u.OwnerId == 0 && u.TypeId == "a_ore_truck");
        var owner1Rifle = snapshot.Units.First(u => u.OwnerId == 1 && u.TypeId == "a_rifleman");
        var owner1Target = snapshot.Units.First(u => u.OwnerId == 1 && u.TypeId == "a_rocket");
        var ore = snapshot.OreCells.First();
        var beforeHash = simulation.ComputeStateHash();
        var beforeEvents = simulation.DrainEvents().Count;
        var beforeNext = simulation.NextEntityId;

        Assert.Equal("invalid_owner",
            simulation.ApplyCommand(new MoveUnitCommand(owner0Rifle.Id, owner0Rifle.Cell, 1)).Reason);
        Assert.Equal("invalid_owner",
            simulation.ApplyCommand(new HarvestCommand(owner0Truck.Id, ore, 1)).Reason);
        Assert.Equal("invalid_owner",
            simulation.ApplyCommand(new AttackCommand(owner0Rifle.Id, owner1Target.Id, 1)).Reason);
        Assert.Equal("missing_prerequisite",
            simulation.ApplyCommand(new StartProductionCommand(1, "a_barracks", new GridPos(20, 20))).Reason);
        Assert.Equal("no_queue",
            simulation.ApplyCommand(new CancelProductionCommand(1, "building:missing")).Reason);
        Assert.Equal("no_path",
            simulation.ApplyCommand(new MoveUnitCommand(99999, owner0Rifle.Cell, 1)).Reason);

        Assert.Equal(beforeHash, simulation.ComputeStateHash());
        Assert.Equal(beforeEvents, simulation.DrainEvents().Count);
        Assert.Equal(beforeNext, simulation.NextEntityId);

        var owner0UnitsBefore = snapshot.Units.Where(u => u.OwnerId == 0).ToArray();
        var owner1UnitsBefore = snapshot.Units.Where(u => u.OwnerId == 1).ToArray();
        var credits0 = simulation.CreditsFor(0);
        var credits1 = simulation.CreditsFor(1);
        var origin = M3TestHelpers.FindFreeOrigin(simulation, TestData.M3Rules.Buildings["a_power_plant"].Footprint);
        Assert.True(simulation.ApplyCommand(new StartProductionCommand(1, "a_power_plant", origin)).Accepted);
        Assert.Equal(credits0, simulation.CreditsFor(0));
        simulation.AdvanceOneTick();
        Assert.Equal(credits0, simulation.CreditsFor(0));
        Assert.Equal(credits1 - 300, simulation.CreditsFor(1));
        var after = simulation.GetSnapshot();
        Assert.Equal(owner0UnitsBefore, after.Units.Where(u => u.OwnerId == 0).ToArray());
        Assert.Contains(after.ProductionQueues, q => q.OwnerId == 1 && q.ItemTypeId == "a_power_plant");
        Assert.DoesNotContain(after.ProductionQueues, q => q.OwnerId == 0);

        var target = FindFreeAdjacentWalkable(simulation.Map, owner1Rifle.Cell);
        Assert.True(simulation.ApplyCommand(new MoveUnitCommand(owner1Rifle.Id, target, 1)).Accepted);
        simulation.AdvanceOneTick();
        Assert.Equal(target, simulation.GetSnapshot().Units.Single(u => u.Id == owner1Rifle.Id).Cell);
        Assert.Equal(owner0UnitsBefore, simulation.GetSnapshot().Units.Where(u => u.OwnerId == 0).ToArray());
        Assert.NotEqual(owner1UnitsBefore.First(u => u.Id == owner1Rifle.Id).Cell, target);
    }

    private static JsonObject PurifierSpec(string id, int bonus)
    {
        return new JsonObject
        {
            ["id"] = id,
            ["display_name"] = id,
            ["cost"] = 0,
            ["build_ticks"] = 0,
            ["strength"] = 100,
            ["footprint"] = new JsonObject { ["width"] = 1, ["depth"] = 1 },
            ["power_produced"] = 0,
            ["power_consumed"] = 0,
            ["prerequisites"] = new JsonArray(),
            ["produces_item_id"] = "",
            ["produces_queue_key"] = "",
            ["armor"] = "building",
            ["provenance"] = "custom:m3_mvp_v1",
            ["weapon_id"] = "",
            ["sight_cells"] = 1,
            ["ore_bonus_percent"] = bonus,
        };
    }

    private static GridPos FindOriginNear(
        MapGrid map,
        Footprint footprint,
        int startX,
        int startY,
        (int X, int Y)? avoid = null)
    {
        for (var y = 0; y < map.Height; y++)
        {
            for (var x = 0; x < map.Width; x++)
            {
                var origin = new GridPos(x, y);
                if (avoid is { } a && origin.X == a.X && origin.Y == a.Y) continue;
                if (map.CanPlaceFootprint(origin, footprint, out var cells) &&
                    !cells.Any(c => (map.Get(c).Flags & CellFlags.Ore) != 0))
                {
                    return origin;
                }
            }
        }

        throw new InvalidOperationException("No free origin found.");
    }

    private static int DistanceToFootprint(GridPos cell, BuildingSnapshot building)
    {
        var best = int.MaxValue;
        for (var dy = 0; dy < building.Footprint.Height; dy++)
        {
            for (var dx = 0; dx < building.Footprint.Width; dx++)
            {
                var fc = new GridPos(building.Origin.X + dx, building.Origin.Y + dy);
                var d = Math.Abs(cell.X - fc.X) + Math.Abs(cell.Y - fc.Y);
                if (d < best) best = d;
            }
        }

        return best;
    }

    private static GridPos FindFreeAdjacentWalkable(MapGrid map, GridPos cell)
    {
        foreach (var (dx, dy) in new[] { (1, 0), (0, 1), (-1, 0), (0, -1) })
        {
            var candidate = new GridPos(cell.X + dx, cell.Y + dy);
            if (map.InBounds(candidate) && map.IsWalkable(candidate) && map.Get(candidate).OccupantId == 0)
            {
                return candidate;
            }
        }

        throw new InvalidOperationException("No adjacent free cell.");
    }
}
