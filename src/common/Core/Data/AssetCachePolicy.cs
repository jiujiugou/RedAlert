namespace RedAlert.Core.Data;

public readonly record struct AssetCacheDecision(
    IReadOnlySet<string> ToLoad,
    IReadOnlySet<string> ToRelease);

/// <summary>
/// Pure cache-eviction decision based on the active asset id set of the current
/// snapshot plus a cooldown window. Godot objects never enter this policy.
/// </summary>
public sealed class AssetCachePolicy
{
    public AssetCachePolicy(long cooldownTicks)
    {
        if (cooldownTicks < 0)
        {
            throw new ArgumentOutOfRangeException(nameof(cooldownTicks));
        }

        CooldownTicks = cooldownTicks;
    }

    public long CooldownTicks { get; }

    public AssetCacheDecision Decide(
        IReadOnlySet<string> activeAssetIds,
        IReadOnlyDictionary<string, long> lastActiveTickByAssetId,
        IReadOnlySet<string> loadedAssetIds,
        long nowTick)
    {
        var toLoad = new HashSet<string>(StringComparer.Ordinal);
        foreach (var id in activeAssetIds)
        {
            if (!loadedAssetIds.Contains(id))
            {
                toLoad.Add(id);
            }
        }

        var toRelease = new HashSet<string>(StringComparer.Ordinal);
        foreach (var id in loadedAssetIds)
        {
            if (activeAssetIds.Contains(id))
            {
                continue;
            }

            var lastActive = lastActiveTickByAssetId.TryGetValue(id, out var tick) ? tick : nowTick;
            if (nowTick - lastActive >= CooldownTicks)
            {
                toRelease.Add(id);
            }
        }

        return new AssetCacheDecision(toLoad, toRelease);
    }
}
