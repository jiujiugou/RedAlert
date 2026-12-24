namespace RedAlert.Protocol;

public readonly record struct GridPos(int X, int Y);
public readonly record struct Footprint(int Width, int Height);

public abstract record Command;
public sealed record MoveUnitCommand(int UnitId, GridPos Target) : Command;
public sealed record PlaceBuildingCommand(int OwnerId, string BuildingTypeId, GridPos Origin) : Command;

public sealed record CommandResult(bool Accepted, string Reason = "");
