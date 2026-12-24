using System;
using System.Collections.Generic;
using Godot;

namespace RedAlert.Client;

public partial class PresentationFx : Node3D
{
    private const int FlashPoolSize = 8;
    private const int ExplosionsPerSize = 4;
    private const float FlashDuration = 0.12f;
    private const float ExplosionDuration = 0.55f;

    private static readonly string[] ExplosionSizes = { "small", "medium", "large" };

    private readonly MeshInstance3D[] _flashes = new MeshInstance3D[FlashPoolSize];
    private readonly float[] _flashTimers = new float[FlashPoolSize];
    private readonly Dictionary<string, Node3D[]> _explosions = new(StringComparer.Ordinal);
    private readonly Dictionary<string, float[]> _explosionTimers = new(StringComparer.Ordinal);
    private AssetLoader? _assetLoader;
    private bool _poolsBuilt;

    public void Configure(AssetLoader assetLoader)
    {
        _assetLoader = assetLoader;
        BuildPools();
    }

    public void Clear()
    {
        for (var i = 0; i < _flashes.Length; i++)
        {
            if (_flashes[i] is not null) _flashes[i].Visible = false;
            _flashTimers[i] = 0f;
        }

        foreach (var (size, nodes) in _explosions)
        {
            var timers = _explosionTimers[size];
            for (var i = 0; i < nodes.Length; i++)
            {
                nodes[i].Visible = false;
                timers[i] = 0f;
            }
        }
    }

    public void SpawnFlash(Vector3 position)
    {
        if (!_poolsBuilt) return;
        var index = FindFree(_flashTimers);
        if (index < 0) index = 0;
        _flashes[index].Position = position;
        _flashes[index].Visible = true;
        _flashTimers[index] = FlashDuration;
    }

    public void SpawnExplosion(string size, Vector3 position)
    {
        if (!_poolsBuilt || !_explosions.TryGetValue(size, out var nodes)) return;
        var timers = _explosionTimers[size];
        var index = FindFree(timers);
        if (index < 0) index = 0;
        nodes[index].Position = position;
        nodes[index].Scale = new Vector3(0.65f, 0.65f, 0.65f);
        nodes[index].Visible = true;
        timers[index] = ExplosionDuration;
    }

    public override void _Process(double delta)
    {
        var dt = (float)delta;
        for (var i = 0; i < _flashes.Length; i++)
        {
            if (_flashTimers[i] <= 0f) continue;
            _flashTimers[i] -= dt;
            if (_flashTimers[i] <= 0f) _flashes[i].Visible = false;
        }

        foreach (var (size, nodes) in _explosions)
        {
            var timers = _explosionTimers[size];
            for (var i = 0; i < nodes.Length; i++)
            {
                if (timers[i] <= 0f) continue;
                timers[i] -= dt;
                var progress = 1f - Mathf.Clamp(timers[i] / ExplosionDuration, 0f, 1f);
                var scale = 0.65f + progress * 0.75f;
                nodes[i].Scale = new Vector3(scale, scale, scale);
                if (timers[i] <= 0f) nodes[i].Visible = false;
            }
        }
    }

    private void BuildPools()
    {
        if (_poolsBuilt) return;
        _poolsBuilt = true;

        var flashMesh = new SphereMesh { Radius = 0.55f, Height = 1.1f };
        var flashMaterial = new StandardMaterial3D
        {
            AlbedoColor = new Color(1.0f, 0.82f, 0.28f),
            EmissionEnabled = true,
            Emission = new Color(1.0f, 0.65f, 0.12f),
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
        };
        for (var i = 0; i < FlashPoolSize; i++)
        {
            var flash = new MeshInstance3D
            {
                Name = $"MuzzleFlash_{i}",
                Mesh = flashMesh,
                MaterialOverride = flashMaterial,
                Visible = false,
                CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
            };
            AddChild(flash);
            _flashes[i] = flash;
        }

        foreach (var size in ExplosionSizes)
        {
            var assetId = $"fx_explosion_{size}";
            var nodes = new Node3D[ExplosionsPerSize];
            var timers = new float[ExplosionsPerSize];
            for (var i = 0; i < ExplosionsPerSize; i++)
            {
                var instance = _assetLoader?.CreateInstance(assetId) ?? new Node3D();
                instance.Name = $"Explosion_{size}_{i}";
                instance.Visible = false;
                AddChild(instance);
                nodes[i] = instance;
            }

            _explosions[size] = nodes;
            _explosionTimers[size] = timers;
        }
    }

    private static int FindFree(float[] timers)
    {
        for (var i = 0; i < timers.Length; i++)
        {
            if (timers[i] <= 0f) return i;
        }

        return -1;
    }
}
