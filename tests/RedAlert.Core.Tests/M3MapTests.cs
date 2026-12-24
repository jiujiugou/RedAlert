using System.Text.Json.Nodes;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class M3MapTests
{
    [Fact]
    public void SM01_M3CatalogAndBothMaps_LoadFromData()
    {
        var catalog = TestData.M3Catalog;
        Assert.Equal(2, catalog.Maps.Count);

        var twin = catalog.Maps[0];
        Assert.Equal("m3_twin_basins", twin.MapId);
        Assert.Equal("Twin Basins", twin.DisplayName);
        Assert.Equal("m3_twin_basins.json", twin.File);
        Assert.Equal(64, twin.Width);
        Assert.Equal(64, twin.Height);
        Assert.True(File.Exists(twin.FilePath));

        var iron = catalog.Maps[1];
        Assert.Equal("m3_iron_crossing", iron.MapId);
        Assert.Equal("Iron Crossing", iron.DisplayName);
        Assert.Equal("m3_iron_crossing.json", iron.File);
        Assert.Equal(96, iron.Width);
        Assert.Equal(96, iron.Height);
        Assert.True(File.Exists(iron.FilePath));

        foreach (var info in catalog.Maps)
        {
            var map = catalog.GetMap(info.MapId);
            Assert.Equal(info.MapId, map.MapId);
            Assert.Equal(info.Width, map.Width);
            Assert.Equal(info.Height, map.Height);
            Assert.NotEmpty(map.BlockedCells);
            Assert.NotEmpty(map.OreCells);
            Assert.Equal(2, map.InitialBuildings.Count);
            Assert.Equal(6, map.InitialUnits.Count);
        }

        Assert.Equal(34, TestData.TwinBasins.BlockedCells.Count);
        Assert.Equal(24, TestData.TwinBasins.OreCells.Count);
        Assert.Equal(336, TestData.IronCrossing.BlockedCells.Count);
        Assert.Equal(32, TestData.IronCrossing.OreCells.Count);
    }

    [Fact]
    public void SM02_InvalidMapGeometryAndSchema_ThrowWithFieldPath()
    {
        AssertMapRejected(root => root["schema_version"] = 2, "$.schema_version");
        AssertMapRejected(root => root["width"] = 0, "$.width");
        AssertMapRejected(root => root["height"] = -1, "$.height");

        AssertMapRejected(root =>
        {
            var blocked = root["blocked_cells"]!.AsArray();
            blocked.Add(blocked[0]!.DeepClone());
        }, "$.blocked_cells");

        AssertMapRejected(root =>
        {
            var ore = root["ore_cells"]!.AsArray();
            ore.Add(ore[0]!.DeepClone());
        }, "$.ore_cells");

        AssertMapRejected(root =>
        {
            var blocked = root["blocked_cells"]!.AsArray()[0]!.AsObject();
            var ore = root["ore_cells"]!.AsArray()[0]!.AsObject();
            ore["x"] = blocked["x"]!.GetValue<int>();
            ore["y"] = blocked["y"]!.GetValue<int>();
        }, "$.ore_cells");

        AssertMapRejected(root =>
            root["ore_cells"]!.AsArray()[0]!.AsObject()["amount"] = 0,
            "$.ore_cells[0].amount");

        AssertMapRejected(root =>
            root["enemy_targets"] = new JsonArray(),
            "$.enemy_targets");
    }

    [Fact]
    public void SM03_InvalidInitialLayouts_ThrowWithContext()
    {
        AssertMapRejected(root =>
            root["initial_buildings"]!.AsArray()[0]!.AsObject()["owner_id"] = 2,
            "$.initial_buildings[0].owner_id");

        AssertMapRejected(root =>
            root["initial_buildings"]!.AsArray()[^1]!.AsObject()["type_id"] = "a_power_plant",
            "$.initial_buildings");

        AssertMapRejected(root =>
        {
            var last = root["initial_buildings"]!.AsArray()[^1]!.AsObject();
            last["x"] = root["width"]!.GetValue<int>() - 1;
        }, "$.initial_buildings[1]");

        AssertMapRejected(root =>
        {
            var blocked = root["blocked_cells"]!.AsArray()[0]!.AsObject();
            var first = root["initial_buildings"]!.AsArray()[0]!.AsObject();
            first["x"] = blocked["x"]!.GetValue<int>();
            first["y"] = blocked["y"]!.GetValue<int>();
        }, "$.initial_buildings[0]");

        AssertMapRejected(root =>
        {
            var ore = root["ore_cells"]!.AsArray()[0]!.AsObject();
            var first = root["initial_buildings"]!.AsArray()[0]!.AsObject();
            first["x"] = ore["x"]!.GetValue<int>();
            first["y"] = ore["y"]!.GetValue<int>();
        }, "$.initial_buildings[0]");

        AssertMapRejected(root =>
        {
            var buildings = root["initial_buildings"]!.AsArray();
            var first = buildings[0]!.AsObject();
            var last = buildings[^1]!.AsObject();
            last["x"] = first["x"]!.GetValue<int>();
            last["y"] = first["y"]!.GetValue<int>();
        }, "$.initial_buildings[1]");

        AssertMapRejected(root =>
        {
            var blocked = root["blocked_cells"]!.AsArray()[0]!.AsObject();
            var unit = root["initial_units"]!.AsArray()[0]!.AsObject();
            unit["x"] = blocked["x"]!.GetValue<int>();
            unit["y"] = blocked["y"]!.GetValue<int>();
        }, "$.initial_units[0]");

        AssertMapRejected(root =>
        {
            var ore = root["ore_cells"]!.AsArray()[0]!.AsObject();
            var unit = root["initial_units"]!.AsArray()[0]!.AsObject();
            unit["x"] = ore["x"]!.GetValue<int>();
            unit["y"] = ore["y"]!.GetValue<int>();
        }, "$.initial_units[0]");

        AssertMapRejected(root =>
        {
            var building = root["initial_buildings"]!.AsArray()[0]!.AsObject();
            var unit = root["initial_units"]!.AsArray()[0]!.AsObject();
            unit["x"] = building["x"]!.GetValue<int>();
            unit["y"] = building["y"]!.GetValue<int>();
        }, "$.initial_units[0]");

        AssertMapRejected(root =>
        {
            var units = root["initial_units"]!.AsArray();
            var first = units[0]!.AsObject();
            var second = units[1]!.AsObject();
            second["x"] = first["x"]!.GetValue<int>();
            second["y"] = first["y"]!.GetValue<int>();
        }, "$.initial_units[1]");

        AssertMapRejected(root =>
            root["initial_buildings"]!.AsArray()[0]!.AsObject()["type_id"] = "missing_building",
            "$.initial_buildings[0].type_id");

        AssertMapRejected(root =>
            root["initial_units"]!.AsArray()[0]!.AsObject()["type_id"] = "missing_unit",
            "$.initial_units[0].type_id");

        AssertMapRejected(root => root["initial_buildings"]!.AsArray()[0]!.AsObject()["owner_id"] = 3,
            "$.initial_buildings[0].owner_id");
    }

    [Fact]
    public void SM04_BothMaps_AreConnectedForBothOwnersAndDeterministic()
    {
        foreach (var map in new[] { TestData.TwinBasins, TestData.IronCrossing })
        {
            var grid = BuildOccupiedGrid(map);
            for (var owner = 0; owner <= 1; owner++)
            {
                var start = map.InitialUnits.First(u => u.OwnerId == owner).Cell;
                Assert.True(grid.IsWalkable(start));
                Assert.Equal(0, grid.Get(start).OccupantId);

                var oreDistances = map.OreCells
                    .Select(ore => TryPathLength(grid, start, ore.Cell))
                    .Where(distance => distance >= 0)
                    .ToArray();
                Assert.NotEmpty(oreDistances);
                var nearestOre = oreDistances.Min();

                var enemyYard = map.InitialBuildings.Single(b =>
                    b.OwnerId == 1 - owner && b.TypeId == "a_construction_yard");
                var enemyStaging = map.InitialUnits.First(u => u.OwnerId == 1 - owner).Cell;
                var enemyDistance = TryPathLength(grid, start, enemyStaging);
                Assert.True(enemyDistance > 0, $"{map.MapId}: owner {owner} cannot reach enemy base");

                var firstPath = FindPath(grid, start, enemyStaging);
                var secondPath = FindPath(grid, start, enemyStaging);
                Assert.Equal(firstPath, secondPath);
                Assert.Equal(enemyDistance + 1, firstPath.Length);
                Assert.Equal(start, firstPath[0]);
                Assert.Equal(enemyStaging, firstPath[^1]);
                Assert.All(firstPath, cell =>
                {
                    Assert.InRange(cell.X, 0, map.Width - 1);
                    Assert.InRange(cell.Y, 0, map.Height - 1);
                    Assert.True(grid.IsWalkable(cell));
                    Assert.Equal(0, grid.Get(cell).OccupantId);
                });

                Assert.True(nearestOre > 0);
                Assert.True(enemyDistance > 0);
                var enemyYardAdjacent = AdjacentFreeCells(grid, enemyYard, TestData.M3Rules)
                    .Any(cell => TryPathLength(grid, start, cell) > 0);
                Assert.True(enemyYardAdjacent, $"{map.MapId}: owner {owner} cannot reach enemy yard");
            }
        }
    }

    [Fact]
    public void SM05_MapsAreFair_AndM2SliceSemanticsRemain()
    {
        foreach (var map in new[] { TestData.TwinBasins, TestData.IronCrossing })
        {
            var grid = BuildOccupiedGrid(map);
            var starts = new GridPos[2];
            for (var owner = 0; owner <= 1; owner++)
            {
                starts[owner] = map.InitialUnits.First(u => u.OwnerId == owner).Cell;

                var composition = map.InitialUnits
                    .Where(u => u.OwnerId == owner)
                    .GroupBy(u => u.TypeId, StringComparer.Ordinal)
                    .OrderBy(group => group.Key, StringComparer.Ordinal)
                    .Select(group => $"{group.Key}:{group.Count()}")
                    .ToArray();
                Assert.Equal(
                    new[] { "a_ore_truck:1", "a_rifleman:1", "a_rocket:1" },
                    composition);

                var buildings = map.InitialBuildings
                    .Where(b => b.OwnerId == owner)
                    .Select(b => b.TypeId)
                    .ToArray();
                Assert.Equal(new[] { "a_construction_yard" }, buildings);
            }

            var nearestOre = new int[2];
            var nearestEnemy = new int[2];
            for (var owner = 0; owner <= 1; owner++)
            {
                nearestOre[owner] = map.OreCells
                    .Select(ore => TryPathLength(grid, starts[owner], ore.Cell))
                    .Where(distance => distance > 0)
                    .Min();

                var enemyStart = starts[1 - owner];
                nearestEnemy[owner] = TryPathLength(grid, starts[owner], enemyStart);
            }

            Assert.Equal(nearestOre[0], nearestOre[1]);
            Assert.Equal(nearestEnemy[0], nearestEnemy[1]);

            var json = TestData.M3MapJson(map.MapId);
            var node = JsonNode.Parse(json)!.AsObject();
            Assert.False(node.ContainsKey("enemy_targets"));
            Assert.Equal(map.MapId, node["map_id"]!.GetValue<string>());
        }

        var slice = TestData.Map;
        Assert.Equal("slice_64x64", slice.MapId);
        Assert.Single(slice.InitialBuildings);
        Assert.Equal(3, slice.InitialUnits.Count);
        Assert.Single(slice.EnemyTargets);
        Assert.Equal(1, slice.EnemyTargets[0].OwnerId);
    }

    private static void AssertMapRejected(Action<JsonObject> mutate, string expectedPath)
    {
        var node = JsonNode.Parse(TestData.M3MapJson("m3_twin_basins"))!.AsObject();
        mutate(node);
        var ex = Assert.Throws<InvalidDataException>(() =>
            SkirmishMap.Parse(node.ToJsonString(), TestData.M3Rules, "invalid_m3_map.json"));
        Assert.Contains(expectedPath, ex.Message);
    }

    private static MapGrid BuildOccupiedGrid(SkirmishMap map)
    {
        var grid = map.CreateGrid();
        foreach (var spawn in map.InitialBuildings)
        {
            var spec = TestData.M3Rules.Buildings[spawn.TypeId];
            var entityId = map.InitialBuildings.ToList().IndexOf(spawn) + 1;
            grid.SetOccupancy(spawn.Cell, spec.Footprint, entityId);
        }

        return grid;
    }

    private static GridPos[] FindPath(MapGrid grid, GridPos start, GridPos goal)
    {
        Assert.True(AStarPathfinder.TryFindPath(grid, start, goal, out var path));
        return path;
    }

    private static int TryPathLength(MapGrid grid, GridPos start, GridPos goal)
    {
        if (start == goal) return 0;
        return AStarPathfinder.TryFindPath(grid, start, goal, out var path) ? path.Length - 1 : -1;
    }

    private static IEnumerable<GridPos> AdjacentFreeCells(
        MapGrid grid,
        MapSpawn spawn,
        RulesDatabase rules)
    {
        var footprint = rules.Buildings[spawn.TypeId].Footprint;
        for (var y = 0; y < grid.Height; y++)
        {
            for (var x = 0; x < grid.Width; x++)
            {
                var cell = new GridPos(x, y);
                if (!grid.IsWalkable(cell) || grid.Get(cell).OccupantId != 0) continue;
                var adjacent = false;
                for (var dy = 0; dy < footprint.Height && !adjacent; dy++)
                {
                    for (var dx = 0; dx < footprint.Width; dx++)
                    {
                        var footprintCell = new GridPos(spawn.Cell.X + dx, spawn.Cell.Y + dy);
                        if (Math.Abs(cell.X - footprintCell.X) + Math.Abs(cell.Y - footprintCell.Y) == 1)
                        {
                            adjacent = true;
                            break;
                        }
                    }
                }

                if (adjacent) yield return cell;
            }
        }
    }
}
