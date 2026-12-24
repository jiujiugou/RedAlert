namespace RedAlert.Protocol;

public readonly record struct UnitSnapshot(
    int Id, int OwnerId, GridPos Cell, GridPos PrevCell, int Hp, int MaxHp, bool Moving,
    int OreLoad = 0, string TypeId = "");

public readonly record struct BuildingSnapshot(
    int Id, int OwnerId, string TypeId, GridPos Origin, Footprint Footprint, int Hp, int MaxHp,
    bool DockedHarvester = false);

public readonly record struct ResourceSnapshot(
    int Credits, int PowerProduced, int PowerConsumed, bool LowPower);

public readonly record struct ProductionSnapshot(
    string QueueKey, string ItemTypeId, int ProgressTicks, int TotalTicks);

public sealed record SimulationEvent(
    int Tick, string Kind, int EntityId, string Detail);

public sealed record SimulationSnapshot(
    int Tick,
    int MapWidth,
    int MapHeight,
    GridPos[] BlockedCells,
    GridPos[] OreCells,
    UnitSnapshot[] Units,
    BuildingSnapshot[] Buildings,
    ProductionSnapshot[] ProductionQueues,
    ResourceSnapshot Resources);
