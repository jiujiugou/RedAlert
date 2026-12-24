using System.Globalization;
using System.Text.Json;
using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed record MapSpawn(string TypeId, int OwnerId, GridPos Cell);

public sealed record MapOreCell(GridPos Cell, int Amount);

public sealed record MapTarget(string TypeId, int OwnerId, GridPos Cell);

public sealed class SliceMap
{
    private SliceMap(
        string mapId,
        int width,
        int height,
        GridPos playerSpawn,
        IReadOnlyList<GridPos> blockedCells,
        IReadOnlyList<MapOreCell> oreCells,
        IReadOnlyList<MapSpawn> initialBuildings,
        IReadOnlyList<MapSpawn> initialUnits,
        IReadOnlyList<MapTarget> enemyTargets)
    {
        MapId = mapId;
        Width = width;
        Height = height;
        PlayerSpawn = playerSpawn;
        BlockedCells = blockedCells;
        OreCells = oreCells;
        InitialBuildings = initialBuildings;
        InitialUnits = initialUnits;
        EnemyTargets = enemyTargets;
    }

    public string MapId { get; }
    public int Width { get; }
    public int Height { get; }
    public GridPos PlayerSpawn { get; }
    public IReadOnlyList<GridPos> BlockedCells { get; }
    public IReadOnlyList<MapOreCell> OreCells { get; }
    public IReadOnlyList<MapSpawn> InitialBuildings { get; }
    public IReadOnlyList<MapSpawn> InitialUnits { get; }
    public IReadOnlyList<MapTarget> EnemyTargets { get; }

    public static SliceMap Load(string jsonPath)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(jsonPath);
        if (!File.Exists(jsonPath))
        {
            throw new FileNotFoundException($"Map file not found: {jsonPath}", jsonPath);
        }

        return Parse(File.ReadAllText(jsonPath), jsonPath);
    }

    public static SliceMap Parse(string json, string sourceName = "slice_map.json")
    {
        ArgumentNullException.ThrowIfNull(json);
        if (string.IsNullOrWhiteSpace(sourceName)) sourceName = "slice_map.json";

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

            var mapId = RequireNonEmptyString(root, "map_id", sourceName, "$");
            var width = RequirePositiveInt(root, "width", sourceName, "$");
            var height = RequirePositiveInt(root, "height", sourceName, "$");
            var playerSpawn = ParsePosition(root, "player_spawn", width, height, sourceName, "$");

            var blocked = ParsePositions(root, "blocked_cells", width, height, sourceName);
            var ore = ParseOreCells(root, width, height, sourceName);
            var initialBuildings = ParseSpawns(root, "initial_buildings", width, height, sourceName);
            var initialUnits = ParseSpawns(root, "initial_units", width, height, sourceName);
            var enemyTargets = ParseTargets(root, "enemy_targets", width, height, sourceName);

            var blockedSet = new HashSet<GridPos>();
            foreach (var cell in blocked)
            {
                if (!blockedSet.Add(cell))
                {
                    throw Fail(sourceName, "$.blocked_cells", $"duplicate blocked cell ({cell.X},{cell.Y})");
                }
            }

            var oreSet = new HashSet<GridPos>();
            foreach (var cell in ore)
            {
                if (blockedSet.Contains(cell.Cell))
                {
                    throw Fail(sourceName, "$.ore_cells", $"ore cell ({cell.Cell.X},{cell.Cell.Y}) overlaps a blocked cell");
                }

                if (!oreSet.Add(cell.Cell))
                {
                    throw Fail(sourceName, "$.ore_cells", $"duplicate ore cell ({cell.Cell.X},{cell.Cell.Y})");
                }
            }

            var initialBuildingCells = new HashSet<GridPos>();
            foreach (var spawn in initialBuildings)
            {
                if (!initialBuildingCells.Add(spawn.Cell))
                {
                    throw Fail(sourceName, "$.initial_buildings", $"duplicate building origin ({spawn.Cell.X},{spawn.Cell.Y})");
                }

                if (oreSet.Contains(spawn.Cell) || blockedSet.Contains(spawn.Cell))
                {
                    throw Fail(sourceName, "$.initial_buildings", $"building origin ({spawn.Cell.X},{spawn.Cell.Y}) overlaps blocked/ore cell");
                }
            }

            return new SliceMap(
                mapId,
                width,
                height,
                playerSpawn,
                blocked,
                ore,
                initialBuildings,
                initialUnits,
                enemyTargets);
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
        int width,
        int height,
        string source)
    {
        var array = RequireArray(root, "ore_cells", source, "$");
        var result = new List<MapOreCell>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.ore_cells[{index}]";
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

    private static List<MapTarget> ParseTargets(
        JsonElement root,
        string name,
        int width,
        int height,
        string source)
    {
        var array = RequireArray(root, name, source, "$");
        var result = new List<MapTarget>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.{name}[{index}]";
            if (item.ValueKind != JsonValueKind.Object) throw Fail(source, path, "must be an object");
            var typeId = RequireNonEmptyString(item, "type_id", source, path);
            var ownerId = RequirePositiveInt(item, "owner_id", source, path);
            var cell = ParseCell(item, width, height, source, path);
            result.Add(new MapTarget(typeId, ownerId, cell));
            index++;
        }

        return result;
    }

    private static GridPos ParsePosition(
        JsonElement parent,
        string name,
        int width,
        int height,
        string source,
        string path)
    {
        var value = RequireObject(parent, name, source, path);
        return ParseCell(value, width, height, source, $"{path}.{name}");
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

    private static JsonElement RequireObject(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Object)
        {
            throw Fail(source, $"{path}.{name}", "must be an object");
        }

        return value;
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
