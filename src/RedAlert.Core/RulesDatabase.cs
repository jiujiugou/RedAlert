using System.Globalization;
using System.Text.Json;
using RedAlert.Protocol;

namespace RedAlert.Core;

public sealed record UnitSpec(
    string Id,
    string DisplayName,
    int Cost,
    int BuildTicks,
    int Strength,
    int SpeedCellsPerTick,
    string Armor,
    string WeaponId,
    string[] Prerequisites,
    int SightCells,
    int OreCapacity,
    string QueueKey,
    string Provenance);

public sealed record BuildingSpec(
    string Id,
    string DisplayName,
    int Cost,
    int BuildTicks,
    int Strength,
    Footprint Footprint,
    int PowerProduced,
    int PowerConsumed,
    string[] Prerequisites,
    string ProducesItemId,
    string ProducesQueueKey,
    string Armor,
    string Provenance,
    string WeaponId = "",
    int SightCells = 0,
    int OreBonusPercent = 0);

public sealed record WeaponSpec(
    string Id,
    int Damage,
    int RangeCells,
    int ReloadTicks,
    IReadOnlyDictionary<string, float> ArmorMultiplier,
    string Provenance);

public sealed class RulesDatabase
{
    private RulesDatabase(
        int schemaVersion,
        string baseline,
        string provenance,
        float cellSizeM,
        int tickHz,
        int startingCredits,
        int lowPowerSpeedPercent,
        int cancelRefundPercent,
        int harvestOrePerTick,
        int creditsPerOre,
        IReadOnlyDictionary<string, BuildingSpec> buildings,
        IReadOnlyDictionary<string, UnitSpec> units,
        IReadOnlyDictionary<string, WeaponSpec> weapons)
    {
        SchemaVersion = schemaVersion;
        Baseline = baseline;
        Provenance = provenance;
        CellSizeM = cellSizeM;
        TickHz = tickHz;
        StartingCredits = startingCredits;
        LowPowerSpeedPercent = lowPowerSpeedPercent;
        CancelRefundPercent = cancelRefundPercent;
        HarvestOrePerTick = harvestOrePerTick;
        CreditsPerOre = creditsPerOre;
        Buildings = buildings;
        Units = units;
        Weapons = weapons;
    }

    public int SchemaVersion { get; }
    public string Baseline { get; }
    public string Provenance { get; }
    public float CellSizeM { get; }
    public int TickHz { get; }
    public int StartingCredits { get; }
    public int LowPowerSpeedPercent { get; }
    public int CancelRefundPercent { get; }
    public int HarvestOrePerTick { get; }
    public int CreditsPerOre { get; }
    public IReadOnlyDictionary<string, BuildingSpec> Buildings { get; }
    public IReadOnlyDictionary<string, UnitSpec> Units { get; }
    public IReadOnlyDictionary<string, WeaponSpec> Weapons { get; }

    public static RulesDatabase Load(string jsonPath)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(jsonPath);
        if (!File.Exists(jsonPath))
        {
            throw new FileNotFoundException($"Rules file not found: {jsonPath}", jsonPath);
        }

