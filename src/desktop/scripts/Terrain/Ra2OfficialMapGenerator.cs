using System;
using System.Collections.Generic;
using System.Text.Json;
using Godot;

namespace RedAlert.Client;

/// <summary>Validation summary of the converted original RA2 map (docs/ra2_map_conversion.md).</summary>
public sealed record Ra2MapValidationReport(
    int GridW,
    int GridH,
    double CellM,
    double MapWidthM,
    double MapHeightM,
    double MinHeightM,
    double MaxHeightM,
    double ReliefM,
    double WaterPercent,
    double FlatPercent,
    double GentlePercent,
    double ShoulderPercent,
    double RestrictedPercent,
    double CliffPercent,
    double CliffRockCoveragePercent,
    int WaterCells,
    int RockCells,
    int RoadCells,
    int OreFieldCount,
    int OreFieldCells,
    int TreeCount,
    int SpawnCount,
    double SpawnDistanceM,
    double SpawnMaxSlopeDeg,
    double OuterSeamMaxErrorM,
    int MaterialViolations,
    int SampleCount)
{
    public void PrintReport()
    {
        GD.Print("=== RA2 Official Map Conversion Validation ===");
        GD.Print($"V1 source     grid={GridW}x{GridH} cell={CellM:F3} m  map={MapWidthM:F1}x{MapHeightM:F1} m inside 192x192 m world");
        GD.Print($"V2 relief     min={MinHeightM:F3} m  max={MaxHeightM:F3} m  total={ReliefM:F3} m (target 8-12) [{(ReliefM >= 8 && ReliefM <= 12 ? "PASS" : "FAIL")}]");
        GD.Print($"V3 water      playable water={WaterPercent:F1}% (source water cells={WaterCells})");
        GD.Print($"V4 slopes     <=3={FlatPercent:F1}%  3-15={GentlePercent:F1}%  15-25={ShoulderPercent:F1}%  25-35={RestrictedPercent:F1}%  >35={CliffPercent:F1}%  cliffRock={CliffRockCoveragePercent:F1}%");
        GD.Print($"V5 cells      rockCells={RockCells} roadCells={RoadCells} oreFields={OreFieldCount} (oreFieldCells={OreFieldCells}) trees={TreeCount}");
        GD.Print($"V6 spawns     count={SpawnCount} distance={SpawnDistanceM:F2} m maxSlope(4m)={SpawnMaxSlopeDeg:F2} deg [{(SpawnMaxSlopeDeg <= 5.0 ? "PASS" : "FAIL")}]");
        GD.Print($"V7 ocean seam max|HeightAt-OuterHeightAt|={OuterSeamMaxErrorM:F4} m [{(OuterSeamMaxErrorM <= 0.01 ? "PASS" : "FAIL")}]");
        GD.Print($"V8 materials  violations={MaterialViolations} over {SampleCount} samples [{(MaterialViolations == 0 ? "PASS" : "FAIL")}]");
        GD.Print("=== End RA2 Official Map Validation ===");
    }
}

/// <summary>
/// Loads a converted original Red Alert 2 map (tools/convert_ra2_map.py output) and exposes a
/// continuous 192x192 m height field, surface material control and outer ocean for Terrain3D.
/// The source is Westwood's official "Official Tournament Map A" (OpenRA/ra2 mods/ra2/maps/tournament-2A).
/// Arrays in the JSON are stored row-major by z (rows = height j, columns = i).
/// </summary>
public sealed class Ra2OfficialMapGenerator
{
    public const string DefaultDataResPath = "res://assets/terrain/maps/ra2_tournament_a.json";
    public const float HalfExtentM = 96f;
    private const int Grass = 0, Dirt = 1, Road = 2, Rock = 3, Sand = 4, Water = 5;

    public string Title { get; private set; } = "";
    public string Author { get; private set; } = "";
    public string MapId { get; private set; } = "";
    public int GridW { get; private set; }
    public int GridH { get; private set; }
    public float CellM { get; private set; }
    public float OriginXM { get; private set; }
    public float OriginZM { get; private set; }
    public float WaterLevelM { get; private set; }
    public float LandBaseM { get; private set; }
    public float LevelStepM { get; private set; }
    public float WorldHalfExtentM => HalfExtentM;
    public IReadOnlyList<Vector2> Spawns { get; private set; } = Array.Empty<Vector2>();
    public IReadOnlyList<MapTreePlacement> Trees { get; private set; } = Array.Empty<MapTreePlacement>();
    public IReadOnlyList<IslandOreField> OreFields { get; private set; } = Array.Empty<IslandOreField>();

