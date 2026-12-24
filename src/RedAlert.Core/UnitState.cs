using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed class UnitState
{
    public int Id { get; init; }
    public int OwnerId { get; init; }
    public string TypeId { get; init; } = string.Empty;
    public GridPos Cell { get; set; }
    public GridPos PrevCell { get; set; }
    public int Hp { get; set; }
    public int MaxHp { get; init; }
    public bool Moving { get; set; }
    public GridPos Target { get; set; }
    public GridPos[] Path { get; set; } = Array.Empty<GridPos>();
    public int PathIndex { get; set; }

    public string Armor { get; init; } = "none";
    public string WeaponId { get; init; } = string.Empty;
    public int SpeedCellsPerTick { get; init; } = 1;

    public int OreCapacity { get; init; }
    public int OreLoad { get; set; }
    public GridPos? HarvestOreCell { get; set; }
    public int DockBuildingId { get; set; }
    public GridPos DockCell { get; set; }

    public int AttackTargetId { get; set; }
    public int AttackCooldown { get; set; }
}
