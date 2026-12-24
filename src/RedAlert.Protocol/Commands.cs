namespace RedAlert.Protocol;

public readonly record struct GridPos(int X, int Y);
public readonly record struct Footprint(int Width, int Height);

public abstract record Command;
public sealed record MoveUnitCommand(int UnitId, GridPos Target, int OwnerId = 0) : Command;
public sealed record PlaceBuildingCommand(int OwnerId, string BuildingTypeId, GridPos Origin) : Command;
public sealed record StartProductionCommand(int OwnerId, string ItemTypeId, GridPos? Origin = null) : Command;
public sealed record CancelProductionCommand(int OwnerId, string QueueKey) : Command;
public sealed record HarvestCommand(int UnitId, GridPos OreCell, int OwnerId = 0) : Command;
public sealed record AttackCommand(int UnitId, int TargetEntityId, int OwnerId = 0) : Command;

public sealed record CommandResult(bool Accepted, string Reason = "");