    private readonly float[,] _cellHeight;
    private readonly int[,] _surface;
    private readonly bool[,] _resource;
    private readonly float[,] _dRoad;
    private readonly float[,] _dRock;
    private readonly float[,] _dDirt;
    private readonly float[,] _dSand;
    private readonly float[,] _dWater;
    private readonly float[,] _dOre;
    private readonly int _baseLevel;
    private readonly float _waterShallowM;
    private readonly float _waterDeepStepM;
    private readonly int _waterDeepCells;
    private readonly float _oceanDeepM;
    private readonly int _seed;

    public Ra2OfficialMapGenerator(string resPath = DefaultDataResPath, int seed = 20261225)
    {
        _seed = seed;
        string json = FileAccess.GetFileAsString(resPath);
        if (string.IsNullOrEmpty(json))
            throw new InvalidOperationException($"RA2 map data not found or empty: {resPath}");

        using JsonDocument doc = JsonDocument.Parse(json);
        JsonElement root = doc.RootElement;
        MapId = root.GetProperty("id").GetString() ?? "";
        Title = root.GetProperty("title").GetString() ?? "";
        Author = root.GetProperty("author").GetString() ?? "";

        JsonElement grid = root.GetProperty("grid");
        GridW = grid.GetProperty("w").GetInt32();
        GridH = grid.GetProperty("h").GetInt32();

        JsonElement world = root.GetProperty("world");
        CellM = (float)world.GetProperty("cell_m").GetDouble();
        OriginXM = (float)world.GetProperty("origin_x_m").GetDouble();
        OriginZM = (float)world.GetProperty("origin_z_m").GetDouble();
        WaterLevelM = (float)world.GetProperty("water_level_m").GetDouble();
        LandBaseM = (float)world.GetProperty("land_base_m").GetDouble();
        _baseLevel = world.GetProperty("base_level").GetInt32();
        LevelStepM = (float)world.GetProperty("level_step_m").GetDouble();
        _waterShallowM = (float)world.GetProperty("water_shallow_m").GetDouble();
        _waterDeepStepM = (float)world.GetProperty("water_deep_step_m").GetDouble();
        _waterDeepCells = world.GetProperty("water_deep_cells").GetInt32();
        _oceanDeepM = -(_waterShallowM + (_waterDeepCells - 1) * _waterDeepStepM);

        _cellHeight = new float[GridW, GridH];
        _surface = new int[GridW, GridH];
        _resource = new bool[GridW, GridH];

        int[,] levels = new int[GridW, GridH];
        JsonElement heights = root.GetProperty("heights");
        JsonElement surfaces = root.GetProperty("surface");
        for (int j = 0; j < GridH; j++)
        {
            JsonElement hrow = heights[j];
            JsonElement srow = surfaces[j];
            for (int i = 0; i < GridW; i++)
            {
                levels[i, j] = hrow[i].GetInt32();
                _surface[i, j] = srow[i].GetInt32();
            }
        }
        foreach (JsonElement res in root.GetProperty("resources").EnumerateArray())
        {
            int i = res[0].GetInt32();
            int j = res[1].GetInt32();
            if (i >= 0 && j >= 0 && i < GridW && j < GridH && _surface[i, j] != Water)
                _resource[i, j] = true;
        }

        RemoveEdgeArtifacts();

        // ---- water depth: distance from land in cells (8-neighbour BFS)
        var waterDist = new float[GridW, GridH];
        var q = new Queue<(int X, int Y)>();
        for (int i = 0; i < GridW; i++)
        {
            for (int j = 0; j < GridH; j++)
            {
                if (_surface[i, j] == Water)
                {
                    waterDist[i, j] = 99f;
                }
                else
                {
                    waterDist[i, j] = 0f;
                    q.Enqueue((i, j));
                }
            }
        }
        while (q.Count > 0)
        {
            (int x, int y) = q.Dequeue();
            float nd = waterDist[x, y] + 1f;
            if (nd > 60f) continue;
            for (int dx = -1; dx <= 1; dx++)
            {
                for (int dy = -1; dy <= 1; dy++)
                {
                    if (dx == 0 && dy == 0) continue;
                    int nx = x + dx, ny = y + dy;
                    if (nx < 0 || ny < 0 || nx >= GridW || ny >= GridH) continue;
                    if (waterDist[nx, ny] > nd + 1e-5f)
                    {
                        waterDist[nx, ny] = nd;
                        q.Enqueue((nx, ny));
                    }
                }
            }
        }

        // Distance from every cell to the nearest water cell; used both for the beach material
        // band and for sloping the low coastal plain gently into the sea.
        _dWater = BuildDistanceField(CellMask(s => s == Water));

        for (int i = 0; i < GridW; i++)
        {
            for (int j = 0; j < GridH; j++)
            {
                if (_surface[i, j] == Water)
                {
                    int d = Math.Max(1, (int)MathF.Round(waterDist[i, j]));
                    int deepBand = Math.Min(d - 1, _waterDeepCells - 1);
                    _cellHeight[i, j] = -(_waterShallowM + deepBand * _waterDeepStepM);
                }
                else
                {
                    int lv = Math.Max(levels[i, j], _baseLevel);
                    float h = LandBaseM + (lv - _baseLevel) * LevelStepM;
                    float dw = _dWater[i, j];
                    if (dw <= 1.5f && lv <= _baseLevel + 1)
                        h = MathF.Min(h, lv == _baseLevel ? 0.40f : 0.62f);
                    else if (dw <= 2.5f && lv <= _baseLevel)
                        h = MathF.Min(h, 0.64f);
                    _cellHeight[i, j] = h;
                }
            }
        }

        // Edge-preserving multi-pass smoothing: removes 1.5 m staircase teeth from RA2 slope
        // pieces while keeping genuine plateau walls (level steps) sharp.
        SmoothCellHeights(3);

        // ---- distance fields (cells) for material control
        _dRoad = BuildDistanceField(CellMask(s => s == Road));
        _dRock = BuildDistanceField(CellMask(s => s == Rock));
        _dDirt = BuildDistanceField(CellMask(s => s == Dirt));
        _dSand = BuildDistanceField(CellMask(s => s == Sand));
        _dOre = BuildDistanceField(_resource);

        // ---- ore fields / spawns / trees
        var ores = new List<IslandOreField>();
        foreach (JsonElement f in root.GetProperty("ore_fields").EnumerateArray())
        {
            float x = (float)f.GetProperty("x").GetDouble();
            float z = (float)f.GetProperty("z").GetDouble();
            float r = (float)f.GetProperty("r").GetDouble();
            bool rich = f.GetProperty("rich").GetBoolean();
            ores.Add(new IslandOreField(new Vector2(x, z), r, rich));
        }
        OreFields = ores;

        var spawns = new List<Vector2>();
        foreach (JsonElement s in root.GetProperty("spawns").EnumerateArray())
            spawns.Add(new Vector2((float)s.GetProperty("x").GetDouble(), (float)s.GetProperty("z").GetDouble()));
        Spawns = spawns;

        var trees = new List<MapTreePlacement>();
        foreach (JsonElement t in root.GetProperty("trees").EnumerateArray())
        {
            var p = new Vector2((float)t.GetProperty("x").GetDouble(), (float)t.GetProperty("z").GetDouble());
            int kind = t.TryGetProperty("kind", out JsonElement k) ? k.GetInt32() : 0;
            trees.Add(new MapTreePlacement(p, kind));
        }
        Trees = trees;

        GD.Print($"Ra2OfficialMapGenerator: \"{Title}\" by {Author} | grid={GridW}x{GridH} cell={CellM:F3}m " +
                 $"oreFields={OreFields.Count} trees={Trees.Count} spawns={Spawns.Count}");
    }

