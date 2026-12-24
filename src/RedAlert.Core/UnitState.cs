using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed class UnitState
{
    public int Id { get; init; }
    public int OwnerId { get; init; }
    public GridPos Cell { get; set; }
    public GridPos PrevCell { get; set; }
    public int Hp { get; set; }
    public int MaxHp { get; init; }
    public bool Moving { get; set; }
    public GridPos Target { get; set; }
    public GridPos[] Path { get; set; } = Array.Empty<GridPos>();
    public int PathIndex { get; set; }
}
