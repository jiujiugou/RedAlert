using System;
using System.Collections.Generic;
using System.IO;
using Godot;
using RedAlert.Core.Data;
using TokisanGames;

namespace RedAlert.Client;

/// <summary>
/// Standalone visual showcase of the converted original Red Alert 2 map
/// "Official Tournament Map A" (Westwood Studios) on a continuous Terrain3D height field.
/// No buildings, vehicles, infantry or UI: Terrain3D (36 ocean/Island regions), water, trees,
/// camera, sun and sky only.
/// Controls: right-drag orbit, wheel zoom, WASD pan, 1 overview / 2 RTS camera, F1 validation.
/// </summary>
public partial class MapShowcase : Node3D
{
    private const float RegionMeters = 96f; // 128 * 0.75
    private const float VertexSpacing = 0.75f;
    private const int RegionSize = 128;

    // uv_scale semantics: texture repeats every 2/uv_scale metres (Terrain3D lightweight shader).
    // Layer mapping: 0 grass, 1 dirt(rough), 2 road(dirt/paved path), 3 rock(cliff), 4 sand/water bed, 5 ore.
    private static readonly (int Id, string Name, string Prefix, float UvScale, float NormalDepth, float DetileRot, Color Tint)[] Layers =
    {
        (0, "grass",  "grass",        0.55f, 1.30f, 0.22f, new Color(0.80f, 1.06f, 0.70f)),
        (1, "dirt",   "dirt",         0.55f, 1.35f, 0.26f, new Color(0.94f, 0.90f, 0.80f)),
        (2, "road",   "road",         0.45f, 1.40f, 0.18f, new Color(0.96f, 0.90f, 0.82f)),
        (3, "rock",   "ac_rock030",   0.45f, 1.70f, 0.32f, new Color(1.08f, 1.08f, 1.10f)),
        (4, "sand",   "gravel",       0.50f, 1.25f, 0.24f, new Color(1.16f, 1.05f, 0.84f)),
        (5, "ore",    "ac_ground030", 0.50f, 1.45f, 0.24f, new Color(0.92f, 0.74f, 0.36f)),
    };

    // Inner 4 regions (-1,-1)..(0,0) are the exact 192x192m playable world;
    // the surrounding 32 regions are continuous non-playable ocean out to +-288m.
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

    private readonly Ra2OfficialMapGenerator _generator = new();
    private Terrain3D _terrain = null!;
    private Camera3D _camera = null!;
    private DirectionalLight3D _sun = null!;

    private bool _rightDragging;
    private float _yaw = 30f;
    private float _pitch = 46f;
    private float _distance = 225f;
    private Vector3 _target = new(0f, 2.5f, 4f);
    private int _frame;
    private bool _screenshotDone;
    private bool _validationDone;

    public override void _Ready()
    {
        _terrain = Terrain3D.Bind(GetNode("Terrain3D"));
        _camera = GetNode<Camera3D>("Camera3D");
        _sun = GetNode<DirectionalLight3D>("DirectionalLight3D");

        ConfigureTerrain();
        ConfigureAssets();
        ConfigureMaterial();
        ConfigureEnvironment();
        ConfigureSun();

        // Original RA2 water ring + shores (one plane at WaterLevelM, shader ripples in gl_compatibility).
        AddChild(RedAlertMapDressing.BuildWater(_generator.WaterLevelM, 1400f));
        // Trees placed at the converted original map actor positions (trees / tibtre).
        AddChild(RedAlertMapDressing.BuildTreesAt(_generator.Trees, _generator.HeightAt));
        // Ore / gem crystal dressing on the four converted ore fields.
        AddChild(RedAlertMapDressing.BuildOreFields(_generator.OreFields, _generator.HeightAt));

        ApplyCameraPreset(System.Environment.GetEnvironmentVariable("REDALERT_MAP_PRESET") != "2");

        GD.Print($"MapShowcase ready: title=\"{_generator.Title}\" regions={_terrain.Data.GetRegionCount()}, " +
                 $"heightRange={_terrain.Data.GetHeightRange()}, assets={_terrain.Assets?.GetTextureCount()}, " +
                 $"trees={_generator.Trees.Count}, oreFields={_generator.OreFields.Count}");
    }

