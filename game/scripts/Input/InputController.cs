using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class InputController : Node3D
{
    private const string BuildTypeId = "a_power_plant";
    private const float MinCameraSize = 30f;
    private const float MaxCameraSize = 320f;
    private const float DragThreshold = 6f;
    private const float PanSpeedFactor = 0.65f;
    private const float BuildPreviewHeight = 2.8f;

    private static readonly Vector3 CameraOffset = new Vector3(0f, 140f, 140f);

    private readonly HashSet<int> _selectedIds = new();
    private Camera3D _camera = null!;
    private IGameSession _session = null!;
    private MeshInstance3D _buildPreview = null!;
    private StandardMaterial3D _validBuildMaterial = null!;
    private StandardMaterial3D _invalidBuildMaterial = null!;
    private bool _buildMode;
    private bool _leftPressed;
    private Vector2 _dragStart;
    private Vector2 _dragCurrent;
    private Vector2 _lastMousePosition;
    private Vector3 _focus;

    public IReadOnlySet<int> SelectedIds => _selectedIds;

    public void Initialize(Camera3D camera, IGameSession session)
    {
        _camera = camera;
        _session = session;
        SetProcessUnhandledInput(true);
        _lastMousePosition = GetViewport().GetMousePosition();

        var initial = session.GetSnapshot();
        var cellSize = GrayboxConstants.CellSizeM;
        _focus = new Vector3(
            initial.MapWidth * cellSize * 0.5f,
            0f,
            initial.MapHeight * cellSize * 0.5f);
        ApplyCameraTransform();

        _validBuildMaterial = CreatePreviewMaterial(new Color(0.20f, 0.95f, 0.35f));
        _invalidBuildMaterial = CreatePreviewMaterial(new Color(0.95f, 0.20f, 0.20f));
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

    public override void _Process(double delta)
    {
        if (_camera is null) return;

        UpdateCameraPan((float)delta);
        if (_buildMode)
        {
            UpdateBuildPreview(_lastMousePosition);
        }
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (_camera is null) return;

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

    private void HandleKey(InputEventKey key)
    {
        if (key.Keycode == Key.Key1)
        {
            _buildMode = true;
            UpdateBuildPreview(_lastMousePosition);
            GetViewport().SetInputAsHandled();
        }
        else if (key.Keycode == Key.Escape)
        {
            _buildMode = false;
            _buildPreview.Visible = false;
            GetViewport().SetInputAsHandled();
        }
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
            IssueMoveCommand(mouseButton.Position);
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
        if (!TryScreenToCell(screenPosition, out var cell)) return;

        var snapshot = _session.GetSnapshot();
        foreach (var unit in snapshot.Units)
        {
            if (unit.Cell == cell)
            {
                _selectedIds.Add(unit.Id);
                break;
            }
        }
    }

    private void SelectInRectangle(Vector2 start, Vector2 end)
    {
        _selectedIds.Clear();
        var snapshot = _session.GetSnapshot();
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

    private void IssueMoveCommand(Vector2 screenPosition)
    {
        if (_selectedIds.Count == 0) return;
        if (!TryScreenToCell(screenPosition, out var target)) return;

        var unitIds = _selectedIds.OrderBy(id => id).ToArray();
        foreach (var unitId in unitIds)
        {
            _session.SendCommand(new MoveUnitCommand(unitId, target));
        }
    }

    private void TryPlaceBuilding(Vector2 screenPosition)
    {
        if (!TryGetBuildOrigin(screenPosition, out var origin, out var valid) || !valid) return;
        _session.SendCommand(new PlaceBuildingCommand(0, BuildTypeId, origin));
    }

    private void UpdateBuildPreview(Vector2 screenPosition)
    {
        if (!TryScreenToCell(screenPosition, out var origin))
        {
            _buildPreview.Visible = false;
            return;
        }

        var snapshot = _session.GetSnapshot();
        var valid = IsValidBuildOrigin(origin, snapshot);
        var cellSize = GrayboxConstants.CellSizeM;
        var footprint = GrayboxConstants.BuildingFootprint;

        _buildPreview.Position = new Vector3(
            (origin.X + footprint * 0.5f) * cellSize,
            BuildPreviewHeight * 0.5f,
            (origin.Y + footprint * 0.5f) * cellSize);
        _buildPreview.Scale = new Vector3(
            footprint * cellSize * 0.95f,
            BuildPreviewHeight,
            footprint * cellSize * 0.95f);
        _buildPreview.MaterialOverride = valid ? _validBuildMaterial : _invalidBuildMaterial;
        _buildPreview.Visible = true;
    }

    private bool TryGetBuildOrigin(Vector2 screenPosition, out GridPos origin, out bool valid)
    {
        valid = false;
        if (!TryScreenToCell(screenPosition, out origin)) return false;

        var snapshot = _session.GetSnapshot();
        valid = IsValidBuildOrigin(origin, snapshot);
        return true;
    }

    private static bool IsValidBuildOrigin(GridPos origin, SimulationSnapshot snapshot)
    {
        var footprint = GrayboxConstants.BuildingFootprint;
        if (origin.X < 0 || origin.Y < 0 ||
            origin.X + footprint > snapshot.MapWidth ||
            origin.Y + footprint > snapshot.MapHeight)
        {
            return false;
        }

        for (var dy = 0; dy < footprint; dy++)
        {
            for (var dx = 0; dx < footprint; dx++)
            {
                var cell = new GridPos(origin.X + dx, origin.Y + dy);
                if (IsBlocked(cell, snapshot.BlockedCells)) return false;
            }
        }

        return true;
    }

    private static bool IsBlocked(GridPos cell, GridPos[] blockedCells)
    {
        for (var i = 0; i < blockedCells.Length; i++)
        {
            if (blockedCells[i] == cell) return true;
        }

        return false;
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
        var snapshot = _session.GetSnapshot();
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

    private static StandardMaterial3D CreatePreviewMaterial(Color color)
    {
        return new StandardMaterial3D
        {
            AlbedoColor = new Color(color.R, color.G, color.B, 0.55f),
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
            Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
        };
    }
}
