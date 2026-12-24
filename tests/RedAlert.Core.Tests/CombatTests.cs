using System.Text.Json.Nodes;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class CombatTests
{
    [Fact]
    public void B01_InRangeAttack_DamagesTargetAfterReloadTicks()
    {
        var simulation = TestData.NewSliceFromMapJson(MapWithEnemyAt(20, 10));
        var rocket = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rocket");
        var target = simulation.GetSnapshot().Buildings.Single(b => b.OwnerId == 1);

        var result = simulation.ApplyCommand(new AttackCommand(rocket.Id, target.Id));
        Assert.True(result.Accepted);

        TestData.Advance(simulation, 19);
        Assert.Equal(target.MaxHp, simulation.GetSnapshot().Buildings.Single(b => b.Id == target.Id).Hp);

        TestData.Advance(simulation, 1);
        var damaged = simulation.GetSnapshot().Buildings.Single(b => b.Id == target.Id);
        Assert.Equal(target.MaxHp - 50, damaged.Hp);
        Assert.Equal(700, damaged.Hp);
        Assert.Equal(50, target.MaxHp - damaged.Hp);
    }

    [Fact]
    public void B02_OutOfRangeTarget_ApproachesFirstThenFires()
    {
        var simulation = TestData.NewSlice();
        var rocket = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rocket");
        var target = simulation.GetSnapshot().Buildings.Single(b => b.OwnerId == 1);

        var result = simulation.ApplyCommand(new AttackCommand(rocket.Id, target.Id));
        Assert.True(result.Accepted);

        TestData.Advance(simulation, 5);
        var moving = TestData.Unit(simulation, rocket.Id);
        Assert.True(moving.Moving);
        Assert.Equal(target.MaxHp, simulation.GetSnapshot().Buildings.Single(b => b.Id == target.Id).Hp);

        TestData.AdvanceUntil(
            simulation,
            () => simulation.GetSnapshot().Buildings.Single(b => b.Id == target.Id).Hp < target.MaxHp,
            maxTicks: 300);

        var snapshot = simulation.GetSnapshot();
        var attacker = snapshot.Units.Single(u => u.Id == rocket.Id);
        var building = snapshot.Buildings.Single(b => b.Id == target.Id);
        Assert.Equal(target.MaxHp - 50, building.Hp);
        Assert.True(DistanceToFootprint(attacker.Cell, building) <= 6);
    }

    [Fact]
    public void B03_SameWeapon_DifferentArmor_AppliesArmorMultiplier()
    {
        var mapJson = MapWithEnemyUnits();
        var infantrySimulation = TestData.NewSliceFromMapJson(mapJson);
        var infantry = infantrySimulation.GetSnapshot().Units.Single(u => u.OwnerId == 1 && u.TypeId == "a_rifleman");
        var rocket = infantrySimulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rocket");
        Assert.True(infantrySimulation.ApplyCommand(new AttackCommand(rocket.Id, infantry.Id)).Accepted);
        TestData.Advance(infantrySimulation, 20);
        Assert.Equal(70, TestData.Unit(infantrySimulation, infantry.Id).Hp);

        var vehicleSimulation = TestData.NewSliceFromMapJson(mapJson);
        var vehicle = vehicleSimulation.GetSnapshot().Units.Single(u => u.OwnerId == 1 && u.TypeId == "a_ore_truck");
        var vehicleRocket = vehicleSimulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rocket");
        Assert.True(vehicleSimulation.ApplyCommand(new AttackCommand(vehicleRocket.Id, vehicle.Id)).Accepted);
        TestData.Advance(vehicleSimulation, 20);
        Assert.Equal(150, TestData.Unit(vehicleSimulation, vehicle.Id).Hp);
    }

    [Fact]
    public void B04_DestroyedBuilding_IsRemovedClearsOccupancyAndEmitsEvent()
    {
        var simulation = TestData.NewSliceFromMapJson(MapWithEnemyAt(20, 10));
        var rocket = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rocket");
        var target = simulation.GetSnapshot().Buildings.Single(b => b.OwnerId == 1);
        Assert.True(simulation.ApplyCommand(new AttackCommand(rocket.Id, target.Id)).Accepted);

        TestData.Advance(simulation, 300);

        Assert.DoesNotContain(simulation.GetSnapshot().Buildings, b => b.Id == target.Id);
        for (var y = target.Origin.Y; y < target.Origin.Y + target.Footprint.Height; y++)
        {
            for (var x = target.Origin.X; x < target.Origin.X + target.Footprint.Width; x++)
            {
                Assert.Equal(0, simulation.Map.Get(new GridPos(x, y)).OccupantId);
            }
        }

        var destroyed = Assert.Single(simulation.DrainEvents(), e => e.Kind == "entity_destroyed");
        Assert.Equal(target.Id, destroyed.EntityId);
        Assert.Equal("a_power_plant", destroyed.Detail);
    }

    [Fact]
    public void B05_DestroyingStaticEnemyTarget_EmitsVictory()
    {
        var simulation = TestData.NewSliceFromMapJson(MapWithEnemyAt(20, 10));
        var rocket = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rocket");
        var target = simulation.GetSnapshot().Buildings.Single(b => b.OwnerId == 1);
        Assert.True(simulation.ApplyCommand(new AttackCommand(rocket.Id, target.Id)).Accepted);

        TestData.Advance(simulation, 300);

        Assert.True(simulation.HasVictory);
        var victory = Assert.Single(simulation.DrainEvents(), e => e.Kind == "Victory");
        Assert.Equal(target.Id, victory.EntityId);
        Assert.DoesNotContain(simulation.GetSnapshot().Buildings, b => b.Id == target.Id);
    }

    [Fact]
    public void B06_FriendlyAttack_IsRejectedWithoutDamage()
    {
        var simulation = TestData.NewSlice();
        var rocket = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rocket");
        var friendly = simulation.GetSnapshot().Units.Single(u => u.TypeId == "a_rifleman");
        var beforeHash = simulation.ComputeStateHash();
        var before = simulation.GetSnapshot();

        var result = simulation.ApplyCommand(new AttackCommand(rocket.Id, friendly.Id));

        Assert.False(result.Accepted);
        Assert.Equal("friendly_target", result.Reason);
        Assert.Equal(beforeHash, simulation.ComputeStateHash());
        TestData.AssertSnapshotsEqual(before, simulation.GetSnapshot());

        TestData.Advance(simulation, 5);
        Assert.Equal(friendly.Hp, TestData.Unit(simulation, friendly.Id).Hp);
    }

    [Fact]
    public void B07_FullSliceScript_600Ticks_IsDeterministic_AndOrderSensitive()
    {
        var first = RunFullScript(swapStartOrder: false);
        var second = RunFullScript(swapStartOrder: false);

        Assert.Equal(first.Snapshots.Count, second.Snapshots.Count);
        Assert.Equal(600, first.Snapshots.Count);
        for (var i = 0; i < first.Snapshots.Count; i++)
        {
            TestData.AssertSnapshotsEqual(first.Snapshots[i], second.Snapshots[i]);
        }

        Assert.Equal(first.Hash, second.Hash);
        Assert.True(first.Victory);
        Assert.Contains(first.Snapshots[^1].Units, u => u.OwnerId == 0 && u.TypeId == "a_rifleman" && u.Id > 4);
        Assert.DoesNotContain(first.Snapshots[^1].Buildings, b => b.OwnerId == 0 && b.TypeId == "a_war_factory");

        var reversed = RunFullScript(swapStartOrder: true);
        Assert.NotEqual(first.Hash, reversed.Hash);
        Assert.Equal(600, reversed.Snapshots.Count);
    }

    private static (List<SimulationSnapshot> Snapshots, string Hash, bool Victory) RunFullScript(bool swapStartOrder)
    {
        var simulation = TestData.NewSlice();
        var initial = simulation.GetSnapshot();
        var initialRiflemen = initial.Units.Count(u => u.OwnerId == 0 && u.TypeId == "a_rifleman");
        var rocketId = initial.Units.Single(u => u.TypeId == "a_rocket").Id;
        var harvesterId = initial.Units.Single(u => u.TypeId == "a_ore_truck").Id;
        var targetId = initial.Buildings.Single(b => b.OwnerId == 1).Id;
        var snapshots = new List<SimulationSnapshot>(600);

        var refineryStarted = false;
        var harvestIssued = false;
        var barracksStarted = false;
        var trainingStarted = false;

        for (var tick = 0; tick < 600; tick++)
        {
            var snapshot = simulation.GetSnapshot();
            if (tick == 0)
            {
                var starts = new[]
                {
                    new StartProductionCommand(0, "a_power_plant", new GridPos(12, 8)),
                    new StartProductionCommand(0, "a_power_plant", new GridPos(16, 8)),
                };
                if (swapStartOrder) (starts[0], starts[1]) = (starts[1], starts[0]);
                foreach (var command in starts)
                {
                    simulation.ApplyCommand(command);
                }

                Assert.True(simulation.ApplyCommand(new AttackCommand(rocketId, targetId)).Accepted);
            }

            if (!refineryStarted && snapshot.Buildings.Any(b => b.OwnerId == 0 && b.TypeId == "a_power_plant"))
            {
                Assert.True(TestData.Start(simulation, "a_ore_refinery", new GridPos(8, 13)).Accepted);
                refineryStarted = true;
            }

            if (refineryStarted && !harvestIssued &&
                snapshot.Buildings.Any(b => b.OwnerId == 0 && b.TypeId == "a_ore_refinery"))
            {
                Assert.True(simulation.ApplyCommand(new HarvestCommand(harvesterId, new GridPos(22, 12))).Accepted);
                harvestIssued = true;
            }

            if (harvestIssued && !barracksStarted && snapshot.Resources.Credits >= 1900)
            {
                Assert.True(TestData.Start(simulation, "a_barracks", new GridPos(13, 12)).Accepted);
                barracksStarted = true;
            }

            if (barracksStarted && !trainingStarted &&
                snapshot.Buildings.Any(b => b.OwnerId == 0 && b.TypeId == "a_barracks"))
            {
                Assert.True(TestData.Start(simulation, "a_rifleman").Accepted);
                trainingStarted = true;
            }

            simulation.AdvanceOneTick();
            snapshots.Add(simulation.GetSnapshot());
        }

        Assert.True(simulation.HasVictory);
        Assert.Contains(simulation.DrainEvents(), e => e.Kind == "Victory");
        Assert.True(simulation.GetSnapshot().Units.Count(u => u.OwnerId == 0 && u.TypeId == "a_rifleman") > initialRiflemen);
        return (snapshots, simulation.ComputeStateHash(), simulation.HasVictory);
    }

    private static string MapWithEnemyAt(int x, int y)
    {
        var node = JsonNode.Parse(TestData.MapJson)!.AsObject();
        var target = node["enemy_targets"]!.AsArray()[0]!.AsObject();
        target["x"] = x;
        target["y"] = y;
        return node.ToJsonString();
    }

    private static string MapWithEnemyUnits()
    {
        var node = JsonNode.Parse(TestData.MapJson)!.AsObject();
        var units = node["initial_units"]!.AsArray();
        units.Add(new JsonObject
        {
            ["type_id"] = "a_rifleman",
            ["owner_id"] = 1,
            ["x"] = 20,
            ["y"] = 10,
        });
        units.Add(new JsonObject
        {
            ["type_id"] = "a_ore_truck",
            ["owner_id"] = 1,
            ["x"] = 20,
            ["y"] = 12,
        });
        return node.ToJsonString();
    }

    private static int DistanceToFootprint(GridPos cell, BuildingSnapshot building)
    {
        var best = int.MaxValue;
        for (var dy = 0; dy < building.Footprint.Height; dy++)
        {
            for (var dx = 0; dx < building.Footprint.Width; dx++)
            {
                var other = new GridPos(building.Origin.X + dx, building.Origin.Y + dy);
                var distance = Math.Abs(cell.X - other.X) + Math.Abs(cell.Y - other.Y);
                if (distance < best) best = distance;
            }
        }

        return best;
    }
}
