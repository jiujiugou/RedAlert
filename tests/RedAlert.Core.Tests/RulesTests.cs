using System.Text.Json.Nodes;
using RedAlert.Core;

namespace RedAlert.Core.Tests;

public sealed class RulesTests
{
    [Fact]
    public void R01_RulesFile_LoadsAllSliceDefinitionsAsStrongTypes()
    {
        var rules = TestData.Rules;

        Assert.Equal(1, rules.SchemaVersion);
        Assert.Equal(5, rules.Buildings.Count);
        Assert.Equal(3, rules.Units.Count);
        Assert.Equal(2, rules.Weapons.Count);
        Assert.Equal(2500, rules.StartingCredits);
        Assert.Equal(50, rules.LowPowerSpeedPercent);
        Assert.Equal(50, rules.CancelRefundPercent);
        Assert.Equal(2, rules.HarvestOrePerTick);
        Assert.Equal(10, rules.CreditsPerOre);

        foreach (var building in rules.Buildings.Values)
        {
            Assert.True(building.Cost >= 0);
            Assert.True(building.BuildTicks >= 0);
            Assert.True(building.Strength > 0);
            Assert.True(building.Footprint.Width > 0);
            Assert.True(building.Footprint.Height > 0);
            Assert.NotEmpty(building.Armor);
            Assert.NotNull(building.Prerequisites);
        }

        foreach (var unit in rules.Units.Values)
        {
            Assert.True(unit.Cost >= 0);
            Assert.True(unit.BuildTicks >= 0);
            Assert.True(unit.Strength > 0);
            Assert.True(unit.SpeedCellsPerTick > 0);
            Assert.True(unit.OreCapacity >= 0);
            Assert.NotEmpty(unit.Armor);
            Assert.NotEmpty(unit.QueueKey);
        }

        foreach (var weapon in rules.Weapons.Values)
        {
            Assert.True(weapon.Damage > 0);
            Assert.True(weapon.RangeCells > 0);
            Assert.True(weapon.ReloadTicks > 0);
            Assert.NotEmpty(weapon.ArmorMultiplier);
        }
    }

    [Fact]
    public void R02_EveryRecord_CarriesCustomProvenance()
    {
        var rules = TestData.Rules;
        var records = rules.Buildings.Values.Cast<object>()
            .Concat(rules.Units.Values)
            .Concat(rules.Weapons.Values);

        foreach (var record in records)
        {
            var provenance = record switch
            {
                BuildingSpec building => building.Provenance,
                UnitSpec unit => unit.Provenance,
                WeaponSpec weapon => weapon.Provenance,
                _ => throw new InvalidOperationException("Unexpected spec type."),
            };
            Assert.Equal("custom:m2_slice_v1", provenance);
            Assert.DoesNotContain("rulesmd.ini", provenance, StringComparison.OrdinalIgnoreCase);
            Assert.DoesNotContain("artmd.ini", provenance, StringComparison.OrdinalIgnoreCase);
        }

        Assert.Equal("custom-slice", rules.Baseline);
        Assert.Equal("custom:m2_slice_v1", rules.Provenance);
    }

    [Fact]
    public void R03_MissingCostField_ThrowsWithFieldPath()
    {
        var node = JsonNode.Parse(TestData.RulesJson)!.AsObject();
        node["buildings"]!.AsArray()[0]!.AsObject().Remove("cost");

        var exception = Assert.Throws<InvalidDataException>(() =>
            RulesDatabase.Parse(node.ToJsonString(), "rules.json"));

        Assert.Contains("$.buildings[0].cost", exception.Message);
    }

    [Fact]
    public void R04_InvalidPrerequisiteOrWeaponReference_Throws()
    {
        var badPrerequisite = JsonNode.Parse(TestData.RulesJson)!.AsObject();
        badPrerequisite["buildings"]!.AsArray()[1]!.AsObject()["prerequisites"] =
            new JsonArray("missing_building");
        var prerequisiteError = Assert.Throws<InvalidDataException>(() =>
            RulesDatabase.Parse(badPrerequisite.ToJsonString(), "rules.json"));
        Assert.Contains("$.buildings[1].prerequisites", prerequisiteError.Message);

        var badWeapon = JsonNode.Parse(TestData.RulesJson)!.AsObject();
        badWeapon["units"]!.AsArray()[0]!.AsObject()["weapon_id"] = "missing_weapon";
        var weaponError = Assert.Throws<InvalidDataException>(() =>
            RulesDatabase.Parse(badWeapon.ToJsonString(), "rules.json"));
        Assert.Contains("$.units[0].weapon_id", weaponError.Message);
    }

    [Fact]
    public void R05_DuplicateIdOrNonPositiveStrength_Throws()
    {
        var duplicate = JsonNode.Parse(TestData.RulesJson)!.AsObject();
        var buildings = duplicate["buildings"]!.AsArray();
        buildings[1]!.AsObject()["id"] = buildings[0]!.AsObject()["id"]!.GetValue<string>();
        var duplicateError = Assert.Throws<InvalidDataException>(() =>
            RulesDatabase.Parse(duplicate.ToJsonString(), "rules.json"));
        Assert.Contains("$.buildings[1].id", duplicateError.Message);

        var badStrength = JsonNode.Parse(TestData.RulesJson)!.AsObject();
        badStrength["buildings"]!.AsArray()[0]!.AsObject()["strength"] = 0;
        var strengthError = Assert.Throws<InvalidDataException>(() =>
            RulesDatabase.Parse(badStrength.ToJsonString(), "rules.json"));
        Assert.Contains("$.buildings[0].strength", strengthError.Message);
    }
}