    private bool[,] CellMask(Func<int, bool> pred)
    {
        var m = new bool[GridW, GridH];
        for (int i = 0; i < GridW; i++)
            for (int j = 0; j < GridH; j++)
                m[i, j] = pred(_surface[i, j]);
        return m;
    }

    /// <summary>
    /// Chamfer distance transform (orthogonal 1, diagonal sqrt(2)) in cell units, capped at 40.
    /// Unlike Chebyshev BFS this gives rounded, quasi-Euclidean distance contours, so material
    /// edges around tile clusters (ore fields, sand patches, cliffs) are smooth curves.
    /// </summary>
    private float[,] BuildDistanceField(bool[,] mask)
    {
        const float Inf = 1e6f;
        const float Diag = 1.41421356f;
        var d = new float[GridW, GridH];
        for (int i = 0; i < GridW; i++)
            for (int j = 0; j < GridH; j++)
                d[i, j] = mask[i, j] ? 0f : Inf;

        for (int j = 0; j < GridH; j++)
        {
            for (int i = 0; i < GridW; i++)
            {
                if (d[i, j] <= 0f) continue;
                float best = d[i, j];
                if (i > 0) best = MathF.Min(best, d[i - 1, j] + 1f);
                if (j > 0) best = MathF.Min(best, d[i, j - 1] + 1f);
                if (i > 0 && j > 0) best = MathF.Min(best, d[i - 1, j - 1] + Diag);
                if (i < GridW - 1 && j > 0) best = MathF.Min(best, d[i + 1, j - 1] + Diag);
                d[i, j] = MathF.Min(best, 40f);
            }
        }
        for (int j = GridH - 1; j >= 0; j--)
        {
            for (int i = GridW - 1; i >= 0; i--)
            {
                if (d[i, j] <= 0f) continue;
                float best = d[i, j];
                if (i < GridW - 1) best = MathF.Min(best, d[i + 1, j] + 1f);
                if (j < GridH - 1) best = MathF.Min(best, d[i, j + 1] + 1f);
                if (i < GridW - 1 && j < GridH - 1) best = MathF.Min(best, d[i + 1, j + 1] + Diag);
                if (i > 0 && j < GridH - 1) best = MathF.Min(best, d[i - 1, j + 1] + Diag);
                d[i, j] = MathF.Min(best, 40f);
            }
        }
        return d;
    }

