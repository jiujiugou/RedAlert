using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed class Simulation : IGameSession
{
    private const int GrayboxBlockedCellCount = 12;
    private const int GrayboxUnitCount = 8;
    private const int PlayerOwnerId = 0;

    private readonly MapGrid _map;
    private readonly List<UnitState> _units;
    private readonly List<BuildingState> _buildings;
    private readonly List<Command> _pendingCommands = new();
    private int _tick;
    private int _nextEntityId;

    private Simulation(
        MapGrid map,
        List<UnitState> units,
        List<BuildingState> buildings,
        int nextEntityId)
    {
        _map = map;
        _units = units;
        _buildings = buildings;
        _nextEntityId = nextEntityId;
    }

    public int TickCount => _tick;
    public int NextEntityId => _nextEntityId;
    public MapGrid Map => _map;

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

        return new Simulation(map, units, buildings, nextEntityId);
    }

    public CommandResult ApplyCommand(Command command)
    {
        ArgumentNullException.ThrowIfNull(command);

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
                var footprint = GetBuildingFootprint(place.BuildingTypeId);
                if (!_map.CanPlaceFootprint(place.Origin, footprint, out _))
                {
                    return new CommandResult(false, "invalid_footprint");
                }

                _pendingCommands.Add(place);
                return new CommandResult(true);
            }
            default:
                return new CommandResult(false, "unsupported_command");
        }
    }

    public void AdvanceOneTick()
    {
        _tick++;

        if (_pendingCommands.Count > 0)
        {
            var commands = _pendingCommands.ToArray();
            _pendingCommands.Clear();
            foreach (var command in commands)
            {
                ExecuteCommand(command);
            }
        }

        foreach (var unit in _units.OrderBy(u => u.Id))
        {
            AdvanceUnit(unit);
        }
    }

    public SimulationSnapshot GetSnapshot()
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

        var units = _units
            .OrderBy(u => u.Id)
            .Select(u => new UnitSnapshot(
                u.Id,
                u.OwnerId,
                u.Cell,
                u.PrevCell,
                u.Hp,
                u.MaxHp,
                u.Moving))
            .ToArray();

        var buildings = _buildings
            .OrderBy(b => b.Id)
            .Select(b => new BuildingSnapshot(
                b.Id,
                b.OwnerId,
                b.TypeId,
                b.Origin,
                b.Footprint,
                b.Hp,
                b.MaxHp))
            .ToArray();

        return new SimulationSnapshot(
            _tick,
            _map.Width,
            _map.Height,
            blockedCells.ToArray(),
            units,
            buildings);
    }

    public string ComputeStateHash()
    {
        return StateHasher.Compute(_map, _tick, _units, _buildings);
    }

    CommandResult IGameSession.SendCommand(Command command) => ApplyCommand(command);

    void IGameSession.AdvanceTick() => AdvanceOneTick();

    SimulationSnapshot IGameSession.GetSnapshot() => GetSnapshot();

    private CommandResult ValidateMove(MoveUnitCommand command)
    {
        var unit = _units.Find(u => u.Id == command.UnitId);
        if (unit is null) return new CommandResult(false, "no_path");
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
        }
    }

    private void ExecuteMove(MoveUnitCommand command)
    {
        var unit = _units.Find(u => u.Id == command.UnitId);
        if (unit is null) return;
        if (!_map.InBounds(command.Target)) return;

        var targetCell = _map.Get(command.Target);
        if (!_map.IsWalkable(command.Target) || targetCell.OccupantId != 0) return;

        if (!AStarPathfinder.TryFindPath(_map, unit.Cell, command.Target, out var path)) return;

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
