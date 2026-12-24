using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class Hud : CanvasLayer
{
    private static readonly Color NormalTextColor = new Color(0.92f, 0.95f, 0.92f);
    private static readonly Color MutedTextColor = new Color(0.65f, 0.72f, 0.70f);
    private static readonly Color LowPowerColor = new Color(1.0f, 0.38f, 0.25f);
    private static readonly Color WarningColor = new Color(1.0f, 0.72f, 0.25f);
    private static readonly Color ErrorColor = new Color(1.0f, 0.35f, 0.30f);
    private static readonly Color SuccessColor = new Color(0.45f, 0.95f, 0.45f);

    private static readonly string[] BuildButtonOrder =
    {
        "a_power_plant",
        "a_ore_refinery",
        "a_barracks",
        "a_war_factory",
    };

    private static readonly string[] TrainButtonOrder =
    {
        "a_rifleman",
        "a_rocket",
        "a_ore_truck",
    };

    private static readonly string[] TrainHotkeys = { "F1", "F2", "F3" };

    private LocalGameSession _session = null!;
    private InputController _input = null!;
    private RulesDatabase _rules = null!;
    private Label _resourcesLabel = null!;
    private PanelContainer _selectionPanel = null!;
    private Label _selectionLabel = null!;
    private PanelContainer _productionPanel = null!;
    private Label _productionLabel = null!;
    private Label _statusLabel = null!;
    private Label _victoryLabel = null!;
    private string _statusText = "Ready";
    private int _lastStatusVersion = -1;

    public void Initialize(LocalGameSession session, InputController input)
    {
        _session = session;
        _input = input;
        _rules = session.Rules;

        BuildResourcePanel();
        BuildSelectionPanel();
        BuildProductionPanel();
        BuildBar();
        BuildStatusAndVictory();
    }

    public void UpdateView(SimulationSnapshot snapshot)
    {
        if (_input.StatusVersion != _lastStatusVersion)
        {
            _lastStatusVersion = _input.StatusVersion;
            _statusText = _input.StatusMessage;
        }

        var resources = snapshot.Resources;
        _resourcesLabel.Text =
            $"Credits: {resources.Credits}    Power: {resources.PowerProduced} / {resources.PowerConsumed}" +
            (resources.LowPower ? "    LOW POWER" : string.Empty);
        _resourcesLabel.AddThemeColorOverride(
            "font_color",
            resources.LowPower ? LowPowerColor : NormalTextColor);

        UpdateSelectionText(snapshot);
        UpdateProductionText(snapshot);
        _statusLabel.Text = _statusText;
        LayoutLeftPanels();
    }

    public void HandleEvents(IReadOnlyList<SimulationEvent> events)
    {
        foreach (var simulationEvent in events)
        {
            switch (simulationEvent.Kind)
            {
                case "Victory":
                    _victoryLabel.Visible = true;
                    SetStatus("VICTORY", SuccessColor);
                    break;
                case "production_completed":
                    SetStatus($"Completed: {DisplayName(simulationEvent.Detail)}", SuccessColor);
                    break;
                case "production_failed":
                case "production_rejected":
                    SetStatus(
                        $"Production failed: {DisplayName(simulationEvent.Detail)}",
                        ErrorColor);
                    break;
                case "production_cancelled":
                    SetStatus($"Cancelled: {simulationEvent.Detail}", WarningColor);
                    break;
                case "harvester_unloaded":
                    SetStatus("Ore unloaded: Credits increased", SuccessColor);
                    break;
                case "entity_destroyed":
                    SetStatus($"Destroyed: {DisplayName(simulationEvent.Detail)}", WarningColor);
                    break;
            }
        }
    }

    private void BuildResourcePanel()
    {
        var panel = CreatePanel(new Vector2(16f, 16f), 620f);
        AddChild(panel);
        var box = new VBoxContainer();
        panel.AddChild(box);

        _resourcesLabel = new Label
        {
            Text = "Credits: 0    Power: 0 / 0",
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _resourcesLabel.AddThemeFontSizeOverride("font_size", 18);
        box.AddChild(_resourcesLabel);

        var hint = new Label
        {
            Text = "1-4 build | F1-F3 train | LMB select | RMB move/harvest/attack | ESC cancel",
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        hint.AddThemeFontSizeOverride("font_size", 12);
        hint.AddThemeColorOverride("font_color", MutedTextColor);
        box.AddChild(hint);
    }

    private void BuildSelectionPanel()
    {
        _selectionPanel = CreatePanel(new Vector2(16f, 92f), 360f);
        AddChild(_selectionPanel);
        _selectionLabel = new Label
        {
            Text = "No selection",
            AutowrapMode = TextServer.AutowrapMode.WordSmart,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _selectionLabel.AddThemeFontSizeOverride("font_size", 14);
        _selectionLabel.AddThemeColorOverride("font_color", NormalTextColor);
        _selectionPanel.AddChild(_selectionLabel);
    }

    private void BuildProductionPanel()
    {
        _productionPanel = CreatePanel(new Vector2(16f, 252f), 360f);
        AddChild(_productionPanel);
        _productionLabel = new Label
        {
            Text = "Production: idle",
            AutowrapMode = TextServer.AutowrapMode.WordSmart,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _productionLabel.AddThemeFontSizeOverride("font_size", 14);
        _productionLabel.AddThemeColorOverride("font_color", NormalTextColor);
        _productionPanel.AddChild(_productionLabel);
    }

    private void LayoutLeftPanels()
    {
        _selectionPanel.ResetSize();
        _productionPanel.Position = new Vector2(
            _productionPanel.Position.X,
            _selectionPanel.Position.Y + _selectionPanel.Size.Y + 12f);
        _productionPanel.ResetSize();
    }

    private void BuildBar()
    {
        var panel = CreatePanel(new Vector2(130f, 658f), 0f);
        AddChild(panel);
        var bar = new HBoxContainer
        {
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        panel.AddChild(bar);

        for (var i = 0; i < BuildButtonOrder.Length; i++)
        {
            var typeId = BuildButtonOrder[i];
            if (!_rules.Buildings.TryGetValue(typeId, out var spec)) continue;
            var hotkey = i + 1;
            AddBarButton(
                bar,
                $"[{hotkey}] {spec.DisplayName} {spec.Cost}",
                () => _input.SelectBuildItem(typeId));
        }

        var spacer = new Control { CustomMinimumSize = new Vector2(14f, 0f) };
        bar.AddChild(spacer);

        for (var i = 0; i < TrainButtonOrder.Length; i++)
        {
            var typeId = TrainButtonOrder[i];
            if (!_rules.Units.TryGetValue(typeId, out var spec)) continue;
            AddBarButton(
                bar,
                $"[{TrainHotkeys[i]}] {spec.DisplayName} {spec.Cost}",
                () => _input.IssueTrain(typeId));
        }
    }

    private void BuildStatusAndVictory()
    {
        _statusLabel = new Label
        {
            Position = new Vector2(130f, 626f),
            Size = new Vector2(1020f, 26f),
            HorizontalAlignment = HorizontalAlignment.Center,
            Text = "Ready",
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _statusLabel.AddThemeFontSizeOverride("font_size", 16);
        _statusLabel.AddThemeColorOverride("font_color", NormalTextColor);
        AddChild(_statusLabel);

        _victoryLabel = new Label
        {
            Position = new Vector2(340f, 270f),
            Size = new Vector2(600f, 90f),
            HorizontalAlignment = HorizontalAlignment.Center,
            Text = "VICTORY",
            Visible = false,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        _victoryLabel.AddThemeFontSizeOverride("font_size", 64);
        _victoryLabel.AddThemeColorOverride("font_color", SuccessColor);
        AddChild(_victoryLabel);
    }

    private void UpdateSelectionText(SimulationSnapshot snapshot)
    {
        var text = new StringBuilder();
        var selectedUnits = snapshot.Units
            .Where(unit => _input.SelectedIds.Contains(unit.Id))
            .OrderBy(unit => unit.Id)
            .ToArray();

        if (selectedUnits.Length > 0)
        {
            text.AppendLine($"Selected units: {selectedUnits.Length}");
            var shown = 0;
            foreach (var unit in selectedUnits)
            {
                var displayName = _rules.Units.TryGetValue(unit.TypeId, out var spec)
                    ? spec.DisplayName
                    : unit.TypeId;
                text.AppendLine($"{displayName} #{unit.Id}  HP {unit.Hp}/{unit.MaxHp}");
                if (spec is not null && spec.OreCapacity > 0)
                {
                    text.AppendLine($"  Ore load: {unit.OreLoad}/{spec.OreCapacity}");
                }

                shown++;
                if (shown >= 3)
                {
                    if (selectedUnits.Length > shown)
                    {
                        text.AppendLine($"... +{selectedUnits.Length - shown} more");
                    }

                    break;
                }
            }
        }
        else if (_input.SelectedBuildingId != 0)
        {
            BuildingSnapshot? selectedBuilding = null;
            foreach (var building in snapshot.Buildings)
            {
                if (building.Id == _input.SelectedBuildingId)
                {
                    selectedBuilding = building;
                    break;
                }
            }

            if (selectedBuilding is { } selected)
            {
                var displayName = _rules.Buildings.TryGetValue(selected.TypeId, out var spec)
                    ? spec.DisplayName
                    : selected.TypeId;
                text.AppendLine($"Selected building: {displayName} #{selected.Id}");
                text.AppendLine($"  HP {selected.Hp}/{selected.MaxHp}");
                text.AppendLine(
                    $"  Origin ({selected.Origin.X},{selected.Origin.Y})  Footprint {selected.Footprint.Width}x{selected.Footprint.Height}");
                if (selected.DockedHarvester)
                {
                    text.AppendLine("  Harvester docked");
                }
            }
        }

        if (text.Length == 0)
        {
            _selectionLabel.Text = "No selection";
            return;
        }

        _selectionLabel.Text = text.ToString().TrimEnd();
    }

    private void UpdateProductionText(SimulationSnapshot snapshot)
    {
        if (snapshot.ProductionQueues.Length == 0)
        {
            _productionLabel.Text = snapshot.Resources.LowPower
                ? "Production: idle\nLOW POWER: production speed reduced"
                : "Production: idle";
            _productionLabel.AddThemeColorOverride(
                "font_color",
                snapshot.Resources.LowPower ? WarningColor : NormalTextColor);
            return;
        }

        var text = new StringBuilder("Production:\n");
        foreach (var queue in snapshot.ProductionQueues)
        {
            var percent = queue.TotalTicks > 0
                ? queue.ProgressTicks * 100 / queue.TotalTicks
                : 100;
            text.AppendLine(
                $"{DisplayName(queue.ItemTypeId)} {queue.ProgressTicks}/{queue.TotalTicks} ({percent}%)");
        }

        if (snapshot.Resources.LowPower)
        {
            text.Append("LOW POWER: production speed reduced");
        }

        _productionLabel.Text = text.ToString().TrimEnd();
        _productionLabel.AddThemeColorOverride(
            "font_color",
            snapshot.Resources.LowPower ? WarningColor : NormalTextColor);
    }

    private string DisplayName(string itemTypeId)
    {
        var separator = itemTypeId.IndexOf(':');
        var id = separator >= 0 ? itemTypeId[..separator] : itemTypeId;
        if (_rules.Buildings.TryGetValue(id, out var building)) return building.DisplayName;
        if (_rules.Units.TryGetValue(id, out var unit)) return unit.DisplayName;
        return itemTypeId;
    }

    private void SetStatus(string text, Color color)
    {
        _statusText = text;
        _statusLabel.Text = text;
        _statusLabel.AddThemeColorOverride("font_color", color);
    }

    private static PanelContainer CreatePanel(Vector2 position, float minWidth)
    {
        var panel = new PanelContainer
        {
            Position = position,
            CustomMinimumSize = new Vector2(minWidth, 0f),
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
        var style = new StyleBoxFlat
        {
            BgColor = new Color(0.04f, 0.05f, 0.06f, 0.82f),
            BorderColor = new Color(0.30f, 0.38f, 0.38f, 0.85f),
            BorderWidthLeft = 1,
            BorderWidthTop = 1,
            BorderWidthRight = 1,
            BorderWidthBottom = 1,
            ContentMarginLeft = 10f,
            ContentMarginTop = 7f,
            ContentMarginRight = 10f,
            ContentMarginBottom = 7f,
        };
        panel.AddThemeStyleboxOverride("panel", style);
        return panel;
    }

    private static void AddBarButton(HBoxContainer bar, string text, Action onPressed)
    {
        var button = new Button
        {
            Text = text,
            FocusMode = Control.FocusModeEnum.None,
            CustomMinimumSize = new Vector2(0f, 34f),
        };
        button.AddThemeFontSizeOverride("font_size", 13);
        button.Pressed += onPressed;
        bar.AddChild(button);
    }
}
