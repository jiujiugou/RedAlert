using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class GridTests
{
    [Fact]
    public void G01_New64x64Grid_InitializesAllCells()
    {
        var grid = new MapGrid(64, 64);

        Assert.Equal(64, grid.Width);
        Assert.Equal(64, grid.Height);
        Assert.Equal(4096, grid.Cells.Length);
        Assert.All(grid.Cells, cell =>
        {
            Assert.Equal(CellFlags.Walkable | CellFlags.Buildable, cell.Flags);
            Assert.Equal(0, cell.OccupantId);
        });
    }

    [Fact]
    public void G02_InBounds_FirstAndLastCell_AreTrue()
    {
        var grid = new MapGrid(64, 64);

        Assert.True(grid.InBounds(new GridPos(0, 0)));
        Assert.True(grid.InBounds(new GridPos(63, 63)));
    }

    [Fact]
    public void G03_InBounds_NegativeAndPastEdge_AreFalse()
    {
        var grid = new MapGrid(64, 64);

        Assert.False(grid.InBounds(new GridPos(-1, 0)));
        Assert.False(grid.InBounds(new GridPos(64, 0)));
        Assert.False(grid.InBounds(new GridPos(0, 64)));
    }

    [Fact]
    public void G04_Get_UsesRowMajorIndexing()
    {
        var grid = new MapGrid(64, 64);

        for (var y = 0; y < grid.Height; y++)
        {
            for (var x = 0; x < grid.Width; x++)
            {
                grid.SetOccupancy(new GridPos(x, y), new Footprint(1, 1), y * grid.Width + x + 1);
            }
        }

        for (var y = 0; y < grid.Height; y++)
        {
            for (var x = 0; x < grid.Width; x++)
            {
                var expected = y * grid.Width + x + 1;
                Assert.Equal(expected, grid.Get(new GridPos(x, y)).OccupantId);
                Assert.Equal(expected, grid.Cells[y * grid.Width + x].OccupantId);
            }
        }
    }

    [Fact]
    public void G05_SetCellFlags_ReplacesFlags()
    {
        var grid = new MapGrid(64, 64);
        var p = new GridPos(5, 5);

        grid.SetCellFlags(p, CellFlags.Walkable);

        Assert.True(grid.IsWalkable(p));
        Assert.False(grid.IsBuildable(p));
    }

    [Fact]
    public void G06_BlockedAndWater_AreNotWalkableOrBuildable()
    {
        var grid = new MapGrid(64, 64);
        var p = new GridPos(5, 5);

        grid.SetCellFlags(p, CellFlags.Blocked | CellFlags.Water);

        Assert.False(grid.IsWalkable(p));
        Assert.False(grid.IsBuildable(p));
    }
}