    public override void _Process(double delta)
    {
        _frame++;
        HandleKeyboardPan(delta);

        if (!_validationDone && _frame >= 3)
        {
            _validationDone = true;
            _generator.Validate().PrintReport();
        }

        // One automatic screenshot after shaders/textures have settled.
        if (!_screenshotDone && _frame >= 10)
        {
            _screenshotDone = true;
            CaptureScreenshot();
        }
    }

    public override void _Input(InputEvent @event)
    {
        if (@event is InputEventMouseButton mb)
        {
            if (mb.ButtonIndex == MouseButton.Right)
            {
                _rightDragging = mb.Pressed;
                GetViewport().SetInputAsHandled();
            }
            else if (mb.Pressed && mb.ButtonIndex == MouseButton.WheelUp)
            {
                _distance = Mathf.Clamp(_distance * 0.9f, 55f, 400f);
                UpdateCameraTransform();
                GetViewport().SetInputAsHandled();
            }
            else if (mb.Pressed && mb.ButtonIndex == MouseButton.WheelDown)
            {
                _distance = Mathf.Clamp(_distance * 1.1f, 55f, 400f);
                UpdateCameraTransform();
                GetViewport().SetInputAsHandled();
            }
        }
        else if (@event is InputEventMouseMotion mm && _rightDragging)
        {
            _yaw -= mm.Relative.X * 0.25f;
            _pitch = Mathf.Clamp(_pitch + mm.Relative.Y * 0.2f, 15f, 82f);
            UpdateCameraTransform();
            GetViewport().SetInputAsHandled();
        }
        else if (@event is InputEventKey key && key.Pressed && !key.Echo)
        {
            switch (key.Keycode)
            {
                case Key.Key1:
                    ApplyCameraPreset(true);
                    GetViewport().SetInputAsHandled();
                    break;
                case Key.Key2:
                    ApplyCameraPreset(false);
                    GetViewport().SetInputAsHandled();
                    break;
                case Key.F1:
                    _generator.Validate().PrintReport();
                    GetViewport().SetInputAsHandled();
                    break;
            }
        }
    }

    // ------------------------------------------------------------------ terrain

    private void ConfigureTerrain()
    {
        _terrain.RegionSize = Terrain3D.RegionSizeEnum.Size128;
        _terrain.VertexSpacing = VertexSpacing;
        _terrain.MeshSize = 48;
        _terrain.CastShadows = RenderingServer.ShadowCastingSetting.On;

        Terrain3DData data = _terrain.Data;
        var regions = new List<Terrain3DRegion>(RegionLocations.Length);
        foreach (Vector2I loc in RegionLocations)
        {
            Terrain3DRegion region = data.AddRegionBlank(loc, false);
            WriteRegionMaps(region, loc);
            region.Edited = true;
            regions.Add(region);
        }

        data.UpdateMaps(Terrain3DRegion.MapType.Max, true);
        foreach (Terrain3DRegion region in regions) region.Edited = false;
        data.CalcHeightRange(true);
    }

