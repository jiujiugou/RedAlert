using RedAlert.Protocol;

namespace RedAlert.Core;

[Flags]
public enum CellFlags : byte
{
    None = 0,
    Walkable = 1,
    Buildable = 2,
    Ore = 4,
    Water = 8,
    Cliff = 16,
    Blocked = 32,
}

public readonly record struct MapCell(byte Terrain, byte Height, CellFlags Flags, int OccupantId);

public sealed class MapGrid
{
    public int Width { get; }
    public int Height { get; }
    public MapCell[] Cells { get; }

    public MapGrid(int width, int height, byte defaultTerrain = 0)
    {
        if (width <= 0) throw new ArgumentOutOfRangeException(nameof(width));
        if (height <= 0) throw new ArgumentOutOfRangeException(nameof(height));

        Width = width;
        Height = height;
        Cells = new MapCell[width * height];
        Array.Fill(Cells, new MapCell(defaultTerrain, 0, CellFlags.Walkable | CellFlags.Buildable, 0));
    }

    public bool InBounds(GridPos p) => p.X >= 0 && p.X < Width && p.Y >= 0 && p.Y < Height;

    public MapCell Get(GridPos p)
    {
        if (!InBounds(p)) throw new ArgumentOutOfRangeException(nameof(p));
        return Cells[p.Y * Width + p.X];
    }

    public bool IsWalkable(GridPos p) => InBounds(p) && (Cells[p.Y * Width + p.X].Flags & CellFlags.Walkable) != 0;

    public bool IsBuildable(GridPos p) => InBounds(p) && (Cells[p.Y * Width + p.X].Flags & CellFlags.Buildable) != 0;

    public void SetCellFlags(GridPos p, CellFlags flags)
    {
        if (!InBounds(p)) throw new ArgumentOutOfRangeException(nameof(p));
        var index = p.Y * Width + p.X;
        Cells[index] = Cells[index] with { Flags = flags };
    }

    public bool CanPlaceFootprint(GridPos origin, Footprint fp, out GridPos[] cells)
    {
        cells = Array.Empty<GridPos>();
        if (fp.Width <= 0 || fp.Height <= 0) return false;

        var result = new GridPos[fp.Width * fp.Height];
        var index = 0;
        for (var dy = 0; dy < fp.Height; dy++)
        {
            for (var dx = 0; dx < fp.Width; dx++)
            {
                var p = new GridPos(origin.X + dx, origin.Y + dy);
                if (!InBounds(p)) return false;
                var cell = Cells[p.Y * Width + p.X];
                if ((cell.Flags & CellFlags.Buildable) == 0 || cell.OccupantId != 0) return false;
                result[index++] = p;
            }
        }

        cells = result;
        return true;
    }

    public void SetOccupancy(GridPos origin, Footprint fp, int ownerEntityId)
    {
        if (ownerEntityId <= 0) throw new ArgumentOutOfRangeException(nameof(ownerEntityId));
        ValidateFootprint(origin, fp);

        for (var dy = 0; dy < fp.Height; dy++)
        {
            for (var dx = 0; dx < fp.Width; dx++)
            {
                var index = (origin.Y + dy) * Width + origin.X + dx;
                Cells[index] = Cells[index] with { OccupantId = ownerEntityId };
            }
        }
    }

    public void ClearOccupancy(GridPos origin, Footprint fp, int ownerEntityId)
    {
        ValidateFootprint(origin, fp);

        for (var dy = 0; dy < fp.Height; dy++)
        {
            for (var dx = 0; dx < fp.Width; dx++)
            {
                var index = (origin.Y + dy) * Width + origin.X + dx;
                if (Cells[index].OccupantId == ownerEntityId)
                {
                    Cells[index] = Cells[index] with { OccupantId = 0 };
                }
            }
        }
    }

    private void ValidateFootprint(GridPos origin, Footprint fp)
    {
        if (fp.Width <= 0 || fp.Height <= 0) throw new ArgumentOutOfRangeException(nameof(fp));
        var last = new GridPos(origin.X + fp.Width - 1, origin.Y + fp.Height - 1);
        if (!InBounds(origin) || !InBounds(last)) throw new ArgumentOutOfRangeException(nameof(origin));
    }
}