    /// <summary>
    /// Drops thin elongated land strips glued to the rectangular border. They are not part of
    /// the original isometric layout: they are fold-back artifacts produced when diagonal
    /// IsoMapPack5 cells cross the U/V boundary of the rectangular conversion grid.
    /// </summary>
    private void RemoveEdgeArtifacts()
    {
        int removed = 0;

        // Fold-back strips often appear as alternating isolated cells along one border column
        // or row: no cell touches the interior, yet dozens of them line the edge. Detect such
        // bands by their isolation rate rather than by connected-component aspect ratio.
        void CheckBorderBand(List<(int I, int J)> band)
        {
            int land = 0, isolated = 0;
            foreach (var (i, j) in band)
            {
                if (_surface[i, j] == Water) continue;
                land++;
                bool touchesInside = (i > 0 && _surface[i - 1, j] != Water)
                                  || (i < GridW - 1 && _surface[i + 1, j] != Water)
                                  || (j > 0 && _surface[i, j - 1] != Water)
                                  || (j < GridH - 1 && _surface[i, j + 1] != Water);
                if (!touchesInside) isolated++;
            }
            if (land < 16 || isolated < land * 0.70f) return;
            foreach (var (i, j) in band)
            {
                if (_surface[i, j] == Water) continue;
                _surface[i, j] = Water;
                _resource[i, j] = false;
                removed++;
            }
        }

        var right = new List<(int, int)>(GridH);
        var left = new List<(int, int)>(GridH);
        var top = new List<(int, int)>(GridW);
        var bottom = new List<(int, int)>(GridW);
        for (int j = 0; j < GridH; j++)
        {
            right.Add((GridW - 1, j));
            left.Add((0, j));
        }
        for (int i = 0; i < GridW; i++)
        {
            top.Add((i, 0));
            bottom.Add((i, GridH - 1));
        }
        CheckBorderBand(right);
        CheckBorderBand(left);
        CheckBorderBand(top);
        CheckBorderBand(bottom);

        int landTotal = 0;
        for (int i = 0; i < GridW; i++)
            for (int j = 0; j < GridH; j++)
                if (_surface[i, j] != Water) landTotal++;
        if (landTotal == 0) return;

        var visited = new bool[GridW, GridH];
        var stack = new Stack<(int I, int J)>();
        var component = new List<(int I, int J)>();

        for (int i = 0; i < GridW; i++)
        {
            for (int j = 0; j < GridH; j++)
            {
                if (_surface[i, j] == Water || visited[i, j]) continue;
                component.Clear();
                stack.Push((i, j));
                visited[i, j] = true;
                int minI = i, maxI = i, minJ = j, maxJ = j;
                bool touchesBorder = false;

                while (stack.Count > 0)
                {
                    var (ci, cj) = stack.Pop();
                    component.Add((ci, cj));
                    if (ci < minI) minI = ci;
                    if (ci > maxI) maxI = ci;
                    if (cj < minJ) minJ = cj;
                    if (cj > maxJ) maxJ = cj;
                    if (ci == 0 || ci == GridW - 1 || cj == 0 || cj == GridH - 1) touchesBorder = true;

                    if (ci > 0 && !visited[ci - 1, cj] && _surface[ci - 1, cj] != Water)
                    { visited[ci - 1, cj] = true; stack.Push((ci - 1, cj)); }
                    if (ci < GridW - 1 && !visited[ci + 1, cj] && _surface[ci + 1, cj] != Water)
                    { visited[ci + 1, cj] = true; stack.Push((ci + 1, cj)); }
                    if (cj > 0 && !visited[ci, cj - 1] && _surface[ci, cj - 1] != Water)
                    { visited[ci, cj - 1] = true; stack.Push((ci, cj - 1)); }
                    if (cj < GridH - 1 && !visited[ci, cj + 1] && _surface[ci, cj + 1] != Water)
                    { visited[ci, cj + 1] = true; stack.Push((ci, cj + 1)); }
                }

                float spanI = maxI - minI + 1f;
                float spanJ = maxJ - minJ + 1f;
                float shortSpan = MathF.Min(spanI, spanJ);
                float longSpan = MathF.Max(spanI, spanJ);
                bool thinStrip = shortSpan <= 2f && longSpan / shortSpan >= 6f
                              && component.Count <= landTotal * 0.04f;
                if (touchesBorder && thinStrip)
                {
                    foreach (var (ci, cj) in component)
                    {
                        _surface[ci, cj] = Water;
                        _resource[ci, cj] = false;
                        removed++;
                    }
                }
            }
        }
        if (removed > 0)
            GD.Print($"Ra2OfficialMapGenerator: removed {removed} border fold-back artifact cells");
    }

