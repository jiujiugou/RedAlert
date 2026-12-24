using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public sealed class LocalGameSession : IGameSession
{
    private readonly Simulation _simulation;

    private LocalGameSession(Simulation simulation)
    {
        _simulation = simulation;
    }

    public static LocalGameSession CreateGraybox(uint seed, int unitCount)
    {
        return new LocalGameSession(Simulation.CreateGrayboxScenario(seed, unitCount));
    }

    public int TickCount => _simulation.TickCount;
    public Simulation Simulation => _simulation;

    public CommandResult SendCommand(Command command) => _simulation.ApplyCommand(command);

    public void AdvanceTick() => _simulation.AdvanceOneTick();

    public SimulationSnapshot GetSnapshot() => _simulation.GetSnapshot();

    public string ComputeStateHash() => _simulation.ComputeStateHash();
}
