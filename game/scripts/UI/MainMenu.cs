using System;
using System.Collections.Generic;
using Godot;

namespace RedAlert.Client;

public partial class MainMenu : CanvasLayer
{
    public event Action<string>? StartRequested;
    public event Action? QuitRequested;

    private readonly List<string> _mapIds = new();
    private OptionButton _mapOption = null!;
    private AudioManager? _audio;

    public override void _Ready()
    {
        var background = new ColorRect
        {
            Color = new Color(0.06f, 0.09f, 0.12f, 0.96f),
            MouseFilter = Control.MouseFilterEnum.Stop,
        };
        background.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        AddChild(background);

        var center = new CenterContainer
        {
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        center.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        AddChild(center);

        var box = new VBoxContainer
        {
            CustomMinimumSize = new Vector2(460f, 300f),
            MouseFilter = Control.MouseFilterEnum.Stop,
        };
        box.AddThemeConstantOverride("separation", 14);
        center.AddChild(box);

        var title = new Label
        {
            Text = "RED ALERT — SINGLE-PLAYER MVP",
            HorizontalAlignment = HorizontalAlignment.Center,
        };
        title.AddThemeFontSizeOverride("font_size", 28);
        title.AddThemeColorOverride("font_color", new Color(0.92f, 0.95f, 0.90f));
        box.AddChild(title);

        var subtitle = new Label
        {
            Text = "Select a skirmish map",
            HorizontalAlignment = HorizontalAlignment.Center,
        };
        subtitle.AddThemeColorOverride("font_color", new Color(0.65f, 0.72f, 0.70f));
        box.AddChild(subtitle);

        _mapOption = new OptionButton
        {
            CustomMinimumSize = new Vector2(360f, 38f),
        };
        box.AddChild(_mapOption);

        var startButton = new Button
        {
            Text = "Start Skirmish",
            CustomMinimumSize = new Vector2(360f, 42f),
        };
        startButton.Pressed += () =>
        {
            _audio?.Play("ui_click");
            if (_mapOption.Selected >= 0 && _mapOption.Selected < _mapIds.Count)
            {
                StartRequested?.Invoke(_mapIds[_mapOption.Selected]);
            }
        };
        box.AddChild(startButton);

        var quitButton = new Button
        {
            Text = "Quit",
            CustomMinimumSize = new Vector2(360f, 42f),
        };
        quitButton.Pressed += () =>
        {
            _audio?.Play("ui_click");
            QuitRequested?.Invoke();
        };
        box.AddChild(quitButton);

        PopulateMaps();
    }

    public void Configure(AudioManager audio)
    {
        _audio = audio;
    }

    private void PopulateMaps()
    {
        _mapOption.Clear();
        _mapIds.Clear();
        var catalog = LocalGameSession.LoadCatalog();
        foreach (var entry in catalog.Maps)
        {
            _mapOption.AddItem(entry.DisplayName);
            _mapIds.Add(entry.MapId);
        }

        if (_mapIds.Count > 0)
        {
            _mapOption.Select(0);
        }
    }
}