    private void SmoothCellHeights(int passes)
    {
        float edgeLimit = LevelStepM * 0.65f;
        for (int pass = 0; pass < passes; pass++)
        {
            var src = (float[,])_cellHeight.Clone();
            for (int i = 0; i < GridW; i++)
            {
                for (int j = 0; j < GridH; j++)
                {
                    bool isWater = _surface[i, j] == Water;
                    float sum = 0f, wsum = 0f;
                    for (int di = -1; di <= 1; di++)
                    {
                        for (int dj = -1; dj <= 1; dj++)
                        {
                            int ni = i + di, nj = j + dj;
                            if (ni < 0 || nj < 0 || ni >= GridW || nj >= GridH) continue;
                            if ((_surface[ni, nj] == Water) != isWater) continue;
                            float wgt = (di == 0 ? 2f : 1f) * (dj == 0 ? 2f : 1f);
                            if (!isWater && MathF.Abs(src[ni, nj] - src[i, j]) > edgeLimit)
                                wgt *= 0.08f;
                            sum += wgt * src[ni, nj];
                            wsum += wgt;
                        }
                    }
                    if (wsum > 0f) _cellHeight[i, j] = sum / wsum;
                }
            }
        }
    }

    // ------------------------------------------------------------------ public API

    public float WorldMinX => OriginXM;
    public float WorldMaxX => OriginXM + GridW * CellM;
    public float WorldMinZ => OriginZM;
    public float WorldMaxZ => OriginZM + GridH * CellM;

    public float HeightAt(float x, float z)
    {
        float fx0 = OriginXM, fx1 = WorldMaxX, fz0 = OriginZM, fz1 = WorldMaxZ;
        if (x < fx0 || x > fx1 || z < fz0 || z > fz1)
        {
            float cx = Mathf.Clamp(x, fx0, fx1);
            float cz = Mathf.Clamp(z, fz0, fz1);
            float edge = SampleInside(cx, cz);
            float ox = x < fx0 ? fx0 - x : x > fx1 ? x - fx1 : 0f;
            float oz = z < fz0 ? fz0 - z : z > fz1 ? z - fz1 : 0f;
            float d = MathF.Sqrt(ox * ox + oz * oz);
            return Mathf.Lerp(edge, DeepOceanHeight(x, z), Smoothstep(0f, 9f, d));
        }
        return SampleInside(x, z);
    }

    /// <summary>
    /// Non-playable outer terrain (outside the 192x192 m world): continuous with HeightAt at the
    /// border (edge height blended to deep ocean over the first 12 m) and pure ocean beyond.
    /// </summary>
    public float OuterHeightAt(float x, float z)
    {
        float d = MathF.Max(MathF.Abs(x), MathF.Abs(z)) - HalfExtentM;
        if (d <= 0f) return HeightAt(x, z);
        float cx = Mathf.Clamp(x, -HalfExtentM, HalfExtentM);
        float cz = Mathf.Clamp(z, -HalfExtentM, HalfExtentM);
        float edge = HeightAt(cx, cz);
        return Mathf.Lerp(edge, DeepOceanHeight(x, z), Smoothstep(0f, 12f, d));
    }

    public float SlopeDegAt(float x, float z, float eps = 0.75f)
    {
        float e = MathF.Max(eps, 0.05f);
        float dx = (HeightAt(x + e, z) - HeightAt(x - e, z)) / (2f * e);
        float dz = (HeightAt(x, z + e) - HeightAt(x, z - e)) / (2f * e);
        return MathF.Atan(MathF.Sqrt(dx * dx + dz * dz)) * 180f / MathF.PI;
    }

    public float RoadDistanceAt(float x, float z)
    {
        float gx = (x - OriginXM) / CellM - 0.5f;
        float gz = (z - OriginZM) / CellM - 0.5f;
        return SampleField(_dRoad, gx, gz) * CellM;
    }

