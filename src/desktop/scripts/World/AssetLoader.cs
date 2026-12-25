using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using RedAlert.Core.Data;

namespace RedAlert.Client;

public sealed class AssetModelInfo
{
    public required string AssetId { get; init; }
    public required string GlbPath { get; init; }
    public required Vector3 BlenderDimensionsM { get; init; }
    public required Vector3 GodotSizeM { get; init; }
    public required float GroundOffsetY { get; init; }
}

/// <summary>
/// Loads GLB geometry from the authoritative data root on demand. All 631 inventory
/// entries provide dimensions immediately; mesh data is parsed per asset id and
/// released when absent from the active set past the cooldown window.
/// </summary>
public sealed class AssetLoader
{
    private const long DefaultCooldownTicks = 600;
    private const int DefaultMaxLoadsPerUpdate = 2;

    // M3c Step 9 visual gate: P1 candidate buildings are normalized to match P0
    // footprint coverage without altering the frozen inventory GLBs.
    private static readonly Dictionary<string, float> VisualGateScales = new(StringComparer.Ordinal)
    {
        ["gapill"] = 1.50f,
        ["gatech"] = 0.90f,
        ["gaorep"] = 0.67f,
    };

    // PresentationFx pools these instances once at match start; keep them resident.
    private static readonly string[] PinnedAssetIds =
    {
        "fx_explosion_small",
        "fx_explosion_medium",
        "fx_explosion_large",
    };

    private readonly DataRoot _dataRoot;
    private readonly AssetInventory _inventory;
    private readonly AssetCachePolicy _cachePolicy;
    private readonly Dictionary<string, AssetModelInfo> _info = new(StringComparer.Ordinal);
    private readonly Dictionary<string, ArrayMesh> _mergedMeshes = new(StringComparer.Ordinal);
    private readonly Dictionary<string, long> _lastActiveTickByAssetId = new(StringComparer.Ordinal);
    private readonly HashSet<string> _failedAssetIds = new(StringComparer.Ordinal);

    public AssetLoader()
    {
        _dataRoot = DataRoot.Resolve();
        _inventory = AssetInventory.Load(_dataRoot);
        _cachePolicy = new AssetCachePolicy(DefaultCooldownTicks);
        LoadInventoryInfo();
    }

    public int AssetCount => _info.Count;
    public int LoadedAssetCount => _mergedMeshes.Count;

    public bool TryGetInfo(string assetId, out AssetModelInfo info)
    {
        return _info.TryGetValue(assetId, out info!);
    }

    public float GetHeightMeters(string assetId, float fallback = 2f)
    {
        return _info.TryGetValue(assetId, out var info) ? info.GodotSizeM.Y : fallback;
    }

    /// <summary>
    /// Updates active timestamps, loads a bounded number of pending meshes, and
    /// releases meshes whose cooldown expired. Called once per rendered frame.
    /// </summary>
    public void UpdateActive(IReadOnlySet<string> activeAssetIds, long nowTick, int maxLoads = DefaultMaxLoadsPerUpdate)
    {
        foreach (var id in activeAssetIds)
        {
            if (_info.ContainsKey(id))
            {
                _lastActiveTickByAssetId[id] = nowTick;
            }
        }

        var effectiveActive = new HashSet<string>(activeAssetIds, StringComparer.Ordinal);
        foreach (var pinned in PinnedAssetIds)
        {
            if (_info.ContainsKey(pinned)) effectiveActive.Add(pinned);
        }

        var decision = _cachePolicy.Decide(
            effectiveActive,
            _lastActiveTickByAssetId,
            _mergedMeshes.Keys.ToHashSet(StringComparer.Ordinal),
            nowTick);

        var loaded = 0;
        foreach (var id in decision.ToLoad)
        {
            if (loaded >= maxLoads) break;
            if (EnsureLoaded(id)) loaded++;
        }

        foreach (var id in decision.ToRelease)
        {
            _mergedMeshes.Remove(id);
            _lastActiveTickByAssetId.Remove(id);
        }
    }

    /// <summary>
    /// Drops all mesh references at match teardown; remaining GPU resources are
    /// reclaimed by Godot's RefCounted / .NET GC once entity nodes are freed.
    /// </summary>
    public void ClearCache()
    {
        _mergedMeshes.Clear();
        _lastActiveTickByAssetId.Clear();
        _failedAssetIds.Clear();
    }

