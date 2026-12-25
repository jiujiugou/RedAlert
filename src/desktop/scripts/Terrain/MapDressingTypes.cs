using Godot;

namespace RedAlert.Client;

/// <summary>One bridge span (used by RedAlertMapDressing.BuildBridges; converted RA2 maps may have none).</summary>
public readonly record struct IslandBridge(
    Vector2 CenterXZ,
    float LengthM,
    float WidthM,
    float YawDeg,
    float BankY,
    float IslandY);

/// <summary>One ore field on the terrain. Rich marks a gem-mixed field (gold + cyan crystal accents).</summary>
public readonly record struct IslandOreField(
    Vector2 CenterXZ,
    float RadiusM,
    bool Rich);

/// <summary>A tree placed from original map actor data. Kind 0 = tree, 1 = tibtre (crystal tree).</summary>
public readonly record struct MapTreePlacement(
    Vector2 PositionXZ,
    int Kind);

/// <summary>Full surface sample at a world-space (x, z) point; all units metres/degrees.</summary>
public readonly record struct SurfaceSample(
    float HeightM,
    float SlopeDeg,
    float RoadDistM,
    float ValleyDistM,
    float EdgeDistM,
    int BaseId,
    int OverlayId,
    float Blend,
    float AngleDeg,
    int ScalePct);
