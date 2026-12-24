using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed class SkirmishAi
{
    private readonly SkirmishAiProfile _profile;
    private readonly RulesDatabase _rules;
    private readonly SkirmishMap _map;
    private readonly int _ownerId;

    public SkirmishAi(
        SkirmishAiProfile profile,
        RulesDatabase rules,
        SkirmishMap map,
        int ownerId = 1)
    {
        ArgumentNullException.ThrowIfNull(profile);
        ArgumentNullException.ThrowIfNull(rules);
        ArgumentNullException.ThrowIfNull(map);
        if (ownerId is not (0 or 1)) throw new ArgumentOutOfRangeException(nameof(ownerId));

        _profile = profile;
        _rules = rules;
        _map = map;
        _ownerId = ownerId;
    }

    public SkirmishAiProfile Profile => _profile;

    public IReadOnlyList<Command> Decide(SimulationSnapshot ownProjectedSnapshot, int tick)
    {
        ArgumentNullException.ThrowIfNull(ownProjectedSnapshot);
        var commands = new List<Command>();
        if (ownProjectedSnapshot.MatchOutcome != "ongoing") return commands;

        var grid = BuildNavigationGrid(ownProjectedSnapshot);
        var credits = ownProjectedSnapshot.Resources.Credits;
        var ownUnits = ownProjectedSnapshot.Units
            .Where(u => u.OwnerId == _ownerId)
            .OrderBy(u => u.Id)
            .ToArray();
        var ownBuildings = ownProjectedSnapshot.Buildings
            .Where(b => b.OwnerId == _ownerId)
            .OrderBy(b => b.Id)
            .ToArray();
        var queues = ownProjectedSnapshot.ProductionQueues
            .Where(q => q.OwnerId == _ownerId)
            .OrderBy(q => q.QueueKey, StringComparer.Ordinal)
            .ToArray();
        var busyQueues = new HashSet<string>(
            queues.Select(q => q.QueueKey),
            StringComparer.Ordinal);

        var buildingIssued = false;
        var hasBuildingQueue = queues.Any(q => q.QueueKey.StartsWith("building:", StringComparison.Ordinal));
        var nextBuilding = FindNextBuilding(ownBuildings);
        if (nextBuilding is not null && !hasBuildingQueue)
        {
            var spec = _rules.Buildings[nextBuilding];
            if (HasAllBuildings(ownBuildings, spec.Prerequisites) && credits >= spec.Cost)
            {
                var origin = FindBuildOrigin(
                    nextBuilding,
                    ownBuildings,
                    ownUnits,
                    ownProjectedSnapshot,
                    grid);
                if (origin is not null)
                {
                    commands.Add(new StartProductionCommand(_ownerId, nextBuilding, origin));
                    credits -= spec.Cost;
                    buildingIssued = true;
                }
            }
        }

        var harvesterSpec = _rules.Units[_profile.HarvesterUnitId];
        var harvesterCount = ownUnits.Count(u => u.TypeId == _profile.HarvesterUnitId);
        var pendingHarvesters = queues.Count(q => q.ItemTypeId == _profile.HarvesterUnitId);
        if (harvesterCount + pendingHarvesters < _profile.DesiredHarvesters &&
            !busyQueues.Contains(harvesterSpec.QueueKey) &&
            HasAllBuildings(ownBuildings, harvesterSpec.Prerequisites) &&
            credits >= harvesterSpec.Cost)
        {
            commands.Add(new StartProductionCommand(_ownerId, harvesterSpec.Id, null));
            credits -= harvesterSpec.Cost;
            busyQueues.Add(harvesterSpec.QueueKey);
        }

        var waitingForBuilding = nextBuilding is not null &&
                                 !buildingIssued &&
                                 !hasBuildingQueue &&
                                 credits < _rules.Buildings[nextBuilding].Cost;
        var aliveCombatCount = 0;
        foreach (var unit in ownUnits)
        {
            if (IsCombatUnit(unit.TypeId)) aliveCombatCount++;
        }

        var combatCount = CountCombatUnits(ownUnits, queues);
        if (nextBuilding is null && !waitingForBuilding && combatCount < _profile.MaxCombatUnits)
        {
            var pendingCombatByType = new Dictionary<string, int>(StringComparer.Ordinal);
            foreach (var queue in queues)
            {
                if (!_rules.Units.TryGetValue(queue.ItemTypeId, out var pendingSpec)) continue;
                if (pendingSpec.WeaponId.Length == 0) continue;
                pendingCombatByType.TryGetValue(queue.ItemTypeId, out var count);
                pendingCombatByType[queue.ItemTypeId] = count + 1;
            }

            foreach (var queueKey in GetQueueKeysInTrainOrder())
            {
                if (combatCount >= _profile.MaxCombatUnits) break;
                if (busyQueues.Contains(queueKey)) continue;

                var candidate = SelectCombatUnit(
                    ownBuildings,
                    ownUnits,
                    pendingCombatByType,
                    queueKey,
                    credits);
                if (candidate is null) continue;

                var spec = _rules.Units[candidate];
                commands.Add(new StartProductionCommand(_ownerId, spec.Id, null));
                credits -= spec.Cost;
                busyQueues.Add(queueKey);
                combatCount++;
                pendingCombatByType.TryGetValue(spec.Id, out var pendingCount);
                pendingCombatByType[spec.Id] = pendingCount + 1;
            }
        }

        foreach (var unit in ownUnits)
        {
            if (unit.TypeId != _profile.HarvesterUnitId) continue;
            if (unit.OreLoad != 0 || unit.Moving) continue;

            var oreCell = FindNearestOre(unit.Cell, ownProjectedSnapshot.OreCells, grid);
            if (oreCell is not null)
            {
                commands.Add(new HarvestCommand(unit.Id, oreCell.Value, _ownerId));
            }
        }

        var enemies = CollectVisibleEnemies(ownProjectedSnapshot);
        if (enemies.Count > 0)
        {
            foreach (var unit in ownUnits)
            {
                if (!IsCombatUnit(unit.TypeId)) continue;
                if (unit.AttackTargetId != 0 || unit.Moving) continue;

                var target = FindAttackTarget(unit, enemies, grid);
                if (target is not null)
                {
                    commands.Add(new AttackCommand(unit.Id, target.Value.Id, _ownerId));
                }
            }
        }
        else if (aliveCombatCount >= _profile.FirstAttackUnits)
        {
            var issued = 0;
            foreach (var unit in ownUnits)
            {
                if (issued >= _profile.AttackWaveSize) break;
                if (!IsCombatUnit(unit.TypeId)) continue;
                if (unit.AttackTargetId != 0 || unit.Moving) continue;

                var staging = FindStagingCell(unit.Cell, grid);
                if (staging is null || staging.Value == unit.Cell) continue;

                commands.Add(new MoveUnitCommand(unit.Id, staging.Value, _ownerId));
                issued++;
            }
        }

        return commands;
    }

    private string? FindNextBuilding(IReadOnlyList<BuildingSnapshot> ownBuildings)
    {
        var built = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (var building in ownBuildings)
        {
            built.TryGetValue(building.TypeId, out var count);
            built[building.TypeId] = count + 1;
        }

        var seen = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (var buildingId in _profile.BuildOrder)
        {
            seen.TryGetValue(buildingId, out var occurrence);
            occurrence++;
            seen[buildingId] = occurrence;

            built.TryGetValue(buildingId, out var builtCount);
            if (builtCount < occurrence) return buildingId;
        }

        return null;
    }

    private static bool HasAllBuildings(
        IReadOnlyList<BuildingSnapshot> ownBuildings,
        IReadOnlyList<string> prerequisites)
    {
        foreach (var prerequisite in prerequisites)
        {
            var found = false;
            foreach (var building in ownBuildings)
            {
                if (building.TypeId != prerequisite) continue;
                found = true;
                break;
            }

            if (!found) return false;
        }

        return true;
    }

    private GridPos? FindBuildOrigin(
        string buildingId,
        IReadOnlyList<BuildingSnapshot> ownBuildings,
        IReadOnlyList<UnitSnapshot> ownUnits,
        SimulationSnapshot snapshot,
        MapGrid navigationGrid)
    {
        var spec = _rules.Buildings[buildingId];
        var yard = ownBuildings.FirstOrDefault(b => b.TypeId == "a_construction_yard");
        var anchor = yard.TypeId == "a_construction_yard"
            ? yard.Origin
            : ownBuildings.Count > 0 ? ownBuildings[0].Origin : new GridPos(_map.Width / 2, _map.Height / 2);

        var oreCells = new HashSet<GridPos>(_map.OreCells.Select(o => o.Cell));
        var unitCells = new HashSet<GridPos>(ownUnits.Select(u => u.Cell));
        var candidates = new List<(GridPos Origin, int Distance)>();
        for (var y = 0; y < _map.Height; y++)
        {
            for (var x = 0; x < _map.Width; x++)
            {
                var origin = new GridPos(x, y);
                if (!navigationGrid.CanPlaceFootprint(origin, spec.Footprint, out var footprintCells)) continue;
                var blocked = false;
                foreach (var cell in footprintCells)
                {
                    if (oreCells.Contains(cell) || unitCells.Contains(cell))
                    {
                        blocked = true;
                        break;
                    }
                }

                if (blocked) continue;
                var distance = Math.Abs(origin.X - anchor.X) + Math.Abs(origin.Y - anchor.Y);
                candidates.Add((origin, distance));
            }
        }

        if (candidates.Count == 0) return null;
        candidates.Sort((a, b) =>
        {
            var byDistance = a.Distance.CompareTo(b.Distance);
            if (byDistance != 0) return byDistance;
            var byY = a.Origin.Y.CompareTo(b.Origin.Y);
            return byY != 0 ? byY : a.Origin.X.CompareTo(b.Origin.X);
        });
        return candidates[0].Origin;
    }

    private int CountCombatUnits(
        IReadOnlyList<UnitSnapshot> ownUnits,
        IReadOnlyList<ProductionSnapshot> queues)
    {
        var count = 0;
        foreach (var unit in ownUnits)
        {
            if (IsCombatUnit(unit.TypeId)) count++;
        }

        foreach (var queue in queues)
        {
            if (!_rules.Units.TryGetValue(queue.ItemTypeId, out var spec)) continue;
            if (spec.WeaponId.Length > 0) count++;
        }

        return count;
    }

    private bool IsCombatUnit(string unitTypeId)
    {
        return _rules.Units.TryGetValue(unitTypeId, out var spec) && spec.WeaponId.Length > 0;
    }

    private IEnumerable<string> GetQueueKeysInTrainOrder()
    {
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var unitId in _profile.TrainOrder)
        {
            if (!_rules.Units.TryGetValue(unitId, out var spec)) continue;
            if (seen.Add(spec.QueueKey)) yield return spec.QueueKey;
        }
    }

    private string? SelectCombatUnit(
        IReadOnlyList<BuildingSnapshot> ownBuildings,
        IReadOnlyList<UnitSnapshot> ownUnits,
        Dictionary<string, int> pendingCombatByType,
        string queueKey,
        int credits)
    {
        var bestUnitId = (string?)null;
        var bestCount = int.MaxValue;

        foreach (var unitId in _profile.TrainOrder)
        {
            if (!_rules.Units.TryGetValue(unitId, out var spec)) continue;
            if (spec.QueueKey != queueKey) continue;
            if (spec.WeaponId.Length == 0) continue;
            if (spec.Cost > credits) continue;
            if (!HasAllBuildings(ownBuildings, spec.Prerequisites)) continue;

            var count = 0;
            foreach (var unit in ownUnits)
            {
                if (unit.TypeId == unitId) count++;
            }

            pendingCombatByType.TryGetValue(unitId, out var pending);
            count += pending;
            if (count < bestCount)
            {
                bestCount = count;
                bestUnitId = unitId;
            }
        }

        return bestUnitId;
    }

    private MapGrid BuildNavigationGrid(SimulationSnapshot snapshot)
    {
        var grid = _map.CreateGrid();
        for (var i = 0; i < _map.InitialBuildings.Count; i++)
        {
            var spawn = _map.InitialBuildings[i];
            if (_rules.Buildings.TryGetValue(spawn.TypeId, out var spec))
            {
                grid.SetOccupancy(spawn.Cell, spec.Footprint, 10000 + i);
            }
        }

        foreach (var building in snapshot.Buildings)
        {
            if (!grid.InBounds(building.Origin)) continue;
            grid.SetOccupancy(building.Origin, building.Footprint, building.Id);
        }

        return grid;
    }

    private static GridPos? FindNearestOre(
        GridPos from,
        IReadOnlyList<GridPos> oreCells,
        MapGrid grid)
    {
        GridPos? best = null;
        var bestDistance = int.MaxValue;
        foreach (var ore in oreCells)
        {
            if (!grid.IsWalkable(ore) || grid.Get(ore).OccupantId != 0) continue;
            if (!AStarPathfinder.TryFindPath(grid, from, ore, out var path)) continue;
            var distance = path.Length;
            if (best is null ||
                distance < bestDistance ||
                (distance == bestDistance &&
                 (ore.Y < best.Value.Y || (ore.Y == best.Value.Y && ore.X < best.Value.X))))
            {
                best = ore;
                bestDistance = distance;
            }
        }

        return best;
    }

    private List<EnemyRef> CollectVisibleEnemies(SimulationSnapshot snapshot)
    {
        var result = new List<EnemyRef>();
        foreach (var unit in snapshot.Units)
        {
            if (unit.OwnerId == _ownerId) continue;
            result.Add(new EnemyRef(unit.Id, false, unit.Cell, new Footprint(1, 1)));
        }

        foreach (var building in snapshot.Buildings)
        {
            if (building.OwnerId == _ownerId) continue;
            result.Add(new EnemyRef(building.Id, true, building.Origin, building.Footprint));
        }

        return result;
    }

    private EnemyRef? FindAttackTarget(UnitSnapshot unit, List<EnemyRef> enemies, MapGrid grid)
    {
        if (!_rules.Units.TryGetValue(unit.TypeId, out var spec) ||
            !_rules.Weapons.TryGetValue(spec.WeaponId, out var weapon))
        {
            return null;
        }

        var ordered = enemies
            .OrderBy(e => DistanceToFootprint(unit.Cell, e.Origin, e.Footprint))
            .ThenBy(e => e.Id)
            .ToArray();
        foreach (var enemy in ordered)
        {
            if (CanReachAttackPosition(unit.Cell, enemy, weapon.RangeCells, grid))
            {
                return enemy;
            }
        }

        return null;
    }

    private static bool CanReachAttackPosition(
        GridPos from,
        EnemyRef enemy,
        int rangeCells,
        MapGrid grid)
    {
        if (DistanceToFootprint(from, enemy.Origin, enemy.Footprint) <= rangeCells) return true;

        if (!enemy.IsBuilding)
        {
            return AStarPathfinder.TryFindPath(grid, from, enemy.Origin, out _);
        }

        var candidates = new List<GridPos>();
        for (var dy = 0; dy < enemy.Footprint.Height; dy++)
        {
            for (var dx = 0; dx < enemy.Footprint.Width; dx++)
            {
                var footprintCell = new GridPos(enemy.Origin.X + dx, enemy.Origin.Y + dy);
                foreach (var direction in new[] { (0, -1), (1, 0), (0, 1), (-1, 0) })
                {
                    var neighbor = new GridPos(footprintCell.X + direction.Item1, footprintCell.Y + direction.Item2);
                    if (!grid.InBounds(neighbor)) continue;
                    if (!grid.IsWalkable(neighbor) || grid.Get(neighbor).OccupantId != 0) continue;
                    if (DistanceToFootprint(neighbor, enemy.Origin, enemy.Footprint) > rangeCells) continue;
                    if (candidates.Contains(neighbor)) continue;
                    candidates.Add(neighbor);
                }
            }
        }

        candidates.Sort((a, b) =>
        {
            var byY = a.Y.CompareTo(b.Y);
            return byY != 0 ? byY : a.X.CompareTo(b.X);
        });
        foreach (var candidate in candidates)
        {
            if (AStarPathfinder.TryFindPath(grid, from, candidate, out _)) return true;
        }

        return false;
    }

    private GridPos? FindStagingCell(GridPos from, MapGrid grid)
    {
        var enemyBaseOrigin = new GridPos(_map.Width / 2, _map.Height / 2);
        var enemyBaseFootprint = new Footprint(1, 1);
        foreach (var spawn in _map.InitialBuildings)
        {
            if (spawn.OwnerId == _ownerId) continue;
            if (spawn.TypeId != "a_construction_yard") continue;
            if (!_rules.Buildings.TryGetValue(spawn.TypeId, out var spec)) continue;
            enemyBaseOrigin = spawn.Cell;
            enemyBaseFootprint = spec.Footprint;
            break;
        }

        var candidates = new List<(GridPos Cell, int Distance)>();
        for (var y = 0; y < _map.Height; y++)
        {
            for (var x = 0; x < _map.Width; x++)
            {
                var cell = new GridPos(x, y);
                if (!grid.IsWalkable(cell) || grid.Get(cell).OccupantId != 0) continue;
                var distance = DistanceToFootprint(cell, enemyBaseOrigin, enemyBaseFootprint);
                if (distance < 1) continue;
                candidates.Add((cell, distance));
            }
        }

        if (candidates.Count == 0) return null;
        candidates.Sort((a, b) =>
        {
            var byDistance = a.Distance.CompareTo(b.Distance);
            if (byDistance != 0) return byDistance;
            var byY = a.Cell.Y.CompareTo(b.Cell.Y);
            return byY != 0 ? byY : a.Cell.X.CompareTo(b.Cell.X);
        });

        foreach (var candidate in candidates)
        {
            if (candidate.Cell == from) return candidate.Cell;
            if (AStarPathfinder.TryFindPath(grid, from, candidate.Cell, out _)) return candidate.Cell;
        }

        return null;
    }

    private static int DistanceToFootprint(GridPos cell, GridPos origin, Footprint footprint)
    {
        var best = int.MaxValue;
        for (var dy = 0; dy < footprint.Height; dy++)
        {
            for (var dx = 0; dx < footprint.Width; dx++)
            {
                var footprintCell = new GridPos(origin.X + dx, origin.Y + dy);
                var distance = Math.Abs(cell.X - footprintCell.X) + Math.Abs(cell.Y - footprintCell.Y);
                if (distance < best) best = distance;
            }
        }

        return best;
    }

    private readonly record struct EnemyRef(
        int Id,
        bool IsBuilding,
        GridPos Origin,
        Footprint Footprint);
}

