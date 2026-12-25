using RedAlert.Core;

namespace RedAlert.Core.Data;

/// <summary>
/// Single entry point for loading authoritative JSON configuration from a DataRoot.
/// All paths are validated against the data root; no upward directory crawling occurs here.
/// </summary>
public static class DataConfig
{
    public const string SliceRulesFile = "rules/rules.json";
    public const string M3RulesFile = "rules/m3_rules.json";
    public const string SliceMapFile = "maps/slice_64x64.json";
    public const string M3MapsFile = "maps/m3_maps.json";
    public const string SkirmishAiFile = "ai/skirmish_normal.json";

    public static RulesDatabase LoadSliceRules(DataRoot root) =>
        LoadRules(root, SliceRulesFile);

    public static RulesDatabase LoadM3Rules(DataRoot root) =>
        LoadRules(root, M3RulesFile);

    public static RulesDatabase LoadRules(DataRoot root, string dataRelativePath)
    {
        var path = RequireFile(root, dataRelativePath);
        return RulesDatabase.Load(path);
    }

    public static SliceMap LoadSliceMap(DataRoot root) =>
        SliceMap.Load(RequireFile(root, SliceMapFile));

    public static SkirmishMapCatalog LoadM3MapCatalog(DataRoot root, RulesDatabase rules) =>
        SkirmishMapCatalog.Load(RequireFile(root, M3MapsFile), rules);

    public static SkirmishAiProfile LoadSkirmishAi(DataRoot root, RulesDatabase rules) =>
        SkirmishAiProfile.Load(RequireFile(root, SkirmishAiFile), rules);

    private static string RequireFile(DataRoot root, string dataRelativePath)
    {
        var full = root.ResolveDataPath(dataRelativePath);
        if (!File.Exists(full))
        {
            throw new DataRootException($"Required data file is missing: {full}");
        }

        return full;
    }
}
