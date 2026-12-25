using System.Text.Json.Nodes;

namespace RedAlert.Core.Data;

/// <summary>
/// Maps rule type ids to inventory asset ids. Today the M3 rule ids are identical
/// to their inventory ids; keeping this explicit resolver preserves the boundary
/// when a rule id later needs a different visual asset.
/// </summary>
public static class AssetIdResolver
{
    public static IReadOnlyList<string> ResolveRequired(
        IEnumerable<string> typeIds,
        AssetInventory inventory)
    {
        var missing = new List<string>();
        var resolved = new List<string>();
        foreach (var typeId in typeIds.Distinct(StringComparer.Ordinal))
        {
            if (inventory.TryGet(typeId, out var record) && record.GlbDataPath is not null)
            {
                resolved.Add(typeId);
            }
            else
            {
                missing.Add(typeId);
            }
        }

        if (missing.Count > 0)
        {
            throw new DataRootException(
                $"No GLB asset in inventory for rule type ids: {string.Join(", ", missing)}");
        }

        return resolved;
    }

    public static IReadOnlyList<string> ResolveFromRulesJson(string rulesJson, AssetInventory inventory)
    {
        var document = JsonNode.Parse(rulesJson)
            ?? throw new DataRootException("Rules JSON is empty.");
        var typeIds = new List<string>();
        foreach (var section in new[] { "buildings", "units" })
        {
            if (document[section] is not JsonArray array)
            {
                continue;
            }

            foreach (var node in array)
            {
                var id = node?["id"]?.GetValue<string>();
                if (!string.IsNullOrEmpty(id))
                {
                    typeIds.Add(id);
                }
            }
        }

        return ResolveRequired(typeIds, inventory);
    }
}
