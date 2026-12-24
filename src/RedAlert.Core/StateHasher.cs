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
        return Compute(
            grid,
            tick,
            units,
            buildings,
            Array.Empty<int>(),
            Array.Empty<ProductionOrder>(),
            credits: 0,
            victory: false,
            ownerCredits: new[] { 0, 0 },
            outcomes: new[] { "ongoing", "ongoing" },
            visibility: null,
            skirmishEnded: false);
    }

    internal static string Compute(
        MapGrid grid,
        int tick,
        IReadOnlyList<UnitState> units,
        IReadOnlyList<BuildingState> buildings,
        int[] oreRemaining,
        IReadOnlyList<ProductionOrder> production,
        int credits,
        bool victory,
        int[]? ownerCredits = null,
        string[]? outcomes = null,
        VisibilitySystem? visibility = null,
        bool skirmishEnded = false)
    {
        ArgumentNullException.ThrowIfNull(grid);
        ArgumentNullException.ThrowIfNull(units);
        ArgumentNullException.ThrowIfNull(buildings);
        ArgumentNullException.ThrowIfNull(oreRemaining);
        ArgumentNullException.ThrowIfNull(production);

        using var stream = new MemoryStream();
        using (var writer = new BinaryWriter(stream, Encoding.UTF8, leaveOpen: true))
        {
            writer.Write(tick);
            writer.Write(grid.Width);
            writer.Write(grid.Height);
            writer.Write(credits);
            writer.Write(victory ? (byte)1 : (byte)0);
            writer.Write(skirmishEnded ? (byte)1 : (byte)0);

            var creditsByOwner = ownerCredits ?? new[] { credits, 0 };
            writer.Write(creditsByOwner.Length);
            foreach (var ownerCredit in creditsByOwner)
            {
                writer.Write(ownerCredit);
            }

            var matchOutcomes = outcomes ?? new[] { "ongoing", "ongoing" };
            foreach (var outcome in matchOutcomes)
            {
                writer.Write(outcome);
            }

            if (visibility is null)
            {
                writer.Write(0);
            }
            else
            {
                writer.Write(2);
                for (var owner = 0; owner < 2; owner++)
                {
                    var visible = visibility.VisibleForHash(owner);
                    writer.Write(visible.Length);
                    foreach (var state in visible) writer.Write(state ? (byte)1 : (byte)0);
                    var explored = visibility.ExploredForHash(owner);
                    writer.Write(explored.Length);
                    foreach (var state in explored) writer.Write(state ? (byte)1 : (byte)0);
                }
            }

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

            writer.Write(oreRemaining.Length);
            foreach (var amount in oreRemaining)
            {
                writer.Write(amount);
            }

            foreach (var unit in units.OrderBy(u => u.Id))
            {
                writer.Write(unit.Id);
                writer.Write(unit.OwnerId);
                writer.Write(unit.TypeId);
                writer.Write(unit.Cell.X);
                writer.Write(unit.Cell.Y);
                writer.Write(unit.PrevCell.X);
                writer.Write(unit.PrevCell.Y);
                writer.Write(unit.Hp);
                writer.Write(unit.MaxHp);
                writer.Write(unit.Moving ? (byte)1 : (byte)0);
                writer.Write(unit.Target.X);
                writer.Write(unit.Target.Y);
                writer.Write(unit.Path.Length);
                foreach (var cell in unit.Path)
                {
                    writer.Write(cell.X);
                    writer.Write(cell.Y);
                }
                writer.Write(unit.PathIndex);
                writer.Write(unit.Armor);
                writer.Write(unit.WeaponId);
                writer.Write(unit.SpeedCellsPerTick);
                writer.Write(unit.OreCapacity);
                writer.Write(unit.OreLoad);
                WriteNullablePosition(writer, unit.HarvestOreCell);
                writer.Write(unit.DockBuildingId);
                writer.Write(unit.DockCell.X);
                writer.Write(unit.DockCell.Y);
                writer.Write(unit.AttackTargetId);
                writer.Write(unit.AttackCooldown);
            }

            foreach (var building in buildings.OrderBy(b => b.Id))
            {
                writer.Write(building.Id);
                writer.Write(building.OwnerId);
                writer.Write(building.TypeId);
                writer.Write(building.Origin.X);
                writer.Write(building.Origin.Y);
                writer.Write(building.Footprint.Width);
                writer.Write(building.Footprint.Height);
                writer.Write(building.Hp);
                writer.Write(building.MaxHp);
                writer.Write(building.Armor);
                writer.Write(building.WeaponId);
                writer.Write(building.AttackCooldown);
                writer.Write(building.IsVictoryTarget ? (byte)1 : (byte)0);
            }

            foreach (var order in production
                         .OrderBy(p => p.OwnerId)
                         .ThenBy(p => p.QueueKey, StringComparer.Ordinal))
            {
                writer.Write(order.QueueKey);
                writer.Write(order.ItemTypeId);
                writer.Write(order.OwnerId);
                WriteNullablePosition(writer, order.Origin);
                writer.Write(order.CostPaid);
                writer.Write(order.TotalTicks);
                writer.Write(order.CreatedTick);
                writer.Write(order.ProgressTicks);
                writer.Write(order.ProgressAccumulator);
                writer.Write(order.IsBuilding ? (byte)1 : (byte)0);
            }
        }

        var hash = SHA256.HashData(stream.ToArray());
        return Convert.ToHexString(hash).ToLowerInvariant();
    }

    private static void WriteNullablePosition(BinaryWriter writer, GridPos? position)
    {
        if (position is { } value)
        {
            writer.Write((byte)1);
            writer.Write(value.X);
            writer.Write(value.Y);
        }
        else
        {
            writer.Write((byte)0);
        }
    }
}
