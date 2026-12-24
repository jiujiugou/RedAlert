using RedAlert.Protocol;

namespace RedAlert.Core;

internal sealed class ProductionOrder
{
    public required string QueueKey { get; init; }
    public required string ItemTypeId { get; init; }
    public required int OwnerId { get; init; }
    public GridPos? Origin { get; init; }
    public required int CostPaid { get; init; }
    public required int TotalTicks { get; init; }
    public required int CreatedTick { get; init; }
    public int ProgressTicks { get; set; }
    public int ProgressAccumulator { get; set; }
    public bool IsBuilding { get; init; }
}

public sealed partial class Simulation
{
    private void ExecuteStartProduction(StartProductionCommand command)
    {
        var validation = ValidateStartProduction(command);
        if (!validation.Accepted)
        {
            Emit(new SimulationEvent(
                _tick,
                "production_rejected",
                0,
                $"{command.ItemTypeId}:{validation.Reason}",
                command.OwnerId));
            return;
        }

        if (_rules!.Buildings.TryGetValue(command.ItemTypeId, out var building))
        {
            AddCredits(command.OwnerId, -building.Cost);
            _production.Add(new ProductionOrder
            {
                QueueKey = GetBuildingQueueKey(building.Id),
                ItemTypeId = building.Id,
                OwnerId = command.OwnerId,
                Origin = command.Origin,
                CostPaid = building.Cost,
                TotalTicks = building.BuildTicks,
                CreatedTick = _tick,
                IsBuilding = true,
            });
            return;
        }

        var unit = _rules.Units[command.ItemTypeId];
        AddCredits(command.OwnerId, -unit.Cost);
        _production.Add(new ProductionOrder
        {
            QueueKey = unit.QueueKey,
            ItemTypeId = unit.Id,
            OwnerId = command.OwnerId,
            CostPaid = unit.Cost,
            TotalTicks = unit.BuildTicks,
            CreatedTick = _tick,
            IsBuilding = false,
        });
    }

    private void ExecuteCancelProduction(CancelProductionCommand command)
    {
        var order = _production
            .OrderBy(p => p.OwnerId)
            .ThenBy(p => p.QueueKey, StringComparer.Ordinal)
            .FirstOrDefault(p => p.OwnerId == command.OwnerId && p.QueueKey == command.QueueKey);
        if (order is null) return;

        _production.Remove(order);
        var refund = order.CostPaid * _rules!.CancelRefundPercent / 100;
        AddCredits(order.OwnerId, refund);
        Emit(new SimulationEvent(_tick, "production_cancelled", 0, order.QueueKey, order.OwnerId));
    }

    private void AdvanceProduction()
    {
        foreach (var order in _production
                     .OrderBy(p => p.OwnerId)
                     .ThenBy(p => p.QueueKey, StringComparer.Ordinal)
                     .ToArray())
        {
            if (order.CreatedTick == _tick) continue;

            var lowPower = ComputeResources(order.OwnerId).LowPower;
            var speed = lowPower ? _rules!.LowPowerSpeedPercent : 100;

            order.ProgressAccumulator += speed;
            while (order.ProgressAccumulator >= 100)
            {
                order.ProgressAccumulator -= 100;
                order.ProgressTicks++;
            }

            if (order.ProgressTicks >= order.TotalTicks)
            {
                _production.Remove(order);
                CompleteProduction(order);
            }
        }
    }

    private void CompleteProduction(ProductionOrder order)
    {
        if (order.IsBuilding)
        {
            CompleteBuilding(order);
        }
        else
        {
            CompleteUnit(order);
        }
    }

    private void CompleteBuilding(ProductionOrder order)
    {
        var spec = _rules!.Buildings[order.ItemTypeId];
        var origin = order.Origin ?? default;
        if (order.Origin is null || !_map.CanPlaceFootprint(origin, spec.Footprint, out _))
        {
            AddCredits(order.OwnerId, order.CostPaid);
            Emit(new SimulationEvent(_tick, "production_failed", 0, order.QueueKey, order.OwnerId));
            return;
        }

        var entityId = _nextEntityId++;
        _buildings.Add(new BuildingState
        {
            Id = entityId,
            OwnerId = order.OwnerId,
            TypeId = spec.Id,
            Origin = origin,
            Footprint = spec.Footprint,
            Hp = spec.Strength,
            MaxHp = spec.Strength,
            Armor = spec.Armor,
            WeaponId = spec.WeaponId,
        });
        _map.SetOccupancy(origin, spec.Footprint, entityId);
        Emit(new SimulationEvent(_tick, "production_completed", entityId, spec.Id, order.OwnerId));
    }

    private void CompleteUnit(ProductionOrder order)
    {
        var spec = _rules!.Units[order.ItemTypeId];
        var spawn = FindUnitSpawnCell(order.OwnerId, spec.QueueKey);
        if (spawn is null)
        {
            AddCredits(order.OwnerId, order.CostPaid);
            Emit(new SimulationEvent(_tick, "production_failed", 0, order.QueueKey, order.OwnerId));
            return;
        }

        var entityId = _nextEntityId++;
        _units.Add(new UnitState
        {
            Id = entityId,
            OwnerId = order.OwnerId,
            TypeId = spec.Id,
            Cell = spawn.Value,
            PrevCell = spawn.Value,
            Hp = spec.Strength,
            MaxHp = spec.Strength,
            Moving = false,
            Target = spawn.Value,
            Armor = spec.Armor,
            WeaponId = spec.WeaponId,
            SpeedCellsPerTick = spec.SpeedCellsPerTick,
            OreCapacity = spec.OreCapacity,
        });
        Emit(new SimulationEvent(_tick, "production_completed", entityId, spec.Id, order.OwnerId));
    }

