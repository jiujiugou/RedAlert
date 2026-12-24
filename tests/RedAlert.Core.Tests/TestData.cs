using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

internal static class TestData
{
    private static readonly Lazy<string> LazyRepoRoot = new(FindRepoRoot);
    private static readonly Lazy<RulesDatabase> LazyRules = new(() => RulesDatabase.Load(RulesPath));
    private static readonly Lazy<SliceMap> LazyMap = new(() => SliceMap.Load(MapPath));
    private static readonly Lazy<RulesDatabase> LazyM3Rules =
        new(() => RulesDatabase.Load(M3RulesPath));
    private static readonly Lazy<SkirmishMapCatalog> LazyM3Catalog =
        new(() => SkirmishMapCatalog.Load(M3MapsPath, M3Rules));
    private static readonly Lazy<SkirmishAiProfile> LazyM3AiProfile =
        new(() => SkirmishAiProfile.Load(M3AiProfilePath, M3Rules));

    public static string RepoRoot => LazyRepoRoot.Value;
    public static string RulesPath => Path.Combine(RepoRoot, "data", "rules", "rules.json");
    public static string MapPath => Path.Combine(RepoRoot, "data", "maps", "slice_64x64.json");
    public static string RulesJson => File.ReadAllText(RulesPath);
    public static string MapJson => File.ReadAllText(MapPath);
    public static RulesDatabase Rules => LazyRules.Value;
    public static SliceMap Map => LazyMap.Value;

    public static string M3RulesPath => Path.Combine(RepoRoot, "data", "rules", "m3_rules.json");
    public static string M3MapsPath => Path.Combine(RepoRoot, "data", "maps", "m3_maps.json");
    public static string M3AiProfilePath => Path.Combine(RepoRoot, "data", "ai", "skirmish_normal.json");
    public static string M3RulesJson => File.ReadAllText(M3RulesPath);
    public static string M3AiProfileJson => File.ReadAllText(M3AiProfilePath);
    public static RulesDatabase M3Rules => LazyM3Rules.Value;
    public static SkirmishMapCatalog M3Catalog => LazyM3Catalog.Value;
    public static SkirmishAiProfile M3AiProfile => LazyM3AiProfile.Value;
    public static SkirmishMap TwinBasins => M3Catalog.GetMap("m3_twin_basins");
    public static SkirmishMap IronCrossing => M3Catalog.GetMap("m3_iron_crossing");

    public static string M3MapJson(string mapId)
    {
        return File.ReadAllText(Path.Combine(RepoRoot, "data", "maps", $"{mapId}.json"));
    }

    public static Simulation NewSkirmish(
        string mapId = "m3_twin_basins",
        SkirmishAiProfile? aiProfile = null,
        int? startingCredits = null)
    {
        return Simulation.CreateSkirmishScenario(
            M3Rules,
            M3Catalog.GetMap(mapId),
            aiProfile,
            startingCredits);
    }


    public static Simulation NewSlice(int? credits = null)
    {
        return Simulation.CreateSliceScenario(Rules, Map, credits);
    }

    public static Simulation NewSliceFromMapJson(string mapJson, int? credits = null)
    {
        var map = SliceMap.Parse(mapJson, "test_slice.json");
        return Simulation.CreateSliceScenario(Rules, map, credits);
    }

    public static CommandResult Start(
        Simulation simulation,
        string itemTypeId,
        GridPos? origin = null,
        int ownerId = 0)
    {
        return simulation.ApplyCommand(new StartProductionCommand(ownerId, itemTypeId, origin));
    }

    public static void Advance(Simulation simulation, int ticks)
    {
        for (var i = 0; i < ticks; i++)
        {
            simulation.AdvanceOneTick();
        }
    }

    public static void AdvanceUntil(
        Simulation simulation,
        Func<bool> predicate,
        int maxTicks = 2000,
        string? message = null)
    {
        for (var i = 0; i < maxTicks; i++)
        {
            if (predicate()) return;
            simulation.AdvanceOneTick();
        }

        Assert.True(predicate(), message ?? $"Condition not met within {maxTicks} ticks.");
    }

    public static void StartAndCompleteBuilding(
        Simulation simulation,
        string typeId,
        GridPos origin,
        int ownerId = 0)
    {
        var beforeIds = simulation.GetSnapshot().Buildings.Select(b => b.Id).ToHashSet();
        var result = StartProductionCommand(simulation, typeId, origin, ownerId);
        Assert.True(result.Accepted, $"StartProduction({typeId}) rejected: {result.Reason}");
        AdvanceUntil(
            simulation,
            () => simulation.GetSnapshot().Buildings.Any(b =>
                b.OwnerId == ownerId &&
                b.TypeId == typeId &&
                b.Origin == origin &&
                !beforeIds.Contains(b.Id)),
            message: $"Building {typeId} did not complete.");
    }

    public static CommandResult StartProductionCommand(
        Simulation simulation,
        string typeId,
        GridPos origin,
        int ownerId = 0)
    {
        return simulation.ApplyCommand(new StartProductionCommand(ownerId, typeId, origin));
    }

    public static BuildingSnapshot Building(Simulation simulation, string typeId, int ownerId = 0)
    {
        return simulation.GetSnapshot().Buildings.Single(b => b.TypeId == typeId && b.OwnerId == ownerId);
    }

    public static UnitSnapshot Unit(Simulation simulation, int unitId)
    {
        return simulation.GetSnapshot().Units.Single(u => u.Id == unitId);
    }

    public static void AssertSnapshotsEqual(SimulationSnapshot expected, SimulationSnapshot actual)
    {
        Assert.Equal(expected.Tick, actual.Tick);
        Assert.Equal(expected.MapWidth, actual.MapWidth);
        Assert.Equal(expected.MapHeight, actual.MapHeight);
        Assert.Equal(expected.BlockedCells, actual.BlockedCells);
        Assert.Equal(expected.OreCells, actual.OreCells);
        Assert.Equal(expected.Units, actual.Units);
        Assert.Equal(expected.Buildings, actual.Buildings);
        Assert.Equal(expected.ProductionQueues, actual.ProductionQueues);
        Assert.Equal(expected.Resources, actual.Resources);
    }

    private static string FindRepoRoot()
    {
        var directory = new DirectoryInfo(AppContext.BaseDirectory);
        while (directory is not null)
        {
            if (File.Exists(Path.Combine(directory.FullName, "data", "rules", "rules.json")))
            {
                return directory.FullName;
            }

            directory = directory.Parent;
        }

        throw new DirectoryNotFoundException("Could not locate repository root containing data/rules/rules.json.");
    }
}
