using System;
using System.Collections.Generic;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class Bootstrap : Node3D
{
    private const int MaxCatchUpTicks = 5;

    private enum GameState
    {
        Menu,
        Playing,
        Paused,
        Result,
    }

    private AssetLoader _assetLoader = null!;
    private AudioManager _audio = null!;
    private MainMenu _mainMenu = null!;
    private PauseMenu _pauseMenu = null!;
    private ResultOverlay _resultOverlay = null!;
    private Camera3D _camera = null!;

    private LocalGameSession? _session;
    private Node3D? _matchRoot;
    private MapRenderer? _mapRenderer;
    private EntityView? _entityView;
    private InputController? _inputController;
    private Hud? _hud;
    private Minimap? _minimap;
    private FogOverlay? _fogOverlay;
    private PresentationFx? _fx;

    private GameState _state = GameState.Menu;
    private string _currentMapId = string.Empty;
    private SimulationSnapshot? _cachedSnapshot;
    private int _cachedSnapshotTick = -1;
    private float _accumulator;
    private bool _catchUpWarningLogged;

    public override void _Ready()
    {
        _assetLoader = new AssetLoader();

        _camera = new Camera3D
        {
            Name = "GameCamera",
            Projection = Camera3D.ProjectionType.Orthogonal,
            Current = true,
            Near = 0.1f,
            Far = 3000f,
            Size = 280f,
        };
        AddChild(_camera);
        AddLighting();

        _audio = new AudioManager { Name = "AudioManager" };
        AddChild(_audio);

        _mainMenu = new MainMenu { Name = "MainMenu" };
        AddChild(_mainMenu);
        _mainMenu.Configure(_audio);
        _mainMenu.StartRequested += OnStartRequested;
        _mainMenu.QuitRequested += OnQuitRequested;

        _pauseMenu = new PauseMenu { Name = "PauseMenu" };
        AddChild(_pauseMenu);
        _pauseMenu.Configure(_audio);
        _pauseMenu.ResumeRequested += OnResumeRequested;
        _pauseMenu.RestartRequested += OnRestartRequested;
        _pauseMenu.MainMenuRequested += OnReturnToMenuRequested;

        _resultOverlay = new ResultOverlay { Name = "ResultOverlay" };
        AddChild(_resultOverlay);
        _resultOverlay.Configure(_audio);
        _resultOverlay.PlayAgainRequested += OnRestartRequested;
        _resultOverlay.MainMenuRequested += OnReturnToMenuRequested;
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

    private void OnStartRequested(string mapId)
    {
        StartMatch(mapId);
    }

    private void OnQuitRequested()
    {
        GetTree().Quit();
    }

    private void OnResumeRequested()
    {
        if (_state == GameState.Paused)
        {
            ResumeMatch();
        }
    }

    private void OnRestartRequested()
    {
        if (_currentMapId.Length > 0)
        {
            StartMatch(_currentMapId);
        }
    }

    private void OnReturnToMenuRequested()
    {
        TearDownMatch();
        _mainMenu.Visible = true;
    }

    private void OnPauseRequested()
    {
        if (_state == GameState.Playing)
        {
            _state = GameState.Paused;
            _pauseMenu.Visible = true;
            _inputController?.SetInputBlocked(true);
            if (_entityView is not null) _entityView.AnimationPaused = true;
        }
        else if (_state == GameState.Paused)
        {
            ResumeMatch();
        }
    }

    private void OnMuteRequested()
    {
        _audio.ToggleMute();
    }

    private void ResumeMatch()
    {
        _state = GameState.Playing;
        _pauseMenu.Visible = false;
        _inputController?.SetInputBlocked(false);
        if (_entityView is not null) _entityView.AnimationPaused = false;
        _accumulator = 0f;
    }

    private void StartMatch(string mapId)
    {
        TearDownMatch();
        _currentMapId = mapId;
        _session = LocalGameSession.CreateSkirmish(mapId);

        var root = new Node3D { Name = "MatchRoot" };
        AddChild(root);
        _matchRoot = root;

        _cachedSnapshot = null;
        _cachedSnapshotTick = -1;
        var initial = CurrentViewSnapshot();

        _mapRenderer = new MapRenderer { Name = "MapRenderer" };
        root.AddChild(_mapRenderer);
        _mapRenderer.Initialize(initial);

        _fogOverlay = new FogOverlay { Name = "FogOverlay" };
        root.AddChild(_fogOverlay);
        _fogOverlay.UpdateVisibility(initial);

        _fx = new PresentationFx { Name = "PresentationFx" };
        root.AddChild(_fx);
        _fx.Configure(_assetLoader);

        _entityView = new EntityView { Name = "EntityView" };
        root.AddChild(_entityView);
        _entityView.Configure(_assetLoader, _session.Rules, _fx);
        _entityView.UpdateView(
            initial,
            0f,
            _inputController?.SelectedIds ?? new System.Collections.Generic.HashSet<int>(),
            0);

        _inputController = new InputController { Name = "InputController" };
        root.AddChild(_inputController);
        _inputController.Initialize(_camera, _session);
        _inputController.PauseRequested += OnPauseRequested;
        _inputController.MuteRequested += OnMuteRequested;

        _hud = new Hud { Name = "Hud" };
        root.AddChild(_hud);
        _hud.Initialize(_session, _inputController, _audio);
        _hud.UpdateView(initial);

        var viewportSize = GetViewport().GetVisibleRect().Size;
        _minimap = new Minimap { Name = "Minimap" };
        root.AddChild(_minimap);
        _minimap.Initialize(
            new Vector2(viewportSize.X - 224f, 16f),
            new Vector2(208f, 208f));
        _minimap.FocusRequested += position => _inputController?.FocusOnWorld(position);
        _minimap.UpdateSnapshot(initial);

        _mainMenu.Visible = false;
        _pauseMenu.Visible = false;
        _resultOverlay.Reset();
        _accumulator = 0f;
        _catchUpWarningLogged = false;
        _state = GameState.Playing;
    }

    private void TearDownMatch()
    {
        _state = GameState.Menu;
        _inputController?.SetInputBlocked(true);
        _session = null;

        if (_matchRoot is not null)
        {
            _matchRoot.QueueFree();
            _matchRoot = null;
        }

        _assetLoader.ClearCache();
        _mapRenderer = null;
        _entityView = null;
        _inputController = null;
        _hud = null;
        _minimap = null;
        _fogOverlay = null;
        _fx = null;
        _cachedSnapshot = null;
        _cachedSnapshotTick = -1;
        _accumulator = 0f;

        _pauseMenu.Visible = false;
        _resultOverlay.Reset();
    }

    private void FinishMatch(string outcome)
    {
        _state = GameState.Result;
        _inputController?.SetInputBlocked(true);
        _resultOverlay.ShowResult(outcome);
    }

    public override void _Process(double delta)
    {
        if (_state != GameState.Playing || _session is null) return;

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

        var events = _session.DrainViewEvents();
        if (events.Count > 0)
        {
            _hud!.HandleEvents(events);
            _entityView!.HandleEvents(events);
            _audio.HandleEvents(events, _session.Rules);
        }

        var snapshot = CurrentViewSnapshot();
        _assetLoader.UpdateActive(CollectActiveAssetIds(snapshot), _session.TickCount);
        _mapRenderer!.UpdateSnapshot(snapshot);
        _fogOverlay!.UpdateVisibility(snapshot, delta);
        _minimap!.UpdateSnapshot(snapshot);

        var alpha = Mathf.Clamp(_accumulator / GrayboxConstants.TickDt, 0f, 1f);
        _entityView!.UpdateView(
            snapshot,
            alpha,
            _inputController!.SelectedIds,
            _inputController.SelectedBuildingId);
        _hud!.UpdateView(snapshot);

        var outcome = _session.GetMatchOutcome();
        if (outcome != "ongoing")
        {
            FinishMatch(outcome);
        }
    }

    private static HashSet<string> CollectActiveAssetIds(SimulationSnapshot snapshot)
    {
        var ids = new HashSet<string>(StringComparer.Ordinal);
        foreach (var unit in snapshot.Units)
        {
            if (!string.IsNullOrEmpty(unit.TypeId)) ids.Add(unit.TypeId);
        }

        foreach (var building in snapshot.Buildings)
        {
            if (!string.IsNullOrEmpty(building.TypeId)) ids.Add(building.TypeId);
        }

        foreach (var queue in snapshot.ProductionQueues)
        {
            if (!string.IsNullOrEmpty(queue.ItemTypeId)) ids.Add(queue.ItemTypeId);
        }

        return ids;
    }

    private SimulationSnapshot CurrentViewSnapshot()
    {
        if (_cachedSnapshot is null || _cachedSnapshotTick != _session!.TickCount)
        {
            _cachedSnapshot = _session!.GetViewSnapshot();
            _cachedSnapshotTick = _session.TickCount;
        }

        return _cachedSnapshot;
    }
}
