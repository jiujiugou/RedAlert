using System;
using System.Collections.Generic;
using System.IO;
using Godot;
using TokisanGames;

namespace RedAlert.Client;

/// <summary>
/// Headless bake tool: reads every campaign map JSON from data/ra2_maps/converted/campaign,
/// builds the 36 Terrain3D regions, saves region .res files under data/ra2_maps/godot/campaign/terrain
/// and writes ready-to-open .tscn scenes under data/ra2_maps/godot/campaign/scenes.
/// Run inside a Godot project with this script and BakeCampaignMaps.tscn copied under res://.
/// </summary>
public partial class Ra2CampaignMapBaker : Node
{
    private const int RegionSize = 128;
    private const float VertexSpacing = 0.75f;
    private const string JsonSubdir = "converted/campaign";
    private const string TerrainSubdir = "godot/campaign/terrain";
    private const string SceneSubdir = "godot/campaign/scenes";
    private const string AssetsPath = "res://assets/terrain/ra2_tournament_assets.tres";

    private static string DataRootAbs =>
        Path.GetFullPath(Path.Combine(ProjectSettings.GlobalizePath("res://"), "../../data/ra2_maps"));

    private static readonly Vector2I[] RegionLocations = BuildRegionLocations();

    private static Vector2I[] BuildRegionLocations()
    {
        var list = new List<Vector2I>(36);
        for (int z = -3; z <= 2; z++)
            for (int x = -3; x <= 2; x++)
                list.Add(new Vector2I(x, z));
        return list.ToArray();
    }

    private static bool IsPlayableRegion(Vector2I loc) => loc.X is -1 or 0 && loc.Y is -1 or 0;

    public override void _Ready()
    {
        string jsonAbs = Path.Combine(DataRootAbs, JsonSubdir);
        string dataAbs = Path.Combine(DataRootAbs, TerrainSubdir);
        string sceneAbs = Path.Combine(DataRootAbs, SceneSubdir);
        Directory.CreateDirectory(dataAbs);
        Directory.CreateDirectory(sceneAbs);

        string[] files = Directory.GetFiles(jsonAbs, "*.json");
        Array.Sort(files, StringComparer.OrdinalIgnoreCase);
        GD.Print($"Ra2CampaignMapBaker: {files.Length} maps");

        int ok = 0;
        foreach (string file in files)
        {
            string id = Path.GetFileNameWithoutExtension(file);
            string jsonPath = Path.Combine(jsonAbs, $"{id}.json");
            string dataPath = Path.Combine(dataAbs, id);
            string scenePath = Path.Combine(sceneAbs, $"{id}.tscn");
            Directory.CreateDirectory(dataPath);

            try
            {
                var generator = new Ra2OfficialMapGenerator(jsonPath);
                Terrain3D terrain = Terrain3D.Instantiate();
                AddChild(terrain);
                terrain.RegionSize = Terrain3D.RegionSizeEnum.Size128;
                terrain.VertexSpacing = VertexSpacing;
                terrain.MeshSize = 48;
                terrain.CastShadows = RenderingServer.ShadowCastingSetting.On;

                Terrain3DData data = terrain.Data;
                var regions = new List<Terrain3DRegion>(RegionLocations.Length);
                foreach (Vector2I loc in RegionLocations)
                {
                    Terrain3DRegion region = data.AddRegionBlank(loc, false);
                    WriteRegionMaps(region, loc, generator);
                    region.Edited = true;
                    regions.Add(region);
                }
                data.UpdateMaps(Terrain3DRegion.MapType.Max, true);
                foreach (Terrain3DRegion region in regions) region.Edited = false;
                data.CalcHeightRange(true);
                data.SaveDirectory(dataPath);

                string jsonRes = $"res://../../data/ra2_maps/{JsonSubdir}/{id}.json";
                string dataRes = $"res://../../data/ra2_maps/{TerrainSubdir}/{id}";
                WriteScene(scenePath, jsonRes, dataRes);

                GD.Print($"BAKED {id}: grid={generator.GridW}x{generator.GridH} regions={data.GetRegionCount()} -> {dataPath}");
                ok++;

                RemoveChild(terrain);
                terrain.Free();
            }
            catch (Exception ex)
            {
                GD.PrintErr($"BAKE FAIL {id}: {ex}");
            }
        }
        GD.Print($"Ra2CampaignMapBaker: done {ok}/{files.Length}");
        GetTree().Quit(ok == files.Length ? 0 : 1);
    }