    public SurfaceSample Sample(float x, float z)
    {
        float h = HeightAt(x, z);
        float slope = SlopeDegAt(x, z);
        float gx = (x - OriginXM) / CellM - 0.5f;
        float gz = (z - OriginZM) / CellM - 0.5f;
        float dRoad = SampleField(_dRoad, gx, gz);
        float dWater = SampleField(_dSand, gx, gz);
        var (baseId, overlayId, blend, angle, scalePct) = ControlAt(x, z, h, slope, gx, gz);
        return new SurfaceSample(
            h, slope, dRoad * CellM, dWater * CellM,
            HalfExtentM - MathF.Max(MathF.Abs(x), MathF.Abs(z)),
            baseId, overlayId, blend, angle, scalePct);
    }

    public (int BaseId, int OverlayId, float Blend) OuterControlAt(float x, float z) => (Sand, Grass, 0f);

    public bool IsUnderwater(float x, float z) => HeightAt(x, z) < WaterLevelM - 0.03f;

    // ------------------------------------------------------------------ height field internals

    private float SampleInside(float x, float z)
    {
        float gx = (x - OriginXM) / CellM - 0.5f;
        float gz = (z - OriginZM) / CellM - 0.5f;
        float h = Bilinear(_cellHeight, gx, gz);
        float above = h - WaterLevelM;
        if (above <= 0.02f) return h;

        float landFade = Smoothstep(0.02f, 0.75f, above);
        float dRoad = SampleField(_dRoad, gx, gz) * CellM;
        float roadFade = 0.35f + 0.65f * Smoothstep(0.9f, 3.5f, dRoad);
        float wx = x + 2.2f * Fbm(x / 19f, z / 19f, _seed + 83);
        float wz = z + 2.2f * Fbm(x / 19f + 4.7f, z / 19f - 2.9f, _seed + 89);

        float rolling = 0.38f * Fbm(wx / 30f, wz / 30f, _seed + 17);
        float hummocks = 0.16f * Fbm(wx / 10.5f, wz / 10.5f, _seed + 23);
        float micro = 0.045f * Fbm(x / 3.2f, z / 3.2f, _seed + 41);
        h += (rolling + hummocks) * landFade * roadFade + micro * landFade;
        return h;
    }

    private float DeepOceanHeight(float x, float z)
    {
        return _oceanDeepM + 0.10f * Fbm(x / 42f, z / 42f, _seed + 101);
    }

    private float Bilinear(float[,] g, float gx, float gz)
    {
        float cx = Mathf.Clamp(gx, 0f, GridW - 1.001f);
        float cz = Mathf.Clamp(gz, 0f, GridH - 1.001f);
        int i0 = (int)MathF.Floor(cx);
        int j0 = (int)MathF.Floor(cz);
        int i1 = Math.Min(i0 + 1, GridW - 1);
        int j1 = Math.Min(j0 + 1, GridH - 1);
        float tx = cx - i0;
        float tz = cz - j0;
        float a = Mathf.Lerp(g[i0, j0], g[i1, j0], tx);
        float b = Mathf.Lerp(g[i0, j1], g[i1, j1], tx);
        return Mathf.Lerp(a, b, tz);
    }

    private float SampleField(float[,] field, float gx, float gz)
    {
        if (gx < -0.5f || gz < -0.5f || gx > GridW - 0.5f || gz > GridH - 0.5f) return 40f;
        return Bilinear(field, gx, gz);
    }

    // ------------------------------------------------------------------ material control map

