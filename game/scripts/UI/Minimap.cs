using System;
using System.Collections.Generic;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class Minimap : Control
{
    public event Action<Vector3>? FocusRequested;

    private static readonly Color Unexplored = new(0.01f, 0.02f, 0.03f, 1f);
    private static readonly Color Shrouded = new(0.16f, 0.10f, 0.11f, 1f);
    private static readonly Color Terrain = new(0.22f, 0.35f, 0.22f, 1f);
    private static readonly Color Blocked = new(0.30f, 0.26f, 0.20f, 1f);
    private static readonly Color Ore = new(0.95f, 0.74f, 0.15f, 1f);
    private static readonly Color OwnBuilding = new(0.20f, 0.55f, 1.0f, 1f);
    private static readonly Color OwnUnit = new(0.55f, 0.85f, 1.0f, 1f);
    private static readonly Color Enemy = new(1.0f, 0.28f, 0.22f, 1f);

    private Image? _image;
    private ImageTexture? _texture;
    private int _width;
    private int _height;
    private double _redrawTimer;
    private SimulationSnapshot? _lastSnapshot;

    public void Initialize(Vector2 position, Vector2 size)
    {
        Position = position;
        CustomMinimumSize = size;
        Size = size;
        MouseFilter = MouseFilterEnum.Stop;
    }

    public override void _Process(double delta)
    {
        _redrawTimer += delta;
        if (_redrawTimer < 0.16 || _lastSnapshot is null) return;
        _redrawTimer = 0;
        RebuildImage(_lastSnapshot);
    }

    public void UpdateSnapshot(SimulationSnapshot snapshot)
    {
        _lastSnapshot = snapshot;
        if (_image is null)
        {
            RebuildImage(snapshot);
        }
    }

    public void Reset()
    {
        _lastSnapshot = null;
        _image = null;
        _texture = null;
        QueueRedraw();
    }

    public override void _Draw()
    {
        DrawRect(new Rect2(Vector2.Zero, Size), new Color(0.04f, 0.05f, 0.06f, 0.92f));
        if (_texture is not null)
        {
            DrawTextureRect(
                _texture,
                new Rect2(new Vector2(2f, 2f), Size - new Vector2(4f, 4f)),
                false);
        }

        DrawRect(new Rect2(Vector2.Zero, Size), new Color(0.35f, 0.42f, 0.42f, 0.9f), false, 2f);
    }

    public override void _GuiInput(InputEvent @event)
    {
        if (@event is InputEventMouseButton button &&
            button.ButtonIndex == MouseButton.Left &&
            button.Pressed &&
            _lastSnapshot is { } snapshot)
        {
            var local = button.Position;
            var cellX = Mathf.Clamp((int)(local.X / Size.X * snapshot.MapWidth), 0, snapshot.MapWidth - 1);
            var cellY = Mathf.Clamp((int)(local.Y / Size.Y * snapshot.MapHeight), 0, snapshot.MapHeight - 1);
            var cellSize = GrayboxConstants.CellSizeM;
            FocusRequested?.Invoke(new Vector3(
                (cellX + 0.5f) * cellSize,
                0f,
                (cellY + 0.5f) * cellSize));
            AcceptEvent();
        }
    }

    private void RebuildImage(SimulationSnapshot snapshot)
    {
        if (_width != snapshot.MapWidth || _height != snapshot.MapHeight || _image is null)
        {
            _width = snapshot.MapWidth;
            _height = snapshot.MapHeight;
            _image = Image.CreateEmpty(_width, _height, false, Image.Format.Rgba8);
            _texture = ImageTexture.CreateFromImage(_image);
        }

        var visibility = snapshot.Visibility;
        var visible = new bool[_width * _height];
        var explored = new bool[_width * _height];
        if (visibility is not null)
        {
            foreach (var cell in visibility.Value.VisibleCells)
            {
                if (InBounds(cell)) visible[cell.Y * _width + cell.X] = true;
            }

            foreach (var cell in visibility.Value.ExploredCells)
            {
                if (InBounds(cell)) explored[cell.Y * _width + cell.X] = true;
            }
        }

        for (var y = 0; y < _height; y++)
        {
            for (var x = 0; x < _width; x++)
            {
                var index = y * _width + x;
                var color = !explored[index]
                    ? Unexplored
                    : !visible[index]
                        ? Shrouded
                        : Terrain;
                _image.SetPixel(x, y, color);
            }
        }

        foreach (var cell in snapshot.BlockedCells)
        {
            if (InBounds(cell) && explored[cell.Y * _width + cell.X])
            {
                _image.SetPixel(cell.X, cell.Y, Blocked);
            }
        }

        foreach (var cell in snapshot.OreCells)
        {
            if (InBounds(cell) && explored[cell.Y * _width + cell.X])
            {
                _image.SetPixel(cell.X, cell.Y, Ore);
            }
        }

        foreach (var building in snapshot.Buildings)
        {
            var color = building.OwnerId == snapshot.ViewerOwnerId ? OwnBuilding : Enemy;
            for (var dy = 0; dy < building.Footprint.Height; dy++)
            {
                for (var dx = 0; dx < building.Footprint.Width; dx++)
                {
                    var cell = new GridPos(building.Origin.X + dx, building.Origin.Y + dy);
                    if (InBounds(cell)) _image.SetPixel(cell.X, cell.Y, color);
                }
            }
        }

        foreach (var unit in snapshot.Units)
        {
            if (!InBounds(unit.Cell)) continue;
            var color = unit.OwnerId == snapshot.ViewerOwnerId ? OwnUnit : Enemy;
            _image.SetPixel(unit.Cell.X, unit.Cell.Y, color);
        }

        _texture?.Update(_image);
        QueueRedraw();
    }

    private bool InBounds(GridPos cell) =>
        cell.X >= 0 && cell.X < _width && cell.Y >= 0 && cell.Y < _height;
}
