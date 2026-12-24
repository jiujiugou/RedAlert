using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class InputController : Node3D
{
    private static readonly string[] BuildHotkeyOrder =
    {
        "a_power_plant",
        "a_ore_refinery",
        "a_barracks",
        "a_war_factory",
        "gapill",
        "gatech",
        "gaorep",
    };

    private static readonly string[] TrainHotkeyOrder =
    {
        "a_rifleman",
        "a_rocket",
        "a_grenadier",
        "a_ore_truck",
        "a_light_tank",
        "a_medium_tank",
    };

    private const float MinCameraSize = 30f;
    private const float MaxCameraSize = 320f;
    private const float DragThreshold = 6f;
    private const float PanSpeedFactor = 0.65f;
    private const float BuildPreviewHeight = 1.6f;

    private static readonly Vector3 CameraOffset = new Vector3(0f, 140f, 140f);

    private readonly HashSet<int> _selectedIds = new();
    private Camera3D _camera = null!;
    private LocalGameSession _session = null!;
    private MeshInstance3D _buildPreview = null!;
    private StandardMaterial3D _validBuildMaterial = null!;
    private StandardMaterial3D _invalidBuildMaterial = null!;
    private bool _buildMode;
    private string _buildItemId = string.Empty;
    private int _selectedBuildingId;
    private bool _leftPressed;
    private Vector2 _dragStart;
    private Vector2 _dragCurrent;
    private Vector2 _lastMousePosition;
    private Vector3 _focus;

    public event Action? PauseRequested;
    public event Action? MuteRequested;

    private bool _inputBlocked;

    public IReadOnlySet<int> SelectedIds => _selectedIds;
    public int SelectedBuildingId => _selectedBuildingId;
    public string StatusMessage { get; private set; } = "Ready";
    public int StatusVersion { get; private set; }

    public void Initialize(Camera3D camera, LocalGameSession session)
    {
        _camera = camera;
        _session = session;
        SetProcessUnhandledInput(true);
        _lastMousePosition = GetViewport().GetMousePosition();

        var initial = session.GetViewSnapshot();
        var cellSize = GrayboxConstants.CellSizeM;
        _focus = new Vector3(
            initial.MapWidth * cellSize * 0.5f,
            0f,
            initial.MapHeight * cellSize * 0.5f);
        ApplyCameraTransform();

        _validBuildMaterial = CreatePreviewMaterial(new Color(0.20f, 0.95f, 0.35f, 0.55f));
        _invalidBuildMaterial = CreatePreviewMaterial(new Color(0.95f, 0.20f, 0.20f, 0.55f));
        _buildPreview = new MeshInstance3D
        {
            Name = "BuildPreview",
            Mesh = new BoxMesh
            {
                Size = Vector3.One,
            },
            MaterialOverride = _validBuildMaterial,
            Visible = false,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        AddChild(_buildPreview);
    }

    public void SetInputBlocked(bool blocked)
    {
        _inputBlocked = blocked;
        if (blocked)
        {
            _leftPressed = false;
            CancelBuildMode(silent: true);
        }
    }

    public void ClearSelection()
    {
        _selectedIds.Clear();
        _selectedBuildingId = 0;
        CancelBuildMode(silent: true);
    }

    public void FocusOnWorld(Vector3 focus)
    {
        _focus.X = Mathf.Clamp(focus.X, 0f, _session.GetViewSnapshot().MapWidth * GrayboxConstants.CellSizeM);
        _focus.Z = Mathf.Clamp(focus.Z, 0f, _session.GetViewSnapshot().MapHeight * GrayboxConstants.CellSizeM);
        ApplyCameraTransform();
    }

    public override void _Process(double delta)
    {
        if (_camera is null || _inputBlocked) return;

        UpdateCameraPan((float)delta);
        if (_buildMode)
        {
            UpdateBuildPreview(_lastMousePosition);
        }
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (_camera is null) return;

        if (@event is InputEventKey globalKey &&
            globalKey.Pressed &&
            !globalKey.Echo &&
            globalKey.Keycode is Key.P or Key.M)
        {
            if (globalKey.Keycode == Key.P)
            {
                PauseRequested?.Invoke();
            }
            else
            {
                MuteRequested?.Invoke();
            }

            GetViewport().SetInputAsHandled();
            return;
        }

        if (_inputBlocked) return;

        switch (@event)
        {
            case InputEventKey key when key.Pressed && !key.Echo:
                HandleKey(key);
                break;
            case InputEventMouseButton mouseButton:
                _lastMousePosition = mouseButton.Position;
                HandleMouseButton(mouseButton);
                break;
            case InputEventMouseMotion mouseMotion:
                _lastMousePosition = mouseMotion.Position;
                if (_leftPressed)
                {
                    _dragCurrent = mouseMotion.Position;
                }

                break;
        }
    }

    public void SelectBuildItem(string buildingTypeId)
    {
        if (!_session.Rules.Buildings.TryGetValue(buildingTypeId, out var spec)) return;
        _buildMode = true;
        _buildItemId = buildingTypeId;
        SetStatus($"Placing {spec.DisplayName} ({spec.Cost})");
        UpdateBuildPreview(_lastMousePosition);
    }

    public void IssueTrain(string unitTypeId)
    {
        if (!_session.Rules.Units.TryGetValue(unitTypeId, out var spec)) return;
        var result = _session.SendCommand(new StartProductionCommand(0, unitTypeId));
        SetStatus(result.Accepted
            ? $"Queued {spec.DisplayName} ({spec.Cost})"
            : $"Rejected: {result.Reason}");
    }

    private void HandleKey(InputEventKey key)
    {
        if (key.Keycode == Key.Escape)
        {
            if (_buildMode)
            {
                CancelBuildMode();
            }
            else
            {
                _selectedIds.Clear();
                _selectedBuildingId = 0;
            }

            GetViewport().SetInputAsHandled();
            return;
        }

        var buildIndex = key.Keycode switch
        {
            Key.Key1 => 0,
            Key.Key2 => 1,
            Key.Key3 => 2,
            Key.Key4 => 3,
            Key.Key5 => 4,
            Key.Key6 => 5,
            Key.Key7 => 6,
            _ => -1,
        };
        if (buildIndex >= 0 && buildIndex < BuildHotkeyOrder.Length)
        {
            SelectBuildItem(BuildHotkeyOrder[buildIndex]);
            GetViewport().SetInputAsHandled();
            return;
        }

        var trainIndex = key.Keycode switch
        {
            Key.F1 => 0,
            Key.F2 => 1,
            Key.F3 => 2,
            Key.F4 => 3,
            Key.F5 => 4,
            Key.F6 => 5,
            _ => -1,
        };
        if (trainIndex >= 0 && trainIndex < TrainHotkeyOrder.Length)
        {
            IssueTrain(TrainHotkeyOrder[trainIndex]);
            GetViewport().SetInputAsHandled();
        }
    }

    private void CancelBuildMode()
    {
        _buildMode = false;
        _buildItemId = string.Empty;
        _buildPreview.Visible = false;
        SetStatus("Build cancelled");
    }

    private void HandleMouseButton(InputEventMouseButton mouseButton)
    {
        if (mouseButton.ButtonIndex == MouseButton.WheelUp && mouseButton.Pressed)
        {
            _camera.Size = Mathf.Clamp(_camera.Size * 0.9f, MinCameraSize, MaxCameraSize);
            GetViewport().SetInputAsHandled();
            return;
        }

        if (mouseButton.ButtonIndex == MouseButton.WheelDown && mouseButton.Pressed)
        {
            _camera.Size = Mathf.Clamp(_camera.Size * 1.1f, MinCameraSize, MaxCameraSize);
            GetViewport().SetInputAsHandled();
            return;
        }

        if (mouseButton.ButtonIndex == MouseButton.Left)
        {
            if (mouseButton.Pressed)
            {
                if (_buildMode)
                {
                    TryPlaceBuilding(mouseButton.Position);
                }
                else
                {
                    _leftPressed = true;
                    _dragStart = mouseButton.Position;
                    _dragCurrent = mouseButton.Position;
                }
            }
            else if (_leftPressed)
            {
                HandleLeftRelease(mouseButton.Position);
            }

            GetViewport().SetInputAsHandled();
            return;
        }

        if (mouseButton.ButtonIndex == MouseButton.Right && mouseButton.Pressed && !_buildMode)
        {
            IssueRightClickOrder(mouseButton.Position);
            GetViewport().SetInputAsHandled();
        }
    }

    private void HandleLeftRelease(Vector2 releasePosition)
    {
        _leftPressed = false;
        _dragCurrent = releasePosition;
        if (_dragStart.DistanceTo(releasePosition) <= DragThreshold)
        {
            SelectAtScreenPosition(releasePosition);
        }
        else
        {
            SelectInRectangle(_dragStart, releasePosition);
        }
    }

    private void SelectAtScreenPosition(Vector2 screenPosition)
    {
        _selectedIds.Clear();
        _selectedBuildingId = 0;
        if (!TryScreenToCell(screenPosition, out var cell)) return;

        var snapshot = _session.GetViewSnapshot();
        foreach (var unit in snapshot.Units)
        {
            if (unit.Cell == cell)
            {
                _selectedIds.Add(unit.Id);
                return;
            }
        }

        foreach (var building in snapshot.Buildings)
        {
            if (IsCellInFootprint(cell, building.Origin, building.Footprint))
            {
                _selectedBuildingId = building.Id;
                return;
            }
        }
    }

    private void SelectInRectangle(Vector2 start, Vector2 end)
    {
        _selectedIds.Clear();
        _selectedBuildingId = 0;
        var snapshot = _session.GetViewSnapshot();
        var cellSize = GrayboxConstants.CellSizeM;
        var minX = Math.Min(start.X, end.X);
        var maxX = Math.Max(start.X, end.X);
        var minY = Math.Min(start.Y, end.Y);
        var maxY = Math.Max(start.Y, end.Y);

        foreach (var unit in snapshot.Units)
        {
            var worldPosition = new Vector3(
                (unit.Cell.X + 0.5f) * cellSize,
                0.8f,
                (unit.Cell.Y + 0.5f) * cellSize);
            var screenPosition = _camera.UnprojectPosition(worldPosition);
            if (screenPosition.X >= minX && screenPosition.X <= maxX &&
                screenPosition.Y >= minY && screenPosition.Y <= maxY)
            {
                _selectedIds.Add(unit.Id);
            }
        }
    }

    private void IssueRightClickOrder(Vector2 screenPosition)
    {
        if (_selectedIds.Count == 0) return;
        if (!TryScreenToCell(screenPosition, out var target)) return;

        var snapshot = _session.GetViewSnapshot();
        var selectedUnitIds = _selectedIds.OrderBy(id => id).ToArray();

        if (IsOreCell(target, snapshot.OreCells))
        {
            var harvesterIds = selectedUnitIds
                .Where(id => IsHarvester(snapshot, id))
                .ToArray();
            if (harvesterIds.Length > 0)
            {
                IssueHarvestOrders(harvesterIds, target);
                return;
            }
        }

        if (TryFindEnemyEntityAt(target, snapshot, out var targetEntityId))
        {
            var attackerIds = selectedUnitIds
                .Where(id => IsCombatUnit(snapshot, id))
                .ToArray();
            if (attackerIds.Length == 0)
            {
                SetStatus("No combat unit selected");
                return;
            }

            IssueAttackOrders(attackerIds, targetEntityId);
            return;
        }

        IssueMoveOrders(selectedUnitIds, target);
    }

    private void IssueHarvestOrders(int[] unitIds, GridPos oreCell)
    {
        var accepted = 0;
        var lastReason = string.Empty;
        foreach (var unitId in unitIds)
        {
            var result = _session.SendCommand(new HarvestCommand(unitId, oreCell));
            if (result.Accepted) accepted++;
            else lastReason = result.Reason;
        }

        SetStatus(accepted > 0
            ? $"Harvest order sent ({accepted})"
            : $"Rejected: {lastReason}");
    }

    private void IssueAttackOrders(int[] unitIds, int targetEntityId)
    {
        var accepted = 0;
        var lastReason = string.Empty;
        foreach (var unitId in unitIds)
        {
            var result = _session.SendCommand(new AttackCommand(unitId, targetEntityId));
            if (result.Accepted) accepted++;
            else lastReason = result.Reason;
        }

        SetStatus(accepted > 0
            ? $"Attack order sent ({accepted})"
            : $"Rejected: {lastReason}");
    }

    private void IssueMoveOrders(int[] unitIds, GridPos target)
    {
        var accepted = 0;
        var lastReason = string.Empty;
        foreach (var unitId in unitIds)
        {
            var result = _session.SendCommand(new MoveUnitCommand(unitId, target));
            if (result.Accepted) accepted++;
            else lastReason = result.Reason;
        }

        SetStatus(accepted > 0
            ? $"Move order sent ({accepted})"
            : $"Rejected: {lastReason}");
    }

    private void TryPlaceBuilding(Vector2 screenPosition)
    {
        if (!TryGetBuildOrigin(screenPosition, out var origin, out var valid)) return;
        if (!valid)
        {
            SetStatus("Invalid build location");
            return;
        }

        var spec = _session.Rules.Buildings[_buildItemId];
        var result = _session.SendCommand(new StartProductionCommand(0, _buildItemId, origin));
        if (result.Accepted)
        {
            SetStatus($"Queued {spec.DisplayName} ({spec.Cost})");
            CancelBuildMode(silent: true);
        }
        else
        {
            SetStatus($"Rejected: {result.Reason}");
        }
    }

    private void CancelBuildMode(bool silent)
    {
        _buildMode = false;
        _buildItemId = string.Empty;
        _buildPreview.Visible = false;
        if (!silent)
        {
            SetStatus("Build cancelled");
        }
    }

    private void UpdateBuildPreview(Vector2 screenPosition)
    {
        if (!_buildMode || _buildItemId.Length == 0)
        {
            _buildPreview.Visible = false;
            return;
        }

        if (!TryScreenToCell(screenPosition, out var origin) ||
            !_session.Rules.Buildings.TryGetValue(_buildItemId, out var spec))
        {
            _buildPreview.Visible = false;
            return;
        }

        var snapshot = _session.GetViewSnapshot();
        var valid = IsValidBuildOrigin(origin, spec, snapshot);
        var cellSize = GrayboxConstants.CellSizeM;
        _buildPreview.Position = new Vector3(
            (origin.X + spec.Footprint.Width * 0.5f) * cellSize,
            BuildPreviewHeight * 0.5f,
            (origin.Y + spec.Footprint.Height * 0.5f) * cellSize);
        _buildPreview.Scale = new Vector3(
            spec.Footprint.Width * cellSize * 0.92f,
            BuildPreviewHeight,
            spec.Footprint.Height * cellSize * 0.92f);
        _buildPreview.MaterialOverride = valid ? _validBuildMaterial : _invalidBuildMaterial;
        _buildPreview.Visible = true;
    }

    private bool TryGetBuildOrigin(Vector2 screenPosition, out GridPos origin, out bool valid)
    {
        valid = false;
        if (!TryScreenToCell(screenPosition, out origin)) return false;
        if (!_session.Rules.Buildings.TryGetValue(_buildItemId, out var spec)) return false;

        valid = IsValidBuildOrigin(origin, spec, _session.GetViewSnapshot());
        return true;
    }

    private bool IsValidBuildOrigin(GridPos origin, BuildingSpec spec, SimulationSnapshot snapshot)
    {
        if (origin.X < 0 || origin.Y < 0 ||
            origin.X + spec.Footprint.Width > snapshot.MapWidth ||
            origin.Y + spec.Footprint.Height > snapshot.MapHeight)
        {
            return false;
        }

        for (var dy = 0; dy < spec.Footprint.Height; dy++)
        {
            for (var dx = 0; dx < spec.Footprint.Width; dx++)
            {
                var cell = new GridPos(origin.X + dx, origin.Y + dy);
                if (snapshot.BlockedCells.Contains(cell) || snapshot.OreCells.Contains(cell) ||
                    snapshot.Units.Any(u => u.Cell == cell))
                {
                    return false;
                }
            }
        }

        if (snapshot.Resources.Credits < spec.Cost) return false;
        if (snapshot.ProductionQueues.Any(q => q.QueueKey == $"building:{spec.Id}")) return false;

        foreach (var prerequisite in spec.Prerequisites)
        {
            var present = snapshot.Buildings.Any(b =>
                b.OwnerId == _session.ViewerOwnerId && b.TypeId == prerequisite);
            if (!present) return false;
        }

        return true;
    }

    private bool IsHarvester(SimulationSnapshot snapshot, int unitId)
    {
        foreach (var unit in snapshot.Units)
        {
            if (unit.Id != unitId) continue;
            return _session.Rules.Units.TryGetValue(unit.TypeId, out var spec) &&
                   spec.OreCapacity > 0;
        }

        return false;
    }

    private bool IsCombatUnit(SimulationSnapshot snapshot, int unitId)
    {
        foreach (var unit in snapshot.Units)
        {
            if (unit.Id != unitId) continue;
            return _session.Rules.Units.TryGetValue(unit.TypeId, out var spec) &&
                   !string.IsNullOrEmpty(spec.WeaponId);
        }

        return false;
    }

    private static bool IsOreCell(GridPos cell, GridPos[] oreCells)
    {
        for (var i = 0; i < oreCells.Length; i++)
        {
            if (oreCells[i] == cell) return true;
        }

        return false;
    }

    private bool TryFindEnemyEntityAt(
        GridPos cell,
        SimulationSnapshot snapshot,
        out int targetEntityId)
    {
        foreach (var unit in snapshot.Units)
        {
            if (unit.OwnerId != _session.ViewerOwnerId && unit.Cell == cell)
            {
                targetEntityId = unit.Id;
                return true;
            }
        }

        foreach (var building in snapshot.Buildings)
        {
            if (building.OwnerId != _session.ViewerOwnerId &&
                IsCellInFootprint(cell, building.Origin, building.Footprint))
            {
                targetEntityId = building.Id;
                return true;
            }
        }

        targetEntityId = 0;
        return false;
    }

    private static bool IsCellInFootprint(GridPos cell, GridPos origin, Footprint footprint)
    {
        return cell.X >= origin.X &&
               cell.X < origin.X + footprint.Width &&
               cell.Y >= origin.Y &&
               cell.Y < origin.Y + footprint.Height;
    }

    private bool TryScreenToCell(Vector2 screenPosition, out GridPos cell)
    {
        cell = default;
        var origin = _camera.ProjectRayOrigin(screenPosition);
        var direction = _camera.ProjectRayNormal(screenPosition);
        if (Mathf.Abs(direction.Y) < 0.0001f) return false;

        var t = -origin.Y / direction.Y;
        if (t < 0f) return false;

        var hit = origin + direction * t;
        var cellSize = GrayboxConstants.CellSizeM;
        cell = new GridPos(
            Mathf.FloorToInt(hit.X / cellSize),
            Mathf.FloorToInt(hit.Z / cellSize));
        return true;
    }

    private void UpdateCameraPan(float delta)
    {
        var direction = Vector3.Zero;
        if (Input.IsKeyPressed(Key.W)) direction += new Vector3(0f, 0f, -1f);
        if (Input.IsKeyPressed(Key.S)) direction += new Vector3(0f, 0f, 1f);
        if (Input.IsKeyPressed(Key.A)) direction += new Vector3(-1f, 0f, 0f);
        if (Input.IsKeyPressed(Key.D)) direction += new Vector3(1f, 0f, 0f);
        if (direction == Vector3.Zero) return;

        _focus += direction.Normalized() * (_camera.Size * PanSpeedFactor * delta);
        var snapshot = _session.GetViewSnapshot();
        var cellSize = GrayboxConstants.CellSizeM;
        _focus.X = Mathf.Clamp(_focus.X, 0f, snapshot.MapWidth * cellSize);
        _focus.Z = Mathf.Clamp(_focus.Z, 0f, snapshot.MapHeight * cellSize);
        ApplyCameraTransform();
    }

    private void ApplyCameraTransform()
    {
        _camera.Position = _focus + CameraOffset;
        _camera.LookAt(_focus, Vector3.Up);
    }

    private void SetStatus(string message)
    {
        StatusMessage = message;
        StatusVersion++;
    }

    private static StandardMaterial3D CreatePreviewMaterial(Color color)
    {
        return new StandardMaterial3D
        {
            AlbedoColor = color,
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
            Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
        };
    }
}
