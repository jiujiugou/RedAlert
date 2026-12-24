using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using Godot;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Client;

public partial class AudioManager : Node
{
    private const int PoolSize = 12;
    private const int MaxPerSfxPerFrame = 2;
    private const string ManifestPath = "res://assets/audio/audio_manifest.json";

    private readonly Dictionary<string, AudioStream> _streams = new(StringComparer.Ordinal);
    private readonly AudioStreamPlayer[] _players = new AudioStreamPlayer[PoolSize];
    private readonly Dictionary<string, int> _frameCounts = new(StringComparer.Ordinal);
    private int _poolCursor;
    private int _frameId;

    public bool Muted { get; private set; }
    public int LoadedCount => _streams.Count;

    public override void _Ready()
    {
        LoadManifest();
        for (var i = 0; i < PoolSize; i++)
        {
            var player = new AudioStreamPlayer
            {
                Name = $"SfxPlayer_{i}",
                Bus = "Master",
            };
            AddChild(player);
            _players[i] = player;
        }
    }

    public override void _Process(double delta)
    {
        _frameId++;
        _frameCounts.Clear();
    }

    public void ToggleMute()
    {
        Muted = !Muted;
        foreach (var player in _players)
        {
            player.VolumeDb = Muted ? -80f : 0f;
        }
    }

    public void Play(string sfxId)
    {
        if (Muted || !_streams.TryGetValue(sfxId, out var stream)) return;
        _frameCounts.TryGetValue(sfxId, out var count);
        if (count >= MaxPerSfxPerFrame) return;
        _frameCounts[sfxId] = count + 1;

        var player = FindFreePlayer();
        player.Stream = stream;
        player.VolumeDb = Muted ? -80f : 0f;
        player.Play();
    }

    public void HandleEvents(IReadOnlyList<SimulationEvent> events, RulesDatabase rules)
    {
        foreach (var simulationEvent in events)
        {
            switch (simulationEvent.Kind)
            {
                case "weapon_fired":
                    Play(simulationEvent.Detail switch
                    {
                        "rifle" => "rifle_shot",
                        "rocket_launcher" => "rocket_shot",
                        _ => "cannon_shot",
                    });
                    break;
                case "entity_destroyed":
                    Play(rules.Buildings.ContainsKey(simulationEvent.Detail)
                        ? "explosion_large"
                        : "explosion_small");
                    break;
                case "production_completed":
                    Play(rules.Buildings.ContainsKey(simulationEvent.Detail)
                        ? "build_complete"
                        : "unit_ready");
                    break;
                case "production_rejected":
                case "production_failed":
                    Play("error");
                    break;
                case "production_cancelled":
                    Play("ui_click");
                    break;
                case "harvester_unloaded":
                    Play("ore_unload");
                    break;
                case "Victory":
                    Play("victory");
                    break;
                case "Defeat":
                case "Draw":
                    Play("defeat");
                    break;
            }
        }
    }

    private AudioStreamPlayer FindFreePlayer()
    {
        for (var i = 0; i < PoolSize; i++)
        {
            var index = (_poolCursor + i) % PoolSize;
            if (!_players[index].Playing)
            {
                _poolCursor = (index + 1) % PoolSize;
                return _players[index];
            }
        }

        var player = _players[_poolCursor];
        _poolCursor = (_poolCursor + 1) % PoolSize;
        return player;
    }

    private void LoadManifest()
    {
        var absolutePath = ProjectSettings.GlobalizePath(ManifestPath);
        if (!File.Exists(absolutePath))
        {
            GD.PushWarning($"AudioManager: missing audio manifest at {absolutePath}.");
            return;
        }

        try
        {
            using var document = JsonDocument.Parse(File.ReadAllText(absolutePath));
            var provenance = document.RootElement.GetProperty("provenance").GetString();
            if (provenance != "generated:m3_sfx_v1")
            {
                GD.PushWarning($"AudioManager: unexpected audio provenance '{provenance}'.");
            }

            foreach (var entry in document.RootElement.GetProperty("sfx").EnumerateObject())
            {
                var resPath = entry.Value.GetProperty("res_path").GetString();
                if (string.IsNullOrEmpty(resPath)) continue;
                var stream = GD.Load<AudioStream>(resPath);
                if (stream is not null)
                {
                    _streams[entry.Name] = stream;
                }
                else
                {
                    GD.PushWarning($"AudioManager: could not load '{resPath}'.");
                }
            }
        }
        catch (Exception ex)
        {
            GD.PushError($"AudioManager: failed to parse manifest: {ex.Message}");
        }
    }
}
