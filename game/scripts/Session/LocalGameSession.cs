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

    private LocalGameSession(Simulation simulation, RulesDatabase? rules = null)
    {
        _simulation = simulation;
        _rules = rules;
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

    public int TickCount => _simulation.TickCount;
    public Simulation Simulation => _simulation;
    public RulesDatabase Rules => _rules ?? throw new InvalidOperationException("This session has no rules database.");

    public CommandResult SendCommand(Command command) => _simulation.ApplyCommand(command);

    public void AdvanceTick() => _simulation.AdvanceOneTick();

    public SimulationSnapshot GetSnapshot() => _simulation.GetSnapshot();

    public IReadOnlyList<SimulationEvent> DrainEvents() => _simulation.DrainEvents();

    public string ComputeStateHash() => _simulation.ComputeStateHash();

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
