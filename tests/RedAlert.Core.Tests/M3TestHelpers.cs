using System.Text.Json.Nodes;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

internal static class M3TestHelpers
{
    public static SkirmishMap OpenMap(
        int width,
        int height,
        IEnumerable<(string TypeId, int OwnerId, int X, int Y)> initialBuildings,
        IEnumerable<(string TypeId, int OwnerId, int X, int Y)> initialUnits,
        IEnumerable<(int X, int Y, int Amount)>? oreCells = null,
        IEnumerable<(int X, int Y)>? blockedCells = null,
        RulesDatabase? rules = null)
    {
        var buildings = new JsonArray();
        foreach (var b in initialBuildings)
        {
            buildings.Add(new JsonObject
            {
                ["type_id"] = b.TypeId,
                ["owner_id"] = b.OwnerId,
                ["x"] = b.X,
                ["y"] = b.Y,
            });
        }

        var units = new JsonArray();
        foreach (var u in initialUnits)
        {
            units.Add(new JsonObject
            {
                ["type_id"] = u.TypeId,
                ["owner_id"] = u.OwnerId,
                ["x"] = u.X,
                ["y"] = u.Y,
            });
        }

        var ore = new JsonArray();
        if (oreCells is not null)
        {
            foreach (var o in oreCells)
            {
                ore.Add(new JsonObject { ["x"] = o.X, ["y"] = o.Y, ["amount"] = o.Amount });
            }
        }

        var blocked = new JsonArray();
        if (blockedCells is not null)
        {
            foreach (var b in blockedCells)
            {
                blocked.Add(new JsonObject { ["x"] = b.X, ["y"] = b.Y });
            }
        }

        var root = new JsonObject
        {
            ["schema_version"] = 1,
            ["map_id"] = "m3_test_map",
            ["display_name"] = "M3 Test Map",
            ["width"] = width,
            ["height"] = height,
            ["blocked_cells"] = blocked,
            ["ore_cells"] = ore,
            ["initial_buildings"] = buildings,
            ["initial_units"] = units,
        };
        return SkirmishMap.Parse(root.ToJsonString(), rules ?? TestData.M3Rules, "m3_test_map.json");
    }

    public static RulesDatabase MutateRules(Action<JsonObject> mutate, RulesDatabase? baseRules = null)
    {
        var node = JsonNode.Parse(TestData.M3RulesJson)!.AsObject();
        mutate(node);
        return RulesDatabase.Parse(node.ToJsonString(), "test_rules.json");
    }

    public static GridPos FindFreeOrigin(Simulation simulation, Footprint footprint, bool avoidOre = true)
    {
        for (var y = 0; y < simulation.Map.Height; y++)
        {
            for (var x = 0; x < simulation.Map.Width; x++)
            {
                var origin = new GridPos(x, y);
                if (!simulation.Map.CanPlaceFootprint(origin, footprint, out var cells)) continue;
                if (avoidOre && cells.Any(c => (simulation.Map.Get(c).Flags & CellFlags.Ore) != 0)) continue;
                return origin;
            }
        }

        throw new InvalidOperationException("No free origin found.");
    }

    public static GridPos[] RowMajorCells(VisibilitySnapshot visibility)
    {
        return visibility.VisibleCells;
    }
}