        return Parse(File.ReadAllText(jsonPath), jsonPath);
    }

    public static RulesDatabase Parse(string json, string sourceName = "rules.json")
    {
        ArgumentNullException.ThrowIfNull(json);
        if (string.IsNullOrWhiteSpace(sourceName)) sourceName = "rules.json";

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

            var schemaVersion = RequireInt(root, "schema_version", sourceName, "$");
            if (schemaVersion != 1)
            {
                throw Fail(sourceName, "$.schema_version", $"unsupported schema_version {schemaVersion}; expected 1");
            }

            var baseline = RequireString(root, "baseline", sourceName, "$");
            if (baseline.Length == 0) throw Fail(sourceName, "$.baseline", "must not be empty");

            var provenance = RequireString(root, "provenance", sourceName, "$");
            if (provenance.Length == 0) throw Fail(sourceName, "$.provenance", "must not be empty");

            var cellSizeM = RequireFloat(root, "cell_size_m", sourceName, "$");
            if (!(cellSizeM > 0f) || float.IsNaN(cellSizeM) || float.IsInfinity(cellSizeM))
            {
                throw Fail(sourceName, "$.cell_size_m", "must be a finite positive number");
            }

            var tickHz = RequireInt(root, "tick_hz", sourceName, "$");
            if (tickHz <= 0) throw Fail(sourceName, "$.tick_hz", "must be > 0");

            var startingCredits = RequireInt(root, "starting_credits", sourceName, "$");
            if (startingCredits < 0) throw Fail(sourceName, "$.starting_credits", "must be >= 0");

            var lowPowerSpeedPercent = RequireInt(root, "low_power_speed_percent", sourceName, "$");
            if (lowPowerSpeedPercent is < 1 or > 100)
            {
                throw Fail(sourceName, "$.low_power_speed_percent", "must be in 1..100");
            }

            var cancelRefundPercent = RequireInt(root, "cancel_refund_percent", sourceName, "$");
            if (cancelRefundPercent is < 0 or > 100)
            {
                throw Fail(sourceName, "$.cancel_refund_percent", "must be in 0..100");
            }

            var harvestOrePerTick = RequireInt(root, "harvest_ore_per_tick", sourceName, "$");
            if (harvestOrePerTick <= 0) throw Fail(sourceName, "$.harvest_ore_per_tick", "must be > 0");

            var creditsPerOre = RequireInt(root, "credits_per_ore", sourceName, "$");
            if (creditsPerOre <= 0) throw Fail(sourceName, "$.credits_per_ore", "must be > 0");

            var buildingsArray = RequireArray(root, "buildings", sourceName, "$");
            var unitsArray = RequireArray(root, "units", sourceName, "$");
            var weaponsArray = RequireArray(root, "weapons", sourceName, "$");

            var buildings = ParseBuildings(buildingsArray, sourceName);
            var units = ParseUnits(unitsArray, sourceName);
            var weapons = ParseWeapons(weaponsArray, sourceName);

            ValidateCrossReferences(sourceName, buildings, units, weapons);

            return new RulesDatabase(
                schemaVersion,
                baseline,
                provenance,
                cellSizeM,
                tickHz,
                startingCredits,
                lowPowerSpeedPercent,
                cancelRefundPercent,
                harvestOrePerTick,
                creditsPerOre,
                buildings.ToDictionary(b => b.Id, StringComparer.Ordinal),
                units.ToDictionary(u => u.Id, StringComparer.Ordinal),
                weapons.ToDictionary(w => w.Id, StringComparer.Ordinal));
        }
    }

    private static List<BuildingSpec> ParseBuildings(JsonElement array, string source)
    {
        var result = new List<BuildingSpec>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.buildings[{index}]";
            if (item.ValueKind != JsonValueKind.Object) throw Fail(source, path, "must be an object");

            var id = RequireNonEmptyString(item, "id", source, path);
            var displayName = RequireNonEmptyString(item, "display_name", source, path);
            var cost = RequireNonNegativeInt(item, "cost", source, path);
            var buildTicks = RequireNonNegativeInt(item, "build_ticks", source, path);
            var strength = RequirePositiveInt(item, "strength", source, path);

            var footprintPath = $"{path}.footprint";
            var footprintObject = RequireObject(item, "footprint", source, path);
            var width = RequirePositiveInt(footprintObject, "width", source, footprintPath);
            var depth = RequirePositiveInt(footprintObject, "depth", source, footprintPath);

            var powerProduced = RequireNonNegativeInt(item, "power_produced", source, path);
            var powerConsumed = RequireNonNegativeInt(item, "power_consumed", source, path);
            var prerequisites = RequireStringArray(item, "prerequisites", source, path);
            var producesItemId = RequireString(item, "produces_item_id", source, path);
            var producesQueueKey = RequireString(item, "produces_queue_key", source, path);
            if (producesItemId.Length > 0 && producesQueueKey.Length == 0)
            {
                throw Fail(source, $"{path}.produces_queue_key", "must not be empty when produces_item_id is set");
            }

            var armor = RequireNonEmptyString(item, "armor", source, path);
            var provenance = RequireNonEmptyString(item, "provenance", source, path);
            var weaponId = OptionalString(item, "weapon_id", source, path);
            var sightCells = OptionalNonNegativeInt(item, "sight_cells", source, path);
            var oreBonusPercent = OptionalNonNegativeInt(item, "ore_bonus_percent", source, path);

            result.Add(new BuildingSpec(
                id,
                displayName,
                cost,
                buildTicks,
                strength,
                new Footprint(width, depth),
                powerProduced,
                powerConsumed,
                prerequisites,
                producesItemId,
                producesQueueKey,
                armor,
                provenance,
                weaponId,
                sightCells,
                oreBonusPercent));
            index++;
        }

        return result;
    }

    private static List<UnitSpec> ParseUnits(JsonElement array, string source)
    {
        var result = new List<UnitSpec>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.units[{index}]";
            if (item.ValueKind != JsonValueKind.Object) throw Fail(source, path, "must be an object");

            var id = RequireNonEmptyString(item, "id", source, path);
            var displayName = RequireNonEmptyString(item, "display_name", source, path);
            var cost = RequireNonNegativeInt(item, "cost", source, path);
            var buildTicks = RequireNonNegativeInt(item, "build_ticks", source, path);
            var strength = RequirePositiveInt(item, "strength", source, path);
            var speed = RequirePositiveInt(item, "speed_cells_per_tick", source, path);
            var armor = RequireNonEmptyString(item, "armor", source, path);
            var weaponId = RequireString(item, "weapon_id", source, path);
            var prerequisites = RequireStringArray(item, "prerequisites", source, path);
            var sight = RequireNonNegativeInt(item, "sight_cells", source, path);
            var oreCapacity = RequireNonNegativeInt(item, "ore_capacity", source, path);
            var queueKey = RequireNonEmptyString(item, "queue_key", source, path);
            var provenance = RequireNonEmptyString(item, "provenance", source, path);

            result.Add(new UnitSpec(
                id,
                displayName,
                cost,
                buildTicks,
                strength,
                speed,
                armor,
                weaponId,
                prerequisites,
                sight,
                oreCapacity,
                queueKey,
                provenance));
            index++;
        }

        return result;
    }

    private static List<WeaponSpec> ParseWeapons(JsonElement array, string source)
    {
        var result = new List<WeaponSpec>(array.GetArrayLength());
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            var path = $"$.weapons[{index}]";
            if (item.ValueKind != JsonValueKind.Object) throw Fail(source, path, "must be an object");

            var id = RequireNonEmptyString(item, "id", source, path);
            var damage = RequirePositiveInt(item, "damage", source, path);
            var range = RequirePositiveInt(item, "range_cells", source, path);
            var reload = RequirePositiveInt(item, "reload_ticks", source, path);
            var provenance = RequireNonEmptyString(item, "provenance", source, path);

            var multipliersPath = $"{path}.armor_multiplier";
            var multipliersObject = RequireObject(item, "armor_multiplier", source, path);
            var multipliers = new Dictionary<string, float>(StringComparer.Ordinal);
            foreach (var property in multipliersObject.EnumerateObject())
            {
                var value = RequireFiniteNonNegativeFloat(multipliersObject, property.Name, source, multipliersPath);
                if (!multipliers.TryAdd(property.Name, value))
                {
                    throw Fail(source, $"{multipliersPath}.{property.Name}", "duplicate armor multiplier");
                }
            }

            if (multipliers.Count == 0)
            {
                throw Fail(source, multipliersPath, "must contain at least one armor multiplier");
            }

            result.Add(new WeaponSpec(id, damage, range, reload, multipliers, provenance));
            index++;
        }

        return result;
    }

    private static void ValidateCrossReferences(
        string source,
        List<BuildingSpec> buildings,
        List<UnitSpec> units,
        List<WeaponSpec> weapons)
    {
        var allIds = new HashSet<string>(StringComparer.Ordinal);

        for (var i = 0; i < buildings.Count; i++)
        {
            var building = buildings[i];
            if (!allIds.Add(building.Id))
            {
                throw Fail(source, $"$.buildings[{i}].id", $"duplicate id '{building.Id}'");
            }
        }

        for (var i = 0; i < units.Count; i++)
        {
            var unit = units[i];
            if (!allIds.Add(unit.Id))
            {
                throw Fail(source, $"$.units[{i}].id", $"duplicate id '{unit.Id}'");
            }
        }

        for (var i = 0; i < weapons.Count; i++)
        {
            var weapon = weapons[i];
            if (!allIds.Add(weapon.Id))
            {
                throw Fail(source, $"$.weapons[{i}].id", $"duplicate id '{weapon.Id}'");
            }
        }

        var buildingIds = buildings.Select(b => b.Id).ToHashSet(StringComparer.Ordinal);
        var unitIds = units.Select(u => u.Id).ToHashSet(StringComparer.Ordinal);
        var weaponById = weapons.ToDictionary(w => w.Id, StringComparer.Ordinal);

        for (var i = 0; i < buildings.Count; i++)
        {
            var building = buildings[i];
            foreach (var prerequisite in building.Prerequisites)
            {
                if (!buildingIds.Contains(prerequisite))
                {
                    throw Fail(source, $"$.buildings[{i}].prerequisites", $"unknown building id '{prerequisite}'");
                }
            }

            if (building.ProducesItemId.Length > 0 && !unitIds.Contains(building.ProducesItemId))
            {
                throw Fail(
                    source,
                    $"$.buildings[{i}].produces_item_id",
                    $"unknown unit id '{building.ProducesItemId}'");
            }

            if (!weaponById.ContainsKey(building.WeaponId) && building.WeaponId.Length > 0)
            {
                throw Fail(
                    source,
                    $"$.buildings[{i}].weapon_id",
                    $"unknown weapon id '{building.WeaponId}'");
            }

            foreach (var weapon in weapons)
            {
                if (!IsArmorCovered(weapon, building.Armor))
                {
                    throw Fail(
                        source,
                        $"$.weapons[{IndexOrId(weapons, weapon)}].armor_multiplier",
                        $"missing armor multiplier for '{building.Armor}'");
                }
            }
        }

        ValidatePrerequisiteGraph(source, buildings);

        for (var i = 0; i < units.Count; i++)
        {
            var unit = units[i];
            foreach (var prerequisite in unit.Prerequisites)
            {
                if (!buildingIds.Contains(prerequisite))
                {
                    throw Fail(source, $"$.units[{i}].prerequisites", $"unknown building id '{prerequisite}'");
                }
            }

            if (unit.WeaponId.Length > 0 && !weaponById.ContainsKey(unit.WeaponId))
            {
                throw Fail(source, $"$.units[{i}].weapon_id", $"unknown weapon id '{unit.WeaponId}'");
            }

            var hasProducer = false;
            foreach (var building in buildings)
            {
                if (building.ProducesQueueKey == unit.QueueKey)
                {
                    hasProducer = true;
                    break;
                }
            }

            if (!hasProducer)
            {
                throw Fail(
                    source,
                    $"$.units[{i}].queue_key",
                    $"no building produces queue_key '{unit.QueueKey}'");
            }

            foreach (var weapon in weapons)
            {
                if (!IsArmorCovered(weapon, unit.Armor))
                {
                    throw Fail(
                        source,
                        $"$.weapons[{IndexOrId(weapons, weapon)}].armor_multiplier",
                        $"missing armor multiplier for '{unit.Armor}'");
                }
            }
        }
    }

    private static void ValidatePrerequisiteGraph(string source, List<BuildingSpec> buildings)
    {
        var byId = new Dictionary<string, BuildingSpec>(StringComparer.Ordinal);
        for (var i = 0; i < buildings.Count; i++)
        {
            byId[buildings[i].Id] = buildings[i];
        }

        var state = new Dictionary<string, int>(StringComparer.Ordinal);
        for (var i = 0; i < buildings.Count; i++)
        {
            VisitPrerequisites(i, buildings, byId, state, source);
        }
    }

    private static void VisitPrerequisites(
        int index,
        List<BuildingSpec> buildings,
        Dictionary<string, BuildingSpec> byId,
        Dictionary<string, int> state,
        string source)
    {
        var building = buildings[index];
        if (state.TryGetValue(building.Id, out var current))
        {
            if (current == 1)
            {
                throw Fail(
                    source,
                    $"$.buildings[{index}].prerequisites",
                    $"prerequisite cycle involving '{building.Id}'");
            }

            return;
        }

        state[building.Id] = 1;
        foreach (var prerequisite in building.Prerequisites)
        {
            if (!byId.TryGetValue(prerequisite, out var dependency))
            {
                throw Fail(
                    source,
                    $"$.buildings[{index}].prerequisites",
                    $"unknown building id '{prerequisite}'");
            }

            VisitPrerequisites(buildings.IndexOf(dependency), buildings, byId, state, source);
        }

        state[building.Id] = 2;
    }

    private static bool IsArmorCovered(WeaponSpec weapon, string armor)
    {
        return weapon.ArmorMultiplier.ContainsKey(armor);
    }

    private static int IndexOrId(List<WeaponSpec> weapons, WeaponSpec weapon)
    {
        for (var i = 0; i < weapons.Count; i++)
        {
            if (ReferenceEquals(weapons[i], weapon) || weapons[i].Id == weapon.Id) return i;
        }

        return -1;
    }

    private static JsonElement RequireObject(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Object)
        {
            throw Fail(source, $"{path}.{name}", "must be an object");
        }

        return value;
    }

    private static JsonElement RequireArray(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Array)
        {
            throw Fail(source, $"{path}.{name}", "must be an array");
        }

        return value;
    }

    private static string OptionalString(
        JsonElement parent,
        string name,
        string source,
        string path)
    {
        if (!parent.TryGetProperty(name, out var value)) return string.Empty;
        if (value.ValueKind != JsonValueKind.String)
        {
            throw Fail(source, $"{path}.{name}", "must be a string");
        }

        return value.GetString() ?? string.Empty;
    }

    private static int OptionalNonNegativeInt(
        JsonElement parent,
        string name,
        string source,
        string path)
    {
        if (!parent.TryGetProperty(name, out var value)) return 0;
        if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt32(out var result))
        {
            throw Fail(source, $"{path}.{name}", "must be an integer");
        }

        if (result < 0) throw Fail(source, $"{path}.{name}", "must be >= 0");
        return result;
    }

    private static string RequireString(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.String)
        {
            throw Fail(source, $"{path}.{name}", "must be a string");
        }

        return value.GetString() ?? string.Empty;
    }

    private static string RequireNonEmptyString(JsonElement parent, string name, string source, string path)
    {
        var value = RequireString(parent, name, source, path);
        if (value.Length == 0) throw Fail(source, $"{path}.{name}", "must not be empty");
        return value;
    }

    private static string[] RequireStringArray(JsonElement parent, string name, string source, string path)
    {
        var array = RequireArray(parent, name, source, path);
        var result = new string[array.GetArrayLength()];
        var index = 0;
        foreach (var item in array.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.String)
            {
                throw Fail(source, $"{path}.{name}[{index}]", "must be a string");
            }

            var value = item.GetString() ?? string.Empty;
            if (value.Length == 0) throw Fail(source, $"{path}.{name}[{index}]", "must not be empty");
            result[index++] = value;
        }

        return result;
    }

    private static int RequireInt(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Number || !value.TryGetInt32(out var result))
        {
            throw Fail(source, $"{path}.{name}", "must be an integer");
        }

        return result;
    }

    private static int RequireNonNegativeInt(JsonElement parent, string name, string source, string path)
    {
        var value = RequireInt(parent, name, source, path);
        if (value < 0) throw Fail(source, $"{path}.{name}", "must be >= 0");
        return value;
    }

    private static int RequirePositiveInt(JsonElement parent, string name, string source, string path)
    {
        var value = RequireInt(parent, name, source, path);
        if (value <= 0) throw Fail(source, $"{path}.{name}", "must be > 0");
        return value;
    }

    private static float RequireFloat(JsonElement parent, string name, string source, string path)
    {
        if (!parent.TryGetProperty(name, out var value) || value.ValueKind == JsonValueKind.Null)
        {
            throw Fail(source, $"{path}.{name}", "missing required field");
        }

        if (value.ValueKind != JsonValueKind.Number || !value.TryGetSingle(out var result))
        {
            throw Fail(source, $"{path}.{name}", "must be a number");
        }

        if (float.IsNaN(result) || float.IsInfinity(result))
        {
            throw Fail(source, $"{path}.{name}", "must be finite");
        }

        return result;
    }

    private static float RequireFiniteNonNegativeFloat(
        JsonElement parent,
        string name,
        string source,
        string path)
    {
        var value = RequireFloat(parent, name, source, path);
        if (value < 0f) throw Fail(source, $"{path}.{name}", "must be >= 0");
        return value;
    }

    private static InvalidDataException Fail(string source, string path, string message)
    {
        return new InvalidDataException(
            string.Create(CultureInfo.InvariantCulture, $"{source}: {path}: {message}"));
    }
}
