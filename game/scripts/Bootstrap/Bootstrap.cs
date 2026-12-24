using Godot;
using RedAlert.Core;

namespace RedAlert.Client;

public partial class Bootstrap : Node3D
{
    private const int MaxCatchUpTicks = 5;

    private LocalGameSession _session = null!;
    private AssetLoader _assetLoader = null!;
    private MapRenderer _mapRenderer = null!;
    private EntityView _entityView = null!;
    private InputController _inputController = null!;
    private Hud _hud = null!;
    private float _accumulator;
    private bool _catchUpWarningLogged;

    public override void _Ready()
    {
        _session = LocalGameSession.CreateSlice();
        _assetLoader = new AssetLoader();

        var camera = new Camera3D
        {
            Name = "SliceCamera",
            Projection = Camera3D.ProjectionType.Orthogonal,
            Current = true,
            Near = 0.1f,
            Far = 3000f,
            Size = 280f,
        };
        AddChild(camera);
        AddLighting();

        var initial = _session.GetSnapshot();

        _mapRenderer = new MapRenderer();
        AddChild(_mapRenderer);
        _mapRenderer.Initialize(initial);

        _entityView = new EntityView();
        _entityView.Configure(_assetLoader, _session.Rules);
        AddChild(_entityView);

        _inputController = new InputController();
        AddChild(_inputController);
        _inputController.Initialize(camera, _session);

        _hud = new Hud();
        AddChild(_hud);
        _hud.Initialize(_session, _inputController);

        _entityView.UpdateView(
            initial,
            0f,
            _inputController.SelectedIds,
            _inputController.SelectedBuildingId);
        _hud.UpdateView(initial);
    }

    private void AddLighting()
    {
        var environment = new Godot.Environment
        {
            BackgroundMode = Godot.Environment.BGMode.Color,
            BackgroundColor = new Color(0.16f, 0.17f, 0.19f),
            AmbientLightSource = Godot.Environment.AmbientSource.Color,
            AmbientLightColor = new Color(0.72f, 0.76f, 0.82f),
            AmbientLightEnergy = 0.8f,
        };
        AddChild(new WorldEnvironment
        {
            Name = "SliceEnvironment",
            Environment = environment,
        });

        var sun = new DirectionalLight3D
        {
            Name = "SliceSun",
            RotationDegrees = new Vector3(-52f, -38f, 0f),
            LightColor = new Color(1.0f, 0.96f, 0.88f),
            LightEnergy = 1.35f,
            ShadowEnabled = false,
        };
        AddChild(sun);
    }

    public override void _Process(double delta)
    {
        _accumulator += (float)delta;

        var steps = 0;
        while (_accumulator >= GrayboxConstants.TickDt && steps < MaxCatchUpTicks)
        {
            _session.AdvanceTick();
            _accumulator -= GrayboxConstants.TickDt;
            steps++;
        }

        if (_accumulator >= GrayboxConstants.TickDt)
        {
            _accumulator = 0f;
            if (!_catchUpWarningLogged)
            {
                _catchUpWarningLogged = true;
                GD.PushWarning("Simulation catch-up limit reached; dropped excess tick time.");
            }
        }

        var events = _session.DrainEvents();
        if (events.Count > 0)
        {
            _hud.HandleEvents(events);
        }

        var snapshot = _session.GetSnapshot();
        _mapRenderer.UpdateSnapshot(snapshot);
        var alpha = Mathf.Clamp(_accumulator / GrayboxConstants.TickDt, 0f, 1f);
        _entityView.UpdateView(
            snapshot,
            alpha,
            _inputController.SelectedIds,
            _inputController.SelectedBuildingId);
        _hud.UpdateView(snapshot);
    }
}
