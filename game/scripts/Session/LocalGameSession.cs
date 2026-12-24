using System;
using System.Collections.Generic;
using System.IO;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public sealed class LocalGameSession : IGameSession
{
    private readonly Simulation _simulation;
    private readonly RulesDatabase? _rules;
    private readonly SkirmishAiProfile? _aiProfile;

    private LocalGameSession(
        Simulation simulation,
        RulesDatabase? rules = null,
        SkirmishAiProfile? aiProfile = null)
    {
        _simulation = simulation;
        _rules = rules;
        _aiProfile = aiProfile;
    }

    public static LocalGameSession CreateGraybox(uint seed, int unitCount)
    {
        return new LocalGameSession(Simulation.CreateGrayboxScenario(seed, unitCount));
    }

    public static LocalGameSession CreateSlice()
    {
        var repoRoot = FindRepoRoot();
        var rules = RulesDatabase.Load(Path.Combine(repoRoot, "data", "rules", "rules.json"));
        var map = SliceMap.Load(Path.Combine(repoRoot, "data", "maps", "slice_64x64.json"));
        return new LocalGameSession(Simulation.CreateSliceScenario(rules, map), rules);
    }

    public static LocalGameSession CreateSkirmish(string mapId, int? startingCredits = null)
    {
        var repoRoot = FindRepoRoot();
        var rules = RulesDatabase.Load(Path.Combine(repoRoot, "data", "rules", "m3_rules.json"));
        var catalog = SkirmishMapCatalog.Load(
            Path.Combine(repoRoot, "data", "maps", "m3_maps.json"),
            rules);
        var map = catalog.GetMap(mapId);
        var aiProfile = SkirmishAiProfile.Load(
            Path.Combine(repoRoot, "data", "ai", "skirmish_normal.json"),
            rules);
        var simulation = Simulation.CreateSkirmishScenario(
            rules,
            map,
            aiProfile,
            startingCredits);
        return new LocalGameSession(simulation, rules, aiProfile);
    }

    public static SkirmishMapCatalog LoadCatalog()
    {
        var repoRoot = FindRepoRoot();
        var rules = RulesDatabase.Load(Path.Combine(repoRoot, "data", "rules", "m3_rules.json"));
        return SkirmishMapCatalog.Load(
            Path.Combine(repoRoot, "data", "maps", "m3_maps.json"),
            rules);
    }

    public int ViewerOwnerId => 0;
    public int TickCount => _simulation.TickCount;
    public Simulation Simulation => _simulation;
    public RulesDatabase Rules => _rules ?? throw new InvalidOperationException("This session has no rules database.");
    public SkirmishAiProfile? AiProfile => _aiProfile;

    public CommandResult SendCommand(Command command)
    {
        if (OwnerIdOf(command) != ViewerOwnerId)
        {
            return new CommandResult(false, "invalid_owner");
        }

        return _simulation.ApplyCommand(command);
    }

    public void AdvanceTick() => _simulation.AdvanceOneTick();

    public SimulationSnapshot GetSnapshot() => _simulation.GetSnapshot();

    public SimulationSnapshot GetViewSnapshot() => _simulation.GetSnapshotFor(ViewerOwnerId);

    public string GetMatchOutcome() => _simulation.GetMatchOutcome(ViewerOwnerId);

    public IReadOnlyList<SimulationEvent> DrainEvents() => _simulation.DrainEvents();

    public IReadOnlyList<SimulationEvent> DrainViewEvents() => _simulation.DrainEventsFor(ViewerOwnerId);

    public string ComputeStateHash() => _simulation.ComputeStateHash();

    private static int OwnerIdOf(Command command) => command switch
    {
        MoveUnitCommand c => c.OwnerId,
        HarvestCommand c => c.OwnerId,
        AttackCommand c => c.OwnerId,
        StartProductionCommand c => c.OwnerId,
        CancelProductionCommand c => c.OwnerId,
        PlaceBuildingCommand c => c.OwnerId,
        _ => -1,
    };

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

        throw new DirectoryNotFoundException(
            "Could not locate repository root containing data/rules/rules.json.");
    }
}
