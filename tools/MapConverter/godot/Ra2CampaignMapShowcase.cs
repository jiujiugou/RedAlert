using System;
using System.IO;
using Godot;
using TokisanGames;

namespace RedAlert.Client;

/// <summary>
/// Runtime showcase for a baked RA2 campaign map. Terrain3D region data is loaded from
/// TerrainDataDirectory (saved by Ra2CampaignMapBaker); the JSON is used for trees, ore fields,
/// water level, validation and camera framing.
/// </summary>
public partial class Ra2CampaignMapShowcase : Node3D
{
    [Export] public string MapJsonPath = "";
    [Export] public string TerrainDataDirectory = "";
    [Export] public string AssetsPath = "res://assets/terrain/ra2_tournament_assets.tres";

    private Ra2OfficialMapGenerator _generator = null!;
    private Terrain3D _terrain = null!;
    private Camera3D _camera = null!;
    private DirectionalLight3D _sun = null!;

    private bool _rightDragging;
    private float _yaw = 20f;
    private float _pitch = 45f;
    private float _distance = 220f;
    private Vector3 _target = new(0f, 2.5f, 0f);
    private int _frame;
    private bool _screenshotDone;
    private bool _validationDone;

    public override void _Ready()
    {
        _terrain = Terrain3D.Bind(GetNode("Terrain3D"));
        _camera = GetNode<Camera3D>("Camera3D");
        _sun = GetNode<DirectionalLight3D>("DirectionalLight3D");

        _generator = new Ra2OfficialMapGenerator(ResolveDataPath(MapJsonPath));

        _terrain.RegionSize = Terrain3D.RegionSizeEnum.Size128;
        _terrain.VertexSpacing = 0.75f;
        _terrain.MeshSize = 48;
        _terrain.CastShadows = RenderingServer.ShadowCastingSetting.On;
        if (!string.IsNullOrEmpty(TerrainDataDirectory))
            _terrain.Data.LoadDirectory(ResolveDataPath(TerrainDataDirectory));
        if (!string.IsNullOrEmpty(AssetsPath))
            _terrain.Assets = Terrain3DAssets.Load(AssetsPath);

        ConfigureMaterial();
        ConfigureEnvironment();
        ConfigureSun();

        AddChild(RedAlertMapDressing.BuildWater(_generator.WaterLevelM, 1400f));
        AddChild(RedAlertMapDressing.BuildTreesAt(_generator.Trees, _generator.HeightAt));
        AddChild(RedAlertMapDressing.BuildOreFields(_generator.OreFields, _generator.HeightAt));

        ApplyCameraPreset(System.Environment.GetEnvironmentVariable("REDALERT_MAP_PRESET") == "2");

        GD.Print($"Ra2CampaignMapShowcase ready: title=\"{_generator.Title}\" regions={_terrain.Data.GetRegionCount()}, " +
                 $"heightRange={_terrain.Data.GetHeightRange()}, assets={_terrain.Assets?.GetTextureCount()}, " +
                 $"trees={_generator.Trees.Count}, oreFields={_generator.OreFields.Count}");
    }

    private static string ResolveDataPath(string path)
    {
        if (!path.StartsWith("res://../../", StringComparison.Ordinal))
            return path;
        string projectRoot = ProjectSettings.GlobalizePath("res://");
        return Path.GetFullPath(Path.Combine(projectRoot, path.Substring("res://".Length)));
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
                _distance = Mathf.Clamp(_distance * 0.9f, 55f, 500f);
                UpdateCameraTransform();
                GetViewport().SetInputAsHandled();
            }
            else if (mb.Pressed && mb.ButtonIndex == MouseButton.WheelDown)
            {
                _distance = Mathf.Clamp(_distance * 1.1f, 55f, 500f);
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
                    ApplyCameraPreset(false);
                    GetViewport().SetInputAsHandled();
                    break;
                case Key.Key2:
                    ApplyCameraPreset(true);
                    GetViewport().SetInputAsHandled();
                    break;
                case Key.F1:
                    _generator.Validate().PrintReport();
                    GetViewport().SetInputAsHandled();
                    break;
            }
        }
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
        _sun.RotationDegrees = new Vector3(-34f, -48f, 0f);
        _sun.LightColor = new Color(1.0f, 0.95f, 0.86f);
        _sun.LightEnergy = 1.25f;
        _sun.ShadowEnabled = true;
        _sun.ShadowBias = 0.06f;
        _sun.ShadowNormalBias = 0.04f;
    }

    private void ApplyCameraPreset(bool rts)
    {
        float cx = (_generator.WorldMinX + _generator.WorldMaxX) * 0.5f;
        float cz = (_generator.WorldMinZ + _generator.WorldMaxZ) * 0.5f;
        float span = Mathf.Max(_generator.WorldMaxX - _generator.WorldMinX, _generator.WorldMaxZ - _generator.WorldMinZ);
        _target = new Vector3(cx, 2.0f, cz);
        if (rts)
        {
            _yaw = 32f;
            _pitch = 45f;
            _distance = Mathf.Clamp(span * 0.55f, 70f, 180f);
            _camera.Fov = 50f;
        }
        else
        {
            _yaw = 20f;
            _pitch = 45f;
            _distance = Mathf.Clamp(span * 1.05f + 20f, 120f, 360f);
            _camera.Fov = 50f;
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
                      ?? "D:/Code/RedAlert/.workbuddy/tmp/campaign_showcase.png";
        try
        {
            string? dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            Image image = GetViewport().GetTexture().GetImage();
            Error err = image.SavePng(path);
            GD.Print($"Ra2CampaignMapShowcase: screenshot err={err} path={path} size={image.GetSize()}");
        }
        catch (Exception ex)
        {
            GD.PrintErr($"Ra2CampaignMapShowcase: screenshot failed: {ex.Message}");
        }
    }
}
