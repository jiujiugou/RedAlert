using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class SliceMapTests
{
    [Fact]
    public void A01_SliceMap_LoadsGridTerrainSpawnsAndTargets()
    {
        var map = TestData.Map;
        var grid = map.CreateGrid();

        Assert.Equal("slice_64x64", map.MapId);
        Assert.Equal(64, map.Width);
        Assert.Equal(64, map.Height);
        Assert.Equal(64, grid.Width);
        Assert.Equal(64, grid.Height);
        Assert.Equal(new GridPos(8, 8), map.PlayerSpawn);
        Assert.Equal(17, map.BlockedCells.Count);
        Assert.Equal(12, map.OreCells.Count);
        Assert.Single(map.InitialBuildings);
        Assert.Equal(3, map.InitialUnits.Count);
        Assert.Single(map.EnemyTargets);

        Assert.Equal("a_construction_yard", map.InitialBuildings[0].TypeId);
        Assert.Equal(new GridPos(8, 8), map.InitialBuildings[0].Cell);
        Assert.Contains(map.InitialUnits, u => u.TypeId == "a_rifleman" && u.Cell == new GridPos(14, 10));
        Assert.Contains(map.InitialUnits, u => u.TypeId == "a_rocket" && u.Cell == new GridPos(16, 10));
        Assert.Contains(map.InitialUnits, u => u.TypeId == "a_ore_truck" && u.Cell == new GridPos(18, 10));
        Assert.Equal("a_power_plant", map.EnemyTargets[0].TypeId);
        Assert.Equal(1, map.EnemyTargets[0].OwnerId);
        Assert.Equal(new GridPos(52, 48), map.EnemyTargets[0].Cell);

        Assert.False(grid.IsWalkable(new GridPos(30, 20)));
        Assert.True(grid.IsWalkable(new GridPos(22, 12)));
        Assert.True(grid.IsBuildable(new GridPos(22, 12)));
        Assert.True((grid.Get(new GridPos(22, 12)).Flags & CellFlags.Ore) != 0);
        Assert.Equal(60, map.OreCells.First(o => o.Cell == new GridPos(22, 12)).Amount);
        Assert.Equal(80, map.OreCells.First(o => o.Cell == new GridPos(42, 38)).Amount);

        var simulation = TestData.NewSlice();
        var snapshot = simulation.GetSnapshot();
        Assert.Equal(64, snapshot.MapWidth);
        Assert.Equal(64, snapshot.MapHeight);
        Assert.Equal(12, snapshot.OreCells.Length);
        Assert.Equal(new GridPos(8, 8), snapshot.Buildings.Single(b => b.OwnerId == 0).Origin);
    }

    [Fact]
    public void A02_RulesFootprints_AreExplicitAndMapValidated()
    {
        var expected = new Dictionary<string, Footprint>(StringComparer.Ordinal)
        {
            ["a_construction_yard"] = new Footprint(3, 3),
            ["a_power_plant"] = new Footprint(2, 2),
            ["a_ore_refinery"] = new Footprint(3, 2),
            ["a_barracks"] = new Footprint(2, 2),
            ["a_war_factory"] = new Footprint(3, 2),
        };

        var rules = TestData.Rules;
        Assert.Equal(expected.Count, rules.Buildings.Count);
        foreach (var (id, footprint) in expected)
        {
            Assert.Equal(footprint, rules.Buildings[id].Footprint);
        }

        var map = TestData.Map;
        var grid = map.CreateGrid();
        Assert.True(grid.CanPlaceFootprint(new GridPos(12, 8), rules.Buildings["a_power_plant"].Footprint, out _));
        Assert.False(grid.CanPlaceFootprint(new GridPos(63, 63), rules.Buildings["a_power_plant"].Footprint, out _));
        Assert.False(grid.CanPlaceFootprint(new GridPos(29, 20), rules.Buildings["a_power_plant"].Footprint, out _));
        var simulation = TestData.NewSlice();
        Assert.False(simulation.Map.CanPlaceFootprint(new GridPos(8, 8), rules.Buildings["a_power_plant"].Footprint, out _));
    }
}
