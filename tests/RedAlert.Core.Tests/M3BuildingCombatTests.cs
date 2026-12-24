using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class M3BuildingCombatTests
{
    [Fact]
    public void CB01_BuildingAutoTargetsNearestEnemyInRangeWithEntityIdTieBreak()
    {
        var map = M3TestHelpers.OpenMap(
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
                ("a_rifleman", 0, 12, 11),
                ("a_rifleman", 1, 15, 11),
                ("a_rocket", 1, 11, 15),
                ("a_ore_truck", 1, 22, 22),
            });
        var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, map, null, 1000);

        var full = simulation.GetSnapshot();
        var pillbox = full.Buildings.Single(b => b.TypeId == "gapill" && b.OwnerId == 0);
        var friendly = full.Units.Single(u => u.OwnerId == 0 && u.TypeId == "a_rifleman");
        var enemies = full.Units.Where(u => u.OwnerId == 1).OrderBy(u => u.Id).ToArray();
        Assert.Equal(3, enemies.Length);
        Assert.True(enemies[0].Cell == new GridPos(15, 11));
        Assert.True(enemies[1].Cell == new GridPos(11, 15));

        simulation.AdvanceOneTick();
        var fired = simulation.DrainEvents().Where(e => e.Kind == "weapon_fired").ToArray();
        var first = Assert.Single(fired);
        Assert.Equal(pillbox.Id, first.EntityId);
        Assert.Equal(enemies[0].Id, first.TargetEntityId);
        Assert.Equal("pillbox_gun", first.Detail);
        Assert.Equal(-1, first.OwnerId);
        Assert.Equal(1, first.Tick);

        var after = simulation.GetSnapshot();
        Assert.Equal(100, after.Units.Single(u => u.Id == friendly.Id).Hp);
        Assert.Equal(75, after.Units.Single(u => u.Id == enemies[0].Id).Hp);
        Assert.Equal(80, after.Units.Single(u => u.Id == enemies[1].Id).Hp);
        Assert.Equal(200, after.Units.Single(u => u.Id == enemies[2].Id).Hp);

        simulation.AdvanceOneTick();
        Assert.Empty(simulation.DrainEvents());
        TestData.Advance(simulation, 11);
        var second = Assert.Single(simulation.DrainEvents(), e => e.Kind == "weapon_fired");
        Assert.Equal(13, second.Tick);
        Assert.Equal(enemies[0].Id, second.TargetEntityId);
        Assert.Equal(50, simulation.GetSnapshot().Units.Single(u => u.Id == enemies[0].Id).Hp);
    }

    [Fact]
    public void CB02_BuildingDestroysTargetsOnceAndClearsFootprint()
    {
        var unitMap = M3TestHelpers.OpenMap(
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
                ("a_rifleman", 1, 14, 11),
            });
        var unitSimulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, unitMap, null, 1000);
        var targetUnit = unitSimulation.GetSnapshot().Units.Single(u => u.OwnerId == 1);
        var events = new List<SimulationEvent>();
        for (var i = 0; i < 60; i++)
        {
            unitSimulation.AdvanceOneTick();
            events.AddRange(unitSimulation.DrainEvents());
        }

        var destroyedUnit = events.Where(e => e.Kind == "entity_destroyed" && e.EntityId == targetUnit.Id).ToArray();
        Assert.Single(destroyedUnit);
        Assert.Equal("a_rifleman", destroyedUnit[0].Detail);
        Assert.Equal(-1, destroyedUnit[0].OwnerId);
        Assert.DoesNotContain(unitSimulation.GetSnapshot().Units, u => u.Id == targetUnit.Id);
        var afterKillFires = events.Count(e => e.Kind == "weapon_fired" && e.Tick > destroyedUnit[0].Tick);
        Assert.Equal(0, afterKillFires);

        var buildingMap = M3TestHelpers.OpenMap(
            48,
            48,
            new[]
            {
                ("a_construction_yard", 0, 0, 0),
                ("gapill", 0, 15, 20),
                ("gapill", 0, 25, 20),
                ("gapill", 0, 20, 15),
                ("gapill", 0, 20, 25),
                ("a_construction_yard", 1, 45, 45),
                ("gapill", 1, 20, 20),
            },
            Array.Empty<(string, int, int, int)>());
        var buildingSimulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, buildingMap, null, 1000);
        var enemyBuilding = buildingSimulation.GetSnapshot().Buildings
            .Single(b => b.TypeId == "gapill" && b.OwnerId == 1);
        var buildingEvents = new List<SimulationEvent>();
        for (var i = 0; i < 600 && buildingSimulation.GetSnapshot().Buildings.Any(b => b.Id == enemyBuilding.Id); i++)
        {
            buildingSimulation.AdvanceOneTick();
            buildingEvents.AddRange(buildingSimulation.DrainEvents());
        }

        var destroyedBuilding = buildingEvents
            .Where(e => e.Kind == "entity_destroyed" && e.EntityId == enemyBuilding.Id)
            .ToArray();
        Assert.Single(destroyedBuilding);
        Assert.Equal("gapill", destroyedBuilding[0].Detail);
        Assert.DoesNotContain(buildingSimulation.GetSnapshot().Buildings, b => b.Id == enemyBuilding.Id);
        Assert.Equal(0, buildingSimulation.Map.Get(new GridPos(20, 20)).OccupantId);
        Assert.True(buildingSimulation.Map.CanPlaceFootprint(new GridPos(20, 20), new Footprint(2, 2), out _));
        Assert.True(AStarPathfinder.TryFindPath(
            buildingSimulation.Map,
            new GridPos(20, 20),
            new GridPos(22, 20),
            out _));
    }

    [Fact]
    public void CB03_BothOwnersFireIndependentlyInBuildingIdOrderAndDeterministically()
    {
        SkirmishMap BuildMap()
        {
            return M3TestHelpers.OpenMap(
                40,
                32,
                new[]
                {
                    ("a_construction_yard", 0, 0, 0),
                    ("gapill", 0, 10, 10),
                    ("a_construction_yard", 1, 37, 29),
                    ("gapill", 1, 20, 10),
                },
                new[]
                {
                    ("a_rifleman", 1, 14, 10),
                    ("a_rifleman", 0, 17, 10),
                });
        }

        (string Hash, List<SimulationEvent> Events, int[] TickOneFired) Run()
        {
            var simulation = Simulation.CreateSkirmishScenario(TestData.M3Rules, BuildMap(), null, 1000);
            var all = new List<SimulationEvent>();
            int[] tickOneFired = Array.Empty<int>();
            for (var i = 0; i < 50; i++)
            {
                simulation.AdvanceOneTick();
                var drained = simulation.DrainEvents();
                if (simulation.TickCount == 1)
                {
                    tickOneFired = drained.Where(e => e.Kind == "weapon_fired").Select(e => e.EntityId).ToArray();
                }

                all.AddRange(drained);
            }

            return (simulation.ComputeStateHash(), all, tickOneFired);
        }

        var first = Run();
        var second = Run();

        Assert.Equal(new[] { 2, 4 }, first.TickOneFired);
        Assert.Equal(first.TickOneFired, second.TickOneFired);
        Assert.Equal(first.Hash, second.Hash);
        Assert.Equal(first.Events, second.Events);

        var tickOneFires = first.Events.Where(e => e.Tick == 1 && e.Kind == "weapon_fired").ToArray();
        Assert.Equal(new[] { 2, 4 }, tickOneFires.Select(e => e.EntityId).ToArray());
        Assert.Equal(new[] { 5, 6 }, tickOneFires.Select(e => e.TargetEntityId).ToArray());
        Assert.All(tickOneFires, e => Assert.Equal(-1, e.OwnerId));
        Assert.Equal(2, first.Events.Count(e => e.Kind == "entity_destroyed"));
    }
}
