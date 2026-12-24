using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class PathfindingTests
{
    [Fact]
    public void P01_EmptyGrid_ReturnsShortestPathIncludingEndpoints()
    {
        var grid = new MapGrid(64, 64);

        var found = AStarPathfinder.TryFindPath(grid, new GridPos(0, 0), new GridPos(3, 4), out var path);

        Assert.True(found);
        Assert.Equal(8, path.Length);
        AssertLegalPath(grid, new GridPos(0, 0), new GridPos(3, 4), path);
    }

    [Fact]
    public void P02_StartEqualsGoal_ReturnsSingleCellPath()
    {
        var grid = new MapGrid(64, 64);
        var cell = new GridPos(7, 9);

        var found = AStarPathfinder.TryFindPath(grid, cell, cell, out var path);

        Assert.True(found);
        Assert.Equal(new[] { cell }, path);
    }

    [Fact]
    public void P03_WallWithSingleGap_PathCrossesGap()
    {
        var grid = new MapGrid(9, 9);
        for (var y = 0; y < grid.Height; y++)
        {
            if (y != 6) grid.SetCellFlags(new GridPos(4, y), CellFlags.Blocked);
        }

        var found = AStarPathfinder.TryFindPath(grid, new GridPos(1, 2), new GridPos(7, 2), out var path);

        Assert.True(found);
        Assert.Contains(new GridPos(4, 6), path);
        AssertLegalPath(grid, new GridPos(1, 2), new GridPos(7, 2), path);
    }

    [Fact]
    public void P04_EnclosedGoal_ReturnsFalseWithEmptyPath()
    {
        var grid = new MapGrid(9, 9);
        grid.SetCellFlags(new GridPos(5, 4), CellFlags.Blocked);
        grid.SetCellFlags(new GridPos(5, 6), CellFlags.Blocked);
        grid.SetCellFlags(new GridPos(4, 5), CellFlags.Blocked);
        grid.SetCellFlags(new GridPos(6, 5), CellFlags.Blocked);

        var found = AStarPathfinder.TryFindPath(grid, new GridPos(1, 1), new GridPos(5, 5), out var path);

        Assert.False(found);
        Assert.Empty(path);
    }

    [Fact]
    public void P05_InvalidGoal_ReturnsFalseWithEmptyPath()
    {
        var grid = new MapGrid(64, 64);

        var outOfBounds = AStarPathfinder.TryFindPath(grid, new GridPos(0, 0), new GridPos(64, 0), out var path);
        Assert.False(outOfBounds);
        Assert.Empty(path);

        grid.SetCellFlags(new GridPos(3, 3), CellFlags.Blocked);
        var blockedGoal = AStarPathfinder.TryFindPath(grid, new GridPos(0, 0), new GridPos(3, 3), out path);
        Assert.False(blockedGoal);
        Assert.Empty(path);
    }

    [Fact]
    public void P06_RepeatedCalls_ReturnIdenticalPaths()
    {
        var grid = new MapGrid(64, 64);
        var start = new GridPos(0, 0);
        var goal = new GridPos(20, 15);
        Assert.True(AStarPathfinder.TryFindPath(grid, start, goal, out var expected));

        for (var i = 0; i < 100; i++)
        {
            Assert.True(AStarPathfinder.TryFindPath(grid, start, goal, out var path));
            Assert.Equal(expected, path);
        }
    }

    [Fact]
    public void P07_SymmetricMap_SwappedStartAndGoal_ReturnsLegalPathsOfEqualLength()
    {
        var grid = new MapGrid(9, 9);
        for (var y = 0; y < grid.Height; y++)
        {
            if (y != 4) grid.SetCellFlags(new GridPos(4, y), CellFlags.Blocked);
        }

        var start = new GridPos(1, 4);
        var goal = new GridPos(7, 4);
        Assert.True(AStarPathfinder.TryFindPath(grid, start, goal, out var forward));
        Assert.True(AStarPathfinder.TryFindPath(grid, goal, start, out var backward));

        Assert.Equal(forward.Length, backward.Length);
        AssertLegalPath(grid, start, goal, forward);
        AssertLegalPath(grid, goal, start, backward);
    }

    private static void AssertLegalPath(MapGrid grid, GridPos start, GridPos goal, GridPos[] path)
    {
        Assert.NotEmpty(path);
        Assert.Equal(start, path[0]);
        Assert.Equal(goal, path[^1]);
        for (var i = 1; i < path.Length; i++)
        {
            Assert.Equal(1, Manhattan(path[i - 1], path[i]));
        }

        Assert.All(path, cell =>
        {
            Assert.True(grid.InBounds(cell));
            Assert.True(grid.IsWalkable(cell));
            Assert.Equal(0, grid.Get(cell).OccupantId);
        });
    }

    private static int Manhattan(GridPos a, GridPos b) => Math.Abs(a.X - b.X) + Math.Abs(a.Y - b.Y);
}
