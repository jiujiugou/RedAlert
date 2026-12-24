using System.Text.Json.Nodes;
using RedAlert.Core;

namespace RedAlert.Core.Tests;

public sealed class M3ContentTests
{
    private static readonly string[] ExpectedBuildingIds =
    {
        "a_barracks",
        "a_construction_yard",
        "a_ore_refinery",
        "a_power_plant",
        "a_war_factory",
        "gaorep",
        "gapill",
        "gatech",
    };

    private static readonly string[] ExpectedUnitIds =
    {
        "a_grenadier",
        "a_light_tank",
        "a_medium_tank",
        "a_ore_truck",
        "a_rifleman",
        "a_rocket",
    };

    private static readonly string[] ExpectedWeaponIds =
    {
        "grenade",
        "light_cannon",
        "medium_cannon",
        "pillbox_gun",
        "rifle",
        "rocket_launcher",
    };

    [Fact]
    public void CT01_M3Rules_LoadFrozenRosterAndProvenance()
    {
        var rules = TestData.M3Rules;

        Assert.Equal(1, rules.SchemaVersion);
        Assert.Equal("custom-m3-mvp", rules.Baseline);
        Assert.Equal("custom:m3_mvp_v1", rules.Provenance);
        Assert.Equal(ExpectedBuildingIds, rules.Buildings.Keys.OrderBy(id => id, StringComparer.Ordinal));
        Assert.Equal(ExpectedUnitIds, rules.Units.Keys.OrderBy(id => id, StringComparer.Ordinal));
        Assert.Equal(ExpectedWeaponIds, rules.Weapons.Keys.OrderBy(id => id, StringComparer.Ordinal));

        foreach (var building in rules.Buildings.Values)
        {
            Assert.True(building.Cost > 0);
            Assert.True(building.BuildTicks > 0);
            Assert.True(building.Strength > 0);
            Assert.True(building.Footprint.Width > 0);
            Assert.True(building.Footprint.Height > 0);
            Assert.NotEmpty(building.Armor);
            Assert.Equal("custom:m3_mvp_v1", building.Provenance);
        }

        foreach (var unit in rules.Units.Values)
        {
            Assert.True(unit.Cost > 0);
            Assert.True(unit.BuildTicks > 0);
            Assert.True(unit.Strength > 0);
            Assert.True(unit.SpeedCellsPerTick > 0);
            Assert.NotEmpty(unit.Armor);
            Assert.NotEmpty(unit.QueueKey);
            Assert.Equal("custom:m3_mvp_v1", unit.Provenance);
        }

        foreach (var weapon in rules.Weapons.Values)
        {
            Assert.True(weapon.Damage > 0);
            Assert.True(weapon.RangeCells > 0);
            Assert.True(weapon.ReloadTicks > 0);
            Assert.NotEmpty(weapon.ArmorMultiplier);
            Assert.Equal("custom:m3_mvp_v1", weapon.Provenance);
        }
    }

    [Fact]
    public void CT02_M3Content_RoleConstraintsAndQueueProducersHold()
    {
        var rules = TestData.M3Rules;

        foreach (var building in rules.Buildings.Values)
        {
            Assert.True(building.SightCells > 0, $"{building.Id} sight_cells");
            if (building.Id == "gapill")
            {
                Assert.Equal("pillbox_gun", building.WeaponId);
            }
            else
            {
                Assert.Equal(string.Empty, building.WeaponId);
            }
        }

        Assert.True(rules.Buildings["gaorep"].OreBonusPercent > 0);
        Assert.Equal("pillbox_gun", rules.Buildings["gapill"].WeaponId);
        Assert.Equal("a_ore_truck", rules.Buildings["a_ore_refinery"].ProducesItemId);
        Assert.Equal("a_rifleman", rules.Buildings["a_barracks"].ProducesItemId);
        Assert.Equal("a_ore_truck", rules.Buildings["a_war_factory"].ProducesItemId);

        var truck = rules.Units["a_ore_truck"];
        Assert.True(truck.OreCapacity > 0);
        Assert.Equal(string.Empty, truck.WeaponId);

        Assert.Equal("grenade", rules.Units["a_grenadier"].WeaponId);
        Assert.Equal("light_cannon", rules.Units["a_light_tank"].WeaponId);
        Assert.Equal("medium_cannon", rules.Units["a_medium_tank"].WeaponId);
        Assert.Contains("gatech", rules.Units["a_medium_tank"].Prerequisites);

        foreach (var unit in rules.Units.Values)
        {
            Assert.Contains(
                rules.Buildings.Values,
                building => building.ProducesQueueKey == unit.QueueKey);
        }

        var armorTypes = rules.Buildings.Values.Select(b => b.Armor)
            .Concat(rules.Units.Values.Select(u => u.Armor))
            .Concat(new[] { "none" })
            .Distinct(StringComparer.Ordinal)
            .ToArray();

        foreach (var weapon in rules.Weapons.Values)
        {
            foreach (var armor in armorTypes)
            {
                Assert.True(
                    weapon.ArmorMultiplier.ContainsKey(armor),
                    $"{weapon.Id} missing armor multiplier {armor}");
            }
        }
    }

