using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed partial class Simulation : IGameSession
{
    private const int GrayboxBlockedCellCount = 12;
    private const int GrayboxUnitCount = 8;
    private const int PlayerOwnerId = 0;
    private const int OwnerCount = 2;

    private readonly MapGrid _map;
    private readonly List<UnitState> _units;
    private readonly List<BuildingState> _buildings;
    private readonly List<Command> _pendingCommands = new();
    private readonly RulesDatabase? _rules;
    private readonly bool _isSlice;
    private readonly bool _isSkirmish;
    private readonly int[] _oreRemaining;
    private readonly List<ProductionOrder> _production = new();
    private readonly List<SimulationEvent> _events = new();
    private readonly List<SimulationEvent>[] _viewerEvents =
    {
        new(),
        new(),
    };
    private readonly int[] _ownerCredits = new int[OwnerCount];
    private readonly string[] _outcomes = { "ongoing", "ongoing" };
    private readonly VisibilitySystem _visibility;
    private readonly SkirmishAi? _ai;
    private int _tick;
    private int _nextEntityId;
    private bool _victory;
    private bool _skirmishEnded;

    private Simulation(
        MapGrid map,
        List<UnitState> units,
        List<BuildingState> buildings,
        int nextEntityId,
        RulesDatabase? rules,
        bool isSlice,
        bool isSkirmish,
        int[] oreRemaining,
        int owner0Credits,
        int owner1Credits,
        SkirmishAi? ai = null)
    {
        _map = map;
        _units = units;
        _buildings = buildings;
        _nextEntityId = nextEntityId;
        _rules = rules;
        _isSlice = isSlice;
        _isSkirmish = isSkirmish;
        _oreRemaining = oreRemaining;
        _ownerCredits[0] = owner0Credits;
        _ownerCredits[1] = owner1Credits;
        _visibility = new VisibilitySystem(map.Width, map.Height);
        _ai = ai;
    }

    public int TickCount => _tick;
    public int NextEntityId => _nextEntityId;
    public MapGrid Map => _map;
    public int Credits => CreditsFor(PlayerOwnerId);
    public bool HasVictory => _victory;
    public int ViewerOwnerId => PlayerOwnerId;
    public SkirmishAiProfile? AiProfile => _ai?.Profile;

    public static Simulation CreateGrayboxScenario(uint seed, int unitCount = GrayboxUnitCount)
    {
        if (unitCount < 1) throw new ArgumentOutOfRangeException(nameof(unitCount));

        var map = new MapGrid(GrayboxConstants.MapWidth, GrayboxConstants.MapHeight);
        var random = new DeterministicRandom(seed);

        for (var i = 0; i < GrayboxBlockedCellCount; i++)
        {
            var x = 38 + i * 2;
            var y = 40 + (int)(random.NextUint() % 16u);
            map.SetCellFlags(new GridPos(x, y), CellFlags.Blocked);
        }

        var buildings = new List<BuildingState>();
        var yardFootprint = new Footprint(
            GrayboxConstants.ConstructionYardFootprint,
            GrayboxConstants.ConstructionYardFootprint);
        var yardOrigin = new GridPos(8, 8);
        if (!map.CanPlaceFootprint(yardOrigin, yardFootprint, out _))
        {
            throw new InvalidOperationException("Invalid graybox scenario.");
        }

        const int yardId = 1;
        buildings.Add(new BuildingState
        {
            Id = yardId,
            OwnerId = PlayerOwnerId,
            TypeId = GrayboxConstants.ConstructionYardTypeId,
            Origin = yardOrigin,
            Footprint = yardFootprint,
            Hp = GrayboxConstants.ConstructionYardMaxHp,
            MaxHp = GrayboxConstants.ConstructionYardMaxHp,
        });
        map.SetOccupancy(yardOrigin, yardFootprint, yardId);

        var defaultStarts = new[]
        {
            new GridPos(12, 12),
            new GridPos(18, 12),
            new GridPos(24, 12),
            new GridPos(30, 12),
            new GridPos(12, 16),
            new GridPos(18, 16),
            new GridPos(24, 16),
            new GridPos(30, 16),
        };

        var units = new List<UnitState>(unitCount);
        var nextEntityId = yardId + 1;
        for (var i = 0; i < unitCount; i++)
        {
            var start = i < defaultStarts.Length
                ? defaultStarts[i]
                : new GridPos(12 + ((i - 8) % 8) * 6, 20 + ((i - 8) / 8) * 4);
            units.Add(new UnitState
            {
                Id = nextEntityId++,
                OwnerId = PlayerOwnerId,
                Cell = start,
                PrevCell = start,
                Hp = GrayboxConstants.UnitMaxHp,
                MaxHp = GrayboxConstants.UnitMaxHp,
                Moving = false,
                Target = start,
            });
        }

        return new Simulation(
            map,
            units,
            buildings,
            nextEntityId,
            rules: null,
            isSlice: false,
            isSkirmish: false,
            oreRemaining: Array.Empty<int>(),
            owner0Credits: 0,
            owner1Credits: 0);
    }

    public static Simulation CreateSliceScenario(
        RulesDatabase rules,
        SliceMap map,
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

        var simulation = new Simulation(
            grid,
            new List<UnitState>(),
            new List<BuildingState>(),
            nextEntityId: 1,
            rules,
            isSlice: true,
            isSkirmish: false,
            oreRemaining,
            owner0Credits: startingCredits ?? rules.StartingCredits,
            owner1Credits: 0);
        simulation.PopulateSlice(map);
        simulation.RecalculateVisibility();
        return simulation;
    }

    private void PopulateSlice(SliceMap map)
    {
        foreach (var spawn in map.InitialBuildings)
        {
            if (!_rules!.Buildings.TryGetValue(spawn.TypeId, out var spec))
            {
                throw new InvalidOperationException($"Unknown initial building type '{spawn.TypeId}'.");
            }

            if (!_map.CanPlaceFootprint(spawn.Cell, spec.Footprint, out _))
            {
                throw new InvalidOperationException(
                    $"Cannot place initial building '{spawn.TypeId}' at ({spawn.Cell.X},{spawn.Cell.Y}).");
            }

            var entityId = _nextEntityId++;
            _buildings.Add(new BuildingState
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
            _map.SetOccupancy(spawn.Cell, spec.Footprint, entityId);
        }

        var unitCells = new HashSet<GridPos>();
        foreach (var spawn in map.InitialUnits)
        {
            if (!_rules!.Units.TryGetValue(spawn.TypeId, out var spec))
            {
                throw new InvalidOperationException($"Unknown initial unit type '{spawn.TypeId}'.");
            }

            if (!_map.IsWalkable(spawn.Cell) ||
                _map.Get(spawn.Cell).OccupantId != 0 ||
                !unitCells.Add(spawn.Cell))
            {
                throw new InvalidOperationException(
                    $"Cannot place initial unit '{spawn.TypeId}' at ({spawn.Cell.X},{spawn.Cell.Y}).");
            }

            var entityId = _nextEntityId++;
            _units.Add(new UnitState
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

        foreach (var target in map.EnemyTargets)
        {
            if (!_rules!.Buildings.TryGetValue(target.TypeId, out var spec))
            {
                throw new InvalidOperationException($"Unknown enemy target type '{target.TypeId}'.");
            }

            if (!_map.CanPlaceFootprint(target.Cell, spec.Footprint, out _))
            {
                throw new InvalidOperationException(
                    $"Cannot place enemy target '{target.TypeId}' at ({target.Cell.X},{target.Cell.Y}).");
            }

            foreach (var unit in _units)
            {
                if (IsCellInFootprint(unit.Cell, target.Cell, spec.Footprint))
                {
                    throw new InvalidOperationException(
                        $"Enemy target '{target.TypeId}' overlaps unit {unit.Id}.");
                }
            }

            var entityId = _nextEntityId++;
            _buildings.Add(new BuildingState
            {
                Id = entityId,
                OwnerId = target.OwnerId,
                TypeId = spec.Id,
                Origin = target.Cell,
                Footprint = spec.Footprint,
                Hp = spec.Strength,
                MaxHp = spec.Strength,
                Armor = spec.Armor,
                WeaponId = spec.WeaponId,
                IsVictoryTarget = true,
            });
            _map.SetOccupancy(target.Cell, spec.Footprint, entityId);
        }
    }

    private static bool IsCellInFootprint(GridPos cell, GridPos origin, Footprint footprint)
    {
        return cell.X >= origin.X &&
               cell.X < origin.X + footprint.Width &&
               cell.Y >= origin.Y &&
               cell.Y < origin.Y + footprint.Height;
    }

    private static int DistanceToFootprint(GridPos cell, BuildingState building)
    {
        var best = int.MaxValue;
        for (var dy = 0; dy < building.Footprint.Height; dy++)
        {
            for (var dx = 0; dx < building.Footprint.Width; dx++)
            {
                var footprintCell = new GridPos(building.Origin.X + dx, building.Origin.Y + dy);
                var distance = Math.Abs(cell.X - footprintCell.X) + Math.Abs(cell.Y - footprintCell.Y);
                if (distance < best) best = distance;
            }
        }

        return best;
    }

    public CommandResult ApplyCommand(Command command)
    {
        ArgumentNullException.ThrowIfNull(command);
        if (_isSkirmish && _skirmishEnded)
        {
            return new CommandResult(false, "match_over");
        }

        switch (command)
        {
            case MoveUnitCommand move:
            {
                var result = ValidateMove(move);
                if (!result.Accepted) return result;
                _pendingCommands.Add(move);
                return new CommandResult(true);
            }
            case PlaceBuildingCommand place:
            {
                if (_isSlice || _isSkirmish) return new CommandResult(false, "unsupported_command");

                var footprint = GetBuildingFootprint(place.BuildingTypeId);
                if (!_map.CanPlaceFootprint(place.Origin, footprint, out _))
                {
                    return new CommandResult(false, "invalid_footprint");
                }

                _pendingCommands.Add(place);
                return new CommandResult(true);
            }
            case StartProductionCommand start:
            {
                var result = ValidateStartProduction(start);
                if (!result.Accepted) return result;
                _pendingCommands.Add(start);
                return new CommandResult(true);
            }
            case CancelProductionCommand cancel:
            {
                var result = ValidateCancelProduction(cancel);
                if (!result.Accepted) return result;
                _pendingCommands.Add(cancel);
                return new CommandResult(true);
            }
            case HarvestCommand harvest:
            {
                var result = ValidateHarvest(harvest);
                if (!result.Accepted) return result;
                _pendingCommands.Add(harvest);
                return new CommandResult(true);
            }
            case AttackCommand attack:
            {
                var result = ValidateAttack(attack);
                if (!result.Accepted) return result;
                _pendingCommands.Add(attack);
                return new CommandResult(true);
            }
            default:
                return new CommandResult(false, "unsupported_command");
        }
    }

    public void AdvanceOneTick()
    {
        if (_isSkirmish && _skirmishEnded) return;

        _tick++;

        if (_isSkirmish && _ai is not null && _tick % _ai.Profile.DecisionIntervalTicks == 0)
        {
            var commands = _ai.Decide(GetSnapshotFor(1), _tick);
            foreach (var command in commands)
            {
                ApplyCommand(command);
            }
        }

        if (_pendingCommands.Count > 0)
        {
            var commands = _pendingCommands.ToArray();
            _pendingCommands.Clear();
            foreach (var command in commands)
            {
                ExecuteCommand(command);
            }
        }

        if (_isSlice || _isSkirmish)
        {
            AdvanceProduction();
        }

        var orderedUnits = _units.OrderBy(u => u.Id).ToArray();
        foreach (var unit in orderedUnits)
        {
            AdvanceUnit(unit);
        }

        if (_isSlice || _isSkirmish)
        {
            foreach (var unit in orderedUnits)
            {
                AdvanceSettlement(unit);
            }
        }

        if (_rules is not null && (_isSlice || _isSkirmish))
        {
            AdvanceBuildingCombat();
        }

        if (_isSkirmish && !_skirmishEnded)
        {
            EvaluateSkirmishOutcome();
        }

        if (_rules is not null && (_isSlice || _isSkirmish))
        {
            RecalculateVisibility();
        }
    }

    private void AdvanceSettlement(UnitState unit)
    {
        if (unit.AttackTargetId != 0)
        {
            AdvanceAttack(unit);
            return;
        }

        if (unit.DockBuildingId != 0)
        {
            AdvanceDocking(unit);
            return;
        }

        if (unit.HarvestOreCell is not null)
        {
            AdvanceHarvester(unit);
        }
    }

    public SimulationSnapshot GetSnapshot()
    {
        var units = _units
            .OrderBy(u => u.Id)
            .Select(ToUnitSnapshot)
            .ToArray();

        var buildings = _buildings
            .OrderBy(b => b.Id)
            .Select(ToBuildingSnapshot)
            .ToArray();

        return new SimulationSnapshot(
            _tick,
            _map.Width,
            _map.Height,
            BuildBlockedCells(),
            BuildOreCells(),
            units,
            buildings,
            GetProductionSnapshot(null),
            ComputeResources(PlayerOwnerId),
            ViewerOwnerId,
            GetMatchOutcome(PlayerOwnerId),
            Visibility: null);
    }

    public SimulationSnapshot GetSnapshotFor(int ownerId)
    {
        if (ownerId is < 0 or >= OwnerCount)
        {
            throw new ArgumentOutOfRangeException(nameof(ownerId));
        }

        var units = _units
            .Where(u => u.OwnerId == ownerId || _visibility.IsVisible(ownerId, u.Cell))
            .OrderBy(u => u.Id)
            .Select(ToUnitSnapshot)
            .ToArray();

        var buildings = _buildings
            .Where(b => b.OwnerId == ownerId || _visibility.IsAnyFootprintVisible(ownerId, b))
            .OrderBy(b => b.Id)
            .Select(ToBuildingSnapshot)
            .ToArray();

        return new SimulationSnapshot(
            _tick,
            _map.Width,
            _map.Height,
            BuildBlockedCells(),
            BuildOreCells(),
            units,
            buildings,
            GetProductionSnapshot(ownerId),
            ComputeResources(ownerId),
            ownerId,
            GetMatchOutcome(ownerId),
            _visibility.GetSnapshot(ownerId));
    }

    private UnitSnapshot ToUnitSnapshot(UnitState unit)
    {
        return new UnitSnapshot(
            unit.Id,
            unit.OwnerId,
            unit.Cell,
            unit.PrevCell,
            unit.Hp,
            unit.MaxHp,
            unit.Moving,
            unit.OreLoad,
            unit.TypeId,
            unit.AttackTargetId);
    }

    private BuildingSnapshot ToBuildingSnapshot(BuildingState building)
    {
        return new BuildingSnapshot(
            building.Id,
            building.OwnerId,
            building.TypeId,
            building.Origin,
            building.Footprint,
            building.Hp,
            building.MaxHp,
            HasDockedHarvester(building));
    }

    private GridPos[] BuildBlockedCells()
    {
        var blockedCells = new List<GridPos>();
        for (var y = 0; y < _map.Height; y++)
        {
            for (var x = 0; x < _map.Width; x++)
            {
                var cell = _map.Cells[y * _map.Width + x];
                if ((cell.Flags & CellFlags.Walkable) == 0 || cell.OccupantId != 0)
                {
                    blockedCells.Add(new GridPos(x, y));
                }
            }
        }

        return blockedCells.ToArray();
    }

    private GridPos[] BuildOreCells()
    {
        var oreCells = new List<GridPos>();
        if (_oreRemaining.Length > 0)
        {
            for (var y = 0; y < _map.Height; y++)
            {
                for (var x = 0; x < _map.Width; x++)
                {
                    if (_oreRemaining[y * _map.Width + x] > 0)
                    {
                        oreCells.Add(new GridPos(x, y));
                    }
                }
            }
        }

        return oreCells.ToArray();
    }

    private bool HasDockedHarvester(BuildingState building)
    {
        foreach (var unit in _units)
        {
            if (unit.OwnerId != building.OwnerId || unit.OreCapacity <= 0) continue;
            if (unit.DockBuildingId == building.Id ||
                IsOrthogonallyAdjacentToFootprint(unit.Cell, building))
            {
                return true;
            }
        }

        return false;
    }

    public int CreditsFor(int ownerId)
    {
        return ownerId is >= 0 and < OwnerCount ? _ownerCredits[ownerId] : 0;
    }

    public ResourceSnapshot GetResources(int ownerId)
    {
        return ComputeResources(ownerId);
    }

    public string GetMatchOutcome(int ownerId)
    {
        if (_isSkirmish)
        {
            return ownerId is >= 0 and < OwnerCount ? _outcomes[ownerId] : "ongoing";
        }

        if (_victory && ownerId == PlayerOwnerId) return "victory";
        return "ongoing";
    }

    private void EvaluateSkirmishOutcome()
    {
        var alive = new bool[OwnerCount];
        for (var owner = 0; owner < OwnerCount; owner++)
        {
            foreach (var building in _buildings)
            {
                if (building.OwnerId == owner)
                {
                    alive[owner] = true;
                    break;
                }
            }

            if (alive[owner]) continue;
            foreach (var unit in _units)
            {
                if (unit.OwnerId == owner)
                {
                    alive[owner] = true;
                    break;
                }
            }
        }

        var aliveCount = 0;
        for (var owner = 0; owner < OwnerCount; owner++)
        {
            if (alive[owner]) aliveCount++;
        }

        if (aliveCount == OwnerCount) return;

        _skirmishEnded = true;
        if (aliveCount == 0)
        {
            for (var owner = 0; owner < OwnerCount; owner++)
            {
                _outcomes[owner] = "draw";
                Emit(new SimulationEvent(_tick, "Draw", 0, string.Empty, owner));
            }

            return;
        }

        for (var owner = 0; owner < OwnerCount; owner++)
        {
            if (alive[owner])
            {
                _outcomes[owner] = "victory";
                Emit(new SimulationEvent(_tick, "Victory", 0, string.Empty, owner));
            }
            else
            {
                _outcomes[owner] = "defeat";
                Emit(new SimulationEvent(_tick, "Defeat", 0, string.Empty, owner));
            }
        }
    }

    internal void Emit(SimulationEvent simulationEvent)
    {
        _events.Add(simulationEvent);
        for (var owner = 0; owner < OwnerCount; owner++)
        {
            if (simulationEvent.OwnerId < 0 || simulationEvent.OwnerId == owner)
            {
                _viewerEvents[owner].Add(simulationEvent);
            }
        }
    }

    internal void RecalculateVisibility()
    {
        if (_rules is not null)
        {
            _visibility.Recalculate(_map, _units, _buildings, _rules);
        }
    }

    public string ComputeStateHash()
    {
        return StateHasher.Compute(
            _map,
            _tick,
            _units,
            _buildings,
            _oreRemaining,
            _production,
            _ownerCredits[0],
            _victory,
            _ownerCredits,
            _outcomes,
            _visibility,
            _skirmishEnded);
    }

    public IReadOnlyList<SimulationEvent> DrainEvents()
    {
        var drained = _events.ToArray();
        _events.Clear();
        return drained;
    }

    public IReadOnlyList<SimulationEvent> DrainEventsFor(int ownerId)
    {
        if (ownerId is < 0 or >= OwnerCount)
        {
            return Array.Empty<SimulationEvent>();
        }

        var drained = _viewerEvents[ownerId].ToArray();
        _viewerEvents[ownerId].Clear();
        return drained;
    }

    CommandResult IGameSession.SendCommand(Command command) => ApplyCommand(command);

    void IGameSession.AdvanceTick() => AdvanceOneTick();

    SimulationSnapshot IGameSession.GetSnapshot() => GetSnapshot();

    IReadOnlyList<SimulationEvent> IGameSession.DrainEvents() => DrainEvents();

    private CommandResult ValidateMove(MoveUnitCommand command)
    {
        var unit = _units.Find(u => u.Id == command.UnitId);
        if (unit is null) return new CommandResult(false, "no_path");
        if (unit.OwnerId != command.OwnerId) return new CommandResult(false, "invalid_owner");
        if (!_map.InBounds(command.Target)) return new CommandResult(false, "no_path");

        var targetCell = _map.Get(command.Target);
        if (!_map.IsWalkable(command.Target) || targetCell.OccupantId != 0)
        {
            return new CommandResult(false, "no_path");
        }

        if (!AStarPathfinder.TryFindPath(_map, unit.Cell, command.Target, out _))
        {
            return new CommandResult(false, "no_path");
        }

        return new CommandResult(true);
    }

    private void ExecuteCommand(Command command)
    {
        switch (command)
        {
            case MoveUnitCommand move:
                ExecuteMove(move);
                break;
            case PlaceBuildingCommand place:
                ExecutePlace(place);
                break;
            case StartProductionCommand start:
                ExecuteStartProduction(start);
                break;
            case CancelProductionCommand cancel:
                ExecuteCancelProduction(cancel);
                break;
            case HarvestCommand harvest:
                ExecuteHarvest(harvest);
                break;
            case AttackCommand attack:
                ExecuteAttack(attack);
                break;
        }
    }

    private void ExecuteMove(MoveUnitCommand command)
    {
        if (!ValidateMove(command).Accepted) return;
        var unit = _units.Find(u => u.Id == command.UnitId)!;
        if (!_map.InBounds(command.Target)) return;

        var targetCell = _map.Get(command.Target);
        if (!_map.IsWalkable(command.Target) || targetCell.OccupantId != 0) return;

        if (!AStarPathfinder.TryFindPath(_map, unit.Cell, command.Target, out var path)) return;

        if (_isSlice || _isSkirmish)
        {
            unit.AttackTargetId = 0;
            unit.AttackCooldown = 0;
            unit.HarvestOreCell = null;
            unit.DockBuildingId = 0;
        }

        unit.Target = command.Target;
        unit.Path = path;
        unit.PathIndex = 0;
        unit.PrevCell = unit.Cell;
        unit.Moving = path.Length > 1;
    }

    private void ExecutePlace(PlaceBuildingCommand command)
    {
        var footprint = GetBuildingFootprint(command.BuildingTypeId);
        if (!_map.CanPlaceFootprint(command.Origin, footprint, out _)) return;

        var entityId = _nextEntityId++;
        var isYard = IsConstructionYard(command.BuildingTypeId);
        var maxHp = isYard
            ? GrayboxConstants.ConstructionYardMaxHp
            : GrayboxConstants.BuildingMaxHp;

        _buildings.Add(new BuildingState
        {
            Id = entityId,
            OwnerId = command.OwnerId,
            TypeId = command.BuildingTypeId ?? string.Empty,
            Origin = command.Origin,
            Footprint = footprint,
            Hp = maxHp,
            MaxHp = maxHp,
        });
        _map.SetOccupancy(command.Origin, footprint, entityId);
    }

    private static void AdvanceUnit(UnitState unit)
    {
        if (!unit.Moving || unit.PathIndex + 1 >= unit.Path.Length)
        {
            unit.Moving = false;
            return;
        }

        unit.PrevCell = unit.Cell;
        unit.PathIndex++;
        unit.Cell = unit.Path[unit.PathIndex];
        if (unit.PathIndex >= unit.Path.Length - 1)
        {
            unit.Moving = false;
        }
    }

    private static Footprint GetBuildingFootprint(string? buildingTypeId)
    {
        var size = IsConstructionYard(buildingTypeId)
            ? GrayboxConstants.ConstructionYardFootprint
            : GrayboxConstants.BuildingFootprint;
        return new Footprint(size, size);
    }

    private static bool IsConstructionYard(string? buildingTypeId)
    {
        return string.Equals(
            buildingTypeId,
            GrayboxConstants.ConstructionYardTypeId,
            StringComparison.Ordinal);
    }
}
