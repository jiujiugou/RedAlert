using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

internal static class TestData
{
    private static readonly Lazy<string> LazyRepoRoot = new(FindRepoRoot);
    private static readonly Lazy<RulesDatabase> LazyRules = new(() => RulesDatabase.Load(RulesPath));
    private static readonly Lazy<SliceMap> LazyMap = new(() => SliceMap.Load(MapPath));

    public static string RepoRoot => LazyRepoRoot.Value;
    public static string RulesPath => Path.Combine(RepoRoot, "data", "rules", "rules.json");
    public static string MapPath => Path.Combine(RepoRoot, "data", "maps", "slice_64x64.json");
    public static string RulesJson => File.ReadAllText(RulesPath);
    public static string MapJson => File.ReadAllText(MapPath);
    public static RulesDatabase Rules => LazyRules.Value;
    public static SliceMap Map => LazyMap.Value;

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
