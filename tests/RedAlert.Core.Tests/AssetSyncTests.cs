using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;

namespace RedAlert.Core.Tests;

public sealed class AssetSyncTests
{
    private static readonly string[] ExpectedAssetIds =
    {
        "a_barracks",
        "a_construction_yard",
        "a_grenadier",
        "a_light_tank",
        "a_medium_tank",
        "a_ore_refinery",
        "a_ore_truck",
        "a_power_plant",
        "a_rifleman",
        "a_rocket",
        "a_war_factory",
        "fx_explosion_large",
        "fx_explosion_medium",
        "fx_explosion_small",
        "gapill",
        "gatech",
        "gaorep",
        "t_dirt_00",
        "t_grass_00",
        "t_ore_00",
        "t_pave_00",
    };

    private static readonly string[] ExpectedSfxIds =
    {
        "ui_click",
        "build_start",
        "build_complete",
        "unit_ready",
        "rifle_shot",
        "rocket_shot",
        "cannon_shot",
        "explosion_small",
        "explosion_large",
        "ore_unload",
        "victory",
        "defeat",
        "error",
    };

    [Fact]
    public void A03_AssetSync_CopiesOnlyVerticalSliceSubsetIntoClient()
    {
        var stdout = RunPython("tools/AssetSync/sync_assets.py --check");
        Assert.Contains("ASSET_SYNC_OK assets=21", stdout, StringComparison.Ordinal);
        var inventoryCheck = RunPython("tools/AssetSync/sync_assets.py --check-inventory");
        Assert.Contains("ASSET_INVENTORY_OK assets=631", inventoryCheck, StringComparison.Ordinal);

        var modelsDir = Path.Combine(TestData.RepoRoot, "src", "desktop", "assets", "models");
        Assert.True(Directory.Exists(modelsDir));
        var actualFiles = Directory.GetFiles(modelsDir)
            .Select(path => Path.GetFileName(path))
            .OfType<string>()
            .Where(name => name.EndsWith(".glb", StringComparison.Ordinal))
            .ToHashSet();
        var expectedFiles = ExpectedAssetIds.Select(id => $"{id}.glb").ToHashSet();
        Assert.Equal(expectedFiles, actualFiles);
        Assert.Equal(21, actualFiles.Count);

        foreach (var id in ExpectedAssetIds)
        {
            var path = Path.Combine(modelsDir, $"{id}.glb");
            var bytes = File.ReadAllBytes(path);
            Assert.True(bytes.Length > 0, $"{path} is empty.");
            Assert.Equal("glTF", Encoding.ASCII.GetString(bytes, 0, 4));
        }

        var inventory = JsonNode.Parse(File.ReadAllText(
            Path.Combine(TestData.RepoRoot, "data", "assets", "asset_inventory.json")))!;
        Assert.Equal(21, ExpectedAssetIds.Length);
        Assert.Equal(631, inventory["assets"]!.AsArray().Count);
    }

