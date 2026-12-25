using System;
using System.Collections.Generic;
using Godot;

namespace RedAlert.Client;

/// <summary>
/// Pure procedural Red Alert style map dressing for the 192x192m twin-bridge island map:
/// water surface, stone bridges, ore crystal fields and tree groves.
/// Built only from Godot's built-in meshes, materials, MultiMesh, Shader and SurfaceTool
/// (no external assets, textures or plugins). Deterministic for a given seed and headless-safe.
/// </summary>
public static class RedAlertMapDressing
{
    private const float DegToRad = MathF.PI / 180f;
    private const float Tau = MathF.PI * 2f;
    private const float DeckThickness = 0.45f;

    // Bridge stone palette (sRGB; vertex colors are stored linear for GL Compatibility).
    private static readonly Color StoneDeck = new(0.63f, 0.59f, 0.53f);
    private static readonly Color StoneDeckBottom = new(0.42f, 0.40f, 0.36f);
    private static readonly Color StoneDeckSide = new(0.53f, 0.50f, 0.45f);
    private static readonly Color StoneDeckEnd = new(0.47f, 0.44f, 0.40f);
    private static readonly Color StoneRail = new(0.49f, 0.46f, 0.42f);
    private static readonly Color StoneCoping = new(0.67f, 0.63f, 0.56f);
    private static readonly Color StonePost = new(0.56f, 0.53f, 0.48f);
    private static readonly Color StonePostCap = new(0.66f, 0.62f, 0.55f);
    private static readonly Color StonePier = new(0.47f, 0.46f, 0.43f);
    private static readonly Color StonePierTide = new(0.39f, 0.40f, 0.37f);
    private static readonly Color StonePierWet = new(0.29f, 0.32f, 0.30f);

    // Tree palette (sRGB).
    private static readonly Color BarkColor = new(0.36f, 0.27f, 0.17f);
    private static readonly Color[] CanopyTierColors =
    {
        new(0.23f, 0.42f, 0.19f),
        new(0.28f, 0.48f, 0.21f),
        new(0.34f, 0.53f, 0.25f),
    };

    // Ore palette (sRGB target colors, linearised into MultiMesh instance colors).
    private static readonly Color OreGold = new(1.0f, 0.76f, 0.20f);
    private static readonly Color OreCyan = new(0.35f, 0.88f, 1.0f);