    [Fact]
    public void CT03_M2RulesAndM3WithoutOptionalFields_LoadWithDefaults()
    {
        var m2 = TestData.Rules;
        Assert.Equal(5, m2.Buildings.Count);
        Assert.Equal(3, m2.Units.Count);
        Assert.Equal(2, m2.Weapons.Count);
        Assert.All(m2.Buildings.Values, building =>
        {
            Assert.Equal(string.Empty, building.WeaponId);
            Assert.Equal(0, building.SightCells);
            Assert.Equal(0, building.OreBonusPercent);
            Assert.Equal("custom:m2_slice_v1", building.Provenance);
        });

        var node = JsonNode.Parse(TestData.M3RulesJson)!.AsObject();
        foreach (var building in node["buildings"]!.AsArray())
        {
            var obj = building!.AsObject();
            obj.Remove("weapon_id");
            obj.Remove("sight_cells");
            obj.Remove("ore_bonus_percent");
        }

        var parsed = RulesDatabase.Parse(node.ToJsonString(), "m3_rules_without_optional.json");
        Assert.Equal(8, parsed.Buildings.Count);
        Assert.All(parsed.Buildings.Values, building =>
        {
            Assert.Equal(string.Empty, building.WeaponId);
            Assert.Equal(0, building.SightCells);
            Assert.Equal(0, building.OreBonusPercent);
        });
    }

    [Fact]
    public void CT04_InvalidExtensionFields_ThrowWithFieldPath()
    {
        AssertRejected(
            root => root["buildings"]!.AsArray()[1]!.AsObject()["weapon_id"] = "missing_weapon",
            "$.buildings[1].weapon_id");
        AssertRejected(
            root => root["buildings"]!.AsArray()[1]!.AsObject()["sight_cells"] = -1,
            "$.buildings[1].sight_cells");
        AssertRejected(
            root => root["buildings"]!.AsArray()[1]!.AsObject()["ore_bonus_percent"] = -1,
            "$.buildings[1].ore_bonus_percent");
    }

    [Fact]
    public void CT05_InvalidPrerequisiteGraphOrQueueProducer_Throws()
    {
        AssertRejected(
            root => root["buildings"]!.AsArray()[0]!.AsObject()["prerequisites"] =
                new JsonArray("a_power_plant"),
            "$.buildings[0].prerequisites");
        AssertRejected(
            root => root["buildings"]!.AsArray()[1]!.AsObject()["prerequisites"] =
                new JsonArray("missing_building"),
            "$.buildings[1].prerequisites");
        AssertRejected(
            root => root["units"]!.AsArray()[0]!.AsObject()["queue_key"] = "air",
            "$.units[0].queue_key");
    }

    private static void AssertRejected(Action<JsonObject> mutate, string expectedPath)
    {
        var node = JsonNode.Parse(TestData.M3RulesJson)!.AsObject();
        mutate(node);
        var ex = Assert.Throws<InvalidDataException>(() =>
            RulesDatabase.Parse(node.ToJsonString(), "invalid_m3_rules.json"));
        Assert.Contains(expectedPath, ex.Message);
    }
}
