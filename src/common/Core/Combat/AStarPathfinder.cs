using RedAlert.Protocol;

namespace RedAlert.Core;

public static class AStarPathfinder
{
    private static readonly (int Dx, int Dy)[] Directions =
    {
        (0, -1),
        (1, 0),
        (0, 1),
        (-1, 0),
    };

    public static bool TryFindPath(MapGrid grid, GridPos start, GridPos goal, out GridPos[] path)
    {
        ArgumentNullException.ThrowIfNull(grid);
        path = Array.Empty<GridPos>();

        if (!IsPassable(grid, start) || !IsPassable(grid, goal)) return false;
        if (start == goal)
        {
            path = new[] { start };
            return true;
        }

        var width = grid.Width;
        var cellCount = width * grid.Height;
        var startIndex = ToIndex(start, width);
        var goalIndex = ToIndex(goal, width);

        var gScore = new int[cellCount];
        var parent = new int[cellCount];
        var closed = new bool[cellCount];
        Array.Fill(gScore, int.MaxValue);
        Array.Fill(parent, -1);

        var open = new PriorityQueue<int, (int F, int G, int Index)>();
        gScore[startIndex] = 0;
        open.Enqueue(startIndex, (Heuristic(start, goal), 0, startIndex));

        while (open.Count > 0)
        {
            var current = open.Dequeue();
            if (closed[current]) continue;
            if (current == goalIndex)
            {
                path = Reconstruct(parent, current, width);
                return true;
            }

            closed[current] = true;
            var currentX = current % width;
            var currentY = current / width;
            var currentG = gScore[current];

            foreach (var (dx, dy) in Directions)
            {
                var next = new GridPos(currentX + dx, currentY + dy);
                if (!grid.InBounds(next) || !IsPassable(grid, next)) continue;

                var nextIndex = ToIndex(next, width);
                if (closed[nextIndex]) continue;

                var tentativeG = currentG + 1;
                if (tentativeG >= gScore[nextIndex]) continue;

                gScore[nextIndex] = tentativeG;
                parent[nextIndex] = current;
                var f = tentativeG + Heuristic(next, goal);
                open.Enqueue(nextIndex, (f, tentativeG, nextIndex));
            }
        }

        return false;
    }

    private static bool IsPassable(MapGrid grid, GridPos p)
    {
        if (!grid.InBounds(p) || !grid.IsWalkable(p)) return false;
        return grid.Get(p).OccupantId == 0;
    }

    private static int ToIndex(GridPos p, int width) => p.Y * width + p.X;

    private static int Heuristic(GridPos a, GridPos b) => Math.Abs(a.X - b.X) + Math.Abs(a.Y - b.Y);

    private static GridPos[] Reconstruct(int[] parent, int goalIndex, int width)
    {
        var reversed = new List<GridPos>();
        for (var current = goalIndex; current != -1; current = parent[current])
        {
            reversed.Add(new GridPos(current % width, current / width));
        }

        reversed.Reverse();
        return reversed.ToArray();
    }
}