    /// <summary>
    /// RA-style river water: one horizontal plane at <paramref name="waterLevelM"/> covering
    /// +-planeSizeM/2. Uses an inline spatial shader (fresnel blend of shallow teal and deep blue
    /// plus TIME-driven analytic ripple normals and glints), compatibility renderer friendly and
    /// free of screen/depth texture dependencies. Casts no shadow.
    /// </summary>
    public static Node3D BuildWater(float waterLevelM, float planeSizeM = 560f)
    {
        float size = MathF.Max(planeSizeM, 1f);
        var root = new Node3D { Name = "Water" };

        var plane = new PlaneMesh
        {
            Size = new Vector2(size, size),
        };

        var material = new ShaderMaterial
        {
            Shader = new Shader { Code = WaterShaderCode },
        };

        var surface = new MeshInstance3D
        {
            Name = "WaterSurface",
            Mesh = plane,
            MaterialOverride = material,
            Position = new Vector3(0f, waterLevelM, 0f),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        root.AddChild(surface);
        return root;
    }

    /// <summary>
    /// Four masonry stone bridges in world coordinates. For each bridge the deck top is exactly
    /// BankY at bankEnd and IslandY at islandEnd (linear along the span), with slightly overhanging
    /// stone slab, low parapets with coping, five square posts per side (corner pavilions ~1.1 m)
    /// and two pier bents at the 1/4 and 3/4 stations reaching down to waterLevelM - 2.2 m.
    /// </summary>
    public static Node3D BuildBridges(IReadOnlyList<IslandBridge> bridges, float waterLevelM)
    {
        var root = new Node3D { Name = "Bridges" };
        if (bridges == null || bridges.Count == 0) return root;

        var material = new StandardMaterial3D
        {
            AlbedoColor = new Color(1f, 1f, 1f),
            VertexColorUseAsAlbedo = true,
            Roughness = 0.92f,
            Metallic = 0f,
            MetallicSpecular = 0.25f,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };

        int triangles = 0;
        for (int bi = 0; bi < bridges.Count; bi++)
        {
            ArrayMesh mesh = BuildBridgeMesh(bi, bridges[bi], waterLevelM, out int tris);
            triangles += tris;
            var instance = new MeshInstance3D
            {
                Name = $"Bridge_{bi}",
                Mesh = mesh,
                MaterialOverride = material,
                CastShadow = GeometryInstance3D.ShadowCastingSetting.On,
            };
            root.AddChild(instance);
        }

        GD.Print($"RedAlertMapDressing.BuildBridges: bridges={bridges.Count} triangles={triangles}");
        return root;
    }

    /// <summary>
    /// Ore crystal clusters (gold/amber, rich central field adds bright cyan gems) built as two
    /// MultiMeshes (crystal clusters + small half-buried shards) sharing one 18-triangle hexagonal
    /// crystal mesh. Deterministic per field via seed + 31 * fieldIndex.
    /// </summary>
    public static Node3D BuildOreFields(IReadOnlyList<IslandOreField> fields, Func<float, float, float> heightAt, int seed = 20261225)
    {
        ArgumentNullException.ThrowIfNull(heightAt);
        var root = new Node3D { Name = "OreFields" };
        if (fields == null || fields.Count == 0) return root;

        ArrayMesh crystalMesh = BuildCrystalMesh();
        var crystals = new List<(Transform3D Xf, Color Col)>(640);
        var shards = new List<(Transform3D Xf, Color Col)>(128);

        int clusterTotal = 0;
        for (int fi = 0; fi < fields.Count; fi++)
        {
            IslandOreField field = fields[fi];
            var rng = new Rng(unchecked(seed + 31 * fi));
            float radius = MathF.Max(field.RadiusM, 0.5f);
            float spread = radius * 0.86f;
            bool rich = field.Rich;

            int clusterTarget = rich ? rng.RangeInt(30, 36) : rng.RangeInt(16, 22);
            var clusterCenters = new List<Vector2>(clusterTarget);
            for (int c = 0; c < clusterTarget; c++)
            {
                Vector2 center = field.CenterXZ;
                for (int attempt = 0; attempt < 32; attempt++)
                {
                    float r = MathF.Sqrt(rng.NextFloat()) * spread;
                    float ang = rng.NextFloat() * Tau;
                    Vector2 candidate = new(
                        field.CenterXZ.X + MathF.Cos(ang) * r,
                        field.CenterXZ.Y + MathF.Sin(ang) * r);
                    bool ok = true;
                    for (int j = 0; j < clusterCenters.Count; j++)
                    {
                        Vector2 d = candidate - clusterCenters[j];
                        if (d.X * d.X + d.Y * d.Y < 1.6f * 1.6f)
                        {
                            ok = false;
                            break;
                        }
                    }
                    center = candidate;
                    if (ok) break;
                }
                clusterCenters.Add(center);
                clusterTotal++;
                AddCrystalCluster(crystals, ref rng, center, rich, heightAt, fi);
            }

            int shardCount = rich ? rng.RangeInt(15, 20) : rng.RangeInt(9, 13);
            for (int s = 0; s < shardCount; s++)
            {
                float r = MathF.Sqrt(rng.NextFloat()) * spread;
                float ang = rng.NextFloat() * Tau;
                float x = field.CenterXZ.X + MathF.Cos(ang) * r;
                float z = field.CenterXZ.Y + MathF.Sin(ang) * r;
                float y = heightAt(x, z) - 0.03f;
                float yaw = rng.Range(0f, Tau);
                float lying = rng.Range(78f, 104f) * DegToRad;
                float sxz = rng.Range(0.34f, 0.60f);
                float sy = rng.Range(0.16f, 0.30f);
                float sz = sxz * rng.Range(0.85f, 1.15f);
                Basis basis = new Basis(Vector3.Up, yaw)
                    * new Basis(Vector3.Right, lying)
                    * Basis.Identity.Scaled(new Vector3(sxz, sy, sz));
                Color col = CrystalColor(ref rng, rich, true);
                col = new Color(col.R * 0.80f, col.G * 0.80f, col.B * 0.80f, 1f);
                shards.Add((new Transform3D(basis, new Vector3(x, y, z)), col));
            }
        }

        var crystalMaterial = new StandardMaterial3D
        {
            AlbedoColor = new Color(1f, 1f, 1f),
            VertexColorUseAsAlbedo = true,
            Metallic = 0.35f,
            Roughness = 0.32f,
            MetallicSpecular = 0.7f,
            EmissionEnabled = true,
            Emission = new Color(0.28f, 0.18f, 0.04f),
            EmissionEnergyMultiplier = 0.35f,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };

        var shardMaterial = new StandardMaterial3D
        {
            AlbedoColor = new Color(1f, 1f, 1f),
            VertexColorUseAsAlbedo = true,
            Metallic = 0.28f,
            Roughness = 0.48f,
            MetallicSpecular = 0.55f,
            EmissionEnabled = true,
            Emission = new Color(0.28f, 0.18f, 0.04f),
            EmissionEnergyMultiplier = 0.26f,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };

        if (crystals.Count > 0)
            root.AddChild(BuildMultiMeshNode("OreCrystals", crystalMesh, crystalMaterial, crystals, 3.5f, true));
        if (shards.Count > 0)
            root.AddChild(BuildMultiMeshNode("OreFragments", crystalMesh, shardMaterial, shards, 2.5f, true));

        GD.Print($"RedAlertMapDressing.BuildOreFields: fields={fields.Count} clusters={clusterTotal} crystals={crystals.Count} shards={shards.Count}");
        return root;
    }

    /// <summary>
    /// Deterministic low-poly tree groves (single merged conifer mesh in one MultiMesh).
    /// Candidates are rejected in/near water, on slopes >= 18 deg, within 6 m of roads,
    /// near ore fields (R + 3.5 m), near spawns (32 m), near the map center (36 m) or within 5 m
    /// of an accepted tree. Half of the candidates grow around accepted trees to form groves,
    /// and shore / valley fringe bands are preferred so trees read as belts instead of uniform noise.
    /// </summary>
    public static Node3D BuildTrees(
        Func<float, float, float> heightAt,
        Func<float, float, float> slopeDegAt,
        Func<float, float, float> roadDistAt,
        float waterLevelM,
        float halfExtentM,
        IReadOnlyList<IslandOreField> oreFields,
        IReadOnlyList<Vector2> spawns,
        int count = 220,
        int seed = 20261225)
    {
        ArgumentNullException.ThrowIfNull(heightAt);
        ArgumentNullException.ThrowIfNull(slopeDegAt);
        ArgumentNullException.ThrowIfNull(roadDistAt);

        var root = new Node3D { Name = "Trees" };
        int target = Mathf.Clamp(count, 0, 260);
        if (target <= 0) return root;

        var rng = new Rng(seed);
        var placed = new List<Vector2>(target);
        var items = new List<(Transform3D Xf, Color Col)>(target);

        float extent = MathF.Max(halfExtentM, 0f) + 4f;
        int oreCount = oreFields?.Count ?? 0;
        int spawnCount = spawns?.Count ?? 0;
        int maxAttempts = target * 40;

        for (int attempt = 0; attempt < maxAttempts && placed.Count < target; attempt++)
        {
            float x;
            float z;
            if (placed.Count > 0 && rng.NextFloat() < 0.55f)
            {
                Vector2 anchor = placed[(int)(rng.NextUInt() % (uint)placed.Count)];
                float ang = rng.Range(0f, Tau);
                float rad = 5.15f + 6.5f * rng.NextFloat();
                x = anchor.X + MathF.Cos(ang) * rad;
                z = anchor.Y + MathF.Sin(ang) * rad;
            }
            else
            {
                x = rng.Range(-extent, extent);
                z = rng.Range(-extent, extent);
            }

            if (MathF.Abs(x) > extent || MathF.Abs(z) > extent) continue;

            float y = heightAt(x, z);
            if (y <= waterLevelM + 0.9f) continue;
            if (x * x + z * z <= 36f * 36f) continue;

            bool blocked = false;
            for (int i = 0; i < spawnCount; i++)
            {
                Vector2 sp = spawns![i];
                float dx = x - sp.X;
                float dz = z - sp.Y;
                if (dx * dx + dz * dz <= 32f * 32f)
                {
                    blocked = true;
                    break;
                }
            }
            if (blocked) continue;

            for (int i = 0; i < oreCount; i++)
            {
                IslandOreField f = oreFields![i];
                float lim = f.RadiusM + 3.5f;
                float dx = x - f.CenterXZ.X;
                float dz = z - f.CenterXZ.Y;
                if (dx * dx + dz * dz <= lim * lim)
                {
                    blocked = true;
                    break;
                }
            }
            if (blocked) continue;

            float slope = slopeDegAt(x, z);
            if (slope >= 18f) continue;

            float road = roadDistAt(x, z);
            if (road <= 6.0f) continue;

            // Prefer the natural shore / valley fringe belt (higher terrain only sparsely treed).
            float band = y - waterLevelM;
            float keep = band < 6f ? 1.0f : band < 10f ? 0.8f : 0.6f;
            if (keep < 1f && rng.NextFloat() > keep) continue;

            bool tooClose = false;
            for (int i = 0; i < placed.Count; i++)
            {
                Vector2 p = placed[i];
                float dx = x - p.X;
                float dz = z - p.Y;
                if (dx * dx + dz * dz <= 5.0f * 5.0f)
                {
                    tooClose = true;
                    break;
                }
            }
            if (tooClose) continue;

            float scale = rng.Range(0.82f, 1.28f);
            float sxz = scale * rng.Range(0.90f, 1.10f);
            float sy = scale * rng.Range(0.94f, 1.06f);
            float yaw = rng.Range(0f, Tau);
            float leanAngle = rng.Range(0f, Tau);
            float lean = rng.Range(0f, 3.5f) * DegToRad;
            Basis basis = new Basis(new Vector3(MathF.Cos(leanAngle), 0f, MathF.Sin(leanAngle)), lean)
                * new Basis(Vector3.Up, yaw)
                * Basis.Identity.Scaled(new Vector3(sxz, sy, sxz));

            float bright = rng.Range(0.84f, 1.0f);
            float rr = Mathf.Clamp(bright * rng.Range(0.93f, 1.04f), 0f, 1f);
            float gg = Mathf.Clamp(bright * rng.Range(0.96f, 1.03f), 0f, 1f);
            float bb = Mathf.Clamp(bright * rng.Range(0.88f, 1.05f), 0f, 1f);

            placed.Add(new Vector2(x, z));
            items.Add((new Transform3D(basis, new Vector3(x, y, z)), new Color(rr, gg, bb, 1f)));
        }

        if (items.Count > 0)
        {
            ArrayMesh treeMesh = BuildTreeMesh();
            var material = new StandardMaterial3D
            {
                AlbedoColor = new Color(1f, 1f, 1f),
                VertexColorUseAsAlbedo = true,
                Roughness = 0.95f,
                Metallic = 0f,
                MetallicSpecular = 0.15f,
                CullMode = BaseMaterial3D.CullModeEnum.Disabled,
            };
            root.AddChild(BuildMultiMeshNode("TreeInstances", treeMesh, material, items, 9f, true));
        }

        GD.Print($"RedAlertMapDressing.BuildTrees: placed={items.Count}/{target}");
        return root;
    }

    /// <summary>
    /// Low-poly conifers at explicit world positions taken from the original map actor list
    /// (convert_ra2_map.py "trees"). Deterministic scale/yaw/lean/tint per tree; headless-safe.
    /// </summary>
    public static Node3D BuildTreesAt(
        IReadOnlyList<MapTreePlacement> trees,
        Func<float, float, float> heightAt,
        int seed = 20261225)
    {
        ArgumentNullException.ThrowIfNull(heightAt);
        var root = new Node3D { Name = "Trees" };
        if (trees == null || trees.Count == 0) return root;

        var rng = new Rng(seed);
        var conifers = new List<(Transform3D Xf, Color Col)>();
        var broadleaf = new List<(Transform3D Xf, Color Col)>();
        var shrubs = new List<(Transform3D Xf, Color Col)>();
        var boulders = new List<(Transform3D Xf, Color Col)>();

        for (int ti = 0; ti < trees.Count; ti++)
        {
            MapTreePlacement t = trees[ti];
            float x = t.PositionXZ.X;
            float z = t.PositionXZ.Y;
            float y = heightAt(x, z);
            if (y < 0.18f) continue;

            float gx = (heightAt(x + 1.2f, z) - heightAt(x - 1.2f, z)) / 2.4f;
            float gz = (heightAt(x, z + 1.2f) - heightAt(x, z - 1.2f)) / 2.4f;
            float slope = MathF.Sqrt(gx * gx + gz * gz);
            if (slope > 0.85f) continue;

            // Grove modulation: dense stands alternate with open glades so the terrain reads
            // through the woodland instead of being carpeted by a uniform cone forest.
            float grove = 0.5f + 0.5f
                * MathF.Sin(x * 0.085f + 1.7f * MathF.Sin(z * 0.061f))
                * MathF.Cos(z * 0.073f - 0.9f * MathF.Cos(x * 0.047f));
            float keep = 0.20f + 0.72f * grove;
            if (rng.NextFloat() > keep)
            {
                if (rng.NextFloat() < 0.28f)
                    shrubs.Add((MakeInstanceTransform(x, y, z, rng.Range(0.45f, 0.95f), rng, 1.4f),
                        TreeTint(rng)));
                continue;
            }

            bool leafy = rng.NextFloat() < (y < 1.6f ? 0.52f : 0.28f);
            float scale = rng.Range(0.62f, 1.12f) * (t.Kind == 1 ? 0.86f : 1f);
            var item = (MakeInstanceTransform(x, y, z, scale, rng, 3.0f), TreeTint(rng));
            if (leafy) broadleaf.Add(item);
            else conifers.Add(item);
        }

        // Shoreline and exposed-slope boulders add mid-scale detail to break up smooth ground.
        int boulderTries = Math.Min(420, trees.Count);
        for (int k = 0; k < boulderTries; k++)
        {
            MapTreePlacement t = trees[rng.RangeInt(0, trees.Count - 1)];
            float x = t.PositionXZ.X + rng.Range(-4.5f, 4.5f);
            float z = t.PositionXZ.Y + rng.Range(-4.5f, 4.5f);
            float y = heightAt(x, z);
            if (y < 0.05f || y > 3.4f) continue;
            if (rng.NextFloat() > 0.22f) continue;
            float scale = rng.Range(0.35f, 1.15f);
            boulders.Add((MakeInstanceTransform(x, y - 0.08f, z, scale, rng, 3.0f), RockTint(rng)));
        }

        var material = new StandardMaterial3D
        {
            AlbedoColor = new Color(1f, 1f, 1f),
            VertexColorUseAsAlbedo = true,
            Roughness = 0.95f,
            Metallic = 0f,
            MetallicSpecular = 0.15f,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };
        if (conifers.Count > 0)
            root.AddChild(BuildMultiMeshNode("ConiferInstances", BuildTreeMesh(), material, conifers, 9f, true));
        if (broadleaf.Count > 0)
            root.AddChild(BuildMultiMeshNode("BroadleafInstances", BuildBroadleafTreeMesh(), material, broadleaf, 9f, true));
        if (shrubs.Count > 0)
            root.AddChild(BuildMultiMeshNode("ShrubInstances", BuildShrubMesh(), material, shrubs, 3f, false));
        if (boulders.Count > 0)
            root.AddChild(BuildMultiMeshNode("BoulderInstances", BuildBoulderMesh(), material, boulders, 3f, true));
        GD.Print($"RedAlertMapDressing.BuildTreesAt: conifers={conifers.Count} broadleaf={broadleaf.Count} " +
                 $"shrubs={shrubs.Count} boulders={boulders.Count}");
        return root;
    }

    // ------------------------------------------------------------------ water shader

    private const string WaterShaderCode = """
        shader_type spatial;
        render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;

        uniform vec4 shallow_color : source_color = vec4(0.13, 0.46, 0.50, 1.0);
        uniform vec4 deep_color : source_color = vec4(0.035, 0.19, 0.34, 1.0);
        uniform float base_alpha : hint_range(0.4, 1.0) = 0.88;

        varying vec3 v_world_pos;

        void vertex() {
            v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
        }

        void fragment() {
            vec2 p = v_world_pos.xz;
            float t = TIME;
            // Layered low-amplitude swell and capillary normals: enough specular breakup to
            // read as water at RTS distance without aliasing into stripes. Partial alpha lets
            // the Terrain3D seabed show through near the coast as a natural shallow-water band.
            float w1 = sin(p.x * 0.19 + p.y * 0.11 + t * 0.55);
            float w2 = sin(p.x * -0.13 + p.y * 0.23 - t * 0.42);
            float w3 = sin(p.x * 0.37 + p.y * 0.31 + t * 0.78);
            NORMAL = normalize(vec3(0.012 * (w1 + 0.5 * w3), 1.0, 0.012 * (w2 - 0.4 * w3)));

            float ndv = clamp(dot(NORMAL, normalize(VIEW)), 0.0, 1.0);
            float fresnel = pow(1.0 - ndv, 3.0);
            float swell = 0.5 + 0.5 * sin(p.x * 0.032 + p.y * 0.024 + t * 0.14);
            float depth_mix = clamp(0.28 + 0.38 * fresnel + 0.05 * (swell - 0.5), 0.0, 1.0);
            vec3 water = mix(shallow_color.rgb, deep_color.rgb, depth_mix);
            ALBEDO = water;
            ALPHA = clamp(mix(0.76, base_alpha, fresnel), 0.0, 1.0);
            METALLIC = 0.08;
            ROUGHNESS = 0.18;
            SPECULAR = 0.55;
            EMISSION = water * 0.025;
        }
        """;

    // ------------------------------------------------------------------ bridge geometry

    private readonly struct BridgeFrame
    {
        public readonly Vector2 Origin;
        public readonly Vector2 Dir;
        public readonly Vector2 Perp;

        public BridgeFrame(Vector2 origin, Vector2 dir, Vector2 perp)
        {
            Origin = origin;
            Dir = dir;
            Perp = perp;
        }

        /// <summary>World position for local (along-axis u, lateral w, absolute height y).</summary>
        public Vector3 P(float u, float w, float y)
            => new(Origin.X + Dir.X * u + Perp.X * w, y, Origin.Y + Dir.Y * u + Perp.Y * w);

        /// <summary>World direction of +u.</summary>
        public Vector3 U => new(Dir.X, 0f, Dir.Y);

        /// <summary>World direction of +w. U x W = +Y, so local (u, w, y) is right-handed.</summary>
        public Vector3 W => new(Perp.X, 0f, Perp.Y);
    }

    private static ArrayMesh BuildBridgeMesh(int bridgeIndex, IslandBridge bridge, float waterLevelM, out int triangleCount)
    {
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);

        float len = MathF.Max(bridge.LengthM, 1f);
        float halfL = len * 0.5f;
        float width = MathF.Max(bridge.WidthM, 3f);
        float halfW = width * 0.5f;

        float yaw = bridge.YawDeg * DegToRad;
        Vector2 dir = new(MathF.Cos(yaw), MathF.Sin(yaw));
        Vector2 perp = new(dir.Y, -dir.X);
        var f = new BridgeFrame(bridge.CenterXZ, dir, perp);

        // Deck top at along-axis u: exactly BankY at -halfL (bankEnd), IslandY at +halfL (islandEnd).
        float TopY(float u) => bridge.BankY + (bridge.IslandY - bridge.BankY) * ((u + halfL) / len);

        // ---- 1) deck slab (top extends 0.3 m past both abutments to sit on the soil)
        float uStart = -halfL - 0.30f;
        float uEnd = halfL + 0.30f;
        float yStart = TopY(uStart);
        float yEnd = TopY(uEnd);

        int deckSegments = Mathf.Clamp((int)MathF.Round(len / 3.4f), 6, 12);

        // Segment splits fall exactly on both abutment ends so the deck top vertices at -halfL and
        // +halfL carry BankY and IslandY verbatim (plus a 0.3 m overhang strip beyond each end).
        void DeckTop(float ua, float ub, int segIndex)
        {
            float ya = TopY(ua);
            float yb = TopY(ub);
            float h1 = Hash01(bridgeIndex, segIndex, 101);
            float h2 = Hash01(bridgeIndex, segIndex, 202);
            Color col = LinVary(StoneDeck, 0.93f + 0.10f * h1, (h2 - 0.5f) * 0.045f);
            AddQuad(st,
                f.P(ua, -halfW, ya), f.P(ub, -halfW, yb), f.P(ub, halfW, yb), f.P(ua, halfW, ya),
                Vector3.Up, col);
        }

        DeckTop(uStart, -halfL, 0);
        for (int i = 0; i < deckSegments; i++)
        {
            float ua = Mathf.Lerp(-halfL, halfL, i / (float)deckSegments);
            float ub = Mathf.Lerp(-halfL, halfL, (i + 1) / (float)deckSegments);
            DeckTop(ua, ub, i + 1);
        }
        DeckTop(halfL, uEnd, deckSegments + 1);

        Color deckBottomCol = LinVary(StoneDeckBottom, 0.96f, 0f);
        AddQuad(st,
            f.P(uStart, -halfW, yStart - DeckThickness), f.P(uEnd, -halfW, yEnd - DeckThickness),
            f.P(uEnd, halfW, yEnd - DeckThickness), f.P(uStart, halfW, yStart - DeckThickness),
            Vector3.Down, deckBottomCol);

        Color deckSideCol = LinVary(StoneDeckSide, 1f, 0f);
        AddQuad(st,
            f.P(uStart, -halfW, yStart - DeckThickness), f.P(uEnd, -halfW, yEnd - DeckThickness),
            f.P(uEnd, -halfW, yEnd), f.P(uStart, -halfW, yStart),
            -f.W, deckSideCol);
        AddQuad(st,
            f.P(uStart, halfW, yStart - DeckThickness), f.P(uEnd, halfW, yEnd - DeckThickness),
            f.P(uEnd, halfW, yEnd), f.P(uStart, halfW, yStart),
            f.W, deckSideCol);

        Color deckEndCol = LinVary(StoneDeckEnd, 1f, 0f);
        AddQuad(st,
            f.P(uStart, -halfW, yStart - DeckThickness), f.P(uStart, halfW, yStart - DeckThickness),
            f.P(uStart, halfW, yStart), f.P(uStart, -halfW, yStart),
            -f.U, deckEndCol);
        AddQuad(st,
            f.P(uEnd, -halfW, yEnd - DeckThickness), f.P(uEnd, halfW, yEnd - DeckThickness),
            f.P(uEnd, halfW, yEnd), f.P(uEnd, -halfW, yEnd),
            f.U, deckEndCol);

        // ---- 2) low stone parapets with a slightly wider coping on both sides
        const float railThickness = 0.42f;
        const float railCenterInset = 0.27f;
        const float railWallH = 0.74f;
        const float railCopingH = 0.14f;
        const float railCopingHalfW = 0.27f;
        float railCenterAbs = halfW - railCenterInset;
        int railSegments = Mathf.Clamp((int)MathF.Round(len / 4.4f), 4, 8);

        for (int side = -1; side <= 1; side += 2)
        {
            float wc = side * railCenterAbs;
            float w0 = wc - railThickness * 0.5f;
            float w1 = wc + railThickness * 0.5f;
            float cw0 = wc - railCopingHalfW;
            float cw1 = wc + railCopingHalfW;

            for (int i = 0; i < railSegments; i++)
            {
                float ua = Mathf.Lerp(-halfL, halfL, i / (float)railSegments);
                float ub = Mathf.Lerp(-halfL, halfL, (i + 1) / (float)railSegments);
                float topA = TopY(ua);
                float topB = TopY(ub);

                Color wallCol = LinVary(StoneRail,
                    0.92f + 0.13f * Hash01(bridgeIndex, i, 303 + side),
                    (Hash01(bridgeIndex, i, 404 + side) - 0.5f) * 0.05f);
                Color copingCol = LinVary(StoneCoping,
                    0.93f + 0.11f * Hash01(bridgeIndex, i, 505 + side),
                    (Hash01(bridgeIndex, i, 606 + side) - 0.5f) * 0.04f);

                AddSlopedPrism(st, f, ua, ub, w0, w1,
                    topA - 0.06f, topB - 0.06f, topA + railWallH, topB + railWallH, wallCol, wallCol);
                AddSlopedPrism(st, f, ua, ub, cw0, cw1,
                    topA + railWallH - 0.015f, topB + railWallH - 0.015f,
                    topA + railWallH + railCopingH, topB + railWallH + railCopingH, copingCol, copingCol);
            }

            // Five posts per side: taller corner posts at both abutments plus three intermediate
            // posts aligned over the pier stations and mid-span.
            float[] postU = { -halfL + 0.04f, -halfL * 0.5f, 0f, halfL * 0.5f, halfL - 0.04f };
            for (int pi = 0; pi < postU.Length; pi++)
            {
                bool corner = pi == 0 || pi == postU.Length - 1;
                float postWidth = corner ? 0.62f : 0.52f;
                float postHeight = corner ? 1.10f : 0.97f;
                AddPost(st, f, postU[pi], side * railCenterAbs, TopY(postU[pi]), postWidth, postHeight, bridgeIndex, pi, side);
            }
        }

        // ---- 3) two pier bents at the 1/4 and 3/4 stations (u = +-L/4)
        float[] pierU = { -halfL * 0.5f, halfL * 0.5f };
        for (int pi = 0; pi < pierU.Length; pi++)
        {
            float pu = pierU[pi];
            float deckBottom = TopY(pu) - DeckThickness;
            float capTop = deckBottom + 0.10f; // embedded 0.1 m into the deck slab so no gap opens on slopes
            const float capH = 0.72f;
            float capBottom = capTop - capH;
            const float capHalfU = 0.60f;
            float capHalfW = Mathf.Max(halfW - 0.85f, 1.2f);

            Color capCol = LinVary(StonePier, 0.95f + 0.08f * Hash01(bridgeIndex, pi, 909), 0f);
            AddBox(st, f, pu - capHalfU, pu + capHalfU, -capHalfW, capHalfW, capBottom, capTop, capCol, null, true);

            const float colHalfW = 0.50f; // 1.0 m across the deck
            const float colHalfU = 0.60f; // 1.2 m along the span
            float colWAbs = Mathf.Clamp(halfW - 1.75f, colHalfW + 0.15f, capHalfW - 0.25f);
            float colTop = capBottom + 0.02f;
            float wetBottom = waterLevelM - 2.2f; // reaches 2.2 m below the waterline into the river bed
            float plinthBottom = waterLevelM - 0.60f;
            float plinthTop = waterLevelM + 0.30f;

            for (int sgn = -1; sgn <= 1; sgn += 2)
            {
                float cw = sgn * colWAbs;
                float hw = Hash01(bridgeIndex, pi * 2 + sgn, 1111);

                Color wetCol = LinVary(StonePierWet, 0.90f + 0.14f * hw, -0.02f);
                AddBox(st, f, pu - colHalfU, pu + colHalfU, cw - colHalfW, cw + colHalfW,
                    wetBottom, plinthTop - 0.01f, wetCol, null, false);

                Color plinthCol = LinVary(StonePier, 0.80f + 0.10f * hw, 0.02f);
                AddBox(st, f, pu - colHalfU - 0.22f, pu + colHalfU + 0.22f,
                    cw - colHalfW - 0.22f, cw + colHalfW + 0.22f,
                    plinthBottom, plinthTop, plinthCol, null, false);

                Color tideCol = LinVary(StonePierTide, 0.93f + 0.10f * (1f - hw), 0.015f);
                float tideTop = Mathf.Min(plinthTop + 0.85f, colTop - 0.01f);
                if (tideTop > plinthTop + 0.02f)
                {
                    AddBox(st, f, pu - colHalfU, pu + colHalfU, cw - colHalfW, cw + colHalfW,
                        plinthTop - 0.01f, tideTop, tideCol, null, false);
                }

                float upperBottom = Mathf.Max(plinthTop, tideTop) - 0.01f;
                if (colTop > upperBottom + 0.02f)
                {
                    Color upperCol = LinVary(StonePier, 0.96f + 0.09f * hw, 0f);
                    AddBox(st, f, pu - colHalfU, pu + colHalfU, cw - colHalfW, cw + colHalfW,
                        upperBottom, colTop, upperCol, null, false);
                }
            }
        }

        ArrayMesh mesh = st.Commit();
        int vertices = mesh.SurfaceGetArrayLen(0);
        triangleCount = vertices / 3;
        return mesh;
    }

