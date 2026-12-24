using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed class BuildingState
{
    public int Id { get; init; }
    public int OwnerId { get; init; }
    public string TypeId { get; init; } = string.Empty;
    public GridPos Origin { get; init; }
    public Footprint Footprint { get; init; }
    public int Hp { get; set; }
    public int MaxHp { get; init; }
    public string Armor { get; init; } = "none";
    public string WeaponId { get; init; } = string.Empty;
    public int AttackCooldown { get; set; }
    public bool IsVictoryTarget { get; init; }
}