    [Fact]
    public void A04_Manifest_MapsEverySliceAssetToExistingGlbWithFrozenDimensions()
    {
        var assetsDir = Path.Combine(TestData.RepoRoot, "src", "desktop", "assets");
        var manifest = JsonNode.Parse(File.ReadAllText(Path.Combine(assetsDir, "manifest.json")))!;
        var inventory = JsonNode.Parse(File.ReadAllText(
            Path.Combine(TestData.RepoRoot, "data", "assets", "asset_inventory.json")))!;
        var inventoryById = inventory["assets"]!.AsArray()
            .ToDictionary(node => node!["id"]!.GetValue<string>(), node => node!);

        Assert.Equal(1, manifest["schema_version"]!.GetValue<int>());
        Assert.Equal(21, manifest["asset_count"]!.GetValue<int>());
        Assert.Equal("+X", manifest["forward_axis"]!.GetValue<string>());
        Assert.Equal("+Y", manifest["up_axis"]!.GetValue<string>());
        Assert.Equal("data/assets/asset_inventory.json", manifest["source_inventory"]!.GetValue<string>());

        var manifestAssets = manifest["assets"]!.AsObject();
        Assert.Equal(ExpectedAssetIds.ToHashSet(), manifestAssets.Select(pair => pair.Key).ToHashSet());
        Assert.Equal(21, manifestAssets.Count);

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

    [Fact]
    public void A05_M3RuntimeSubset_IsExactly21ApprovedModels()
    {
        var first = RunPython("tools/AssetSync/sync_assets.py --check");
        var second = RunPython("tools/AssetSync/sync_assets.py --check");
        Assert.Contains("ASSET_SYNC_OK assets=21", first, StringComparison.Ordinal);
        Assert.Equal(first, second);

        var assetsDir = Path.Combine(TestData.RepoRoot, "src", "desktop", "assets");
        var manifest = JsonNode.Parse(File.ReadAllText(Path.Combine(assetsDir, "manifest.json")))!;
        Assert.Equal(21, manifest["asset_count"]!.GetValue<int>());
        var assets = manifest["assets"]!.AsObject();
        Assert.Equal(21, assets.Count);
        Assert.Equal(ExpectedAssetIds.ToHashSet(), assets.Select(pair => pair.Key).ToHashSet());
        Assert.All(assets, pair =>
        {
            var phase = pair.Value!["phase"]!.GetValue<string>();
            Assert.True(phase is "P0" or "P1", $"Disallowed runtime phase {phase} for {pair.Key}.");
            var resPath = pair.Value["res_path"]!.GetValue<string>();
            Assert.Equal($"res://assets/models/{pair.Key}.glb", resPath);
            var localPath = Path.Combine(assetsDir, "models", $"{pair.Key}.glb");
            Assert.True(File.Exists(localPath) && new FileInfo(localPath).Length > 0);
        });

        Assert.Equal(
            ExpectedAssetIds.Select(id => $"{id}.glb").ToHashSet(),
            Directory.GetFiles(Path.Combine(assetsDir, "models"), "*.glb")
                .Select(Path.GetFileName)
                .OfType<string>()
                .ToHashSet());
    }

    [Fact]
    public void A06_ManifestMetadataMatchesFrozenInventoryAndCheckDetectsTampering()
    {
        var assetsDir = Path.Combine(TestData.RepoRoot, "src", "desktop", "assets");
        var manifest = JsonNode.Parse(File.ReadAllText(Path.Combine(assetsDir, "manifest.json")))!;
        var inventory = JsonNode.Parse(File.ReadAllText(
            Path.Combine(TestData.RepoRoot, "data", "assets", "asset_inventory.json")))!;
        var inventoryById = inventory["assets"]!.AsArray()
            .ToDictionary(node => node!["id"]!.GetValue<string>(), node => node!);

        Assert.Equal("data/assets/asset_inventory.json", manifest["source_inventory"]!.GetValue<string>());
        foreach (var (assetId, node) in manifest["assets"]!.AsObject())
        {
            var entry = node!;
            var source = inventoryById[assetId];
            Assert.Equal(source["files"]!["glb"]!.GetValue<string>(), entry["source_glb"]!.GetValue<string>());
            Assert.Equal(source["kind"]!.GetValue<string>(), entry["kind"]!.GetValue<string>());
            Assert.Equal(source["phase"]!.GetValue<string>(), entry["phase"]!.GetValue<string>());
            foreach (var axis in new[] { "x", "y", "z" })
            {
                Assert.Equal(
                    source["dimensions_m"]![axis]!.GetValue<double>(),
                    entry["dimensions_m"]![axis]!.GetValue<double>());
            }
        }

        foreach (var id in new[] { "gapill", "gatech", "gaorep" })
        {
            Assert.Equal("P1", manifest["assets"]![id]!["phase"]!.GetValue<string>());
        }

        foreach (var id in new[] { "a_grenadier", "a_light_tank", "a_medium_tank" })
        {
            Assert.Equal("P0", manifest["assets"]![id]!["phase"]!.GetValue<string>());
        }

        var checkScript = """
import json, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path('tools/AssetSync').resolve()))
import sync_assets as sync
assets, manifest = sync.build_plan()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    models = root / 'models'
    models.mkdir()
    import argparse
    class Args: check = False
    old_models, old_manifest = sync.MODELS_DIR, sync.MANIFEST_PATH
    sync.MODELS_DIR, sync.MANIFEST_PATH = models, root / 'manifest.json'
    try:
        sync.sync(assets, manifest)
        assert sync.check(assets, manifest) == []
        (models / 'gapill.glb').unlink()
        assert sync.check(assets, manifest)
        sync.sync(assets, manifest)
        (models / 'extra.glb').write_bytes(b'glTF')
        assert sync.check(assets, manifest)
        sync.sync(assets, manifest)
        (models / 'gapill.glb').write_bytes(b'glTF')
        assert sync.check(assets, manifest)
    finally:
        sync.MODELS_DIR, sync.MANIFEST_PATH = old_models, old_manifest
print('CHECK_CONTRACT_OK')
""";
        Assert.Contains("CHECK_CONTRACT_OK", RunPythonInline(checkScript), StringComparison.Ordinal);
    }

    [Fact]
    public void A07_M3Sfx_AreDeterministicPcmWavWithProvenance()
    {
        var audioDir = Path.Combine(TestData.RepoRoot, "src", "desktop", "assets", "audio");
        var manifestPath = Path.Combine(audioDir, "audio_manifest.json");
        var firstManifest = File.ReadAllBytes(manifestPath);
        var firstHashes = ExpectedSfxIds
            .ToDictionary(id => id, id => Sha256(Path.Combine(audioDir, $"{id}.wav")));

        var checkOut = RunPython("tools/generate_m3_sfx.py --check");
        var generateOut = RunPython("tools/generate_m3_sfx.py");
        var secondCheckOut = RunPython("tools/generate_m3_sfx.py --check");
        Assert.Contains("M3_SFX_OK sfx=13 provenance=generated:m3_sfx_v1", checkOut, StringComparison.Ordinal);
        Assert.Contains("M3_SFX_WRITTEN sfx=13", generateOut, StringComparison.Ordinal);
        Assert.Equal(checkOut, secondCheckOut);
        Assert.Equal(firstManifest, File.ReadAllBytes(manifestPath));

        var manifest = JsonNode.Parse(firstManifest)!;
        Assert.Equal(1, manifest["schema_version"]!.GetValue<int>());
        Assert.Equal("generated:m3_sfx_v1", manifest["provenance"]!.GetValue<string>());
        Assert.Equal(13, manifest["sfx_count"]!.GetValue<int>());
        var sfx = manifest["sfx"]!.AsObject();
        Assert.Equal(ExpectedSfxIds.ToHashSet(), sfx.Select(pair => pair.Key).ToHashSet());

        foreach (var (id, node) in sfx)
        {
            var entry = node!;
            Assert.Equal($"res://assets/audio/{id}.wav", entry["res_path"]!.GetValue<string>());
            Assert.Equal($"{id}.wav", entry["file"]!.GetValue<string>());
            Assert.Equal("pcm_s16le", entry["format"]!.GetValue<string>());
            Assert.Equal(22050, entry["sample_rate"]!.GetValue<int>());
            Assert.Equal(1, entry["channels"]!.GetValue<int>());
            Assert.Equal(16, entry["bits_per_sample"]!.GetValue<int>());

            var path = Path.Combine(audioDir, $"{id}.wav");
            var bytes = File.ReadAllBytes(path);
            Assert.True(bytes.Length > 44);
            Assert.Equal("RIFF", Encoding.ASCII.GetString(bytes, 0, 4));
            Assert.Equal("WAVE", Encoding.ASCII.GetString(bytes, 8, 4));
            Assert.Equal("fmt ", Encoding.ASCII.GetString(bytes, 12, 4));
            Assert.Equal("data", Encoding.ASCII.GetString(bytes, 36, 4));
            Assert.Equal(bytes.Length - 8, BitConverter.ToInt32(bytes, 4));
            Assert.Equal(bytes.Length, entry["bytes"]!.GetValue<int>());
            var hash = Sha256(path);
            Assert.Equal(hash, entry["sha256"]!.GetValue<string>());
            Assert.Equal(firstHashes[id], hash);
        }

        var generatorSource = File.ReadAllText(
            Path.Combine(TestData.RepoRoot, "tools", "generate_m3_sfx.py"));
        Assert.DoesNotContain("import random", generatorSource, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("import time", generatorSource, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("urllib", generatorSource, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("http://", generatorSource, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("https://", generatorSource, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain(".mix", generatorSource, StringComparison.OrdinalIgnoreCase);
    }

    private static string Sha256(string path) =>
        Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();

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
        // Drain both pipes concurrently to avoid a deadlock when stderr exceeds the OS pipe buffer.
        var stdoutTask = process.StandardOutput.ReadToEndAsync();
        var stderrTask = process.StandardError.ReadToEndAsync();
        var drained = Task.WhenAll(stdoutTask, stderrTask).Wait(30_000);
        Assert.True(drained && process.WaitForExit(5_000), $"Python command timed out: {arguments}");
        var stdout = stdoutTask.GetAwaiter().GetResult();
        var stderr = stderrTask.GetAwaiter().GetResult();
        Assert.True(
            process.ExitCode == 0,
            $"Python command failed ({process.ExitCode}): {arguments}\n{stdout}{stderr}");
        return stdout;
    }

    private static string RunPythonInline(string script)
    {
        var encoded = Convert.ToBase64String(Encoding.UTF8.GetBytes(script));
        return RunPython($"-c \"import base64; exec(base64.b64decode('{encoded}').decode('utf-8'))\"");
    }
}
