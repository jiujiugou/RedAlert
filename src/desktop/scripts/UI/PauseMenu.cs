using System;
using Godot;

namespace RedAlert.Client;

public partial class PauseMenu : CanvasLayer
{
    public event Action? ResumeRequested;
    public event Action? RestartRequested;
    public event Action? MainMenuRequested;

    private AudioManager? _audio;

    public override void _Ready()
    {
        var background = new ColorRect
        {
            Color = new Color(0f, 0f, 0f, 0.55f),
            MouseFilter = Control.MouseFilterEnum.Stop,
        };
        background.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        AddChild(background);

        var center = new CenterContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        center.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        AddChild(center);

        var box = new VBoxContainer
        {
            CustomMinimumSize = new Vector2(320f, 240f),
            MouseFilter = Control.MouseFilterEnum.Stop,
        };
        box.AddThemeConstantOverride("separation", 12);
        center.AddChild(box);

        var title = new Label
        {
            Text = "PAUSED",
            HorizontalAlignment = HorizontalAlignment.Center,
        };
        title.AddThemeFontSizeOverride("font_size", 32);
        box.AddChild(title);

        AddButton(box, "Resume", () =>
        {
            _audio?.Play("ui_click");
            ResumeRequested?.Invoke();
        });
        AddButton(box, "Restart", () =>
        {
            _audio?.Play("ui_click");
            RestartRequested?.Invoke();
        });
        AddButton(box, "Main Menu", () =>
        {
            _audio?.Play("ui_click");
            MainMenuRequested?.Invoke();
        });

        Visible = false;
    }

    public void Configure(AudioManager audio)
    {
        _audio = audio;
    }

    private static void AddButton(VBoxContainer box, string text, Action onPressed)
    {
        var button = new Button
        {
            Text = text,
            CustomMinimumSize = new Vector2(280f, 40f),
        };
        button.Pressed += onPressed;
        box.AddChild(button);
    }
}
