using System.Globalization;
using System.Text.Json;

namespace RedAlert.Core;

public sealed record SkirmishMapInfo(
    string MapId,
    string DisplayName,
    string File,
    string FilePath,
    int Width,
    int Height);

public sealed class SkirmishMapCatalog
{
    private SkirmishMapCatalog(
        IReadOnlyList<SkirmishMapInfo> maps,
        IReadOnlyDictionary<string, SkirmishMap> loadedMaps)
    {
        Maps = maps;
        _loadedMaps = loadedMaps;
    }

    private readonly IReadOnlyDictionary<string, SkirmishMap> _loadedMaps;

    public IReadOnlyList<SkirmishMapInfo> Maps { get; }

    public static SkirmishMapCatalog Load(string catalogPath, RulesDatabase rules)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(catalogPath);
        ArgumentNullException.ThrowIfNull(rules);
        if (!File.Exists(catalogPath))
        {
            throw new FileNotFoundException($"Map catalog not found: {catalogPath}", catalogPath);
        }

        var fullCatalogPath = Path.GetFullPath(catalogPath);
        var baseDirectory = Path.GetDirectoryName(fullCatalogPath)
            ?? throw new InvalidDataException($"{catalogPath}: $.maps: missing directory");
        var source = fullCatalogPath;

        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(File.ReadAllText(fullCatalogPath));
        }
        catch (JsonException ex)
        {
            throw new InvalidDataException($"{source}: invalid JSON: {ex.Message}", ex);
        }

        using (document)
        {
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
            {
                throw Fail(source, "$", "root must be an object");
            }

            var schemaVersion = RequireInt(root, "schema_version", source, "$");
            if (schemaVersion != 1)
            {
                throw Fail(
                    source,
                    "$.schema_version",
                    $"unsupported schema_version {schemaVersion}; expected 1");
            }

            if (!root.TryGetProperty("maps", out var mapsElement) ||
                mapsElement.ValueKind != JsonValueKind.Array)
            {
                throw Fail(source, "$.maps", "must be an array");
            }

            if (mapsElement.GetArrayLength() != 2)
            {
                throw Fail(
                    source,
                    "$.maps",
                    $"must contain exactly 2 entries, got {mapsElement.GetArrayLength()}");
            }

            var maps = new List<SkirmishMapInfo>(2);
            var loadedMaps = new Dictionary<string, SkirmishMap>(StringComparer.Ordinal);
            var seenIds = new HashSet<string>(StringComparer.Ordinal);
            var index = 0;
            foreach (var item in mapsElement.EnumerateArray())
            {
                var path = $"$.maps[{index}]";
                if (item.ValueKind != JsonValueKind.Object)
                {
                    throw Fail(source, path, "must be an object");
                }

                var mapId = RequireNonEmptyString(item, "map_id", source, path);
                var displayName = RequireNonEmptyString(item, "display_name", source, path);
                var file = RequireNonEmptyString(item, "file", source, path);
                var width = RequirePositiveInt(item, "width", source, path);
                var height = RequirePositiveInt(item, "height", source, path);

                if (!seenIds.Add(mapId))
                {
                    throw Fail(source, $"{path}.map_id", $"duplicate map_id '{mapId}'");
                }

                if (Path.IsPathRooted(file) ||
                    file.Contains('/') ||
                    file.Contains('\\') ||
                    file is "." or "..")
                {
                    throw Fail(source, $"{path}.file", $"must be a file name in data/maps, got '{file}'");
                }

                var mapPath = Path.Combine(baseDirectory, file);
                if (!File.Exists(mapPath))
                {
                    throw Fail(source, $"{path}.file", $"map file not found: '{file}'");
                }

                var map = SkirmishMap.Load(mapPath, rules);
                if (!string.Equals(map.MapId, mapId, StringComparison.Ordinal))
                {
                    throw Fail(
                        source,
                        $"{path}.map_id",
                        $"catalog map_id '{mapId}' does not match map file map_id '{map.MapId}'");
                }

                if (map.Width != width || map.Height != height)
                {
                    throw Fail(
                        source,
                        $"{path}.width",
                        $"catalog size {width}x{height} does not match map file {map.Width}x{map.Height}");
                }

                maps.Add(new SkirmishMapInfo(mapId, displayName, file, mapPath, width, height));
                loadedMaps[mapId] = map;
                index++;
            }

            return new SkirmishMapCatalog(maps, loadedMaps);
        }
    }

    public SkirmishMap GetMap(string mapId)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(mapId);
        if (!_loadedMaps.TryGetValue(mapId, out var map))
        {
            throw new KeyNotFoundException($"Unknown skirmish map '{mapId}'.");
        }

        return map;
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

    private static InvalidDataException Fail(string source, string path, string message)
    {
        return new InvalidDataException(
            string.Create(CultureInfo.InvariantCulture, $"{source}: {path}: {message}"));
    }
}