    private (int BaseId, int OverlayId, float Blend, float AngleDeg, int ScalePct) ControlAt(
        float x, float z, float h, float slope, float gx, float gz)
    {
        if (h < WaterLevelM - 0.03f || gx < -0.5f || gz < -0.5f || gx > GridW - 0.5f || gz > GridH - 0.5f)
            return (Sand, Grass, 0f, 0f, 0);

        // Domain warp bends material boundaries into organic curves instead of following the
        // underlying 1.5 m source grid, while preserving the layout of roads, cliffs and shores.
        float wx = x + 1.75f * Fbm(x / 13.5f, z / 13.5f, _seed + 91);
        float wz = z + 1.75f * Fbm(x / 13.5f + 6.1f, z / 13.5f - 3.4f, _seed + 97);
        float gwx = (wx - OriginXM) / CellM - 0.5f;
        float gwz = (wz - OriginZM) / CellM - 0.5f;

        float dRoad = SampleField(_dRoad, gwx, gwz);
        float dRock = SampleField(_dRock, gwx, gwz);
        float dDirt = SampleField(_dDirt, gwx, gwz);
        float dSand = SampleField(_dSand, gwx, gwz);
        float dWater = SampleField(_dWater, gwx, gwz);
        float dOre = SampleField(_dOre, gwx, gwz);
        float nMacro = Fbm(wx / 21f, wz / 21f, _seed + 31);
        float nLarge = Fbm(wx / 9f, wz / 9f, _seed + 57);
        float nDetail = Fbm(x / 3.8f, z / 3.8f, _seed + 73);
        float jitter = 0.55f * nMacro + 0.20f * nDetail;

        // Opaque feature masks in [0,1]. Each layer occludes lower-priority layers, so at
        // any point at most one transition is active and Terrain3D's 2-layer control map can
        // represent the blend without the 3-layer "patchwork" jumps of raw top-2 weights.
        float mRock = MathF.Max(
            Smoothstep(19f, 34f, slope),
            0.96f * (1f - Smoothstep(0.15f, 1.45f, dRock + 0.45f * jitter)));
        mRock *= 0.35f + 0.65f * Smoothstep(0.25f, 0.85f, dRoad);

        float mRoad = 1f - Smoothstep(0.18f, 1.05f, dRoad + 0.16f * jitter);
        float mOre = (1f - Smoothstep(0.55f, 1.65f + 0.25f * jitter, dOre))
                   * Smoothstep(0.35f, 0.80f, dRoad);
        float mSand = 1f - Smoothstep(0.15f, 1.70f, dWater + 0.32f * jitter);
        // Height-driven beach band: low coastal ground turns to sand even where the coarse
        // source tile was grass, giving the shoreline a continuous shallow-water transition.
        mSand = MathF.Max(mSand, 0.88f * (1f - Smoothstep(0.28f, 1.00f, h - WaterLevelM))
                                  * (1f - Smoothstep(0.6f, 3.0f, dRoad)));
        float mDirt = 0.42f * (1f - Smoothstep(0.45f, 2.20f, dDirt + 0.5f * jitter))
                    + 0.22f * (1f - Smoothstep(0.55f, 2.30f, dSand + 0.5f * jitter))
                    + 0.55f * (1f - Smoothstep(1.20f, 2.70f, dRoad + jitter))
                    + 0.22f * (1f - Smoothstep(1.10f, 2.50f, dRock + 0.5f * jitter))
                    + 0.18f * Smoothstep(0.10f, 0.65f, nLarge);
        mDirt = Mathf.Clamp(mDirt, 0f, 0.95f);

        if (slope > 38f)
            return (Rock, Grass, 0f, 0f, 0);

        float rem = 1f;
        float wRock = 2.7f * mRock;
        rem *= 1f - 0.92f * mRock;
        float wRoad = 2.4f * mRoad * rem;
        rem *= 1f - 0.92f * mRoad;
        float wOre = 2.4f * mOre * rem;
        rem *= 1f - 0.90f * mOre;
        float wSand = 2.1f * mSand * rem;
        rem *= 1f - 0.90f * mSand;
        float wDirt = 0.95f * mDirt * rem;
        rem *= 1f - 0.80f * mDirt;
        float wGrass = 1.12f * rem + 0.02f;

        float[] w = { wGrass, wDirt, wRoad, wRock, wSand, wOre };
        int a = 0;
        for (int i = 1; i < 6; i++)
            if (w[i] > w[a]) a = i;
        int b = a == 0 ? 1 : 0;
        for (int i = 0; i < 6; i++)
            if (i != a && w[i] > w[b]) b = i;
        float ratio = w[b] / MathF.Max(1e-5f, w[a] + w[b]);
        float blend = Mathf.Clamp(Smoothstep(0.08f, 0.92f, ratio), 0f, 1f);
        int scalePct = 20 * Mathf.Clamp((int)MathF.Round((nMacro + 0.3f * nDetail) * 1.5f), -2, 2);
        return (a, b, blend, 0f, scalePct);
    }

    // ------------------------------------------------------------------ validation

