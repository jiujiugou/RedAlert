using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed partial class Simulation
{
    private CommandResult ValidateHarvest(HarvestCommand command)
    {
        if (_rules is null) return new CommandResult(false, "unsupported_command");

        var unit = _units.Find(u => u.Id == command.UnitId);
        if (unit is null) return new CommandResult(false, "unknown_unit");
        if (unit.OwnerId != command.OwnerId) return new CommandResult(false, "invalid_owner");
        if (unit.OreCapacity <= 0) return new CommandResult(false, "not_harvester");
        if (!_map.InBounds(command.OreCell)) return new CommandResult(false, "invalid_ore_target");

        var mapCell = _map.Get(command.OreCell);
        if ((mapCell.Flags & CellFlags.Ore) == 0 ||
            mapCell.OccupantId != 0 ||
            GetOreAmount(command.OreCell) <= 0)
        {
            return new CommandResult(false, "invalid_ore_target");
        }

        if (unit.Cell != command.OreCell &&
            !AStarPathfinder.TryFindPath(_map, unit.Cell, command.OreCell, out _))
        {
            return new CommandResult(false, "no_path");
        }

        return new CommandResult(true);
    }

    private void ExecuteHarvest(HarvestCommand command)
    {
        if (!ValidateHarvest(command).Accepted) return;

        var unit = _units.Find(u => u.Id == command.UnitId)!;
        unit.AttackTargetId = 0;
        unit.AttackCooldown = 0;
        unit.DockBuildingId = 0;
        unit.HarvestOreCell = command.OreCell;

        if (unit.Cell == command.OreCell)
        {
            ClearUnitPath(unit);
            return;
        }

        if (!AStarPathfinder.TryFindPath(_map, unit.Cell, command.OreCell, out var path))
        {
            unit.HarvestOreCell = null;
            return;
        }

        SetUnitPath(unit, command.OreCell, path);
    }

    private void AdvanceHarvester(UnitState unit)
    {
        if (unit.HarvestOreCell is not { } oreCell)
        {
            ClearUnitPath(unit);
            return;
        }

        if (unit.Cell != oreCell)
        {
            if (!unit.Moving)
            {
                unit.HarvestOreCell = null;
            }

            return;
        }

        var remaining = GetOreAmount(oreCell);
        if (remaining <= 0)
        {
            unit.HarvestOreCell = null;
            if (unit.OreLoad > 0)
            {
                StartDocking(unit);
            }

            return;
        }

        var room = unit.OreCapacity - unit.OreLoad;
        if (room > 0)
        {
            var amount = Math.Min(Math.Min(_rules!.HarvestOrePerTick, room), remaining);
            _oreRemaining[oreCell.Y * _map.Width + oreCell.X] = remaining - amount;
            unit.OreLoad += amount;
            if (remaining - amount <= 0)
            {
                var flags = _map.Get(oreCell).Flags & ~CellFlags.Ore;
                _map.SetCellFlags(oreCell, flags);
            }
        }

        if (unit.OreLoad >= unit.OreCapacity || GetOreAmount(oreCell) <= 0)
        {
            StartDocking(unit);
        }
    }

    private void StartDocking(UnitState unit)
    {
        var refinery = FindNearestRefinery(unit.Cell, unit.OwnerId);
        if (refinery is null)
        {
            unit.DockBuildingId = 0;
            ClearUnitPath(unit);
            return;
        }

        unit.DockBuildingId = refinery.Id;
        if (IsOrthogonallyAdjacentToFootprint(unit.Cell, refinery))
        {
            unit.DockCell = unit.Cell;
            ClearUnitPath(unit);
            return;
        }

        GridPos? best = null;
        GridPos[]? bestPath = null;
        for (var y = 0; y < _map.Height; y++)
        {
            for (var x = 0; x < _map.Width; x++)
            {
                var cell = new GridPos(x, y);
                if (!IsOrthogonallyAdjacentToFootprint(cell, refinery)) continue;
                var mapCell = _map.Get(cell);
                if ((mapCell.Flags & CellFlags.Walkable) == 0 || mapCell.OccupantId != 0) continue;
                if (!AStarPathfinder.TryFindPath(_map, unit.Cell, cell, out var path)) continue;
                if (bestPath is not null && path.Length >= bestPath.Length) continue;
                best = cell;
                bestPath = path;
            }
        }

        if (best is null || bestPath is null)
        {
            unit.DockBuildingId = 0;
            ClearUnitPath(unit);
            return;
        }

        unit.DockCell = best.Value;
        SetUnitPath(unit, best.Value, bestPath);
    }

    private void AdvanceDocking(UnitState unit)
    {
        var refinery = _buildings.Find(b => b.Id == unit.DockBuildingId);
        if (refinery is null ||
            refinery.OwnerId != unit.OwnerId ||
            !IsRefinery(refinery.TypeId) ||
            !IsOrthogonallyAdjacentToFootprint(unit.Cell, refinery))
        {
            if (!unit.Moving)
            {
                unit.DockBuildingId = 0;
                if (unit.HarvestOreCell is { } ore &&
                    (_map.InBounds(ore) &&
                     (_map.Get(ore).Flags & CellFlags.Ore) != 0 &&
                     GetOreAmount(ore) > 0) &&
                    AStarPathfinder.TryFindPath(_map, unit.Cell, ore, out var back))
                {
                    SetUnitPath(unit, ore, back);
                }
                else
                {
                    unit.HarvestOreCell = null;
                }
            }

            return;
        }

        if (unit.OreLoad > 0)
        {
            var bonus = MaxOreBonusPercent(unit.OwnerId);
            var gross = unit.OreLoad * _rules!.CreditsPerOre;
            var gain = gross * (100 + bonus) / 100;
            AddCredits(unit.OwnerId, gain);
            unit.OreLoad = 0;
            Emit(new SimulationEvent(
                _tick,
                "harvester_unloaded",
                refinery.Id,
                unit.TypeId,
                unit.OwnerId));
        }

        unit.DockBuildingId = 0;
        ClearUnitPath(unit);

        if (unit.HarvestOreCell is { } resume &&
            _map.InBounds(resume) &&
            (_map.Get(resume).Flags & CellFlags.Ore) != 0 &&
            GetOreAmount(resume) > 0 &&
            AStarPathfinder.TryFindPath(_map, unit.Cell, resume, out var resumePath))
        {
            SetUnitPath(unit, resume, resumePath);
        }
        else
        {
            unit.HarvestOreCell = null;
        }
    }

    private bool IsRefinery(string typeId)
    {
        return _rules is not null &&
               _rules.Buildings.TryGetValue(typeId, out var spec) &&
               spec.Id == "a_ore_refinery";
    }

    private int MaxOreBonusPercent(int ownerId)
    {
        var best = 0;
        foreach (var building in _buildings)
        {
            if (building.OwnerId != ownerId) continue;
            if (!_rules!.Buildings.TryGetValue(building.TypeId, out var spec)) continue;
            if (spec.OreBonusPercent > best) best = spec.OreBonusPercent;
        }

        return best;
    }

    private void AddCredits(int ownerId, int delta)
    {
        if (ownerId is < 0 or >= OwnerCount) return;
        _ownerCredits[ownerId] += delta;
    }

    private BuildingState? FindNearestRefinery(GridPos from, int ownerId)
    {
        BuildingState? best = null;
        var bestDistance = int.MaxValue;
        foreach (var building in _buildings
                     .Where(b => b.OwnerId == ownerId && IsRefinery(b.TypeId))
                     .OrderBy(b => b.Id))
        {
            var distance = DistanceToFootprint(from, building);
            if (distance < bestDistance)
            {
                bestDistance = distance;
                best = building;
            }
        }

        return best;
    }

    private bool IsOrthogonallyAdjacentToFootprint(GridPos cell, BuildingState building)
    {
        for (var dy = 0; dy < building.Footprint.Height; dy++)
        {
            for (var dx = 0; dx < building.Footprint.Width; dx++)
            {
                var footprintCell = new GridPos(building.Origin.X + dx, building.Origin.Y + dy);
                var distance = Math.Abs(cell.X - footprintCell.X) + Math.Abs(cell.Y - footprintCell.Y);
                if (distance == 1) return true;
            }
        }

        return false;
    }

    public int GetOreAmount(GridPos cell)
    {
        if (_oreRemaining.Length == 0 || !_map.InBounds(cell)) return 0;
        return _oreRemaining[cell.Y * _map.Width + cell.X];
    }

    private ResourceSnapshot ComputeResources(int ownerId)
    {
        var produced = 0;
        var consumed = 0;
        if (_rules is not null)
        {
            foreach (var building in _buildings)
            {
                if (building.OwnerId != ownerId) continue;
                if (!_rules.Buildings.TryGetValue(building.TypeId, out var spec)) continue;
                produced += spec.PowerProduced;
                consumed += spec.PowerConsumed;
            }
        }

        return new ResourceSnapshot(CreditsFor(ownerId), produced, consumed, consumed > produced);
    }

    private static void ClearUnitPath(UnitState unit)
    {
        unit.Moving = false;
        unit.Path = Array.Empty<GridPos>();
        unit.PathIndex = 0;
        unit.Target = unit.Cell;
    }

    private static void SetUnitPath(UnitState unit, GridPos target, GridPos[] path)
    {
        unit.Target = target;
        unit.Path = path;
        unit.PathIndex = 0;
        unit.PrevCell = unit.Cell;
        unit.Moving = path.Length > 1;
    }
}
