using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class EntityView : Node3D
{
    private static readonly Color SelectionColor = new Color(0.25f, 1.0f, 0.95f);
    private static readonly Color OreColor = new Color(0.98f, 0.73f, 0.12f);
    private static readonly Color BarBackgroundColor = new Color(0.05f, 0.06f, 0.07f);
    private static readonly Color ProgressColor = new Color(1.0f, 0.82f, 0.20f);
    private static readonly Color FallbackUnitColor = new Color(0.20f, 0.45f, 0.95f);
    private static readonly Color FallbackBuildingColor = new Color(0.82f, 0.82f, 0.86f);
    private static readonly HashSet<string> InfantryTypes = new(StringComparer.Ordinal)
    {
        "a_rifleman",
        "a_rocket",
        "a_grenadier",
    };
    private const float BuildingPopDuration = 0.28f;

    private readonly Dictionary<int, UnitVisual> _unitViews = new();
    private readonly Dictionary<int, BuildingVisual> _buildingViews = new();
    private readonly Dictionary<string, ProgressVisual> _progressViews = new(StringComparer.Ordinal);

    private AssetLoader _assetLoader = null!;
    private RulesDatabase _rules = null!;
    private PresentationFx? _fx;
    private float _animTime;
    public bool AnimationPaused { get; set; }
    private BoxMesh _selectionMesh = null!;
    private BoxMesh _barMesh = null!;
    private BoxMesh _oreMesh = null!;
    private BoxMesh _fallbackMesh = null!;
    private StandardMaterial3D _selectionMaterial = null!;
    private StandardMaterial3D _oreMaterial = null!;
    private StandardMaterial3D _barBackgroundMaterial = null!;
    private StandardMaterial3D _progressMaterial = null!;
    private StandardMaterial3D _fallbackUnitMaterial = null!;
    private StandardMaterial3D _fallbackBuildingMaterial = null!;
    private MultiMeshInstance3D _oreOverlay = null!;
    private Label3D _lowPowerLabel = null!;
    private GridPos[] _lastOreCells = Array.Empty<GridPos>();
    private bool _oreBuilt;

    public void Configure(AssetLoader assetLoader, RulesDatabase rules, PresentationFx? fx = null)
    {
        _assetLoader = assetLoader;
        _rules = rules;
        _fx = fx;
    }

    public void HandleEvents(IReadOnlyList<SimulationEvent> events)
    {
        if (_fx is null) return;
        foreach (var simulationEvent in events)
        {
            switch (simulationEvent.Kind)
            {
                case "weapon_fired":
                    HandleWeaponFired(simulationEvent.EntityId);
                    break;
                case "entity_destroyed":
                    HandleEntityDestroyed(simulationEvent.EntityId, simulationEvent.Detail);
                    break;
                case "production_completed":
                    if (_rules.Buildings.ContainsKey(simulationEvent.Detail) &&
                        _buildingViews.TryGetValue(simulationEvent.EntityId, out var completed))
                    {
                        completed.PopTimer = BuildingPopDuration;
                    }

                    break;
            }
        }
    }

    public override void _Process(double delta)
    {
        if (AnimationPaused) return;
        var dt = (float)delta;
        _animTime += dt;

        foreach (var visual in _unitViews.Values)
        {
            if (visual.Recoil > 0f)
            {
                visual.Recoil = Mathf.Max(0f, visual.Recoil - dt * 4.5f);
            }

            var bob = 0f;
            var pitch = 0f;
            var roll = 0f;
            if (visual.Moving)
            {
                if (visual.IsInfantry)
                {
                    bob = Mathf.Abs(Mathf.Sin(_animTime * 9f + visual.Phase)) * 0.16f;
                }
                else
                {
                    bob = Mathf.Sin(_animTime * 12f + visual.Phase) * 0.035f;
                    pitch = Mathf.Sin(_animTime * 11f + visual.Phase) * 0.035f;
                    roll = Mathf.Sin(_animTime * 8f + visual.Phase) * 0.025f;
                }
            }

            visual.Model.Position = new Vector3(-visual.Recoil * 0.28f, bob, 0f);
            visual.Model.Rotation = new Vector3(pitch, 0f, roll);
        }

        foreach (var visual in _buildingViews.Values)
        {
            if (visual.PopTimer <= 0f) continue;
            visual.PopTimer = Mathf.Max(0f, visual.PopTimer - dt);
            var progress = 1f - visual.PopTimer / BuildingPopDuration;
            var factor = 0.80f + 0.20f * Mathf.Sin(progress * Mathf.Pi * 0.5f);
            factor += 0.05f * Mathf.Sin(progress * Mathf.Pi) * (1f - progress);
            visual.Model.Scale = visual.PopTimer <= 0f
                ? visual.BaseScale
                : visual.BaseScale * factor;
        }
    }

    private void HandleWeaponFired(int attackerId)
    {
        if (_unitViews.TryGetValue(attackerId, out var unitVisual))
        {
            var forward = new Vector3(
                Mathf.Cos(unitVisual.Yaw),
                0f,
                -Mathf.Sin(unitVisual.Yaw));
            var position = unitVisual.Root.Position +
                           new Vector3(0f, unitVisual.ModelHeight * 0.65f, 0f) +
                           forward * (GrayboxConstants.CellSizeM * 0.42f);
            _fx!.SpawnFlash(position);
            unitVisual.Recoil = 1f;
            return;
        }

        if (_buildingViews.TryGetValue(attackerId, out var buildingVisual))
        {
            var position = buildingVisual.Root.Position +
                           new Vector3(0f, buildingVisual.ModelHeight * 0.65f, 0f);
            _fx!.SpawnFlash(position);
        }
    }

    private void HandleEntityDestroyed(int entityId, string typeId)
    {
        Vector3 position;
        if (_unitViews.TryGetValue(entityId, out var unitVisual))
        {
            position = unitVisual.Root.Position + new Vector3(0f, unitVisual.ModelHeight * 0.4f, 0f);
        }
        else if (_buildingViews.TryGetValue(entityId, out var buildingVisual))
        {
            position = buildingVisual.Root.Position + new Vector3(0f, buildingVisual.ModelHeight * 0.4f, 0f);
        }
        else
        {
            return;
        }

        var size = _rules.Buildings.ContainsKey(typeId)
            ? "large"
            : typeId is "a_light_tank" or "a_medium_tank" or "a_ore_truck"
                ? "medium"
                : "small";
        _fx!.SpawnExplosion(size, position);
    }

    public override void _Ready()
    {
        _selectionMesh = new BoxMesh
        {
            Size = new Vector3(
                GrayboxConstants.CellSizeM * 0.90f,
                0.08f,
                GrayboxConstants.CellSizeM * 0.90f),
        };
        _barMesh = new BoxMesh { Size = Vector3.One };
        _fallbackMesh = new BoxMesh { Size = Vector3.One };
        _oreMesh = new BoxMesh
        {
            Size = new Vector3(
                GrayboxConstants.CellSizeM * 0.84f,
                0.05f,
                GrayboxConstants.CellSizeM * 0.84f),
        };

        _selectionMaterial = CreateUnshadedMaterial(SelectionColor);
        _oreMaterial = CreateUnshadedMaterial(OreColor);
        _barBackgroundMaterial = CreateUnshadedMaterial(BarBackgroundColor);
        _progressMaterial = CreateUnshadedMaterial(ProgressColor);
        _fallbackUnitMaterial = CreateUnshadedMaterial(FallbackUnitColor);
        _fallbackBuildingMaterial = CreateUnshadedMaterial(FallbackBuildingColor);

        _oreOverlay = new MultiMeshInstance3D
        {
            Name = "OreCells",
            MaterialOverride = _oreMaterial,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        AddChild(_oreOverlay);

        _lowPowerLabel = new Label3D
        {
            Name = "LowPowerWorldHint",
            Text = "LOW POWER",
            PixelSize = 0.02f,
            FontSize = 48,
            Modulate = new Color(1.0f, 0.55f, 0.10f),
            OutlineModulate = Colors.Black,
            OutlineSize = 10,
            Billboard = BaseMaterial3D.BillboardModeEnum.Enabled,
            NoDepthTest = true,
            Visible = false,
        };
        AddChild(_lowPowerLabel);
    }

    public void UpdateView(
        SimulationSnapshot snapshot,
        float alpha,
        IReadOnlySet<int> selectedIds,
        int selectedBuildingId)
    {
        UpdateUnits(snapshot, alpha, selectedIds);
        UpdateBuildings(snapshot, selectedBuildingId);
        UpdateOreOverlay(snapshot.OreCells);
        UpdateProgressBars(snapshot);
        UpdateLowPowerHint(snapshot);
    }

    private void UpdateUnits(SimulationSnapshot snapshot, float alpha, IReadOnlySet<int> selectedIds)
    {
        var cellSize = GrayboxConstants.CellSizeM;
        var t = Mathf.Clamp(alpha, 0f, 1f);
        var activeUnits = new HashSet<int>();
        foreach (var unit in snapshot.Units)
        {
            activeUnits.Add(unit.Id);
            if (!_unitViews.TryGetValue(unit.Id, out var visual))
            {
                visual = CreateUnitView(unit);
                _unitViews.Add(unit.Id, visual);
            }

            var x = (Mathf.Lerp(unit.PrevCell.X, unit.Cell.X, t) + 0.5f) * cellSize;
            var z = (Mathf.Lerp(unit.PrevCell.Y, unit.Cell.Y, t) + 0.5f) * cellSize;
            var dx = unit.Cell.X - unit.PrevCell.X;
            var dz = unit.Cell.Y - unit.PrevCell.Y;
            visual.Moving = dx != 0 || dz != 0;
            if (visual.Moving)
            {
                visual.Yaw = Mathf.Atan2(-dz, dx);
            }

            visual.Root.Position = new Vector3(x, 0f, z);
            visual.Root.Rotation = new Vector3(0f, visual.Yaw, 0f);
            var selected = selectedIds.Contains(unit.Id);
            if (visual.Selection.Visible != selected)
            {
                visual.Selection.Visible = selected;
            }

            var capacity = _rules.Units.TryGetValue(unit.TypeId, out var unitSpec)
                ? unitSpec.OreCapacity
                : 0;
            if (visual.LoadLabel.Visible != (capacity > 0))
            {
                visual.LoadLabel.Visible = capacity > 0;
            }

            if (capacity > 0)
            {
                var loadText = $"ORE {unit.OreLoad}/{capacity}";
                if (visual.LoadLabel.Text != loadText)
                {
                    visual.LoadLabel.Text = loadText;
                }
            }
        }

        RemoveMissingUnits(activeUnits);
    }

    private void UpdateBuildings(SimulationSnapshot snapshot, int selectedBuildingId)
    {
        var cellSize = GrayboxConstants.CellSizeM;
        var activeBuildings = new HashSet<int>();
        foreach (var building in snapshot.Buildings)
        {
            activeBuildings.Add(building.Id);
            if (!_buildingViews.TryGetValue(building.Id, out var visual))
            {
                visual = CreateBuildingView(building);
                _buildingViews.Add(building.Id, visual);
            }

            visual.Root.Position = new Vector3(
                (building.Origin.X + building.Footprint.Width * 0.5f) * cellSize,
                0f,
                (building.Origin.Y + building.Footprint.Height * 0.5f) * cellSize);
            visual.Selection.Visible = building.Id == selectedBuildingId;

            var ratio = building.MaxHp > 0
                ? Mathf.Clamp((float)building.Hp / building.MaxHp, 0f, 1f)
                : 0f;
            var fillWidth = Mathf.Max(0.001f, visual.BarWidth * ratio);
            visual.HealthFill.Scale = new Vector3(fillWidth, 0.22f, 0.52f);
            visual.HealthFill.Position = new Vector3(-(visual.BarWidth - fillWidth) * 0.5f, 0f, 0f);
            visual.HealthMaterial.AlbedoColor = HealthColor(ratio);
        }

        RemoveMissingBuildings(activeBuildings);
    }

    private void UpdateOreOverlay(GridPos[] oreCells)
    {
        if (_oreBuilt && SameCells(_lastOreCells, oreCells)) return;

        var cellSize = GrayboxConstants.CellSizeM;
        var multiMesh = new MultiMesh
        {
            TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
            Mesh = _oreMesh,
            InstanceCount = oreCells.Length,
        };

        for (var i = 0; i < oreCells.Length; i++)
        {
            var cell = oreCells[i];
            var position = new Vector3(
                (cell.X + 0.5f) * cellSize,
                0.025f,
                (cell.Y + 0.5f) * cellSize);
            multiMesh.SetInstanceTransform(i, new Transform3D(Basis.Identity, position));
        }

        _oreOverlay.Multimesh = multiMesh;
        _oreOverlay.Visible = oreCells.Length > 0;
        _lastOreCells = new GridPos[oreCells.Length];
        oreCells.CopyTo(_lastOreCells, 0);
        _oreBuilt = true;
    }

    private void UpdateProgressBars(SimulationSnapshot snapshot)
    {
        var activeQueues = new HashSet<string>(StringComparer.Ordinal);
        var stackByAnchor = new Dictionary<int, int>();
        foreach (var queue in snapshot.ProductionQueues)
        {
            activeQueues.Add(queue.QueueKey);
            if (!_progressViews.TryGetValue(queue.QueueKey, out var visual))
            {
                visual = CreateProgressView(queue.QueueKey);
                _progressViews.Add(queue.QueueKey, visual);
            }

            var anchor = FindProgressAnchor(queue.QueueKey, snapshot);
            if (anchor.Id == 0 || !_buildingViews.TryGetValue(anchor.Id, out var anchorVisual))
            {
                visual.Root.Visible = false;
                continue;
            }

            var stack = stackByAnchor.TryGetValue(anchor.Id, out var count) ? count : 0;
            stackByAnchor[anchor.Id] = stack + 1;

            var cellSize = GrayboxConstants.CellSizeM;
            var width = Mathf.Max(4f, anchor.Footprint.Width * cellSize * 0.8f);
            visual.Root.Position = anchorVisual.Root.Position + new Vector3(
                0f,
                anchorVisual.ModelHeight + 2.1f + stack * 0.55f,
                0f);
            visual.Root.Visible = true;

            var ratio = queue.TotalTicks > 0
                ? Mathf.Clamp((float)queue.ProgressTicks / queue.TotalTicks, 0f, 1f)
                : 1f;
            var fillWidth = Mathf.Max(0.001f, width * ratio);
            visual.Background.Scale = new Vector3(width, 0.22f, 0.54f);
            visual.Fill.MaterialOverride = _progressMaterial;
            visual.Fill.Scale = new Vector3(fillWidth, 0.26f, 0.58f);
            visual.Fill.Position = new Vector3(-(width - fillWidth) * 0.5f, 0f, 0f);
        }

        List<string>? staleQueues = null;
        foreach (var queueKey in _progressViews.Keys)
        {
            if (!activeQueues.Contains(queueKey))
            {
                staleQueues ??= new List<string>();
                staleQueues.Add(queueKey);
            }
        }

        if (staleQueues is null) return;
        foreach (var queueKey in staleQueues)
        {
            var visual = _progressViews[queueKey];
            _progressViews.Remove(queueKey);
            visual.Root.QueueFree();
        }
    }

    private void UpdateLowPowerHint(SimulationSnapshot snapshot)
    {
        var lowPower = snapshot.Resources.LowPower;
        if (!lowPower)
        {
            _lowPowerLabel.Visible = false;
            return;
        }

        var yard = FindBuilding(snapshot, b =>
            b.OwnerId == 0 && b.TypeId == GrayboxConstants.ConstructionYardTypeId);
        if (yard.Id == 0)
        {
            _lowPowerLabel.Visible = false;
            return;
        }

        var cellSize = GrayboxConstants.CellSizeM;
        var height = _buildingViews.TryGetValue(yard.Id, out var visual)
            ? visual.ModelHeight
            : _assetLoader.GetHeightMeters(yard.TypeId, 4f);
        _lowPowerLabel.Position = new Vector3(
            (yard.Origin.X + yard.Footprint.Width * 0.5f) * cellSize,
            height + 3.4f,
            (yard.Origin.Y + yard.Footprint.Height * 0.5f) * cellSize);
        _lowPowerLabel.Visible = true;
    }

    private UnitVisual CreateUnitView(UnitSnapshot unit)
    {
        var root = new Node3D { Name = $"Unit_{unit.Id}" };
        AddChild(root);

        var height = _assetLoader.GetHeightMeters(unit.TypeId, 1.8f);
        var model = _assetLoader.CreateInstance(unit.TypeId);
        if (model is null)
        {
            model = CreateFallbackModel(unit.TypeId, _fallbackUnitMaterial, height);
        }

        root.AddChild(model);

        var selection = new MeshInstance3D
        {
            Name = "Selection",
            Mesh = _selectionMesh,
            MaterialOverride = _selectionMaterial,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
            Position = new Vector3(0f, 0.06f, 0f),
            Visible = false,
        };
        root.AddChild(selection);

        var loadLabel = new Label3D
        {
            Name = "Load",
            Text = string.Empty,
            Position = new Vector3(0f, height + 0.8f, 0f),
            PixelSize = 0.01f,
            FontSize = 32,
            Modulate = new Color(1.0f, 0.86f, 0.35f),
            OutlineModulate = Colors.Black,
            OutlineSize = 8,
            Billboard = BaseMaterial3D.BillboardModeEnum.Enabled,
            NoDepthTest = true,
            Visible = false,
        };
        root.AddChild(loadLabel);

        return new UnitVisual
        {
            Root = root,
            Model = model,
            Selection = selection,
            LoadLabel = loadLabel,
            ModelHeight = height,
            IsInfantry = InfantryTypes.Contains(unit.TypeId),
            Phase = (unit.Id * 1.37f) % (Mathf.Pi * 2f),
        };
    }

    private BuildingVisual CreateBuildingView(BuildingSnapshot building)
    {
        var root = new Node3D { Name = $"Building_{building.Id}" };
        AddChild(root);

        var height = _assetLoader.GetHeightMeters(building.TypeId, 3f);
        var model = _assetLoader.CreateInstance(building.TypeId);
        if (model is null)
        {
            model = CreateFallbackModel(building.TypeId, _fallbackBuildingMaterial, height);
        }

        root.AddChild(model);

        var selection = new MeshInstance3D
        {
            Name = "Selection",
            Mesh = _selectionMesh,
            MaterialOverride = _selectionMaterial,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
            Position = new Vector3(0f, 0.06f, 0f),
            Scale = new Vector3(building.Footprint.Width, 1f, building.Footprint.Height),
            Visible = false,
        };
        root.AddChild(selection);

        var barWidth = Mathf.Max(
            4f,
            building.Footprint.Width * GrayboxConstants.CellSizeM * 0.8f);
        var barRoot = new Node3D
        {
            Name = "HealthBar",
            Position = new Vector3(0f, height + 0.8f, 0f),
        };
        var background = new MeshInstance3D
        {
            Name = "Background",
            Mesh = _barMesh,
            MaterialOverride = _barBackgroundMaterial,
            Scale = new Vector3(barWidth, 0.18f, 0.46f),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        barRoot.AddChild(background);

        var healthMaterial = CreateUnshadedMaterial(HealthColor(1f));
        var fill = new MeshInstance3D
        {
            Name = "Fill",
            Mesh = _barMesh,
            MaterialOverride = healthMaterial,
            Scale = new Vector3(barWidth, 0.22f, 0.52f),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        barRoot.AddChild(fill);
        root.AddChild(barRoot);

        return new BuildingVisual
        {
            Root = root,
            Model = model,
            BaseScale = model.Scale,
            Selection = selection,
            HealthFill = fill,
            HealthMaterial = healthMaterial,
            ModelHeight = height,
            BarWidth = barWidth,
        };
    }

    private ProgressVisual CreateProgressView(string queueKey)
    {
        var root = new Node3D
        {
            Name = $"Progress_{queueKey.Replace(':', '_')}",
        };
        AddChild(root);

        var background = new MeshInstance3D
        {
            Name = "Background",
            Mesh = _barMesh,
            MaterialOverride = _barBackgroundMaterial,
            Scale = new Vector3(4f, 0.22f, 0.54f),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        root.AddChild(background);

        var fill = new MeshInstance3D
        {
            Name = "Fill",
            Mesh = _barMesh,
            MaterialOverride = _progressMaterial,
            Scale = new Vector3(0.001f, 0.26f, 0.58f),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        root.AddChild(fill);

        return new ProgressVisual
        {
            Root = root,
            Background = background,
            Fill = fill,
        };
    }

    private Node3D CreateFallbackModel(string typeId, StandardMaterial3D material, float height)
    {
        var root = new Node3D { Name = $"Fallback_{typeId}" };
        var mesh = new MeshInstance3D
        {
            Mesh = _fallbackMesh,
            MaterialOverride = material,
            Scale = new Vector3(height * 0.7f, height, height * 0.7f),
            Position = new Vector3(0f, height * 0.5f, 0f),
        };
        root.AddChild(mesh);
        return root;
    }

    private BuildingSnapshot FindProgressAnchor(string queueKey, SimulationSnapshot snapshot)
    {
        if (queueKey.StartsWith("building:", StringComparison.Ordinal))
        {
            var yard = FindBuilding(snapshot, b =>
                b.OwnerId == 0 && b.TypeId == GrayboxConstants.ConstructionYardTypeId);
            if (yard.Id != 0) return yard;
            return FindBuilding(snapshot, b => b.OwnerId == 0);
        }

        foreach (var building in snapshot.Buildings.OrderBy(b => b.Id))
        {
            if (building.OwnerId != 0) continue;
            if (_rules.Buildings.TryGetValue(building.TypeId, out var spec) &&
                spec.ProducesQueueKey == queueKey)
            {
                return building;
            }
        }

        return FindBuilding(snapshot, b =>
            b.OwnerId == 0 && b.TypeId == GrayboxConstants.ConstructionYardTypeId);
    }

    private static BuildingSnapshot FindBuilding(
        SimulationSnapshot snapshot,
        Func<BuildingSnapshot, bool> predicate)
    {
        foreach (var building in snapshot.Buildings)
        {
            if (predicate(building)) return building;
        }

        return default;
    }

    private void RemoveMissingUnits(HashSet<int> activeIds)
    {
        List<int>? staleIds = null;
        foreach (var id in _unitViews.Keys)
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
            var visual = _unitViews[id];
            _unitViews.Remove(id);
            visual.Root.QueueFree();
        }
    }

    private void RemoveMissingBuildings(HashSet<int> activeIds)
    {
        List<int>? staleIds = null;
        foreach (var id in _buildingViews.Keys)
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
            var visual = _buildingViews[id];
            _buildingViews.Remove(id);
            visual.Root.QueueFree();
        }
    }

    private static Color HealthColor(float ratio)
    {
        if (ratio > 0.5f) return new Color(0.25f, 0.90f, 0.35f);
        if (ratio > 0.25f) return new Color(0.98f, 0.78f, 0.18f);
        return new Color(0.95f, 0.24f, 0.20f);
    }

    private static StandardMaterial3D CreateUnshadedMaterial(Color color)
    {
        return new StandardMaterial3D
        {
            AlbedoColor = color,
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
        };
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

    private sealed class UnitVisual
    {
        public required Node3D Root { get; init; }
        public required Node3D Model { get; init; }
        public required MeshInstance3D Selection { get; init; }
        public required Label3D LoadLabel { get; init; }
        public required float ModelHeight { get; init; }
        public required bool IsInfantry { get; init; }
        public required float Phase { get; init; }
        public float Yaw { get; set; }
        public float Recoil { get; set; }
        public bool Moving { get; set; }
    }

    private sealed class BuildingVisual
    {
        public required Node3D Root { get; init; }
        public required Node3D Model { get; init; }
        public required Vector3 BaseScale { get; init; }
        public required MeshInstance3D Selection { get; init; }
        public required MeshInstance3D HealthFill { get; init; }
        public required StandardMaterial3D HealthMaterial { get; init; }
        public required float ModelHeight { get; init; }
        public required float BarWidth { get; init; }
        public float PopTimer { get; set; }
    }

    private sealed class ProgressVisual
    {
        public required Node3D Root { get; init; }
        public required MeshInstance3D Background { get; init; }
        public required MeshInstance3D Fill { get; init; }
    }
}