    public Ra2MapValidationReport Validate()
    {
        const float step = 1.0f;
        double minH = double.MaxValue, maxH = double.MinValue;
        int samples = 0, water = 0, flat = 0, gentle = 0, shoulder = 0, restricted = 0, cliff = 0;
        int cliffTotal = 0, cliffRock = 0, violations = 0;
        for (float z = -HalfExtentM; z <= HalfExtentM + 1e-4f; z += step)
        {
            for (float x = -HalfExtentM; x <= HalfExtentM + 1e-4f; x += step)
            {
                float h = HeightAt(x, z);
                float slope = SlopeDegAt(x, z);
                var (baseId, overlayId, _, _, _) = ControlAt(x, z, h, slope,
                    (x - OriginXM) / CellM - 0.5f, (z - OriginZM) / CellM - 0.5f);
                samples++;
                if (h < minH) minH = h;
                if (h > maxH) maxH = h;
                if (h < WaterLevelM - 0.03f) water++;
                if (slope <= 3f) flat++;
                else if (slope <= 15f) gentle++;
                else if (slope <= 25f) shoulder++;
                else if (slope <= 35f) restricted++;
                else cliff++;
                if (slope > 35f)
                {
                    cliffTotal++;
                    if (baseId == Rock) cliffRock++;
                    if (baseId != Rock) violations++;
                }
                if (h < WaterLevelM - 0.08f && baseId != Sand) violations++;
                if (baseId < 0 || baseId > 5 || overlayId < 0 || overlayId > 5) violations++;
            }
        }

        int waterCells = 0, rockCells = 0, roadCells = 0, oreFieldCells = 0;
        var oreCells = new HashSet<long>();
        foreach (IslandOreField f in OreFields) oreFieldCells += (int)MathF.Round(MathF.PI * f.RadiusM * f.RadiusM / (CellM * CellM));
        for (int i = 0; i < GridW; i++)
        {
            for (int j = 0; j < GridH; j++)
            {
                if (_surface[i, j] == Water) waterCells++;
                else if (_surface[i, j] == Rock) rockCells++;
                else if (_surface[i, j] == Road) roadCells++;
                if (_resource[i, j]) oreCells.Add(((long)i << 32) | (uint)j);
            }
        }

        double spawnMaxSlope = 0;
        foreach (Vector2 sp in Spawns)
        {
            for (float dz = -4f; dz <= 4.01f; dz += 1f)
            {
                for (float dx = -4f; dx <= 4.01f; dx += 1f)
                {
                    if (dx * dx + dz * dz > 17f) continue;
                    spawnMaxSlope = Math.Max(spawnMaxSlope, SlopeDegAt(sp.X + dx, sp.Y + dz));
                }
            }
        }
        double spawnDist = 0;
        if (Spawns.Count >= 2)
        {
            float dx = Spawns[0].X - Spawns[1].X;
            float dz = Spawns[0].Y - Spawns[1].Y;
            spawnDist = Math.Sqrt(dx * dx + dz * dz);
        }

        double seam = 0;
        for (float t = -HalfExtentM; t <= HalfExtentM + 1e-4f; t += 3f)
        {
            seam = Math.Max(seam, Math.Abs(HeightAt(t, -HalfExtentM) - OuterHeightAt(t, -HalfExtentM)));
            seam = Math.Max(seam, Math.Abs(HeightAt(t, HalfExtentM) - OuterHeightAt(t, HalfExtentM)));
            seam = Math.Max(seam, Math.Abs(HeightAt(-HalfExtentM, t) - OuterHeightAt(-HalfExtentM, t)));
            seam = Math.Max(seam, Math.Abs(HeightAt(HalfExtentM, t) - OuterHeightAt(HalfExtentM, t)));
        }

        return new Ra2MapValidationReport(
            GridW, GridH, CellM, GridW * CellM, GridH * CellM,
            minH, maxH, maxH - minH,
            100.0 * water / samples,
            100.0 * flat / samples, 100.0 * gentle / samples, 100.0 * shoulder / samples,
            100.0 * restricted / samples, 100.0 * cliff / samples,
            cliffTotal > 0 ? 100.0 * cliffRock / cliffTotal : 100.0,
            waterCells, rockCells, roadCells,
            OreFields.Count, oreFieldCells, Trees.Count, Spawns.Count,
            spawnDist, spawnMaxSlope, seam, violations, samples);
    }

    // ------------------------------------------------------------------ math helpers

    private static float Smoothstep(float a, float b, float v)
    {
        float t = Mathf.Clamp((v - a) / (b - a), 0f, 1f);
        return t * t * (3f - 2f * t);
    }

    private static float Hash(int x, int z, int seed)
    {
        uint h = (uint)(x * 374761393 + z * 668265263 + seed * 1442695041);
        h = (h ^ (h >> 13)) * 1274126177u;
        h ^= h >> 16;
        return (h & 0xFFFFFFu) / 16777216f;
    }

    private static float ValueNoise(float x, float z, int seed)
    {
        int xi = (int)MathF.Floor(x), zi = (int)MathF.Floor(z);
        float tx = x - xi, tz = z - zi;
        tx = tx * tx * (3f - 2f * tx);
        tz = tz * tz * (3f - 2f * tz);
        float a = Hash(xi, zi, seed);
        float b = Hash(xi + 1, zi, seed);
        float c = Hash(xi, zi + 1, seed);
        float d = Hash(xi + 1, zi + 1, seed);
        return Mathf.Lerp(Mathf.Lerp(a, b, tx), Mathf.Lerp(c, d, tx), tz) * 2f - 1f;
    }

    private static float Fbm(float x, float z, int seed)
    {
        float sum = 0f, amp = 0.55f, norm = 0f;
        for (int o = 0; o < 3; o++)
        {
            sum += amp * ValueNoise(x, z, seed + o * 131);
            norm += amp;
            x = x * 2.03f + 7.1f;
            z = z * 2.03f - 3.7f;
            amp *= 0.5f;
        }
        return sum / norm;
    }
}