    private GridPos? FindUnitSpawnCell(int ownerId, string queueKey)
    {
        var anchors = _buildings
            .Where(b => b.OwnerId == ownerId)
            .OrderBy(b => ProducerPriority(b, queueKey))
            .ThenBy(b => b.Id)
            .ToArray();
        if (anchors.Length == 0) return null;

        foreach (var anchor in anchors)
        {
            GridPos? best = null;
            var bestDistance = int.MaxValue;
            for (var y = 0; y < _map.Height; y++)
            {
                for (var x = 0; x < _map.Width; x++)
                {
                    var cell = new GridPos(x, y);
                    var mapCell = _map.Get(cell);
                    if ((mapCell.Flags & CellFlags.Walkable) == 0 ||
                        (mapCell.Flags & CellFlags.Ore) != 0 ||
                        mapCell.OccupantId != 0 ||
                        IsUnitAt(cell))
                    {
                        continue;
                    }

                    var distance = DistanceToFootprint(cell, anchor);
                    if (distance < bestDistance)
                    {
                        bestDistance = distance;
                        best = cell;
                    }
                }
            }

            if (best is not null) return best;
        }

        return null;
    }

    private int ProducerPriority(BuildingState building, string queueKey)
    {
        var spec = _rules!.Buildings[building.TypeId];
        if (spec.ProducesQueueKey == queueKey) return 0;
        if (building.TypeId == GrayboxConstants.ConstructionYardTypeId) return 1;
        return 2;
    }

    private bool IsUnitAt(GridPos cell)
    {
        foreach (var unit in _units)
        {
            if (unit.Cell == cell) return true;
        }

        return false;
    }

    private CommandResult ValidateStartProduction(StartProductionCommand command)
    {
        if (_rules is null) return new CommandResult(false, "unsupported_command");
        if (command.OwnerId is < 0 or >= OwnerCount)
        {
            return new CommandResult(false, "invalid_owner");
        }

        if (_rules.Buildings.TryGetValue(command.ItemTypeId, out var building))
        {
            if (!HasAllBuildings(command.OwnerId, building.Prerequisites))
            {
                return new CommandResult(false, "missing_prerequisite");
            }

            if (command.Origin is null ||
                !_map.CanPlaceFootprint(command.Origin.Value, building.Footprint, out _))
            {
                return new CommandResult(false, "invalid_footprint");
            }

            if (CreditsFor(command.OwnerId) < building.Cost)
            {
                return new CommandResult(false, "insufficient_credits");
            }

            var queueKey = GetBuildingQueueKey(building.Id);
            if (HasQueue(command.OwnerId, queueKey))
            {
                return new CommandResult(false, "queue_full");
            }

            return new CommandResult(true);
        }

        if (_rules.Units.TryGetValue(command.ItemTypeId, out var unit))
        {
            if (!HasAllBuildings(command.OwnerId, unit.Prerequisites))
            {
                return new CommandResult(false, "missing_prerequisite");
            }

            if (!HasProducer(command.OwnerId, unit.QueueKey))
            {
                return new CommandResult(false, "missing_producer");
            }

            if (CreditsFor(command.OwnerId) < unit.Cost)
            {
                return new CommandResult(false, "insufficient_credits");
            }

            if (HasQueue(command.OwnerId, unit.QueueKey))
            {
                return new CommandResult(false, "queue_full");
            }

            return new CommandResult(true);
        }

        return new CommandResult(false, "unknown_item");
    }

    private bool HasAllBuildings(int ownerId, IReadOnlyList<string> prerequisites)
    {
        foreach (var prerequisite in prerequisites)
        {
            if (!HasBuilding(ownerId, prerequisite)) return false;
        }

        return true;
    }

    private bool HasBuilding(int ownerId, string typeId)
    {
        foreach (var building in _buildings)
        {
            if (building.OwnerId == ownerId && building.TypeId == typeId) return true;
        }

        return false;
    }

    private bool HasProducer(int ownerId, string queueKey)
    {
        foreach (var building in _buildings)
        {
            if (building.OwnerId != ownerId) continue;
            if (!_rules!.Buildings.TryGetValue(building.TypeId, out var spec)) continue;
            if (spec.ProducesQueueKey == queueKey) return true;
        }

        return false;
    }

    private bool HasQueue(int ownerId, string queueKey)
    {
        foreach (var order in _production)
        {
            if (order.OwnerId == ownerId && order.QueueKey == queueKey) return true;
        }

        return false;
    }

    private CommandResult ValidateCancelProduction(CancelProductionCommand command)
    {
        if (_rules is null) return new CommandResult(false, "unsupported_command");
        if (command.OwnerId is < 0 or >= OwnerCount)
        {
            return new CommandResult(false, "invalid_owner");
        }

        return HasQueue(command.OwnerId, command.QueueKey)
            ? new CommandResult(true)
            : new CommandResult(false, "no_queue");
    }

    private static string GetBuildingQueueKey(string buildingTypeId) => $"building:{buildingTypeId}";

    private ProductionSnapshot[] GetProductionSnapshot(int? ownerId)
    {
        return _production
            .Where(p => ownerId is null || p.OwnerId == ownerId)
            .OrderBy(p => p.OwnerId)
            .ThenBy(p => p.QueueKey, StringComparer.Ordinal)
            .Select(p => new ProductionSnapshot(
                p.QueueKey,
                p.ItemTypeId,
                p.ProgressTicks,
                p.TotalTicks,
                p.OwnerId))
            .ToArray();
    }
}
