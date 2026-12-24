using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using Godot;

namespace RedAlert.Client;

public sealed class AssetModelInfo
{
    public required string AssetId { get; init; }
    public required string ResPath { get; init; }
    public required Vector3 BlenderDimensionsM { get; init; }
    public required Vector3 GodotSizeM { get; init; }
    public required float GroundOffsetY { get; init; }
}

public sealed class AssetLoader
{
    private const string ManifestResourcePath = "res://assets/manifest.json";

    // M3c Step 9 visual gate: P1 candidate buildings are normalized to match P0
    // footprint coverage without altering the frozen inventory GLBs.
    private static readonly Dictionary<string, float> VisualGateScales = new(StringComparer.Ordinal)
    {
        ["gapill"] = 1.50f,
        ["gatech"] = 0.90f,
        ["gaorep"] = 0.67f,
    };

    private readonly Dictionary<string, AssetModelInfo> _info = new(StringComparer.Ordinal);
    private readonly Dictionary<string, PackedScene> _scenes = new(StringComparer.Ordinal);
    private readonly Dictionary<string, ArrayMesh> _mergedMeshes = new(StringComparer.Ordinal);

    public AssetLoader()
    {
        LoadManifest();
        PreloadScenes();
    }

    public int AssetCount => _info.Count;

    public bool TryGetInfo(string assetId, out AssetModelInfo info)
    {
        return _info.TryGetValue(assetId, out info!);
    }

    public float GetHeightMeters(string assetId, float fallback = 2f)
    {
        return _info.TryGetValue(assetId, out var info) ? info.GodotSizeM.Y : fallback;
    }

    public Node3D? CreateInstance(string assetId)
    {
        if (_mergedMeshes.TryGetValue(assetId, out var mergedMesh))
        {
            var mergedWrapper = new Node3D
            {
                Name = $"Model_{assetId}",
            };
            var meshInstance = new MeshInstance3D
            {
                Name = "Mesh",
                Mesh = mergedMesh,
            };
            if (_info.TryGetValue(assetId, out var mergedInfo))
            {
                meshInstance.Position = new Vector3(0f, mergedInfo.GroundOffsetY, 0f);
            }

            mergedWrapper.AddChild(meshInstance);
            ApplyVisualGateScale(mergedWrapper, assetId);
            mergedWrapper.SetMeta("asset_id", assetId);
            return mergedWrapper;
        }

        if (!_scenes.TryGetValue(assetId, out var scene) || scene is null)
        {
            GD.PushError($"AssetLoader: no loaded scene for '{assetId}'.");
            return null;
        }

        Node instance;
        try
        {
            instance = scene.Instantiate();
        }
        catch (Exception ex)
        {
            GD.PushError($"AssetLoader: failed to instantiate '{assetId}': {ex.Message}");
            return null;
        }

        if (instance is not Node3D model)
        {
            instance.Free();
            GD.PushError($"AssetLoader: root of '{assetId}' is not Node3D.");
            return null;
        }

        var wrapper = new Node3D
        {
            Name = $"Model_{assetId}",
        };
        model.Name = "Mesh";
        if (_info.TryGetValue(assetId, out var info))
        {
            model.Position = new Vector3(0f, info.GroundOffsetY, 0f);
        }

        wrapper.AddChild(model);
        ApplyVisualGateScale(wrapper, assetId);
        wrapper.SetMeta("asset_id", assetId);
        return wrapper;
    }

    private static void ApplyVisualGateScale(Node3D wrapper, string assetId)
    {
        if (VisualGateScales.TryGetValue(assetId, out var scale))
        {
            wrapper.Scale = new Vector3(scale, scale, scale);
        }
    }

