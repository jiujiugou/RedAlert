namespace RedAlert.Core;

public sealed class DeterministicRandom
{
    private const uint ZeroSeedFallback = 0x9E3779B9u;
    private uint _state;

    public DeterministicRandom(uint seed)
    {
        _state = seed == 0 ? ZeroSeedFallback : seed;
    }

    public uint NextUint()
    {
        var x = _state;
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        _state = x;
        return x;
    }
}