    private static void AddPost(
        SurfaceTool st, BridgeFrame f, float u, float wc, float deckTopY,
        float width, float totalHeight, int bridgeIndex, int postIndex, int side)
    {
        const float capH = 0.13f;
        const float pyramidH = 0.14f;
        const float embed = 0.06f;

        float half = width * 0.5f;
        float capHalf = half + 0.08f;
        float baseY = deckTopY - embed;
        float shaftTop = deckTopY + totalHeight - capH - pyramidH;
        float capTop = shaftTop + capH;

        float h1 = Hash01(bridgeIndex, postIndex * 2 + side, 707);
        float h2 = Hash01(bridgeIndex, postIndex * 2 + side, 808);
        Color shaftCol = LinVary(StonePost, 0.92f + 0.12f * h1, (h2 - 0.5f) * 0.04f);
        Color capCol = LinVary(StonePostCap, 0.94f + 0.10f * h1, (h2 - 0.5f) * 0.03f);

        AddBox(st, f, u - half, u + half, wc - half, wc + half, baseY, shaftTop, shaftCol, null, false);
        AddBox(st, f, u - capHalf, u + capHalf, wc - capHalf, wc + capHalf, shaftTop, capTop, capCol, null, true);

        // Low pyramidal finial on the cap.
        float apexY = capTop + pyramidH;
        float inset = 0.03f;
        Vector3 apex = f.P(u, wc, apexY);
        Vector3 c0 = f.P(u - capHalf + inset, wc - capHalf + inset, capTop);
        Vector3 c1 = f.P(u + capHalf - inset, wc - capHalf + inset, capTop);
        Vector3 c2 = f.P(u + capHalf - inset, wc + capHalf - inset, capTop);
        Vector3 c3 = f.P(u - capHalf + inset, wc + capHalf - inset, capTop);
        AddTri(st, c0, c1, apex, -f.W, capCol);
        AddTri(st, c1, c2, apex, f.U, capCol);
        AddTri(st, c2, c3, apex, f.W, capCol);
        AddTri(st, c3, c0, apex, -f.U, capCol);
    }

