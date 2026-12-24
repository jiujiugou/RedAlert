using Godot;
using RedAlert.Core;

namespace RedAlert.Client;

public partial class Bootstrap : Node3D
{
    private const int GrayboxUnitCount = 24;
    private const int MaxCatchUpTicks = 5;

    private LocalGameSession _session = null!;
    private MapRenderer _mapRenderer = null!;
    private EntityView _entityView = null!;
    private InputController _inputController = null!;
    private float _accumulator;
    private bool _catchUpWarningLogged;

    public override void _Ready()
    {
        _session = LocalGameSession.CreateGraybox(
            GrayboxConstants.DefaultSeed,
            GrayboxUnitCount);

        var camera = new Camera3D
        {
            Name = "GrayboxCamera",
            Projection = Camera3D.ProjectionType.Orthogonal,
            Current = true,
            Near = 0.1f,
            Far = 3000f,
            Size = 260f,
        };
        AddChild(camera);

        var initial = _session.GetSnapshot();

        _mapRenderer = new MapRenderer();
        AddChild(_mapRenderer);
        _mapRenderer.Initialize(initial);

        _entityView = new EntityView();
        AddChild(_entityView);

        _inputController = new InputController();
        AddChild(_inputController);
        _inputController.Initialize(camera, _session);

        _entityView.UpdateView(initial, 0f, _inputController.SelectedIds);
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

        var snapshot = _session.GetSnapshot();
        _mapRenderer.UpdateSnapshot(snapshot);
        var alpha = Mathf.Clamp(_accumulator / GrayboxConstants.TickDt, 0f, 1f);
        _entityView.UpdateView(snapshot, alpha, _inputController.SelectedIds);
    }
}