    /// <summary>
    /// Writes height (FORMAT_RF metres) and control (packed uint32 bits as float) images at exact
    /// global coordinates (loc * 96 + pixel * 0.75), guaranteeing seam continuity across regions.
    /// </summary>
    private void WriteRegionMaps(Terrain3DRegion region, Vector2I loc)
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
                    SurfaceSample s = _generator.Sample(x, z);
                    WriteFloat(heightBytes, offset, s.HeightM);
                    bits = ((uint)s.BaseId << 27)
                         | ((uint)s.OverlayId << 22)
                         | ((uint)Mathf.Round(Mathf.Clamp(s.Blend, 0f, 1f) * 255f) << 14)
                         | (((uint)Mathf.Round(s.AngleDeg / 22.5f) & 0xFu) << 10)
                         | (((uint)ScaleIndex(s.ScalePct) & 0x7u) << 7);
                }
                else
                {
                    WriteFloat(heightBytes, offset, _generator.OuterHeightAt(x, z));
                    var (baseId, overlayId, blend) = _generator.OuterControlAt(x, z);
                    bits = ((uint)baseId << 27)
                         | ((uint)overlayId << 22)
                         | ((uint)Mathf.Round(Mathf.Clamp(blend, 0f, 1f) * 255f) << 14);
                }
                WriteFloat(controlBytes, offset, BitConverter.Int32BitsToSingle(unchecked((int)bits)));
            }
        }

        Image heightMap = Image.CreateFromData(RegionSize, RegionSize, false, Image.Format.Rf, heightBytes);
        Image controlMap = Image.CreateFromData(RegionSize, RegionSize, false, Image.Format.Rf, controlBytes);
        region.HeightMap = heightMap;
        region.ControlMap = controlMap;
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

    private void ConfigureAssets()
    {
        var dataRoot = DataRoot.Resolve();
        var assets = Terrain3DAssets.Instantiate();
        var textureList = new Godot.Collections.Array();
        foreach (var layer in Layers)
        {
            var albedo = LoadTexture(Path.Combine(dataRoot.TerrainTexturesDirectory, layer.Prefix + "_alb_ht.png"));
            var normal = LoadTexture(Path.Combine(dataRoot.TerrainTexturesDirectory, layer.Prefix + "_nrm_rgh.png"));
            if (albedo == null || normal == null)
            {
                GD.PrintErr($"MapShowcase: missing texture pair for layer {layer.Id} ({layer.Name})");
                continue;
            }

            var tex = Terrain3DTextureAsset.Instantiate();
            tex.Name = layer.Name;
            tex.Id = layer.Id;
            tex.AlbedoTexture = albedo;
            tex.NormalTexture = normal;
            tex.AlbedoColor = layer.Tint;
            tex.UvScale = layer.UvScale;
            tex.NormalDepth = layer.NormalDepth;
            tex.DetilingRotation = layer.DetileRot;
            tex.DetilingShift = 0.15f;
            tex.AoStrength = 0.75f;
            tex.AoLightAffect = 0.4f;
            textureList.Add(tex);
        }

        assets.TextureList = textureList;
        assets.UpdateTextureList();
        _terrain.Assets = assets;
    }

    private static Texture2D? LoadTexture(string path)
    {
        var bytes = Godot.FileAccess.GetFileAsBytes(path);
        if (bytes is null)
        {
            GD.PrintErr($"MapShowcase: missing texture {path}");
            return null;
        }

        var image = new Image();
        if (image.LoadPngFromBuffer(bytes) != Error.Ok)
        {
            GD.PrintErr($"MapShowcase: failed to decode {path}");
            return null;
        }

        image.GenerateMipmaps();
        return ImageTexture.CreateFromImage(image);
    }

    private void ConfigureMaterial()
    {
        Terrain3DMaterial material = _terrain.Material;
        material.MacroVariationEnabled = true;
        material.DualScalingEnabled = false;
        material.TextureFiltering = Terrain3DMaterial.TextureFilteringEnum.LinearAnisotropic;
        material.WorldBackground = Terrain3DMaterial.WorldBackgroundEnum.None;
        material.SetShaderParam("macro_variation1", new Color(0.84f, 0.88f, 0.80f));
        material.SetShaderParam("macro_variation2", new Color(1.06f, 1.00f, 0.88f));
        material.SetShaderParam("macro_variation_slope", 0.35f);
        material.Update((long)Terrain3DMaterial.UpdateFlags.FullRebuild);
    }

    // ------------------------------------------------------------------ environment / lighting

    private void ConfigureEnvironment()
    {
        var envNode = GetNode<WorldEnvironment>("WorldEnvironment");
        var env = new Godot.Environment();
        env.BackgroundMode = Godot.Environment.BGMode.Sky;
        var sky = new ProceduralSkyMaterial();
        sky.SkyTopColor = new Color(0.16f, 0.32f, 0.56f);
        sky.SkyHorizonColor = new Color(0.55f, 0.66f, 0.74f);
        sky.GroundBottomColor = new Color(0.20f, 0.34f, 0.44f);
        sky.GroundHorizonColor = new Color(0.42f, 0.55f, 0.66f);
        sky.SunAngleMax = 4f;
        env.Sky = new Sky { SkyMaterial = sky };
        env.AmbientLightSource = Godot.Environment.AmbientSource.Sky;
        env.AmbientLightSkyContribution = 0.32f;
        env.AmbientLightColor = new Color(0.36f, 0.39f, 0.38f);
        env.AmbientLightEnergy = 0.34f;
        env.TonemapMode = Godot.Environment.ToneMapper.Filmic;
        env.TonemapExposure = 0.96f;
        env.FogEnabled = true;
        env.FogMode = Godot.Environment.FogModeEnum.Depth;
        env.FogLightColor = new Color(0.52f, 0.62f, 0.70f);
        env.FogDepthBegin = 240f;
        env.FogDepthEnd = 560f;
        env.FogSkyAffect = 0f;
        envNode.Environment = env;
    }

    private void ConfigureSun()
    {
        // Gossy sunlight from the side: plateau cliffs throw readable shadows and the sea gets glints.
        _sun.RotationDegrees = new Vector3(-34f, -48f, 0f);
        _sun.LightColor = new Color(1.0f, 0.95f, 0.86f);
        _sun.LightEnergy = 1.25f;
        _sun.ShadowEnabled = true;
        _sun.ShadowBias = 0.06f;
        _sun.ShadowNormalBias = 0.04f;
    }

    // ------------------------------------------------------------------ camera & debug

    private void ApplyCameraPreset(bool overview)
    {
        _target = new Vector3(0f, 2.0f, 5f);
        if (overview)
        {
            // Full island + surrounding ocean, slightly off-axis toward the south-west.
            _yaw = 20f;
            _pitch = 45f;
            _distance = 172f;
            _camera.Fov = 50f;
        }
        else
        {
            // RTS 45-degree view: central plateau, western ore field and tree belts.
            _yaw = 32f;
            _pitch = 45f;
            _distance = 95f;
            _camera.Fov = 50f;
            _target = new Vector3(-8f, 3.0f, 4f);
        }
        UpdateCameraTransform();
    }

    private void HandleKeyboardPan(double delta)
    {
        float speed = (float)delta * 45f;
        Vector3 forward = new(MathF.Sin(_yaw * MathF.PI / 180f), 0, MathF.Cos(_yaw * MathF.PI / 180f));
        Vector3 right = new(forward.Z, 0, -forward.X);
        Vector3 move = Vector3.Zero;
        if (Input.IsKeyPressed(Key.W)) move -= forward * speed;
        if (Input.IsKeyPressed(Key.S)) move += forward * speed;
        if (Input.IsKeyPressed(Key.A)) move -= right * speed;
        if (Input.IsKeyPressed(Key.D)) move += right * speed;
        if (move != Vector3.Zero)
        {
            _target = new Vector3(
                Mathf.Clamp(_target.X + move.X, -100f, 100f),
                _target.Y,
                Mathf.Clamp(_target.Z + move.Z, -100f, 100f));
            UpdateCameraTransform();
        }
    }

    private void UpdateCameraTransform()
    {
        float yaw = _yaw * MathF.PI / 180f;
        float pitch = _pitch * MathF.PI / 180f;
        Vector3 offset = new Vector3(
            MathF.Sin(yaw) * MathF.Cos(pitch),
            MathF.Sin(pitch),
            MathF.Cos(yaw) * MathF.Cos(pitch)) * _distance;
        _camera.Position = _target + offset;
        _camera.LookAt(_target);
    }

    private void CaptureScreenshot()
    {
        string? disabled = System.Environment.GetEnvironmentVariable("REDALERT_MAP_SCREENSHOT");
        if (disabled == "0") return;
        if (DisplayServer.GetName() == "headless") return;

        string path = System.Environment.GetEnvironmentVariable("REDALERT_MAP_SCREENSHOT_PATH")
                      ?? "D:/Code/RedAlert/.workbuddy/tmp/map_showcase.png";
        try
        {
            string? dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            Image image = GetViewport().GetTexture().GetImage();
            Error err = image.SavePng(path);
            GD.Print($"MapShowcase: screenshot err={err} path={path} size={image.GetSize()}");
        }
        catch (Exception ex)
        {
            GD.PrintErr($"MapShowcase: screenshot failed: {ex.Message}");
        }
    }
}
