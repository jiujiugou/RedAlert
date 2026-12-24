using System;
using Godot;

namespace RedAlert.Client;

public partial class ResultOverlay : CanvasLayer
{
    public event Action? PlayAgainRequested;
    public event Action? MainMenuRequested;

    private AudioManager? _audio;
    private Label _titleLabel = null!;
    private string _shownOutcome = string.Empty;

    public override void _Ready()
    {
        var background = new ColorRect
        {
            Color = new Color(0f, 0f, 0f, 0.68f),
            MouseFilter = Control.MouseFilterEnum.Stop,
        };
        background.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        AddChild(background);

        var center = new CenterContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        center.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        AddChild(center);

        var box = new VBoxContainer
        {
            CustomMinimumSize = new Vector2(360f, 220f),
            MouseFilter = Control.MouseFilterEnum.Stop,
        };
        box.AddThemeConstantOverride("separation", 14);
        center.AddChild(box);

        _titleLabel = new Label
        {
            Text = "VICTORY",
            HorizontalAlignment = HorizontalAlignment.Center,
        };
        _titleLabel.AddThemeFontSizeOverride("font_size", 48);
        box.AddChild(_titleLabel);

        var again = new Button
        {
            Text = "Play Again",
            CustomMinimumSize = new Vector2(280f, 42f),
        };
        again.Pressed += () =>
        {
            _audio?.Play("ui_click");
            PlayAgainRequested?.Invoke();
        };
        box.AddChild(again);

        var menu = new Button
        {
            Text = "Main Menu",
            CustomMinimumSize = new Vector2(280f, 42f),
        };
        menu.Pressed += () =>
        {
            _audio?.Play("ui_click");
            MainMenuRequested?.Invoke();
        };
        box.AddChild(menu);

        Visible = false;
    }

    public void Configure(AudioManager audio)
    {
        _audio = audio;
    }

    public void ShowResult(string outcome)
    {
        if (_shownOutcome == outcome && Visible) return;
        _shownOutcome = outcome;
        var title = outcome switch
        {
            "victory" => "VICTORY",
            "defeat" => "DEFEAT",
            "draw" => "DRAW",
            _ => outcome.ToUpperInvariant(),
        };
        _titleLabel.Text = title;
        _titleLabel.AddThemeColorOverride(
            "font_color",
            outcome == "victory"
                ? new Color(0.45f, 0.95f, 0.45f)
                : outcome == "defeat"
                    ? new Color(1.0f, 0.35f, 0.30f)
                    : new Color(1.0f, 0.78f, 0.30f));
        Visible = true;
    }

    public void Reset()
    {
        _shownOutcome = string.Empty;
        Visible = false;
    }
}
