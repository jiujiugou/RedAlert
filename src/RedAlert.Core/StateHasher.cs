using System.Security.Cryptography;
using System.Text;
using RedAlert.Protocol;

namespace RedAlert.Core;

public static class StateHasher
{
    public static string Compute(
        MapGrid grid,
        int tick,
        IReadOnlyList<UnitState> units,
        IReadOnlyList<BuildingState> buildings)
    {
        ArgumentNullException.ThrowIfNull(grid);
        ArgumentNullException.ThrowIfNull(units);
        ArgumentNullException.ThrowIfNull(buildings);

        using var stream = new MemoryStream();
        using (var writer = new BinaryWriter(stream, Encoding.UTF8, leaveOpen: true))
        {
            writer.Write(tick);
            writer.Write(grid.Width);
            writer.Write(grid.Height);

            for (var y = 0; y < grid.Height; y++)
            {
                for (var x = 0; x < grid.Width; x++)
                {
                    var cell = grid.Cells[y * grid.Width + x];
                    writer.Write(cell.Terrain);
                    writer.Write(cell.Height);
                    writer.Write((byte)cell.Flags);
                    writer.Write(cell.OccupantId);
                }
            }

            foreach (var unit in units.OrderBy(u => u.Id))
            {
                writer.Write(unit.Id);
                writer.Write(unit.OwnerId);
                writer.Write(unit.Cell.X);
                writer.Write(unit.Cell.Y);
                writer.Write(unit.PrevCell.X);
                writer.Write(unit.PrevCell.Y);
                writer.Write(unit.Hp);
                writer.Write(unit.Moving ? (byte)1 : (byte)0);
            }

            foreach (var building in buildings.OrderBy(b => b.Id))
            {
                writer.Write(building.Id);
                writer.Write(building.OwnerId);
                writer.Write(building.Origin.X);
                writer.Write(building.Origin.Y);
                writer.Write(building.Footprint.Width);
                writer.Write(building.Footprint.Height);
                writer.Write(building.Hp);
            }
        }

        var hash = SHA256.HashData(stream.ToArray());
        return Convert.ToHexString(hash).ToLowerInvariant();
    }
}
