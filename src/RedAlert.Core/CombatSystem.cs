using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed partial class Simulation
{
    private CommandResult ValidateAttack(AttackCommand command)
    {
        if (_rules is null) return new CommandResult(false, "unsupported_command");

        var attacker = _units.Find(u => u.Id == command.UnitId);
        if (attacker is null) return new CommandResult(false, "unknown_unit");
        if (attacker.Hp <= 0) return new CommandResult(false, "unit_destroyed");
        if (!_rules.Units.TryGetValue(attacker.TypeId, out var unitSpec) ||
            string.IsNullOrEmpty(unitSpec.WeaponId) ||
            !_rules.Weapons.TryGetValue(unitSpec.WeaponId, out var weapon))
        {
            return new CommandResult(false, "no_weapon");
        }

        if (!TryFindTarget(command.TargetEntityId, out var targetUnit, out var targetBuilding))
        {
            return new CommandResult(false, "unknown_target");
        }

        var targetOwnerId = targetUnit?.OwnerId ?? targetBuilding!.OwnerId;
        if (targetOwnerId == attacker.OwnerId)
        {
            return new CommandResult(false, "friendly_target");
        }

        var distance = DistanceToEntity(attacker.Cell, targetUnit, targetBuilding);
        if (distance <= weapon.RangeCells)
        {
            return new CommandResult(true);
        }

        return FindAttackApproach(attacker, command.TargetEntityId, weapon.RangeCells, out _, out _)
            ? new CommandResult(true)
            : new CommandResult(false, "out_of_range");
    }

    private void ExecuteAttack(AttackCommand command)
    {
        if (!ValidateAttack(command).Accepted) return;

        var attacker = _units.Find(u => u.Id == command.UnitId)!;
        var spec = _rules!.Units[attacker.TypeId];
        var weapon = _rules.Weapons[spec.WeaponId];

        attacker.HarvestOreCell = null;
        attacker.DockBuildingId = 0;
        attacker.AttackTargetId = command.TargetEntityId;

        if (TryFindTarget(command.TargetEntityId, out var targetUnit, out var targetBuilding) &&
            DistanceToEntity(attacker.Cell, targetUnit, targetBuilding) <= weapon.RangeCells)
        {
            attacker.AttackCooldown = weapon.ReloadTicks;
            ClearUnitPath(attacker);
            return;
        }

        attacker.AttackCooldown = 0;
        if (FindAttackApproach(
                attacker,
                command.TargetEntityId,
                weapon.RangeCells,
                out var approach,
                out var path))
        {
            SetUnitPath(attacker, approach, path);
        }
        else
        {
            attacker.AttackTargetId = 0;
            ClearUnitPath(attacker);
        }
    }

    private void AdvanceAttack(UnitState unit)
    {
        if (unit.AttackTargetId == 0) return;

        if (!_rules!.Units.TryGetValue(unit.TypeId, out var unitSpec) ||
            string.IsNullOrEmpty(unitSpec.WeaponId) ||
            !_rules.Weapons.TryGetValue(unitSpec.WeaponId, out var weapon) ||
            !TryFindTarget(unit.AttackTargetId, out var targetUnit, out var targetBuilding))
        {
            unit.AttackTargetId = 0;
            unit.AttackCooldown = 0;
            ClearUnitPath(unit);
            return;
        }

        var distance = DistanceToEntity(unit.Cell, targetUnit, targetBuilding);
        if (distance > weapon.RangeCells)
        {
            unit.AttackCooldown = 0;
            if (!unit.Moving &&
                FindAttackApproach(unit, unit.AttackTargetId, weapon.RangeCells, out var approach, out var path))
            {
                SetUnitPath(unit, approach, path);
            }

            return;
        }

        if (unit.Moving)
        {
            unit.Moving = false;
            unit.Path = Array.Empty<GridPos>();
            unit.PathIndex = 0;
            unit.Target = unit.Cell;
        }

        if (unit.AttackCooldown <= 0)
        {
            unit.AttackCooldown = weapon.ReloadTicks;
            if (unit.AttackCooldown > 0) return;
        }

        unit.AttackCooldown--;
        if (unit.AttackCooldown > 0) return;

        FireAtTarget(unit, unit.AttackTargetId, weapon);
        unit.AttackCooldown = weapon.ReloadTicks;
    }

    private void FireAtTarget(UnitState attacker, int targetId, WeaponSpec weapon)
    {
        var targetUnit = _units.Find(u => u.Id == targetId);
        var targetBuilding = targetUnit is null ? _buildings.Find(b => b.Id == targetId) : null;
        if (targetUnit is null && targetBuilding is null)
        {
            attacker.AttackTargetId = 0;
            return;
        }

        var targetArmor = targetUnit?.Armor ?? targetBuilding!.Armor;
        var multiplier = weapon.ArmorMultiplier.TryGetValue(targetArmor, out var value) ? value : 1.0f;
        var damage = (int)Math.Round(weapon.Damage * (double)multiplier, MidpointRounding.AwayFromZero);

        if (targetUnit is not null)
        {
            targetUnit.Hp -= damage;
            if (targetUnit.Hp > 0) return;

            _units.Remove(targetUnit);
            _events.Add(new SimulationEvent(_tick, "entity_destroyed", targetUnit.Id, targetUnit.TypeId));
            attacker.AttackTargetId = 0;
            attacker.AttackCooldown = 0;
            return;
        }

        targetBuilding!.Hp -= damage;
        if (targetBuilding.Hp > 0) return;

        _buildings.Remove(targetBuilding);
        _map.ClearOccupancy(targetBuilding.Origin, targetBuilding.Footprint, targetBuilding.Id);
        _events.Add(new SimulationEvent(_tick, "entity_destroyed", targetBuilding.Id, targetBuilding.TypeId));

        if (targetBuilding.IsVictoryTarget && !_victory)
        {
            _victory = true;
            _events.Add(new SimulationEvent(_tick, "Victory", targetBuilding.Id, targetBuilding.TypeId));
        }

        attacker.AttackTargetId = 0;
        attacker.AttackCooldown = 0;
    }

    private bool TryFindTarget(int targetId, out UnitState? unit, out BuildingState? building)
    {
        unit = _units.Find(u => u.Id == targetId);
        building = unit is null ? _buildings.Find(b => b.Id == targetId) : null;
        return unit is not null || building is not null;
    }

    private int DistanceToEntity(GridPos from, UnitState? unit, BuildingState? building)
    {
        if (unit is not null)
        {
            return Math.Abs(from.X - unit.Cell.X) + Math.Abs(from.Y - unit.Cell.Y);
        }

        return DistanceToFootprint(from, building!);
    }

    private bool FindAttackApproach(
        UnitState attacker,
        int targetId,
        int rangeCells,
        out GridPos approachCell,
        out GridPos[] path)
    {
        approachCell = default;
        path = Array.Empty<GridPos>();

        if (!TryFindTarget(targetId, out var targetUnit, out var targetBuilding)) return false;
        if (DistanceToEntity(attacker.Cell, targetUnit, targetBuilding) <= rangeCells)
        {
            approachCell = attacker.Cell;
            return true;
        }

        var bestLength = int.MaxValue;
        var found = false;
        for (var y = 0; y < _map.Height; y++)
        {
            for (var x = 0; x < _map.Width; x++)
            {
                var candidate = new GridPos(x, y);
                if (!_map.IsWalkable(candidate) || _map.Get(candidate).OccupantId != 0) continue;
                if (DistanceToEntity(candidate, targetUnit, targetBuilding) > rangeCells) continue;
                if (TargetOccupiesCell(targetUnit, targetBuilding, candidate)) continue;
                if (IsOccupiedByOtherUnit(candidate, attacker.Id)) continue;

                if (!AStarPathfinder.TryFindPath(_map, attacker.Cell, candidate, out var candidatePath)) continue;
                if (candidatePath.Length >= bestLength) continue;

                bestLength = candidatePath.Length;
                approachCell = candidate;
                path = candidatePath;
                found = true;
            }
        }

        return found;
    }

    private bool TargetOccupiesCell(UnitState? targetUnit, BuildingState? targetBuilding, GridPos cell)
    {
        if (targetUnit is not null) return targetUnit.Cell == cell;
        if (targetBuilding is null) return false;

        return cell.X >= targetBuilding.Origin.X &&
               cell.X < targetBuilding.Origin.X + targetBuilding.Footprint.Width &&
               cell.Y >= targetBuilding.Origin.Y &&
               cell.Y < targetBuilding.Origin.Y + targetBuilding.Footprint.Height;
    }

    private bool IsOccupiedByOtherUnit(GridPos cell, int exceptUnitId)
    {
        foreach (var unit in _units)
        {
            if (unit.Id != exceptUnitId && unit.Cell == cell) return true;
        }

        return false;
    }
}