    private void LoadManifest()
    {
        var manifestPath = ProjectSettings.GlobalizePath(ManifestResourcePath);
        if (!File.Exists(manifestPath))
        {
            GD.PushError($"AssetLoader: manifest not found at {manifestPath}.");
            return;
        }

        try
        {
            using var document = JsonDocument.Parse(File.ReadAllText(manifestPath));
            var root = document.RootElement;
            var forwardAxis = root.GetProperty("forward_axis").GetString();
            var upAxis = root.GetProperty("up_axis").GetString();
            if (forwardAxis != "+X" || upAxis != "+Y")
            {
                GD.PushError(
                    $"AssetLoader: unsupported manifest axes forward='{forwardAxis}' up='{upAxis}'.");
                return;
            }

            var assets = root.GetProperty("assets");
            foreach (var property in assets.EnumerateObject())
            {
                var assetId = property.Name;
                var asset = property.Value;
                var resPath = asset.GetProperty("res_path").GetString() ?? string.Empty;
                var dims = asset.GetProperty("dimensions_m");
                var blenderDims = new Vector3(
                    dims.GetProperty("x").GetSingle(),
                    dims.GetProperty("y").GetSingle(),
                    dims.GetProperty("z").GetSingle());
                var min = asset.GetProperty("bbox_m").GetProperty("min");
                var minHeightBlenderZ = min[2].GetSingle();
                var godotSize = new Vector3(blenderDims.X, blenderDims.Z, blenderDims.Y);
                if (resPath.Length == 0 || godotSize.X <= 0f || godotSize.Y <= 0f || godotSize.Z <= 0f)
                {
                    GD.PushError($"AssetLoader: invalid manifest entry for '{assetId}'.");
                    continue;
                }

                _info[assetId] = new AssetModelInfo
                {
                    AssetId = assetId,
                    ResPath = resPath,
                    BlenderDimensionsM = blenderDims,
                    GodotSizeM = godotSize,
                    GroundOffsetY = -minHeightBlenderZ,
                };
            }
        }
        catch (Exception ex)
        {
            GD.PushError($"AssetLoader: failed to parse manifest: {ex.Message}");
        }
    }

    private void PreloadScenes()
    {
        foreach (var pair in _info)
        {
            var scene = GD.Load<PackedScene>(pair.Value.ResPath);
            if (scene is null)
            {
                GD.PushError(
                    $"AssetLoader: failed to load '{pair.Value.ResPath}' for '{pair.Key}'.");
                continue;
            }

            if (TryBuildMergedMesh(scene, out var mergedMesh))
            {
                _mergedMeshes[pair.Key] = mergedMesh;
            }
            else
            {
                _scenes[pair.Key] = scene;
            }
        }
    }

    private static bool TryBuildMergedMesh(PackedScene scene, out ArrayMesh mergedMesh)
    {
        mergedMesh = null!;
        var root = scene.Instantiate();
        try
        {
            // M3 units may carry an unused Skeleton3D from glTF export; bake their
            // bind-pose geometry into a static merged mesh (no skeletal clips in M3).
            var meshInstances = Descendants(root).OfType<MeshInstance3D>().ToArray();
            if (meshInstances.Length == 0) return false;

            var batches = new Dictionary<ulong, SurfaceBatch>();
            WalkModel(root, Transform3D.Identity, batches);
            if (batches.Count == 0) return false;

            var combined = new ArrayMesh();
            foreach (var batch in batches.Values)
            {
                var surface = new SurfaceTool();
                surface.Begin(Mesh.PrimitiveType.Triangles);
                if (batch.Material is not null)
                {
                    surface.SetMaterial(batch.Material);
                }

                foreach (var part in batch.Parts)
                {
                    surface.AppendFrom(part.Mesh, part.Surface, part.Transform);
                }

                surface.Commit(combined);
            }

            mergedMesh = combined;
            return true;
        }
        finally
        {
            root.Free();
        }
    }

    private static void WalkModel(
        Node node,
        Transform3D parentTransform,
        Dictionary<ulong, SurfaceBatch> batches)
    {
        var localTransform = node is Node3D node3D ? node3D.Transform : Transform3D.Identity;
        var transform = parentTransform * localTransform;
        if (node is MeshInstance3D meshInstance &&
            meshInstance.Mesh is not null)
        {
            var mesh = meshInstance.Mesh;
            for (var surfaceIndex = 0; surfaceIndex < mesh.GetSurfaceCount(); surfaceIndex++)
            {
                var material = meshInstance.GetActiveMaterial(surfaceIndex) ??
                               mesh.SurfaceGetMaterial(surfaceIndex);
                var key = material?.GetInstanceId() ?? 0UL;
                if (!batches.TryGetValue(key, out var batch))
                {
                    batch = new SurfaceBatch(material);
                    batches.Add(key, batch);
                }

                batch.Parts.Add(new SurfacePart(mesh, surfaceIndex, transform));
            }
        }

        foreach (var child in node.GetChildren())
        {
            WalkModel(child, transform, batches);
        }
    }

    private static IEnumerable<Node> Descendants(Node root)
    {
        foreach (var child in root.GetChildren())
        {
            yield return child;
            foreach (var descendant in Descendants(child))
            {
                yield return descendant;
            }
        }
    }

    private sealed class SurfaceBatch
    {
        public SurfaceBatch(Material? material)
        {
            Material = material;
        }

        public Material? Material { get; }
        public List<SurfacePart> Parts { get; } = new();
    }

    private readonly record struct SurfacePart(Mesh Mesh, int Surface, Transform3D Transform);
}