    /// <summary>Sloped prism (parapet wall or coping) whose bottom and top follow the deck grade.</summary>
    private static void AddSlopedPrism(
        SurfaceTool st, BridgeFrame f, float ua, float ub,
        float w0, float w1, float botA, float botB, float topA, float topB,
        Color sideCol, Color topCol)
    {
        if (ub <= ua || w1 <= w0) return;
        AddQuad(st, f.P(ua, w0, botA), f.P(ub, w0, botB), f.P(ub, w0, topB), f.P(ua, w0, topA), -f.W, sideCol);
        AddQuad(st, f.P(ua, w1, botA), f.P(ub, w1, botB), f.P(ub, w1, topB), f.P(ua, w1, topA), f.W, sideCol);
        AddQuad(st, f.P(ua, w0, topA), f.P(ub, w0, topB), f.P(ub, w1, topB), f.P(ua, w1, topA), Vector3.Up, topCol);
    }

    private static void AddBox(
        SurfaceTool st, BridgeFrame f,
        float u0, float u1, float w0, float w1, float y0, float y1,
        Color col, Color? topCol, bool includeBottom)
    {
        if (u1 <= u0 || w1 <= w0 || y1 <= y0) return;
        Color top = topCol ?? col;

        AddQuad(st, f.P(u0, w0, y1), f.P(u1, w0, y1), f.P(u1, w1, y1), f.P(u0, w1, y1), Vector3.Up, top);
        if (includeBottom)
            AddQuad(st, f.P(u0, w0, y0), f.P(u1, w0, y0), f.P(u1, w1, y0), f.P(u0, w1, y0), Vector3.Down, col);
        AddQuad(st, f.P(u1, w0, y0), f.P(u1, w1, y0), f.P(u1, w1, y1), f.P(u1, w0, y1), f.U, col);
        AddQuad(st, f.P(u0, w0, y0), f.P(u0, w1, y0), f.P(u0, w1, y1), f.P(u0, w0, y1), -f.U, col);
        AddQuad(st, f.P(u0, w1, y0), f.P(u1, w1, y0), f.P(u1, w1, y1), f.P(u0, w1, y1), f.W, col);
        AddQuad(st, f.P(u0, w0, y0), f.P(u1, w0, y0), f.P(u1, w0, y1), f.P(u0, w0, y1), -f.W, col);
    }

