using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed partial class Simulation
{
    public static Simulation CreateSkirmishScenario(
        RulesDatabase rules,
        SkirmishMap map,
        SkirmishAiProfile? aiProfile = null,
        int? startingCredits = null)
    {
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(map);
        if (startingCredits is < 0) throw new ArgumentOutOfRangeException(nameof(startingCredits));

        var grid = map.CreateGrid();
        var oreRemaining = new int[grid.Width * grid.Height];
        foreach (var ore in map.OreCells)
        {
            oreRemaining[ore.Cell.Y * grid.Width + ore.Cell.X] = ore.Amount;
        }

        var buildings = new List<BuildingState>();
        var units = new List<UnitState>();
        var unitCells = new HashSet<GridPos>();
        var nextEntityId = 1;

        foreach (var spawn in map.InitialBuildings)
        {
            if (!rules.Buildings.TryGetValue(spawn.TypeId, out var spec))
            {
                throw new InvalidOperationException($"Unknown initial building type '{spawn.TypeId}'.");
            }

            if (!grid.CanPlaceFootprint(spawn.Cell, spec.Footprint, out _))
            {
                throw new InvalidOperationException(
                    $"Cannot place initial building '{spawn.TypeId}' at ({spawn.Cell.X},{spawn.Cell.Y}).");
            }

            var entityId = nextEntityId++;
            buildings.Add(new BuildingState
            {
                Id = entityId,
                OwnerId = spawn.OwnerId,
                TypeId = spec.Id,
                Origin = spawn.Cell,
                Footprint = spec.Footprint,
                Hp = spec.Strength,
                MaxHp = spec.Strength,
                Armor = spec.Armor,
                WeaponId = spec.WeaponId,
            });
            grid.SetOccupancy(spawn.Cell, spec.Footprint, entityId);
        }

        foreach (var spawn in map.InitialUnits)
        {
            if (!rules.Units.TryGetValue(spawn.TypeId, out var spec))
            {
                throw new InvalidOperationException($"Unknown initial unit type '{spawn.TypeId}'.");
            }

            if (!grid.IsWalkable(spawn.Cell) ||
                grid.Get(spawn.Cell).OccupantId != 0 ||
                !unitCells.Add(spawn.Cell))
            {
                throw new InvalidOperationException(
                    $"Cannot place initial unit '{spawn.TypeId}' at ({spawn.Cell.X},{spawn.Cell.Y}).");
            }

            var entityId = nextEntityId++;
            units.Add(new UnitState
            {
                Id = entityId,
                OwnerId = spawn.OwnerId,
                TypeId = spec.Id,
                Cell = spawn.Cell,
                PrevCell = spawn.Cell,
                Hp = spec.Strength,
                MaxHp = spec.Strength,
                Moving = false,
                Target = spawn.Cell,
                Armor = spec.Armor,
                WeaponId = spec.WeaponId,
                SpeedCellsPerTick = spec.SpeedCellsPerTick,
                OreCapacity = spec.OreCapacity,
            });
        }

        var credits = startingCredits ?? rules.StartingCredits;
        var ai = aiProfile is null ? null : new SkirmishAi(aiProfile, rules, map, ownerId: 1);
        var simulation = new Simulation(
            grid,
            units,
            buildings,
            nextEntityId,
            rules,
            isSlice: false,
            isSkirmish: true,
            oreRemaining,
            owner0Credits: credits,
            owner1Credits: credits,
            ai);
        simulation.RecalculateVisibility();
        return simulation;
    }
}
