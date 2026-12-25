using System.Diagnostics;
using System.Text;
using System.Text.Json.Nodes;
using RedAlert.Core.Data;

namespace RedAlert.Core.Tests;

public sealed class DataPipelineTests
{
    [Fact]
    public void DP01_DataRoot_ResolvesByExplicitEnvAndSearch_AndRejectsEscapes()
    {
        var root = DataRoot.Resolve(TestData.RepoRoot);
        Assert.Equal(Path.Combine(Path.GetFullPath(TestData.RepoRoot), "data"), root.Root);
        Assert.True(File.Exists(root.InventoryPath));
        Assert.True(File.Exists(Path.Combine(root.RulesDirectory, "rules.json")));
        Assert.True(File.Exists(Path.Combine(root.RulesDirectory, "m3_rules.json")));

        var previous = Environment.GetEnvironmentVariable(DataRoot.EnvironmentVariable);
        try
        {
            Environment.SetEnvironmentVariable(DataRoot.EnvironmentVariable, TestData.RepoRoot);
            Assert.Equal(root.Root, DataRoot.Resolve().Root);

            Environment.SetEnvironmentVariable(DataRoot.EnvironmentVariable, Path.GetTempPath());
            Assert.Equal(root.Root, DataRoot.Resolve(TestData.RepoRoot).Root);
            Assert.Throws<DataRootException>(() => DataRoot.Resolve());
        }
        finally
        {
            Environment.SetEnvironmentVariable(DataRoot.EnvironmentVariable, previous);
        }

        var escape = Assert.Throws<DataRootException>(() => root.ResolveDataPath("data/../outside.json"));
        Assert.Contains("escapes", escape.Message, StringComparison.OrdinalIgnoreCase);
        Assert.Throws<DataRootException>(() => root.ResolveDataPath(Path.GetFullPath("C:/Windows/win.ini")));
        Assert.Throws<DataRootException>(() => DataRoot.FromDirectory(Path.GetTempPath()));
    }

    [Fact]
    public void DP02_AssetInventory_LoadsAll631EntriesWithValidGlbPaths()
    {
        var root = DataRoot.Resolve(TestData.RepoRoot);
        var inventory = AssetInventory.Load(root);
        Assert.Equal(631, inventory.Count);
        Assert.Equal(631, inventory.All.Select(record => record.Id).Distinct(StringComparer.Ordinal).Count());

        var barracks = inventory.Get("a_barracks");
        Assert.Equal("P0", barracks.Phase);
        Assert.Equal("building", barracks.Kind);
        Assert.Equal(0f, barracks.GroundOffsetY);
        Assert.NotNull(barracks.GlbDataPath);
        var glb = root.ResolveDataPath(barracks.GlbDataPath!);
        Assert.True(File.Exists(glb), $"Missing GLB: {glb}");
        Assert.Equal("glTF", Encoding.ASCII.GetString(File.ReadAllBytes(glb), 0, 4));
        Assert.Equal(glb, inventory.ResolveGlbDataPath(root, "a_barracks"));

        var missing = Assert.Throws<DataRootException>(() => inventory.Get("not_a_real_asset"));
        Assert.Contains("not_a_real_asset", missing.Message, StringComparison.Ordinal);
    }

    [Fact]
    public void DP03_AssetIdResolver_MapsEveryM3RuleTypeIdToInventory()
    {
        var root = DataRoot.Resolve(TestData.RepoRoot);
        var inventory = AssetInventory.Load(root);
        var rules = JsonNode.Parse(TestData.M3RulesJson)!;
        var ruleIds = rules["buildings"]!.AsArray().Select(node => node!["id"]!.GetValue<string>())
            .Concat(rules["units"]!.AsArray().Select(node => node!["id"]!.GetValue<string>()))
            .ToArray();
        Assert.Equal(14, ruleIds.Length);

        var resolved = AssetIdResolver.ResolveFromRulesJson(TestData.M3RulesJson, inventory);
        Assert.Equal(ruleIds.ToHashSet(StringComparer.Ordinal), resolved.ToHashSet(StringComparer.Ordinal));

        var missing = Assert.Throws<DataRootException>(() =>
            AssetIdResolver.ResolveRequired(new[] { "a_barracks", "ghost_unit" }, inventory));
        Assert.Contains("ghost_unit", missing.Message, StringComparison.Ordinal);
    }

