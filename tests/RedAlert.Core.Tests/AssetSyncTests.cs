using System.Diagnostics;
using System.Text;
using System.Text.Json.Nodes;

namespace RedAlert.Core.Tests;

public sealed class AssetSyncTests
{
    private static readonly string[] ExpectedAssetIds =
    {
        "a_barracks",
        "a_construction_yard",
        "a_ore_refinery",
        "a_ore_truck",
        "a_power_plant",
        "a_rifleman",
        "a_rocket",
        "a_war_factory",
        "fx_explosion_large",
        "fx_explosion_medium",
        "fx_explosion_small",
        "t_dirt_00",
        "t_grass_00",
        "t_ore_00",
        "t_pave_00",
    };

    [Fact]
    public void A03_AssetSync_CopiesOnlyVerticalSliceSubsetIntoClient()
    {
        var startInfo = new ProcessStartInfo
        {
            FileName = "python",
            Arguments = "tools/AssetSync/sync_assets.py --check",
            WorkingDirectory = TestData.RepoRoot,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true,
        };

        using var process = Process.Start(startInfo);
        Assert.NotNull(process);
        var stdout = process.StandardOutput.ReadToEnd();
        var stderr = process.StandardError.ReadToEnd();
        Assert.True(process.WaitForExit(30_000), "AssetSync check timed out.");
        Assert.True(
            process.ExitCode == 0,
            $"AssetSync check failed ({process.ExitCode}): {stdout}{stderr}");
        Assert.Contains("ASSET_SYNC_OK assets=15", stdout, StringComparison.Ordinal);

        var modelsDir = Path.Combine(TestData.RepoRoot, "game", "assets", "models");
        Assert.True(Directory.Exists(modelsDir));
        var actualFiles = Directory.GetFiles(modelsDir)
            .Select(path => Path.GetFileName(path))
            .OfType<string>()
            .Where(name => name.EndsWith(".glb", StringComparison.Ordinal))
            .ToHashSet();
        var expectedFiles = ExpectedAssetIds.Select(id => $"{id}.glb").ToHashSet();
        Assert.Equal(expectedFiles, actualFiles);
        Assert.Equal(15, actualFiles.Count);

        foreach (var id in ExpectedAssetIds)
        {
            var path = Path.Combine(modelsDir, $"{id}.glb");
            var bytes = File.ReadAllBytes(path);
            Assert.True(bytes.Length > 0, $"{path} is empty.");
            Assert.Equal("glTF", Encoding.ASCII.GetString(bytes, 0, 4));
        }

        var inventory = JsonNode.Parse(File.ReadAllText(
            Path.Combine(TestData.RepoRoot, "data", "assets", "asset_inventory.json")))!;
        Assert.Equal(15, ExpectedAssetIds.Length);
        Assert.True(inventory["assets"]!.AsArray().Count > ExpectedAssetIds.Length);
    }

    [Fact]
    public void A04_Manifest_MapsEverySliceAssetToExistingGlbWithFrozenDimensions()
    {
        var assetsDir = Path.Combine(TestData.RepoRoot, "game", "assets");
        var manifest = JsonNode.Parse(File.ReadAllText(Path.Combine(assetsDir, "manifest.json")))!;
        var inventory = JsonNode.Parse(File.ReadAllText(
            Path.Combine(TestData.RepoRoot, "data", "assets", "asset_inventory.json")))!;
        var inventoryById = inventory["assets"]!.AsArray()
            .ToDictionary(node => node!["id"]!.GetValue<string>(), node => node!);

        Assert.Equal(1, manifest["schema_version"]!.GetValue<int>());
        Assert.Equal(15, manifest["asset_count"]!.GetValue<int>());
        Assert.Equal("+X", manifest["forward_axis"]!.GetValue<string>());
        Assert.Equal("+Y", manifest["up_axis"]!.GetValue<string>());
        Assert.Equal("data/assets/asset_inventory.json", manifest["source_inventory"]!.GetValue<string>());

        var manifestAssets = manifest["assets"]!.AsObject();
        Assert.Equal(ExpectedAssetIds.ToHashSet(), manifestAssets.Select(pair => pair.Key).ToHashSet());
        Assert.Equal(15, manifestAssets.Count);

        foreach (var (assetId, node) in manifestAssets)
        {
            var asset = node!;
            var source = inventoryById[assetId];
            var expectedResPath = $"res://assets/models/{assetId}.glb";
            Assert.Equal(expectedResPath, asset["res_path"]!.GetValue<string>());
            Assert.Equal(assetId, asset["asset_id"]!.GetValue<string>());
            Assert.Equal(source["kind"]!.GetValue<string>(), asset["kind"]!.GetValue<string>());
            Assert.Equal(source["phase"]!.GetValue<string>(), asset["phase"]!.GetValue<string>());
            Assert.Equal(source["files"]!["glb"]!.GetValue<string>(), asset["source_glb"]!.GetValue<string>());

            var filePath = Path.Combine(assetsDir, "models", $"{assetId}.glb");
            Assert.True(File.Exists(filePath), $"Missing GLB for manifest asset {assetId}.");
            Assert.True(new FileInfo(filePath).Length > 0, $"Empty GLB for manifest asset {assetId}.");

            foreach (var axis in new[] { "x", "y", "z" })
            {
                Assert.Equal(
                    source["dimensions_m"]![axis]!.GetValue<double>(),
                    asset["dimensions_m"]![axis]!.GetValue<double>());
            }

            var sourceBbox = source["bbox_m"]!;
            var manifestBbox = asset["bbox_m"]!;
            foreach (var bound in new[] { "min", "max" })
            {
                var expectedValues = sourceBbox[bound]!.AsArray()
                    .Select(value => value!.GetValue<double>()).ToArray();
                var actualValues = manifestBbox[bound]!.AsArray()
                    .Select(value => value!.GetValue<double>()).ToArray();
                Assert.Equal(expectedValues, actualValues);
            }
        }
    }
}
