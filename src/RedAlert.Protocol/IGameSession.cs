namespace RedAlert.Protocol;

public interface IGameSession
{
    CommandResult SendCommand(Command command);
    void AdvanceTick();
    SimulationSnapshot GetSnapshot();
    IReadOnlyList<SimulationEvent> DrainEvents();
}
