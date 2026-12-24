using System.Globalization;
using System.Text.Json;

namespace RedAlert.Core;

public sealed class SkirmishAiProfile
{
    private SkirmishAiProfile(
        int schemaVersion,
        string id,
        string displayName,
        string provenance,
        int decisionIntervalTicks,
        int firstAttackUnits,
        int attackWaveSize,
        int maxCombatUnits,
        int desiredHarvesters,
        string harvesterUnitId,
        string powerBuildingId,
        string[] buildOrder,
        string[] trainOrder)
    {
        SchemaVersion = schemaVersion;
        Id = id;
        DisplayName = displayName;
        Provenance = provenance;
        DecisionIntervalTicks = decisionIntervalTicks;
        FirstAttackUnits = firstAttackUnits;
        AttackWaveSize = attackWaveSize;
        MaxCombatUnits = maxCombatUnits;
        DesiredHarvesters = desiredHarvesters;
        HarvesterUnitId = harvesterUnitId;
        PowerBuildingId = powerBuildingId;
        BuildOrder = buildOrder;
        TrainOrder = trainOrder;
    }

    public int SchemaVersion { get; }
    public string Id { get; }
    public string DisplayName { get; }
    public string Provenance { get; }
    public int DecisionIntervalTicks { get; }
    public int FirstAttackUnits { get; }
    public int AttackWaveSize { get; }
    public int MaxCombatUnits { get; }
    public int DesiredHarvesters { get; }
    public string HarvesterUnitId { get; }
    public string PowerBuildingId { get; }
    public string[] BuildOrder { get; }
    public string[] TrainOrder { get; }

    public static SkirmishAiProfile Load(string jsonPath, RulesDatabase rules)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(jsonPath);
        ArgumentNullException.ThrowIfNull(rules);
        if (!File.Exists(jsonPath))
        {
            throw new FileNotFoundException($"AI profile not found: {jsonPath}", jsonPath);
        }