    private static void WriteRegionMaps(Terrain3DRegion region, Vector2I loc, Ra2OfficialMapGenerator generator)
    {
        byte[] heightBytes = new byte[RegionSize * RegionSize * 4];
        byte[] controlBytes = new byte[RegionSize * RegionSize * 4];
        bool playable = IsPlayableRegion(loc);
        for (int pz = 0; pz < RegionSize; pz++)
        {
            float z = (loc.Y * RegionSize + pz) * VertexSpacing;
            for (int px = 0; px < RegionSize; px++)
            {
                float x = (loc.X * RegionSize + px) * VertexSpacing;
                int offset = (pz * RegionSize + px) * 4;
                uint bits;
                if (playable)
                {
                    SurfaceSample s = generator.Sample(x, z);
                    WriteFloat(heightBytes, offset, s.HeightM);
                    bits = ((uint)s.BaseId << 27)
                         | ((uint)s.OverlayId << 22)
                         | ((uint)Mathf.Round(Mathf.Clamp(s.Blend, 0f, 1f) * 255f) << 14)
                         | (((uint)Mathf.Round(s.AngleDeg / 22.5f) & 0xFu) << 10)
                         | (((uint)ScaleIndex(s.ScalePct) & 0x7u) << 7);
                }
                else
                {
                    WriteFloat(heightBytes, offset, generator.OuterHeightAt(x, z));
                    var (baseId, overlayId, blend) = generator.OuterControlAt(x, z);
                    bits = ((uint)baseId << 27)
                         | ((uint)overlayId << 22)
                         | ((uint)Mathf.Round(Mathf.Clamp(blend, 0f, 1f) * 255f) << 14);
                }
                WriteFloat(controlBytes, offset, BitConverter.Int32BitsToSingle(unchecked((int)bits)));
            }
        }
        region.HeightMap = Image.CreateFromData(RegionSize, RegionSize, false, Image.Format.Rf, heightBytes);
        region.ControlMap = Image.CreateFromData(RegionSize, RegionSize, false, Image.Format.Rf, controlBytes);
    }

    private static void WriteFloat(byte[] buffer, int offset, float value)
    {
        uint bits = BitConverter.SingleToUInt32Bits(value);
        buffer[offset] = (byte)bits;
        buffer[offset + 1] = (byte)(bits >> 8);
        buffer[offset + 2] = (byte)(bits >> 16);
        buffer[offset + 3] = (byte)(bits >> 24);
    }

    private static int ScaleIndex(int scalePct) => scalePct switch
    {
        0 => 0,
        20 => 1,
        40 => 2,
        60 => 3,
        80 => 4,
        -60 => 5,
        -40 => 6,
        -20 => 7,
        _ => 0,
    };

    private static void WriteScene(string scenePath, string jsonRes, string dataRes)
    {
        string text =
            "[gd_scene load_steps=2 format=3]\n\n" +
            "[ext_resource type=\"Script\" path=\"res://scripts/Terrain/Ra2CampaignMapShowcase.cs\" id=\"1_showcase\"]\n\n" +
            "[node name=\"CampaignMap\" type=\"Node3D\"]\n" +
            "script = ExtResource(\"1_showcase\")\n" +
            $"MapJsonPath = \"{jsonRes}\"\n" +
            $"TerrainDataDirectory = \"{dataRes}\"\n" +
            $"AssetsPath = \"{AssetsPath}\"\n\n" +
            "[node name=\"Terrain3D\" type=\"Terrain3D\" parent=\".\"]\n\n" +
            "[node name=\"Camera3D\" type=\"Camera3D\" parent=\".\"]\n" +
            "current = true\n" +
            "fov = 50.0\n\n" +
            "[node name=\"DirectionalLight3D\" type=\"DirectionalLight3D\" parent=\".\"]\n\n" +
            "[node name=\"WorldEnvironment\" type=\"WorldEnvironment\" parent=\".\"]\n";
        File.WriteAllText(scenePath, text);
    }
}
