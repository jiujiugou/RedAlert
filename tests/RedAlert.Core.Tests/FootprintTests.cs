using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class FootprintTests
{
    [Fact]
    public void F01_CanPlaceFootprint_OnEmptyGrid_ReturnsCells()
    {
        var grid = new MapGrid(64, 64);

        var canPlace = grid.CanPlaceFootprint(new GridPos(10, 10), new Footprint(2, 2), out var cells);

        Assert.True(canPlace);
        Assert.Equal(
            new[]
            {
                new GridPos(10, 10),
                new GridPos(11, 10),
                new GridPos(10, 11),
                new GridPos(11, 11),
            },
            cells);
    }

    [Fact]
    public void F02_CanPlaceFootprint_CrossingBorder_ReturnsFalse()
    {
        var grid = new MapGrid(64, 64);

        var canPlace = grid.CanPlaceFootprint(new GridPos(62, 62), new Footprint(3, 3), out var cells);

        Assert.False(canPlace);
        Assert.Empty(cells);
    }

    [Fact]
    public void F03_CanPlaceFootprint_OverBlockedCell_ReturnsFalseWithoutMutation()
    {
        var grid = new MapGrid(64, 64);
        grid.SetCellFlags(new GridPos(10, 10), CellFlags.Blocked);
        var before = grid.Cells.ToArray();

        var canPlace = grid.CanPlaceFootprint(new GridPos(9, 9), new Footprint(2, 2), out var cells);

        Assert.False(canPlace);
        Assert.Empty(cells);
        Assert.Equal(before, grid.Cells);
    }

    [Fact]
    public void F04_CanPlaceFootprint_OverlappingOccupancy_ReturnsFalse()
    {
        var grid = new MapGrid(64, 64);
        grid.SetOccupancy(new GridPos(10, 10), new Footprint(2, 2), 7);

        Assert.False(grid.CanPlaceFootprint(new GridPos(9, 9), new Footprint(2, 2), out var cells));
        Assert.Empty(cells);
    }

    [Fact]
    public void F05_ClearOccupancy_WithOwner_ClearsCellsForPlacement()
    {
        var grid = new MapGrid(64, 64);
        var origin = new GridPos(10, 10);
        var fp = new Footprint(2, 2);
        grid.SetOccupancy(origin, fp, 7);

        grid.ClearOccupancy(origin, fp, 7);

        Assert.True(grid.CanPlaceFootprint(origin, fp, out var cells));
        Assert.Equal(4, cells.Length);
        Assert.All(cells, cell => Assert.Equal(0, grid.Get(cell).OccupantId));
    }

    [Fact]
    public void F06_ClearOccupancy_WithWrongOwner_DoesNotClear()
    {
        var grid = new MapGrid(64, 64);
        var origin = new GridPos(10, 10);
        var fp = new Footprint(2, 2);
        grid.SetOccupancy(origin, fp, 7);

        grid.ClearOccupancy(origin, fp, 99);

        Assert.False(grid.CanPlaceFootprint(origin, fp, out var cells));
        Assert.Empty(cells);
        for (var dy = 0; dy < fp.Height; dy++)
        {
            for (var dx = 0; dx < fp.Width; dx++)
            {
                Assert.Equal(7, grid.Get(new GridPos(origin.X + dx, origin.Y + dy)).OccupantId);
            }
        }
    }
}
