namespace RedAlert.Core.Data;

/// <summary>
/// Resolves the single authoritative data root (the data/ directory itself).
/// Accepts either the data/ directory or the repository root containing it.
/// Explicit argument takes precedence over the environment variable, which takes
/// precedence over walking up from AppContext.BaseDirectory.
/// </summary>
public sealed class DataRoot
{
    public const string EnvironmentVariable = "REDALERT_DATA_ROOT";

    private DataRoot(string root)
    {
        Root = Path.GetFullPath(root);
        RulesDirectory = Path.Combine(Root, "rules");
        MapsDirectory = Path.Combine(Root, "maps");
        AiDirectory = Path.Combine(Root, "ai");
        AssetsDirectory = Path.Combine(Root, "assets");
        Ra2AssetsDirectory = Path.Combine(Root, "ra2_assets");
        Ra2MapsDirectory = Path.Combine(Root, "ra2_maps");
        AudioDirectory = Path.Combine(Root, "audio");
        TerrainTexturesDirectory = Path.Combine(Root, "terrain", "textures");
    }

    public string Root { get; }
    public string RulesDirectory { get; }
    public string MapsDirectory { get; }
    public string AiDirectory { get; }
    public string AssetsDirectory { get; }
    public string Ra2AssetsDirectory { get; }
    public string Ra2MapsDirectory { get; }
    public string AudioDirectory { get; }
    public string TerrainTexturesDirectory { get; }
    public string InventoryPath => Path.Combine(AssetsDirectory, "asset_inventory.json");

    public static DataRoot Resolve(string? explicitRoot = null)
    {
        if (!string.IsNullOrWhiteSpace(explicitRoot))
        {
            return FromDirectory(explicitRoot, $"explicit root '{explicitRoot}'");
        }

        var envRoot = Environment.GetEnvironmentVariable(EnvironmentVariable);
        if (!string.IsNullOrWhiteSpace(envRoot))
        {
            return FromDirectory(envRoot, $"{EnvironmentVariable}='{envRoot}'");
        }

        var attempted = new List<string>();
        var directory = new DirectoryInfo(AppContext.BaseDirectory);
        while (directory is not null)
        {
            attempted.Add(directory.FullName);
            var candidate = FindDataDirectory(directory.FullName);
            if (candidate is not null)
            {
                return new DataRoot(candidate);
            }

            directory = directory.Parent;
        }

        throw new DataRootException(
            "Could not locate a data directory containing assets/asset_inventory.json and rules/rules.json. " +
            $"Set {EnvironmentVariable} or pass an explicit root. Searched: {string.Join(", ", attempted)}");
    }

    public static DataRoot FromDirectory(string path, string? source = null)
    {
        var full = Path.GetFullPath(path);
        var candidate = FindDataDirectory(full)
            ?? throw new DataRootException(
                $"Not a valid data root ({source ?? "directory"}): {full}. " +
                "Expected assets/asset_inventory.json and rules/rules.json either here or under data/.");
        return new DataRoot(candidate);
    }

    /// <summary>
    /// Resolves a path recorded in data/ (e.g. "data/ra2_assets/...") against this root.
    /// Rejects rooted paths and paths escaping the data root.
    /// </summary>
    public string ResolveDataPath(string dataRelativePath)
    {
        if (Path.IsPathRooted(dataRelativePath))
        {
            throw new DataRootException($"Data path must be relative: {dataRelativePath}");
        }

        var normalized = dataRelativePath.Replace('\\', Path.DirectorySeparatorChar)
            .Replace('/', Path.DirectorySeparatorChar);
        var prefix = "data" + Path.DirectorySeparatorChar;
        if (normalized.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
        {
            normalized = normalized[prefix.Length..];
        }

        var full = Path.GetFullPath(Path.Combine(Root, normalized));
        var rootPrefix = Root.TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
        if (!full.StartsWith(rootPrefix, StringComparison.OrdinalIgnoreCase) &&
            !string.Equals(full, Root, StringComparison.OrdinalIgnoreCase))
        {
            throw new DataRootException($"Data path escapes the data root: {dataRelativePath}");
        }

        return full;
    }

    private static string? FindDataDirectory(string directory)
    {
        if (IsValid(directory))
        {
            return directory;
        }

        var nested = Path.Combine(directory, "data");
        return IsValid(nested) ? nested : null;
    }

    private static bool IsValid(string directory) =>
        File.Exists(Path.Combine(directory, "assets", "asset_inventory.json")) &&
        File.Exists(Path.Combine(directory, "rules", "rules.json"));
}

public sealed class DataRootException : Exception
{
    public DataRootException(string message) : base(message)
    {
    }
}