    // ------------------------------------------------------------------ ore crystal geometry

    private static ArrayMesh BuildCrystalMesh()
    {
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);

        // Unit crystal: base at y=0, apex at y=1, maximum radius 0.14; scaled per instance.
        const int sides = 6;
        const float rBase = 0.14f;
        const float rShoulder = 0.112f;
        const float shoulderY = 0.64f;
        const float apexY = 1.0f;
        Color cBase = new(0.72f, 0.72f, 0.72f);
        Color cShoulder = new(0.95f, 0.95f, 0.95f);
        Color cApex = new(1.0f, 1.0f, 1.0f);

        for (int i = 0; i < sides; i++)
        {
            float a0 = i / (float)sides * Tau;
            float a1 = (i + 1) / (float)sides * Tau;
            float am = (a0 + a1) * 0.5f;
            Vector3 b0 = new(MathF.Cos(a0) * rBase, 0f, MathF.Sin(a0) * rBase);
            Vector3 b1 = new(MathF.Cos(a1) * rBase, 0f, MathF.Sin(a1) * rBase);
            Vector3 s0 = new(MathF.Cos(a0) * rShoulder, shoulderY, MathF.Sin(a0) * rShoulder);
            Vector3 s1 = new(MathF.Cos(a1) * rShoulder, shoulderY, MathF.Sin(a1) * rShoulder);
            Vector3 apex = new(0f, apexY, 0f);
            Vector3 hint = new(MathF.Cos(am), 0.18f, MathF.Sin(am));

            float facet = 0.84f + 0.18f * Hash01(i, 3, 97);
            EmitQuad(st, b0, b1, s1, s0, hint,
                Mul(cBase, facet), Mul(cBase, facet), Mul(cShoulder, facet), Mul(cShoulder, facet));
            EmitTriColored(st, s0, s1, apex, hint,
                Mul(cShoulder, facet), Mul(cShoulder, facet), Mul(cApex, facet));
        }

