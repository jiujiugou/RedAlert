using System.Collections.Generic;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class EntityView : Node3D
{
    private const float UnitHeight = 1.2f;
    private const float BuildingHeight = 2.4f;

    private static readonly Color UnitColor = new Color(0.20f, 0.45f, 0.95f);
    private static readonly Color UnitSelectedColor = new Color(1.0f, 0.80f, 0.15f);
    private static readonly Color SelectionColor = new Color(0.25f, 1.0f, 0.95f);
    private static readonly Color YardColor = new Color(0.75f, 0.62f, 0.32f);
    private static readonly Color BuildingColor = new Color(0.82f, 0.82f, 0.86f);

    private readonly Dictionary<int, MeshInstance3D> _unitViews = new();
    private readonly Dictionary<int, MeshInstance3D> _buildingViews = new();

    private BoxMesh _unitMesh = null!;
    private BoxMesh _buildingMesh = null!;
    private BoxMesh _selectionMesh = null!;
    private StandardMaterial3D _unitMaterial = null!;
    private StandardMaterial3D _unitSelectedMaterial = null!;
    private StandardMaterial3D _selectionMaterial = null!;
    private StandardMaterial3D _yardMaterial = null!;
    private StandardMaterial3D _buildingMaterial = null!;

    public override void _Ready()
    {
        _unitMesh = new BoxMesh
        {
            Size = new Vector3(
                GrayboxConstants.CellSizeM * 0.58f,
                UnitHeight,
                GrayboxConstants.CellSizeM * 0.58f),
        };
        _buildingMesh = new BoxMesh { Size = Vector3.One };
        _selectionMesh = new BoxMesh
        {
            Size = new Vector3(
                GrayboxConstants.CellSizeM * 0.88f,
                0.08f,
                GrayboxConstants.CellSizeM * 0.88f),
        };

        _unitMaterial = CreateMaterial(UnitColor);
        _unitSelectedMaterial = CreateMaterial(UnitSelectedColor);
        _selectionMaterial = CreateMaterial(SelectionColor);
        _yardMaterial = CreateMaterial(YardColor);
        _buildingMaterial = CreateMaterial(BuildingColor);
    }

    public void UpdateView(SimulationSnapshot snapshot, float alpha, IReadOnlySet<int> selectedIds)
    {
        var cellSize = GrayboxConstants.CellSizeM;
        var t = Mathf.Clamp(alpha, 0f, 1f);
        var activeUnits = new HashSet<int>();
        foreach (var unit in snapshot.Units)
        {
            activeUnits.Add(unit.Id);
            if (!_unitViews.TryGetValue(unit.Id, out var view))
            {
                view = CreateUnitView(unit.Id);
                _unitViews.Add(unit.Id, view);
            }

            view.Position = new Vector3(
                (Mathf.Lerp(unit.PrevCell.X, unit.Cell.X, t) + 0.5f) * cellSize,
                UnitHeight * 0.5f,
                (Mathf.Lerp(unit.PrevCell.Y, unit.Cell.Y, t) + 0.5f) * cellSize);

            var selected = selectedIds.Contains(unit.Id);
            view.MaterialOverride = selected ? _unitSelectedMaterial : _unitMaterial;
            var marker = view.GetNodeOrNull<MeshInstance3D>("Selection");
            if (marker is not null)
            {
                marker.Visible = selected;
            }
        }

        RemoveMissing(_unitViews, activeUnits);

        var activeBuildings = new HashSet<int>();
        foreach (var building in snapshot.Buildings)
        {
            activeBuildings.Add(building.Id);
            if (!_buildingViews.TryGetValue(building.Id, out var view))
            {
                view = CreateBuildingView(building.Id);
                _buildingViews.Add(building.Id, view);
            }

            view.Position = new Vector3(
                (building.Origin.X + building.Footprint.Width * 0.5f) * cellSize,
                BuildingHeight * 0.5f,
                (building.Origin.Y + building.Footprint.Height * 0.5f) * cellSize);
            view.Scale = new Vector3(
                building.Footprint.Width * cellSize * 0.9f,
                BuildingHeight,
                building.Footprint.Height * cellSize * 0.9f);
            view.MaterialOverride = building.TypeId == GrayboxConstants.ConstructionYardTypeId
                ? _yardMaterial
                : _buildingMaterial;
        }

        RemoveMissing(_buildingViews, activeBuildings);
    }

    private MeshInstance3D CreateUnitView(int id)
    {
        var view = new MeshInstance3D
        {
            Name = $"Unit_{id}",
            Mesh = _unitMesh,
            MaterialOverride = _unitMaterial,
        };
        var marker = new MeshInstance3D
        {
            Name = "Selection",
            Mesh = _selectionMesh,
            MaterialOverride = _selectionMaterial,
            Position = new Vector3(0f, -UnitHeight * 0.5f + 0.05f, 0f),
            Visible = false,
        };
        view.AddChild(marker);
        AddChild(view);
        return view;
    }

    private MeshInstance3D CreateBuildingView(int id)
    {
        var view = new MeshInstance3D
        {
            Name = $"Building_{id}",
            Mesh = _buildingMesh,
            MaterialOverride = _buildingMaterial,
        };
        AddChild(view);
        return view;
    }

    private static void RemoveMissing(
        Dictionary<int, MeshInstance3D> views,
        HashSet<int> activeIds)
    {
        List<int>? staleIds = null;
        foreach (var id in views.Keys)
        {
            if (!activeIds.Contains(id))
            {
                staleIds ??= new List<int>();
                staleIds.Add(id);
            }
        }

        if (staleIds is null) return;
        foreach (var id in staleIds)
        {
            var view = views[id];
            views.Remove(id);
            view.QueueFree();
        }
    }

    private static StandardMaterial3D CreateMaterial(Color color)
    {
        return new StandardMaterial3D
        {
            AlbedoColor = color,
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
        };
    }
}
