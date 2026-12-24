using RedAlert.Protocol;

namespace RedAlert.Core;

internal sealed class VisibilitySystem
{
    private const int OwnerCount = 2;

    private readonly int _width;
    private readonly int _height;
    private readonly bool[][] _visible;
    private readonly bool[][] _explored;

    public VisibilitySystem(int width, int height)
    {
        _width = width;
        _height = height;
        _visible = new bool[OwnerCount][];
        _explored = new bool[OwnerCount][];
        for (var owner = 0; owner < OwnerCount; owner++)
        {
            _visible[owner] = new bool[width * height];
            _explored[owner] = new bool[width * height];
        }
    }

    public void Recalculate(
        MapGrid map,
        IReadOnlyList<UnitState> units,
        IReadOnlyList<BuildingState> buildings,
        RulesDatabase rules)
    {
        for (var owner = 0; owner < OwnerCount; owner++)
        {
            var visible = _visible[owner];
            Array.Clear(visible);

            foreach (var unit in units)
            {
                if (unit.OwnerId != owner) continue;
                if (!rules.Units.TryGetValue(unit.TypeId, out var spec) || spec.SightCells <= 0) continue;
                MarkCircle(visible, unit.Cell, spec.SightCells);
            }

            foreach (var building in buildings)
            {
                if (building.OwnerId != owner) continue;
                if (!rules.Buildings.TryGetValue(building.TypeId, out var spec) || spec.SightCells <= 0) continue;

                for (var dy = 0; dy < building.Footprint.Height; dy++)
                {
                    for (var dx = 0; dx < building.Footprint.Width; dx++)
                    {
                        MarkCircle(
                            visible,
                            new GridPos(building.Origin.X + dx, building.Origin.Y + dy),
                            spec.SightCells);
                    }
                }
            }

            var explored = _explored[owner];
            for (var i = 0; i < visible.Length; i++)
            {
                if (visible[i]) explored[i] = true;
            }
        }
    }

    public bool IsVisible(int ownerId, GridPos cell)
    {
        if (ownerId < 0 || ownerId >= OwnerCount) return false;
        if (cell.X < 0 || cell.X >= _width || cell.Y < 0 || cell.Y >= _height) return false;
        return _visible[ownerId][cell.Y * _width + cell.X];
    }

    public bool IsExplored(int ownerId, GridPos cell)
    {
        if (ownerId < 0 || ownerId >= OwnerCount) return false;
        if (cell.X < 0 || cell.X >= _width || cell.Y < 0 || cell.Y >= _height) return false;
        return _explored[ownerId][cell.Y * _width + cell.X];
    }

    public bool IsAnyFootprintVisible(int ownerId, BuildingState building)
    {
        for (var dy = 0; dy < building.Footprint.Height; dy++)
        {
            for (var dx = 0; dx < building.Footprint.Width; dx++)
            {
                if (IsVisible(ownerId, new GridPos(building.Origin.X + dx, building.Origin.Y + dy)))
                {
                    return true;
                }
            }
        }

        return false;
    }

    public VisibilitySnapshot GetSnapshot(int ownerId)
    {
        if (ownerId < 0 || ownerId >= OwnerCount)
        {
            throw new ArgumentOutOfRangeException(nameof(ownerId));
        }

        var visible = new List<GridPos>();
        var explored = new List<GridPos>();
        for (var y = 0; y < _height; y++)
        {
            for (var x = 0; x < _width; x++)
            {
                var index = y * _width + x;
                if (_visible[ownerId][index]) visible.Add(new GridPos(x, y));
                if (_explored[ownerId][index]) explored.Add(new GridPos(x, y));
            }
        }

        return new VisibilitySnapshot(ownerId, visible.ToArray(), explored.ToArray());
    }

    public bool[] VisibleForHash(int ownerId)
    {
        var copy = new bool[_visible[ownerId].Length];
        Array.Copy(_visible[ownerId], copy, copy.Length);
        return copy;
    }

    public bool[] ExploredForHash(int ownerId)
    {
        var copy = new bool[_explored[ownerId].Length];
        Array.Copy(_explored[ownerId], copy, copy.Length);
        return copy;
    }

    private void MarkCircle(bool[] target, GridPos center, int radius)
    {
        var radiusSquared = radius * radius;
        var minX = Math.Max(0, center.X - radius);
        var maxX = Math.Min(_width - 1, center.X + radius);
        var minY = Math.Max(0, center.Y - radius);
        var maxY = Math.Min(_height - 1, center.Y + radius);
        for (var y = minY; y <= maxY; y++)
        {
            var dy = y - center.Y;
            for (var x = minX; x <= maxX; x++)
            {
                var dx = x - center.X;
                if (dx * dx + dy * dy <= radiusSquared)
                {
                    target[y * _width + x] = true;
                }
            }
        }
    }
}