    public Node3D? CreateInstance(string assetId)
    {
        if (!_mergedMeshes.ContainsKey(assetId) && !EnsureLoaded(assetId))
        {
            return null;
        }

        var mergedMesh = _mergedMeshes[assetId];
        var wrapper = new Node3D
        {
            Name = $"Model_{assetId}",
        };
        var meshInstance = new MeshInstance3D
        {
            Name = "Mesh",
            Mesh = mergedMesh,
        };
        if (_info.TryGetValue(assetId, out var info))
        {
            meshInstance.Position = new Vector3(0f, info.GroundOffsetY, 0f);
        }

        wrapper.AddChild(meshInstance);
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

    private void LoadInventoryInfo()
    {
        foreach (var record in _inventory.All)
        {
            if (record.GlbDataPath is null)
            {
                continue;
            }

            var glbPath = _dataRoot.ResolveDataPath(record.GlbDataPath);
            var dims = record.DimensionsM;
            if (!dims.TryGetValue("x", out var dx) ||
                !dims.TryGetValue("y", out var dy) ||
                !dims.TryGetValue("z", out var dz) ||
                dx <= 0f || dy <= 0f || dz <= 0f)
            {
                GD.PushError($"AssetLoader: invalid dimensions for '{record.Id}'.");
                continue;
            }

            var blenderDims = new Vector3((float)dx, (float)dy, (float)dz);
            _info[record.Id] = new AssetModelInfo
            {
                AssetId = record.Id,
                GlbPath = glbPath,
                BlenderDimensionsM = blenderDims,
                GodotSizeM = new Vector3(blenderDims.X, blenderDims.Z, blenderDims.Y),
                GroundOffsetY = record.GroundOffsetY,
            };
        }
    }

    private bool EnsureLoaded(string assetId)
    {
        if (_mergedMeshes.ContainsKey(assetId) || _failedAssetIds.Contains(assetId))
        {
            return false;
        }

        if (!_info.TryGetValue(assetId, out var info))
        {
            GD.PushError($"AssetLoader: unknown asset id '{assetId}'.");
            _failedAssetIds.Add(assetId);
            return false;
        }

        byte[] bytes;
        try
        {
            bytes = FileAccess.GetFileAsBytes(info.GlbPath);
        }
        catch (Exception ex)
        {
            GD.PushError($"AssetLoader: failed to read '{info.GlbPath}': {ex.Message}");
            _failedAssetIds.Add(assetId);
            return false;
        }

        if (bytes is null || bytes.Length < 20)
        {
            GD.PushError($"AssetLoader: empty GLB for '{assetId}' at '{info.GlbPath}'.");
            _failedAssetIds.Add(assetId);
            return false;
        }

        var gltfDocument = new GltfDocument();
        var gltfState = new GltfState
        {
            HandleBinaryImageMode = GltfState.HandleBinaryImageModeEnum.EmbedAsUncompressed,
        };
        var appendError = gltfDocument.AppendFromBuffer(bytes, string.Empty, gltfState);
        if (appendError != Error.Ok)
        {
            GD.PushError($"AssetLoader: AppendFromBuffer failed for '{assetId}': {appendError}.");
            _failedAssetIds.Add(assetId);
            return false;
        }

        Node? sceneRoot = null;
        try
        {
            sceneRoot = gltfDocument.GenerateScene(gltfState);
            if (sceneRoot is null || !TryBuildMergedMesh(sceneRoot, out var mergedMesh))
            {
                GD.PushError($"AssetLoader: no mesh geometry generated for '{assetId}'.");
                _failedAssetIds.Add(assetId);
                return false;
            }

            _mergedMeshes[assetId] = mergedMesh;
            return true;
        }
        catch (Exception ex)
        {
            GD.PushError($"AssetLoader: GenerateScene failed for '{assetId}': {ex.Message}");
            _failedAssetIds.Add(assetId);
            return false;
        }
        finally
        {
            sceneRoot?.Free();
        }
    }

    private static bool TryBuildMergedMesh(Node root, out ArrayMesh mergedMesh)
    {
        mergedMesh = null!;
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