        return Parse(File.ReadAllText(jsonPath), rules, jsonPath);
    }

    public static SkirmishAiProfile Parse(
        string json,
        RulesDatabase rules,
        string sourceName = "skirmish_normal.json")
    {
        ArgumentNullException.ThrowIfNull(json);
        ArgumentNullException.ThrowIfNull(rules);
        if (string.IsNullOrWhiteSpace(sourceName)) sourceName = "skirmish_normal.json";

        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(json);
        }
        catch (JsonException ex)
        {
            throw new InvalidDataException($"{sourceName}: invalid JSON: {ex.Message}", ex);
        }

        using (document)
        {
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
            {
                throw Fail(sourceName, "$", "root must be an object");
            }

            var schemaVersion = RequireInt(root, "schema_version", sourceName);
            if (schemaVersion != 1)
            {
                throw Fail(
                    sourceName,
                    "$.schema_version",
                    $"unsupported schema_version {schemaVersion}; expected 1");
            }

            var id = RequireNonEmptyString(root, "id", sourceName);
            var displayName = RequireNonEmptyString(root, "display_name", sourceName);
            var provenance = RequireNonEmptyString(root, "provenance", sourceName);
            var decisionInterval = RequireInt(root, "decision_interval_ticks", sourceName);
            if (decisionInterval <= 0)
            {
                throw Fail(sourceName, "$.decision_interval_ticks", "must be > 0");
            }

            var firstAttack = RequireInt(root, "first_attack_units", sourceName);
            if (firstAttack < 1)
            {
                throw Fail(sourceName, "$.first_attack_units", "must be >= 1");
            }

            var maxCombat = RequireInt(root, "max_combat_units", sourceName);
            if (maxCombat < firstAttack)
            {
                throw Fail(
                    sourceName,
                    "$.max_combat_units",
                    $"must be >= first_attack_units ({firstAttack})");
            }

            var attackWave = RequireInt(root, "attack_wave_size", sourceName);
            if (attackWave < 1 || attackWave > maxCombat)
            {
                throw Fail(
                    sourceName,
                    "$.attack_wave_size",
                    $"must be in 1..max_combat_units ({maxCombat})");
            }

            var desiredHarvesters = RequireInt(root, "desired_harvesters", sourceName);
            if (desiredHarvesters < 1)
            {
                throw Fail(sourceName, "$.desired_harvesters", "must be >= 1");
            }

            var harvesterUnitId = RequireNonEmptyString(root, "harvester_unit_id", sourceName);
            if (!rules.Units.TryGetValue(harvesterUnitId, out var harvesterSpec))
            {
                throw Fail(
                    sourceName,
                    "$.harvester_unit_id",
                    $"unknown unit id '{harvesterUnitId}'");
            }

            if (harvesterSpec.OreCapacity <= 0 || harvesterSpec.WeaponId.Length != 0)
            {
                throw Fail(
                    sourceName,
                    "$.harvester_unit_id",
                    $"unit '{harvesterUnitId}' must have ore_capacity > 0 and no weapon");
            }

            var powerBuildingId = RequireNonEmptyString(root, "power_building_id", sourceName);
            if (!rules.Buildings.TryGetValue(powerBuildingId, out var powerSpec))
            {
                throw Fail(
                    sourceName,
                    "$.power_building_id",
                    $"unknown building id '{powerBuildingId}'");
            }

            if (powerSpec.Cost <= 0 || powerSpec.PowerProduced <= 0)
            {
                throw Fail(
                    sourceName,
                    "$.power_building_id",
                    $"building '{powerBuildingId}' must have cost > 0 and power_produced > 0");
            }

            var buildOrder = RequireStringArray(root, "build_order", sourceName);
            for (var i = 0; i < buildOrder.Length; i++)
            {
                var buildingId = buildOrder[i];
                if (!rules.Buildings.TryGetValue(buildingId, out var spec))
                {
                    throw Fail(
                        sourceName,
                        $"$.build_order[{i}]",
                        $"unknown building id '{buildingId}'");
                }

                if (spec.Cost <= 0 || buildingId == "a_construction_yard")
                {
                    throw Fail(
                        sourceName,
                        $"$.build_order[{i}]",
                        $"building '{buildingId}' cannot be built from the build order");
                }
            }

            var trainOrder = RequireStringArray(root, "train_order", sourceName);
            for (var i = 0; i < trainOrder.Length; i++)
            {
                var unitId = trainOrder[i];
                if (!rules.Units.TryGetValue(unitId, out var spec))
                {
                    throw Fail(
                        sourceName,
                        $"$.train_order[{i}]",
                        $"unknown unit id '{unitId}'");
                }

                if (spec.Cost <= 0 || spec.WeaponId.Length == 0)
                {
                    throw Fail(
                        sourceName,
                        $"$.train_order[{i}]",
                        $"unit '{unitId}' must have cost > 0 and a weapon");
                }
            }

            return new SkirmishAiProfile(
                schemaVersion,
                id,
                displayName,
                provenance,
                decisionInterval,
                firstAttack,
                attackWave,
                maxCombat,
                desiredHarvesters,
                harvesterUnitId,
                powerBuildingId,
                buildOrder,
                trainOrder);
        }
    }

    private static string[] RequireStringArray(JsonElement root, string name, string source)
    {
        if (!root.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"$.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Array)
        {
            throw Fail(source, $"$.{name}", "must be an array");
        }

        var result = new string[value.GetArrayLength()];
        var index = 0;
        foreach (var item in value.EnumerateArray())
        {
            var path = $"$.{name}[{index}]";
            if (item.ValueKind != JsonValueKind.String)
            {
                throw Fail(source, path, "must be a string");
            }

            var text = item.GetString() ?? string.Empty;
            if (text.Length == 0) throw Fail(source, path, "must not be empty");
            result[index++] = text;
        }

        return result;
    }

    private static string RequireNonEmptyString(JsonElement root, string name, string source)
    {
        if (!root.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"$.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.String)
        {
            throw Fail(source, $"$.{name}", "must be a string");
        }

        var text = value.GetString() ?? string.Empty;
        if (text.Length == 0) throw Fail(source, $"$.{name}", "must not be empty");
        return text;
    }

    private static int RequireInt(JsonElement root, string name, string source)
    {
        if (!root.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"$.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt32(out var result))
        {
            throw Fail(source, $"$.{name}", "must be an integer");
        }

        return result;
    }

    private static InvalidDataException Fail(string source, string path, string message)
    {
        return new InvalidDataException(
            string.Create(CultureInfo.InvariantCulture, $"{source}: {path}: {message}"));
    }
}
