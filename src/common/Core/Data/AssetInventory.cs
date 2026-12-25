using System.Text.Json.Nodes;

namespace RedAlert.Core.Data;

public sealed record AssetRecord(
    string Id,
    string Phase,
    string Kind,
    string Usage,
    string? GlbDataPath,
    string? BlendDataPath,
    IReadOnlyDictionary<string, double> DimensionsM,
    float GroundOffsetY);

/// <summary>
/// Full 631-entry frozen asset inventory. The inventory is the single authority
/// for asset ids and their data/-relative source paths; no curated whitelist is kept here.
/// </summary>
public sealed class AssetInventory
{
    private readonly Dictionary<string, AssetRecord> _byId;

    private AssetInventory(Dictionary<string, AssetRecord> byId)
    {
        _byId = byId;
    }

    public int Count => _byId.Count;
    public IReadOnlyCollection<AssetRecord> All => _byId.Values;

    public static AssetInventory Load(DataRoot root)
    {
        if (!File.Exists(root.InventoryPath))
        {
            throw new DataRootException($"Asset inventory is missing: {root.InventoryPath}");
        }

        var document = JsonNode.Parse(File.ReadAllText(root.InventoryPath))
            ?? throw new DataRootException($"Asset inventory is empty: {root.InventoryPath}");
        var assets = document["assets"]?.AsArray()
            ?? throw new DataRootException("Asset inventory has no 'assets' array.");
        var declaredTotal = document["counts"]?["total"]?.GetValue<int>();
        if (declaredTotal.HasValue && declaredTotal.Value != assets.Count)
        {
            throw new DataRootException(
                $"Asset inventory count mismatch: counts.total={declaredTotal.Value}, assets={assets.Count}.");
        }

        var byId = new Dictionary<string, AssetRecord>(StringComparer.Ordinal);
        foreach (var node in assets)
        {
            if (node is null)
            {
                throw new DataRootException("Asset inventory contains a null entry.");
            }

            var id = node["id"]?.GetValue<string>()
                ?? throw new DataRootException("Asset inventory entry has no 'id'.");
            var files = node["files"]?.AsObject()
                ?? throw new DataRootException($"Asset '{id}' has no 'files' object.");
            var glbPath = files["glb"]?.GetValue<string>();
            var blendPath = files["blend"]?.GetValue<string>();
            if (glbPath is not null)
            {
                root.ResolveDataPath(glbPath);
            }

            var dimensions = new Dictionary<string, double>(StringComparer.Ordinal);
            if (node["dimensions_m"] is JsonObject dimensionNode)
            {
                foreach (var (axis, value) in dimensionNode)
                {
                    if (value is not null)
                    {
                        dimensions[axis] = value.GetValue<double>();
                    }
                }
            }

            var minZ = node["bbox_m"]?["min"]?[2]?.GetValue<double>() ?? 0.0;
            var record = new AssetRecord(
                id,
                node["phase"]?.GetValue<string>() ?? string.Empty,
                node["kind"]?.GetValue<string>() ?? string.Empty,
                node["usage"]?.ToString() ?? string.Empty,
                glbPath,
                blendPath,
                dimensions,
                (float)(-minZ));
            if (!byId.TryAdd(id, record))
            {
                throw new DataRootException($"Duplicate asset id in inventory: {id}");
            }
        }

        return new AssetInventory(byId);
    }

    public bool TryGet(string assetId, out AssetRecord record) => _byId.TryGetValue(assetId, out record!);

    public AssetRecord Get(string assetId)
    {
        if (!_byId.TryGetValue(assetId, out var record))
        {
            throw new DataRootException($"Asset id '{assetId}' is not present in the frozen inventory.");
        }

        return record;
    }

    public string ResolveGlbDataPath(DataRoot root, string assetId)
    {
        var glb = Get(assetId).GlbDataPath
            ?? throw new DataRootException($"Asset '{assetId}' has no GLB file in the frozen inventory.");
        return root.ResolveDataPath(glb);
    }
}
