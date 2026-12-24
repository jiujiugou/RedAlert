namespace RedAlert.Protocol;

public interface IGameSession
{
    int ViewerOwnerId { get; }
    CommandResult SendCommand(Command command);
    void AdvanceTick();
    SimulationSnapshot GetSnapshot();
    IReadOnlyList<SimulationEvent> DrainEvents();
}