    [Fact]
    public void DP04_AssetCachePolicy_UsesActiveSetAndCooldownWindow()
    {
        var policy = new AssetCachePolicy(cooldownTicks: 10);

        var first = policy.Decide(
            new HashSet<string> { "a", "b" },
            new Dictionary<string, long>(),
            new HashSet<string>(),
            nowTick: 0);
        Assert.Equal(new HashSet<string> { "a", "b" }, first.ToLoad);
        Assert.Empty(first.ToRelease);

        var withinCooldown = policy.Decide(
            new HashSet<string>(),
            new Dictionary<string, long> { ["a"] = 10, ["b"] = 10 },
            new HashSet<string> { "a", "b" },
            nowTick: 15);
        Assert.Empty(withinCooldown.ToLoad);
        Assert.Empty(withinCooldown.ToRelease);

        var expired = policy.Decide(
            new HashSet<string> { "a" },
            new Dictionary<string, long> { ["a"] = 10, ["b"] = 10 },
            new HashSet<string> { "a", "b" },
            nowTick: 20);
        Assert.Empty(expired.ToLoad);
        Assert.Equal(new HashSet<string> { "b" }, expired.ToRelease);

        var unknownTimestamp = policy.Decide(
            new HashSet<string>(),
            new Dictionary<string, long>(),
            new HashSet<string> { "a", "b" },
            nowTick: 20);
        Assert.Empty(unknownTimestamp.ToRelease);

        var teardown = new AssetCachePolicy(0).Decide(
            new HashSet<string>(),
            new Dictionary<string, long>(),
            new HashSet<string> { "a", "b" },
            nowTick: 20);
        Assert.Equal(new HashSet<string> { "a", "b" }, teardown.ToRelease);

        Assert.Throws<ArgumentOutOfRangeException>(() => new AssetCachePolicy(-1));
    }

    [Fact]
    public void DP05_InventoryCheck_DetectsCountAndEscapeTampering()
    {
        var script = """
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path('tools/AssetSync').resolve()))
import sync_assets as sync
real_root, real_inventory = sync.ROOT, sync.INVENTORY_PATH
try:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / 'model.glb').write_bytes(b'glTF-fake')
        sync.ROOT = root
        sync.INVENTORY_PATH = root / 'asset_inventory.json'
        doc = {'counts': {'total': 2}, 'assets': [{'id': 'a', 'files': {'glb': 'model.glb'}}]}
        sync.INVENTORY_PATH.write_text(json.dumps(doc), encoding='utf-8')
        errors, count = sync.check_inventory()
        assert count == 1 and any('count mismatch' in e for e in errors)
        doc['counts']['total'] = 1
        doc['assets'][0]['files']['glb'] = '../outside.glb'
        sync.INVENTORY_PATH.write_text(json.dumps(doc), encoding='utf-8')
        errors, count = sync.check_inventory()
        assert count == 1 and any('escapes' in e for e in errors)
finally:
    sync.ROOT, sync.INVENTORY_PATH = real_root, real_inventory
print('INVENTORY_CHECK_CONTRACT_OK')
""";
        var stdout = RunPythonInline(script);
        Assert.Contains("INVENTORY_CHECK_CONTRACT_OK", stdout, StringComparison.Ordinal);
    }

    [Fact]
    public void DP06_DataConfig_LoadsAllAuthoritativeJsonViaDataRoot()
    {
        var root = DataRoot.Resolve(TestData.RepoRoot);
        var sliceRules = DataConfig.LoadSliceRules(root);
        Assert.True(sliceRules.Units.Count > 0 || sliceRules.Buildings.Count > 0);

        var sliceMap = DataConfig.LoadSliceMap(root);
        Assert.NotNull(sliceMap);

        var m3Rules = DataConfig.LoadM3Rules(root);
        Assert.Equal(8, m3Rules.Buildings.Count);
        Assert.Equal(6, m3Rules.Units.Count);

        var catalog = DataConfig.LoadM3MapCatalog(root, m3Rules);
        Assert.NotNull(catalog.GetMap("m3_twin_basins"));

        var aiProfile = DataConfig.LoadSkirmishAi(root, m3Rules);
        Assert.NotNull(aiProfile);

        var missing = Assert.Throws<DataRootException>(() =>
            DataConfig.LoadRules(root, "rules/does_not_exist.json"));
        Assert.Contains("missing", missing.Message, StringComparison.OrdinalIgnoreCase);
        Assert.Throws<DataRootException>(() =>
            DataConfig.LoadRules(root, "rules/../../outside.json"));
    }

    private static string RunPython(string arguments)
    {
        var startInfo = new ProcessStartInfo
        {
            FileName = "python",
            Arguments = arguments,
            WorkingDirectory = TestData.RepoRoot,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true,
        };

        using var process = Process.Start(startInfo);
        Assert.NotNull(process);
        var stdoutTask = process.StandardOutput.ReadToEndAsync();
        var stderrTask = process.StandardError.ReadToEndAsync();
        var drained = Task.WhenAll(stdoutTask, stderrTask).Wait(30_000);
        Assert.True(drained && process.WaitForExit(5_000), $"Python command timed out: {arguments}");
        var stdout = stdoutTask.GetAwaiter().GetResult();
        var stderr = stderrTask.GetAwaiter().GetResult();
        Assert.True(process.ExitCode == 0, $"Python command failed: {arguments}\n{stdout}{stderr}");
        return stdout;
    }

    private static string RunPythonInline(string script)
    {
        var encoded = Convert.ToBase64String(Encoding.UTF8.GetBytes(script));
        return RunPython($"-c \"import base64; exec(base64.b64decode('{encoded}').decode('utf-8'))\"");
    }
}
