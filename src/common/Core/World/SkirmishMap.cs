using System.Globalization;
using System.Text.Json;
using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed class SkirmishMap
{
    private SkirmishMap(
        string mapId,
        int width,
        int height,
        IReadOnlyList<GridPos> blockedCells,
        IReadOnlyList<MapOreCell> oreCells,
        IReadOnlyList<MapSpawn> initialBuildings,
        IReadOnlyList<MapSpawn> initialUnits)
    {
        MapId = mapId;
        Width = width;
        Height = height;
        BlockedCells = blockedCells;
        OreCells = oreCells;
        InitialBuildings = initialBuildings;
        InitialUnits = initialUnits;
    }

    public string MapId { get; }
    public int Width { get; }
    public int Height { get; }
    public IReadOnlyList<GridPos> BlockedCells { get; }
    public IReadOnlyList<MapOreCell> OreCells { get; }
    public IReadOnlyList<MapSpawn> InitialBuildings { get; }
    public IReadOnlyList<MapSpawn> InitialUnits { get; }

    public static SkirmishMap Load(string jsonPath, RulesDatabase rules)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(jsonPath);
        ArgumentNullException.ThrowIfNull(rules);
        if (!File.Exists(jsonPath))
        {
            throw new FileNotFoundException($"Map file not found: {jsonPath}", jsonPath);
        }

        return Parse(File.ReadAllText(jsonPath), rules, jsonPath);
    }

    public static SkirmishMap Parse(
        string json,
        RulesDatabase rules,
        string sourceName = "skirmish_map.json")
    {
        ArgumentNullException.ThrowIfNull(json);
        ArgumentNullException.ThrowIfNull(rules);
        if (string.IsNullOrWhiteSpace(sourceName)) sourceName = "skirmish_map.json";

        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(json);
        }
        catch (JsonException ex)
        {
            throw new InvalidDataException($"{sourceName}: invalid JSON: {ex.Message}", ex);
        }

        using (document)
        {
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
            {
                throw Fail(sourceName, "$", "root must be an object");
            }

            var schemaVersion = RequireInt(root, "schema_version", sourceName, "$");
            if (schemaVersion != 1)
            {
                throw Fail(
                    sourceName,
                    "$.schema_version",
                    $"unsupported schema_version {schemaVersion}; expected 1");
            }

            var mapId = RequireNonEmptyString(root, "map_id", sourceName, "$");
            var width = RequirePositiveInt(root, "width", sourceName, "$");
            var height = RequirePositiveInt(root, "height", sourceName, "$");

            if (root.TryGetProperty("enemy_targets", out _))
            {
                throw Fail(sourceName, "$.enemy_targets", "not supported in a skirmish map");
            }

            var blocked = ParsePositions(root, "blocked_cells", width, height, sourceName);
            var ore = ParseOreCells(root, "ore_cells", width, height, sourceName);
            var initialBuildings = ParseSpawns(root, "initial_buildings", width, height, sourceName);
            var initialUnits = ParseSpawns(root, "initial_units", width, height, sourceName);

            var blockedSet = new HashSet<GridPos>();
            for (var i = 0; i < blocked.Count; i++)
            {
                if (!blockedSet.Add(blocked[i]))
                {
                    var cell = blocked[i];
                    throw Fail(
                        sourceName,
                        $"$.blocked_cells[{i}]",
                        $"duplicate blocked cell ({cell.X},{cell.Y})");
                }
            }

            var oreSet = new HashSet<GridPos>();
            for (var i = 0; i < ore.Count; i++)
            {
                var item = ore[i];
                if (blockedSet.Contains(item.Cell))
                {
                    throw Fail(
                        sourceName,
                        $"$.ore_cells[{i}]",
                        $"ore cell ({item.Cell.X},{item.Cell.Y}) overlaps a blocked cell");
                }

                if (!oreSet.Add(item.Cell))
                {
                    throw Fail(
                        sourceName,
                        $"$.ore_cells[{i}]",
                        $"duplicate ore cell ({item.Cell.X},{item.Cell.Y})");
                }
            }

            var occupiedByBuildings = new HashSet<GridPos>();
            var yardsByOwner = new Dictionary<int, int>();
            for (var i = 0; i < initialBuildings.Count; i++)
            {
                var spawn = initialBuildings[i];
                var path = $"$.initial_buildings[{i}]";
                if (spawn.OwnerId is not (0 or 1))
                {
                    throw Fail(
                        sourceName,
                        $"{path}.owner_id",
                        $"owner_id must be 0 or 1, got {spawn.OwnerId}");
                }

                if (!rules.Buildings.TryGetValue(spawn.TypeId, out var spec))
                {
                    throw Fail(
                        sourceName,
                        $"{path}.type_id",
                        $"unknown building type_id '{spawn.TypeId}'");
                }

                for (var dy = 0; dy < spec.Footprint.Height; dy++)
                {
                    for (var dx = 0; dx < spec.Footprint.Width; dx++)
                    {
                        var cell = new GridPos(spawn.Cell.X + dx, spawn.Cell.Y + dy);
                        if (cell.X < 0 || cell.X >= width || cell.Y < 0 || cell.Y >= height)
                        {
                            throw Fail(
                                sourceName,
                                path,
                                $"building footprint for '{spawn.TypeId}' at ({spawn.Cell.X},{spawn.Cell.Y}) is out of bounds");
                        }

                        if (blockedSet.Contains(cell))
                        {
                            throw Fail(
                                sourceName,
                                path,
                                $"building '{spawn.TypeId}' overlaps blocked cell ({cell.X},{cell.Y})");
                        }

                        if (oreSet.Contains(cell))
                        {
                            throw Fail(
                                sourceName,
                                path,
                                $"building '{spawn.TypeId}' overlaps ore cell ({cell.X},{cell.Y})");
                        }

                        if (!occupiedByBuildings.Add(cell))
                        {
                            throw Fail(
                                sourceName,
                                path,
                                $"building '{spawn.TypeId}' overlaps another building at ({cell.X},{cell.Y})");
                        }
                    }
                }

                if (spawn.TypeId == "a_construction_yard")
                {
                    yardsByOwner.TryGetValue(spawn.OwnerId, out var count);
                    yardsByOwner[spawn.OwnerId] = count + 1;
                }
            }

            for (var ownerId = 0; ownerId <= 1; ownerId++)
            {
                if (!yardsByOwner.TryGetValue(ownerId, out var count) || count == 0)
                {
                    throw Fail(
                        sourceName,
                        "$.initial_buildings",
                        $"owner {ownerId} requires an a_construction_yard");
                }
            }

            var occupiedByUnits = new HashSet<GridPos>();
            for (var i = 0; i < initialUnits.Count; i++)
            {
                var spawn = initialUnits[i];
                var path = $"$.initial_units[{i}]";
                if (spawn.OwnerId is not (0 or 1))
                {
                    throw Fail(
                        sourceName,
                        $"{path}.owner_id",
                        $"owner_id must be 0 or 1, got {spawn.OwnerId}");
                }

                if (!rules.Units.ContainsKey(spawn.TypeId))
                {
                    throw Fail(
                        sourceName,
                        $"{path}.type_id",
                        $"unknown unit type_id '{spawn.TypeId}'");
                }

                if (spawn.Cell.X < 0 || spawn.Cell.X >= width || spawn.Cell.Y < 0 || spawn.Cell.Y >= height)
                {
                    throw Fail(sourceName, path, $"unit cell ({spawn.Cell.X},{spawn.Cell.Y}) is out of bounds");
                }

                if (blockedSet.Contains(spawn.Cell))
                {
                    throw Fail(
                        sourceName,
                        path,
                        $"unit '{spawn.TypeId}' is on blocked cell ({spawn.Cell.X},{spawn.Cell.Y})");
                }

                if (oreSet.Contains(spawn.Cell))
                {
                    throw Fail(
                        sourceName,
                        path,
                        $"unit '{spawn.TypeId}' is on ore cell ({spawn.Cell.X},{spawn.Cell.Y})");
                }

                if (occupiedByBuildings.Contains(spawn.Cell))
                {
                    throw Fail(
                        sourceName,
                        path,
                        $"unit '{spawn.TypeId}' overlaps a building at ({spawn.Cell.X},{spawn.Cell.Y})");
                }

                if (!occupiedByUnits.Add(spawn.Cell))
                {
                    throw Fail(
                        sourceName,
                        path,
                        $"duplicate unit cell ({spawn.Cell.X},{spawn.Cell.Y})");
                }
            }

            return new SkirmishMap(
                mapId,
                width,
                height,
                blocked,
                ore,
                initialBuildings,
                initialUnits);
        }
    }

    public MapGrid CreateGrid()
    {
        var grid = new MapGrid(Width, Height);
        foreach (var cell in BlockedCells)
        {
            grid.SetCellFlags(cell, CellFlags.Blocked);
        }

        foreach (var ore in OreCells)
        {
            grid.SetCellFlags(ore.Cell, CellFlags.Walkable | CellFlags.Buildable | CellFlags.Ore);
        }

        return grid;
    }

    private static List<GridPos> ParsePositions(
        JsonElement root,
        string name,
        int width,
        int height,
        string source)
    {
        var array = RequireArray(root, name, source, "$");
        var result = new List<GridPos>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.{name}[{index}]";
            if (item.ValueKind != JsonValueKind.Object) throw Fail(source, path, "must be an object");
            result.Add(ParseCell(item, width, height, source, path));
            index++;
        }

        return result;
    }

    private static List<MapOreCell> ParseOreCells(
        JsonElement root,
        string name,
        int width,
        int height,
        string source)
    {
        var array = RequireArray(root, name, source, "$");
        var result = new List<MapOreCell>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.{name}[{index}]";
            if (item.ValueKind != JsonValueKind.Object) throw Fail(source, path, "must be an object");
            var cell = ParseCell(item, width, height, source, path);
            var amount = RequirePositiveInt(item, "amount", source, path);
            result.Add(new MapOreCell(cell, amount));
            index++;
        }

        return result;
    }

    private static List<MapSpawn> ParseSpawns(
        JsonElement root,
        string name,
        int width,
        int height,
        string source)
    {
        var array = RequireArray(root, name, source, "$");
        var result = new List<MapSpawn>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.{name}[{index}]";
            if (item.ValueKind != JsonValueKind.Object) throw Fail(source, path, "must be an object");
            var typeId = RequireNonEmptyString(item, "type_id", source, path);
            var ownerId = RequireNonNegativeInt(item, "owner_id", source, path);
            var cell = ParseCell(item, width, height, source, path);
            result.Add(new MapSpawn(typeId, ownerId, cell));
            index++;
        }

        return result;
    }

    private static GridPos ParseCell(JsonElement value, int width, int height, string source, string path)
    {
        var x = RequireInt(value, "x", source, path);
        var y = RequireInt(value, "y", source, path);
        if (x < 0 || x >= width)
        {
            throw Fail(source, $"{path}.x", $"out of bounds 0..{width - 1}");
        }

        if (y < 0 || y >= height)
        {
            throw Fail(source, $"{path}.y", $"out of bounds 0..{height - 1}");
        }

        return new GridPos(x, y);
    }

    private static JsonElement RequireArray(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Array)
        {
            throw Fail(source, $"{path}.{name}", "must be an array");
        }

        return value;
    }

    private static string RequireNonEmptyString(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.String)
        {
            throw Fail(source, $"{path}.{name}", "must be a string");
        }

        var stringValue = value.GetString() ?? string.Empty;
        if (stringValue.Length == 0) throw Fail(source, $"{path}.{name}", "must not be empty");
        return stringValue;
    }

    private static int RequireInt(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt32(out var result))
        {
            throw Fail(source, $"{path}.{name}", "must be an integer");
        }

        return result;
    }

    private static int RequirePositiveInt(JsonElement parent, string name, string source, string path)
    {
        var value = RequireInt(parent, name, source, path);
        if (value <= 0) throw Fail(source, $"{path}.{name}", "must be > 0");
        return value;
    }

    private static int RequireNonNegativeInt(JsonElement parent, string name, string source, string path)
    {
        var value = RequireInt(parent, name, source, path);
        if (value < 0) throw Fail(source, $"{path}.{name}", "must be >= 0");
        return value;
    }

    private static InvalidDataException Fail(string source, string path, string message)
    {
        return new InvalidDataException(
            string.Create(CultureInfo.InvariantCulture, $"{source}: {path}: {message}"));
    }
}
