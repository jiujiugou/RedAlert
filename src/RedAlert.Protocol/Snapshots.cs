namespace RedAlert.Protocol;

public readonly record struct UnitSnapshot(
    int Id, int OwnerId, GridPos Cell, GridPos PrevCell, int Hp, int MaxHp, bool Moving);

public readonly record struct BuildingSnapshot(
    int Id, int OwnerId, string TypeId, GridPos Origin, Footprint Footprint, int Hp, int MaxHp);

public sealed record SimulationSnapshot(
    int Tick,
    int MapWidth,
    int MapHeight,
    GridPos[] BlockedCells,
    UnitSnapshot[] Units,
    BuildingSnapshot[] Buildings);
