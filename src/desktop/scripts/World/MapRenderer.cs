using System;
using System.Collections.Generic;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class MapRenderer : Node3D
{
    private const int ChunkSize = 16;

    private static readonly Color TerrainLight = new Color(0.22f, 0.38f, 0.23f);
    private static readonly Color TerrainDark = new Color(0.18f, 0.33f, 0.20f);
    private static readonly Color BlockedColor = new Color(0.26f, 0.22f, 0.18f);

    private MultiMeshInstance3D _blockedOverlay = null!;
    private BoxMesh _blockedMesh = null!;
    private GridPos[] _lastBlocked = Array.Empty<GridPos>();

    public void Initialize(SimulationSnapshot initial)
    {
        var terrainMaterial = new StandardMaterial3D
        {
            AlbedoColor = Colors.White,
            VertexColorUseAsAlbedo = true,
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };

        var columns = (initial.MapWidth + ChunkSize - 1) / ChunkSize;
        var rows = (initial.MapHeight + ChunkSize - 1) / ChunkSize;
        for (var cy = 0; cy < rows; cy++)
        {
            for (var cx = 0; cx < columns; cx++)
            {
                var x0 = cx * ChunkSize;
                var y0 = cy * ChunkSize;
                var x1 = Math.Min(x0 + ChunkSize, initial.MapWidth);
                var y1 = Math.Min(y0 + ChunkSize, initial.MapHeight);
                var chunk = new MeshInstance3D
                {
                    Name = $"TerrainChunk_{cx}_{cy}",
                    Mesh = BuildChunkMesh(x0, y0, x1, y1),
                    MaterialOverride = terrainMaterial,
                    CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
                };
                AddChild(chunk);
            }
        }

        var blockedMaterial = new StandardMaterial3D
        {
            AlbedoColor = BlockedColor,
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
        };
        _blockedMesh = new BoxMesh
        {
            Size = new Vector3(
                GrayboxConstants.CellSizeM * 0.92f,
                0.12f,
                GrayboxConstants.CellSizeM * 0.92f),
        };
        _blockedOverlay = new MultiMeshInstance3D
        {
            Name = "BlockedOverlay",
            MaterialOverride = blockedMaterial,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        AddChild(_blockedOverlay);

        RebuildBlockedOverlay(initial.BlockedCells);
    }

    public void UpdateSnapshot(SimulationSnapshot snapshot)
    {
        if (!SameCells(_lastBlocked, snapshot.BlockedCells))
        {
            RebuildBlockedOverlay(snapshot.BlockedCells);
        }
    }

    private ArrayMesh BuildChunkMesh(int x0, int y0, int x1, int y1)
    {
        var cellSize = GrayboxConstants.CellSizeM;
        var surface = new SurfaceTool();
        surface.Begin(Mesh.PrimitiveType.Triangles);

        for (var y = y0; y < y1; y++)
        {
            for (var x = x0; x < x1; x++)
            {
                var color = ((x + y) & 1) == 0 ? TerrainLight : TerrainDark;
                var wx = x * cellSize;
                var wz = y * cellSize;
                var p0 = new Vector3(wx, 0f, wz);
                var p1 = new Vector3(wx + cellSize, 0f, wz);
                var p2 = new Vector3(wx + cellSize, 0f, wz + cellSize);
                var p3 = new Vector3(wx, 0f, wz + cellSize);

                AddVertex(surface, p0, color);
                AddVertex(surface, p1, color);
                AddVertex(surface, p2, color);
                AddVertex(surface, p0, color);
                AddVertex(surface, p2, color);
                AddVertex(surface, p3, color);
            }
        }

        return surface.Commit();
    }

    private static void AddVertex(SurfaceTool surface, Vector3 position, Color color)
    {
        surface.SetNormal(Vector3.Up);
        surface.SetColor(color);
        surface.AddVertex(position);
    }

    private void RebuildBlockedOverlay(GridPos[] blockedCells)
    {
        var cellSize = GrayboxConstants.CellSizeM;
        var multiMesh = new MultiMesh
        {
            TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
            Mesh = _blockedMesh,
            InstanceCount = blockedCells.Length,
        };

        for (var i = 0; i < blockedCells.Length; i++)
        {
            var cell = blockedCells[i];
            var position = new Vector3(
                (cell.X + 0.5f) * cellSize,
                0.06f,
                (cell.Y + 0.5f) * cellSize);
            multiMesh.SetInstanceTransform(i, new Transform3D(Basis.Identity, position));
        }

        _blockedOverlay.Multimesh = multiMesh;
        _blockedOverlay.Visible = blockedCells.Length > 0;

        _lastBlocked = new GridPos[blockedCells.Length];
        blockedCells.CopyTo(_lastBlocked, 0);
    }

    private static bool SameCells(GridPos[] left, GridPos[] right)
    {
        if (left.Length != right.Length) return false;
        for (var i = 0; i < left.Length; i++)
        {
            if (left[i] != right[i]) return false;
        }

        return true;
    }
}