        return st.Commit();
    }

    private static void AddCrystalCluster(
        List<(Transform3D Xf, Color Col)> list, ref Rng rng, Vector2 center,
        bool rich, Func<float, float, float> heightAt, int fieldIndex)
    {
        float mainH = rich ? rng.Range(1.0f, 2.0f) : rng.Range(0.7f, 1.5f);
        float mainW = rng.Range(0.92f, 1.24f);
        Vector2 mainPos = center + new Vector2(rng.Range(-0.12f, 0.12f), rng.Range(-0.12f, 0.12f));
        float mainY = heightAt(mainPos.X, mainPos.Y) - 0.06f;
        float mainYaw = rng.Range(0f, Tau);
        float mainTiltAz = rng.Range(0f, Tau);
        float mainTilt = rng.Range(0f, 9f) * DegToRad;
        Color mainCol = CrystalColor(ref rng, rich, true);
        list.Add((CrystalTransform(mainPos.X, mainY, mainPos.Y, mainH, mainW, mainYaw,
            MathF.Cos(mainTiltAz), MathF.Sin(mainTiltAz), mainTilt), mainCol));

        int sideCount = rng.RangeInt(2, 4);
        float baseAz = rng.Range(0f, Tau);
        for (int s = 0; s < sideCount; s++)
        {
            float az = baseAz + s / (float)sideCount * Tau + rng.Range(-0.35f, 0.35f);
            float off = rng.Range(0.16f, 0.34f) * (0.8f + mainH * 0.22f);
            float ox = MathF.Cos(az);
            float oz = MathF.Sin(az);
            float sx = mainPos.X + ox * off;
            float sz = mainPos.Y + oz * off;
            float sy = heightAt(sx, sz) - 0.08f;
            float sh = Mathf.Max(mainH * rng.Range(0.30f, 0.58f), 0.26f);
            float sw = rng.Range(0.95f, 1.35f);
            float syaw = rng.Range(0f, Tau);
            float lean = rng.Range(16f, 40f) * DegToRad;
            Color sc = CrystalColor(ref rng, rich, true);
            list.Add((CrystalTransform(sx, sy, sz, sh, sw, syaw, ox, oz, lean), sc));
        }
    }

    private static Transform3D CrystalTransform(
        float x, float y, float z, float height, float widthFactor,
        float yaw, float leanDirX, float leanDirZ, float leanRad)
    {
        Basis yawBasis = new(Vector3.Up, yaw);
        Basis leanBasis = Basis.Identity;
        if (MathF.Abs(leanRad) > 1e-4f)
        {
            // Axis perpendicular to the outward lean direction; positive angle leans the +Y axis outward.
            var axis = new Vector3(leanDirZ, 0f, -leanDirX);
            leanBasis = new Basis(axis, leanRad);
        }
        float sxz = height * widthFactor;
        Basis scaleBasis = Basis.Identity.Scaled(new Vector3(sxz, height, sxz));
        return new Transform3D(leanBasis * yawBasis * scaleBasis, new Vector3(x, y, z));
    }

    private static Color CrystalColor(ref Rng rng, bool rich, bool allowCyan)
    {
        float bright = rng.Range(rich ? 0.96f : 0.85f, 1.15f);
        if (rich && allowCyan && rng.NextFloat() < 0.25f)
        {
            float hue = rng.Range(0.94f, 1.06f);
            return Lin(
                Mathf.Clamp(OreCyan.R * bright * hue, 0f, 1f),
                Mathf.Clamp(OreCyan.G * bright, 0f, 1f),
                Mathf.Clamp(OreCyan.B * bright * (1.02f - (hue - 0.94f) * 0.5f), 0f, 1f));
        }

        float g = rng.Range(0.92f, 1.06f);
        float b = rng.Range(0.86f, 1.20f);
        return Lin(
            Mathf.Clamp(OreGold.R * bright, 0f, 1f),
            Mathf.Clamp(OreGold.G * bright * g, 0f, 1f),
            Mathf.Clamp(OreGold.B * bright * b, 0f, 1f));
    }

    // ------------------------------------------------------------------ tree geometry

    private static ArrayMesh BuildTreeMesh()
    {
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);

        // Trunk: tapered hexagonal prism; base sits 0.06 m below the instance origin so it roots into the ground.
        const int trunkSides = 6;
        const float trunkBaseY = -0.06f;
        const float trunkTopY = 1.35f;
        const float trunkR0 = 0.17f;
        const float trunkR1 = 0.11f;
        for (int i = 0; i < trunkSides; i++)
        {
            float a0 = i / (float)trunkSides * Tau;
            float a1 = (i + 1) / (float)trunkSides * Tau;
            Vector3 b0 = new(MathF.Cos(a0) * trunkR0, trunkBaseY, MathF.Sin(a0) * trunkR0);
            Vector3 b1 = new(MathF.Cos(a1) * trunkR0, trunkBaseY, MathF.Sin(a1) * trunkR0);
            Vector3 t0 = new(MathF.Cos(a0) * trunkR1, trunkTopY, MathF.Sin(a0) * trunkR1);
            Vector3 t1 = new(MathF.Cos(a1) * trunkR1, trunkTopY, MathF.Sin(a1) * trunkR1);
            float am = (a0 + a1) * 0.5f;
            Vector3 hint = new(MathF.Cos(am), 0.10f, MathF.Sin(am));
            Color col = LinVary(BarkColor, 0.88f + 0.18f * Hash01(i, 1, 31), (Hash01(i, 2, 47) - 0.5f) * 0.06f);
            AddQuad(st, b0, b1, t1, t0, hint, col);
        }

        // Canopy: 3 stacked 7-sided cones (low-poly conifer), darker at the bottom and lighter on top.
        const int canopySides = 7;
        float[] baseY = { 0.88f, 2.05f, 3.25f };
        float[] baseR = { 1.55f, 1.15f, 0.80f };
        float[] apexY = { 3.10f, 4.35f, 5.55f };
        for (int tier = 0; tier < 3; tier++)
        {
            float phase = tier * 0.42f;
            Vector3 apex = new(0f, apexY[tier], 0f);
            for (int i = 0; i < canopySides; i++)
            {
                float a0 = phase + i / (float)canopySides * Tau;
                float a1 = phase + (i + 1) / (float)canopySides * Tau;
                Vector3 p0 = new(MathF.Cos(a0) * baseR[tier], baseY[tier], MathF.Sin(a0) * baseR[tier]);
                Vector3 p1 = new(MathF.Cos(a1) * baseR[tier], baseY[tier], MathF.Sin(a1) * baseR[tier]);
                float am = (a0 + a1) * 0.5f;
                Vector3 hint = new(MathF.Cos(am), 0.45f, MathF.Sin(am));
                float k = 0.90f + 0.16f * Hash01(tier, i, 53);
                float warm = (Hash01(tier, i, 71) - 0.5f) * 0.08f;
                AddTri(st, p0, p1, apex, hint, LinVary(CanopyTierColors[tier], k, warm));
            }
        }

        return st.Commit();
    }

    private static Transform3D MakeInstanceTransform(float x, float y, float z, float scale, Rng rng, float maxLeanDeg)
    {
        float sxz = scale * rng.Range(0.88f, 1.12f);
        float sy = scale * rng.Range(0.92f, 1.10f);
        float yaw = rng.Range(0f, Tau);
        float leanAngle = rng.Range(0f, Tau);
        float lean = rng.Range(0f, maxLeanDeg) * DegToRad;
        Basis basis = new Basis(new Vector3(MathF.Cos(leanAngle), 0f, MathF.Sin(leanAngle)), lean)
            * new Basis(Vector3.Up, yaw)
            * Basis.Identity.Scaled(new Vector3(sxz, sy, sxz));
        return new Transform3D(basis, new Vector3(x, y - 0.04f, z));
    }

    private static Color TreeTint(Rng rng)
    {
        float bright = rng.Range(0.80f, 1.04f);
        return new Color(
            Mathf.Clamp(bright * rng.Range(0.90f, 1.06f), 0f, 1f),
            Mathf.Clamp(bright * rng.Range(0.94f, 1.05f), 0f, 1f),
            Mathf.Clamp(bright * rng.Range(0.84f, 1.04f), 0f, 1f), 1f);
    }

    private static Color RockTint(Rng rng)
    {
        float bright = rng.Range(0.74f, 1.02f);
        return new Color(
            Mathf.Clamp(bright * rng.Range(0.94f, 1.06f), 0f, 1f),
            Mathf.Clamp(bright * rng.Range(0.94f, 1.04f), 0f, 1f),
            Mathf.Clamp(bright * rng.Range(0.88f, 1.02f), 0f, 1f), 1f);
    }

    private static ArrayMesh BuildBroadleafTreeMesh()
    {
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);
        const int sides = 6;
        for (int i = 0; i < sides; i++)
        {
            float a0 = i / (float)sides * Tau;
            float a1 = (i + 1) / (float)sides * Tau;
            Vector3 b0 = new(MathF.Cos(a0) * 0.22f, -0.06f, MathF.Sin(a0) * 0.22f);
            Vector3 b1 = new(MathF.Cos(a1) * 0.22f, -0.06f, MathF.Sin(a1) * 0.22f);
            Vector3 t0 = new(MathF.Cos(a0) * 0.14f, 2.15f, MathF.Sin(a0) * 0.14f);
            Vector3 t1 = new(MathF.Cos(a1) * 0.14f, 2.15f, MathF.Sin(a1) * 0.14f);
            float am = (a0 + a1) * 0.5f;
            AddQuad(st, b0, b1, t1, t0, new Vector3(MathF.Cos(am), 0.1f, MathF.Sin(am)),
                LinVary(BarkColor, 0.9f + 0.15f * Hash01(i, 3, 71), 0f));
        }
        AddBlob(st, new Vector3(0f, 3.45f, 0f), 1.85f, 1.65f, 1.80f, 8, 1, new Color(0.29f, 0.47f, 0.22f), 211);
        AddBlob(st, new Vector3(0.82f, 2.85f, 0.36f), 1.20f, 1.05f, 1.15f, 7, 2, new Color(0.25f, 0.43f, 0.19f), 223);
        AddBlob(st, new Vector3(-0.76f, 2.98f, -0.42f), 1.22f, 1.10f, 1.12f, 7, 3, new Color(0.34f, 0.52f, 0.24f), 227);
        return st.Commit();
    }

    private static ArrayMesh BuildShrubMesh()
    {
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);
        AddBlob(st, new Vector3(0f, 0.45f, 0f), 0.72f, 0.48f, 0.68f, 7, 4, new Color(0.27f, 0.44f, 0.20f), 307);
        AddBlob(st, new Vector3(0.42f, 0.34f, -0.25f), 0.48f, 0.34f, 0.45f, 6, 5, new Color(0.33f, 0.49f, 0.22f), 311);
        return st.Commit();
    }

    private static ArrayMesh BuildBoulderMesh()
    {
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);
        AddBlob(st, new Vector3(0f, 0.28f, 0f), 0.90f, 0.48f, 0.76f, 7, 6, new Color(0.46f, 0.44f, 0.40f), 401);
        return st.Commit();
    }

    private static void AddBlob(
        SurfaceTool st, Vector3 center, float rx, float ry, float rz,
        int sides, int ring, Color baseColor, int seed)
    {
        Vector3 apex = center + new Vector3(0f, ry, 0f);
        Vector3 bottom = center - new Vector3(0f, ry * 0.65f, 0f);
        var upper = new Vector3[sides];
        var lower = new Vector3[sides];
        for (int i = 0; i < sides; i++)
        {
            float a = i / (float)sides * Tau;
            float jitter = 0.86f + 0.28f * Hash01(i, ring, seed);
            upper[i] = center + new Vector3(
                MathF.Cos(a) * rx * 0.72f * jitter, ry * 0.34f, MathF.Sin(a) * rz * 0.72f * jitter);
            lower[i] = center + new Vector3(
                MathF.Cos(a + 0.3f) * rx * jitter, -ry * 0.22f, MathF.Sin(a + 0.3f) * rz * jitter);
        }
        Color darkBase = Lin(baseColor.R * 0.72f, baseColor.G * 0.72f, baseColor.B * 0.72f);
        for (int i = 0; i < sides; i++)
        {
            int j = (i + 1) % sides;
            Color cTop = LinVary(baseColor, 0.90f + 0.16f * Hash01(i, ring, seed + 11),
                (Hash01(i, ring, seed + 17) - 0.5f) * 0.08f);
            Color cBot = LinVary(baseColor, 0.76f + 0.14f * Hash01(i, ring, seed + 23), 0f);
            Vector3 hintTop = (upper[i] + upper[j] + apex) / 3f - center;
            Vector3 hintMid = (upper[i] + upper[j] + lower[i] + lower[j]) * 0.25f - center;
            Vector3 hintBot = (lower[i] + lower[j] + bottom) / 3f - center;
            AddTri(st, upper[i], upper[j], apex, hintTop, cTop);
            AddQuad(st, lower[i], lower[j], upper[j], upper[i], hintMid, cBot);
            AddTri(st, bottom, lower[j], lower[i], hintBot, darkBase);
        }
    }

    // ------------------------------------------------------------------ mesh / MultiMesh helpers

    private static MultiMeshInstance3D BuildMultiMeshNode(
        string name, ArrayMesh mesh, Material material,
        List<(Transform3D Xf, Color Col)> items, float aabbPadding, bool castShadow)
    {
        // UseColors must be set while InstanceCount <= 0, so it precedes InstanceCount in the initializer.
        var multimesh = new MultiMesh
        {
            TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
            UseColors = true,
            Mesh = mesh,
            InstanceCount = items.Count,
        };

        Vector3 min = new(float.MaxValue, float.MaxValue, float.MaxValue);
        Vector3 max = new(float.MinValue, float.MinValue, float.MinValue);
        for (int i = 0; i < items.Count; i++)
        {
            (Transform3D xf, Color col) = items[i];
            multimesh.SetInstanceTransform(i, xf);
            multimesh.SetInstanceColor(i, col);
            Vector3 p = xf.Origin;
            min = new Vector3(MathF.Min(min.X, p.X), MathF.Min(min.Y, p.Y), MathF.Min(min.Z, p.Z));
            max = new Vector3(MathF.Max(max.X, p.X), MathF.Max(max.Y, p.Y), MathF.Max(max.Z, p.Z));
        }
        multimesh.CustomAabb = new Aabb(min, max - min).Grow(aabbPadding);

        return new MultiMeshInstance3D
        {
            Name = name,
            Multimesh = multimesh,
            MaterialOverride = material,
            CastShadow = castShadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off,
        };
    }

    /// <summary>
    /// Emits one flat-shaded triangle. <paramref name="a"/>, <paramref name="b"/>, <paramref name="c"/> are
    /// expected in counter-clockwise order seen from outside, or <paramref name="hint"/> points to the
    /// outside; the helper reorders to Godot's clockwise front-face winding and writes the outward normal.
    /// </summary>
    private static void EmitTriColored(
        SurfaceTool st, Vector3 a, Vector3 b, Vector3 c, Vector3 hint, Color ca, Color cb, Color cc)
    {
        Vector3 n = (b - a).Cross(c - a);
        if (n.Dot(hint) < 0f)
        {
            (b, c) = (c, b);
            (cb, cc) = (cc, cb);
            n = -n;
        }
        float lenSq = n.LengthSquared();
        n = lenSq > 1e-12f ? n / MathF.Sqrt(lenSq) : hint.Normalized();

        // Godot front faces are clockwise: emit the exterior CCW loop reversed.
        st.SetNormal(n);
        st.SetColor(ca);
        st.AddVertex(a);
        st.SetNormal(n);
        st.SetColor(cc);
        st.AddVertex(c);
        st.SetNormal(n);
        st.SetColor(cb);
        st.AddVertex(b);
    }

    private static void EmitQuad(
        SurfaceTool st, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 hint,
        Color ca, Color cb, Color cc, Color cd)
    {
        EmitTriColored(st, a, b, c, hint, ca, cb, cc);
        EmitTriColored(st, a, c, d, hint, ca, cc, cd);
    }

    private static void AddQuad(SurfaceTool st, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 hint, Color col)
        => EmitQuad(st, a, b, c, d, hint, col, col, col, col);

    private static void AddTri(SurfaceTool st, Vector3 a, Vector3 b, Vector3 c, Vector3 hint, Color col)
        => EmitTriColored(st, a, b, c, hint, col, col, col);

    // ------------------------------------------------------------------ color utilities

    /// <summary>sRGB (authored palette) to linear. Vertex/instance colors are linear in Godot 4.</summary>
    private static Color Lin(float r, float g, float b)
        => new(SrgbToLinear(r), SrgbToLinear(g), SrgbToLinear(b), 1f);

    private static float SrgbToLinear(float c)
        => c <= 0.04045f ? c / 12.92f : MathF.Pow((c + 0.055f) / 1.055f, 2.4f);

    /// <summary>Applies a brightness multiplier and optional warm shift (+warms R, cools B) in sRGB, then linearises.</summary>
    private static Color LinVary(Color srgbBase, float brightness, float warm)
    {
        float r = Mathf.Clamp(srgbBase.R * brightness * (1f + warm), 0f, 1f);
        float g = Mathf.Clamp(srgbBase.G * brightness, 0f, 1f);
        float b = Mathf.Clamp(srgbBase.B * brightness * (1f - warm), 0f, 1f);
        return Lin(r, g, b);
    }

    private static Color Mul(Color c, float k) => new(c.R * k, c.G * k, c.B * k, c.A);

    // ------------------------------------------------------------------ deterministic random

    /// <summary>Self-contained xorshift32 PRNG (stable across .NET versions, no System.Random).</summary>
    private struct Rng
    {
        private uint _state;

        public Rng(int seed)
        {
            uint s = unchecked((uint)seed);
            s ^= s >> 16;
            s *= 0x7FEB352Du;
            s ^= s >> 15;
            s *= 0x846CA68Bu;
            s ^= s >> 16;
            _state = s == 0 ? 0xA341316Cu : s;
        }

        public uint NextUInt()
        {
            uint x = _state;
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            _state = x;
            return x;
        }

        /// <summary>Uniform float in [0, 1).</summary>
        public float NextFloat() => (NextUInt() >> 8) * (1f / 16777216f);

        public float Range(float a, float b) => a + (b - a) * NextFloat();

        /// <summary>Uniform integer in [aInclusive, bInclusive].</summary>
        public int RangeInt(int aInclusive, int bInclusive)
            => aInclusive + (int)(NextUInt() % (uint)(bInclusive - aInclusive + 1));
    }

    private static float Hash01(int a, int b, int c = 0)
    {
        uint h = unchecked((uint)a * 0x9E3779B1u ^ (uint)b * 0x85EBCA77u ^ (uint)c * 0xC2B2AE3Du);
        h ^= h >> 15;
        h *= 0x2C1B3C6Du;
        h ^= h >> 12;
        h *= 0x297A2D39u;
        h ^= h >> 15;
        return (h >> 8) * (1f / 16777216f);
    }
}
