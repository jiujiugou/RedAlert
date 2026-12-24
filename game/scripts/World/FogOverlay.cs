using System;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class FogOverlay : Node3D
{
    private const double FogRebuildInterval = 0.15;

    private readonly PlaneMesh _tileMesh = new()
    {
        Size = new Vector2(
            GrayboxConstants.CellSizeM * 1.02f,
            GrayboxConstants.CellSizeM * 1.02f),
    };

    private MultiMeshInstance3D _unexplored = null!;
    private MultiMeshInstance3D _shrouded = null!;
    private MultiMesh? _unexploredMultiMesh;
    private MultiMesh? _shroudedMultiMesh;
    private int _width;
    private int _height;
    private ulong _lastSignature;
    private double _rebuildTimer;
    private bool _initialized;

    public override void _Ready()
    {
        var unexploredMaterial = new StandardMaterial3D
        {
            AlbedoColor = new Color(0.01f, 0.02f, 0.03f, 0.94f),
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
            Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };
        var shroudedMaterial = new StandardMaterial3D
        {
            AlbedoColor = new Color(0.02f, 0.04f, 0.06f, 0.52f),
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
            Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };

        _unexplored = new MultiMeshInstance3D
        {
            Name = "UnexploredFog",
            MaterialOverride = unexploredMaterial,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        _shrouded = new MultiMeshInstance3D
        {
            Name = "ShroudedFog",
            MaterialOverride = shroudedMaterial,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        AddChild(_unexplored);
        AddChild(_shrouded);
    }

    public void UpdateVisibility(SimulationSnapshot snapshot, double delta = 0.0)
    {
        if (!_initialized || _width != snapshot.MapWidth || _height != snapshot.MapHeight)
        {
            _width = snapshot.MapWidth;
            _height = snapshot.MapHeight;
            _lastSignature = 0;
            _rebuildTimer = 0;
            _unexploredMultiMesh = null;
            _shroudedMultiMesh = null;
            _initialized = true;
        }

        var visibility = snapshot.Visibility;
        if (visibility is null)
        {
            _unexplored.Visible = false;
            _shrouded.Visible = false;
            _lastSignature = 0;
            return;
        }

        _rebuildTimer += delta;
        var signature = ComputeSignature(visibility.Value.VisibleCells, visibility.Value.ExploredCells);
        if (signature == _lastSignature) return;
        if (_lastSignature != 0 && _rebuildTimer < FogRebuildInterval) return;
        _lastSignature = signature;
        _rebuildTimer = 0;

        var visible = new bool[_width * _height];
        var explored = new bool[_width * _height];
        foreach (var cell in visibility.Value.VisibleCells)
        {
            if (InBounds(cell)) visible[cell.Y * _width + cell.X] = true;
        }

        foreach (var cell in visibility.Value.ExploredCells)
        {
            if (InBounds(cell)) explored[cell.Y * _width + cell.X] = true;
        }

        var unexploredCount = 0;
        var shroudedCount = 0;
        for (var i = 0; i < visible.Length; i++)
        {
            if (!explored[i]) unexploredCount++;
            else if (!visible[i]) shroudedCount++;
        }

        if (_unexploredMultiMesh is null)
        {
            _unexploredMultiMesh = new MultiMesh
            {
                TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
                Mesh = _tileMesh,
            };
            _unexplored.Multimesh = _unexploredMultiMesh;
        }

        if (_shroudedMultiMesh is null)
        {
            _shroudedMultiMesh = new MultiMesh
            {
                TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
                Mesh = _tileMesh,
            };
            _shrouded.Multimesh = _shroudedMultiMesh;
        }

        _unexploredMultiMesh.InstanceCount = unexploredCount;
        _shroudedMultiMesh.InstanceCount = shroudedCount;
        var unexploredMesh = _unexploredMultiMesh;
        var shroudedMesh = _shroudedMultiMesh;

        var tileBasis = Basis.Identity;
        var unexploredIndex = 0;
        var shroudedIndex = 0;
        for (var y = 0; y < _height; y++)
        {
            for (var x = 0; x < _width; x++)
            {
                var index = y * _width + x;
                if (explored[index] && visible[index]) continue;
                var position = new Vector3(
                    (x + 0.5f) * GrayboxConstants.CellSizeM,
                    0.42f,
                    (y + 0.5f) * GrayboxConstants.CellSizeM);
                var transform = new Transform3D(tileBasis, position);
                if (!explored[index])
                {
                    unexploredMesh.SetInstanceTransform(unexploredIndex++, transform);
                }
                else
                {
                    shroudedMesh.SetInstanceTransform(shroudedIndex++, transform);
                }
            }
        }

        _unexplored.Visible = unexploredCount > 0;
        _shrouded.Visible = shroudedCount > 0;
    }

    public void Clear()
    {
        _lastSignature = 0;
        _rebuildTimer = 0;
        _unexplored.Visible = false;
        _shrouded.Visible = false;
    }

    private bool InBounds(GridPos cell) =>
        cell.X >= 0 && cell.X < _width && cell.Y >= 0 && cell.Y < _height;

    private static ulong ComputeSignature(GridPos[] visibleCells, GridPos[] exploredCells)
    {
        const ulong offset = 14695981039346656037UL;
        const ulong prime = 1099511628211UL;
        var hash = offset;
        for (var i = 0; i < visibleCells.Length; i++)
        {
            var cell = visibleCells[i];
            hash = (hash ^ (uint)(cell.Y * 512 + cell.X)) * prime;
        }

        hash = (hash ^ 0x9E3779B97F4A7C15UL) * prime;
        for (var i = 0; i < exploredCells.Length; i++)
        {
            var cell = exploredCells[i];
            hash = (hash ^ (uint)(cell.Y * 512 + cell.X)) * prime;
        }

        return hash;
    }
}
