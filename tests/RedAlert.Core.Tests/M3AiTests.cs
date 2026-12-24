using System.Text.Json.Nodes;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class M3AiTests
{
    [Fact]
    public void AI01_AiProfile_LoadsNormalAndRejectsInvalidVariants()
    {
        var profile = TestData.M3AiProfile;

        Assert.Equal(1, profile.SchemaVersion);
        Assert.Equal("normal", profile.Id);
        Assert.Equal("Normal", profile.DisplayName);
        Assert.Equal("custom:m3_mvp_v1", profile.Provenance);
        Assert.Equal(10, profile.DecisionIntervalTicks);
        Assert.Equal(4, profile.FirstAttackUnits);
        Assert.Equal(3, profile.AttackWaveSize);
        Assert.Equal(24, profile.MaxCombatUnits);
        Assert.Equal(2, profile.DesiredHarvesters);
        Assert.Equal("a_ore_truck", profile.HarvesterUnitId);
        Assert.Equal("a_power_plant", profile.PowerBuildingId);
        Assert.Equal(
            new[]
            {
                "a_power_plant", "a_ore_refinery", "a_barracks", "a_power_plant",
                "a_war_factory", "gapill", "gaorep", "gatech",
            },
            profile.BuildOrder);
        Assert.Equal(
            new[]
            {
                "a_rifleman", "a_grenadier", "a_rocket", "a_light_tank", "a_medium_tank",
            },
            profile.TrainOrder);

        AssertAiRejected(root => root["decision_interval_ticks"] = 0, "$.decision_interval_ticks");
        AssertAiRejected(root => root["first_attack_units"] = 0, "$.first_attack_units");
        AssertAiRejected(root => root["max_combat_units"] = 3, "$.max_combat_units");
        AssertAiRejected(root => root["attack_wave_size"] = 0, "$.attack_wave_size");
        AssertAiRejected(root => root["attack_wave_size"] = 25, "$.attack_wave_size");
        AssertAiRejected(root => root["desired_harvesters"] = 0, "$.desired_harvesters");
        AssertAiRejected(root =>
            root["build_order"]!.AsArray()[0] = "missing_building", "$.build_order[0]");
        AssertAiRejected(root =>
            root["train_order"]!.AsArray()[0] = "missing_unit", "$.train_order[0]");
        AssertAiRejected(root => root["harvester_unit_id"] = "a_rifleman", "$.harvester_unit_id");
        AssertAiRejected(root => root["power_building_id"] = "gapill", "$.power_building_id");
        AssertAiRejected(root =>
            root["build_order"]!.AsArray()[0] = "a_construction_yard", "$.build_order[0]");
        AssertAiRejected(root =>
            root["train_order"]!.AsArray()[0] = "a_ore_truck", "$.train_order[0]");
    }

    [Fact]
    public void AI02_Decide_IsPureDeterministicAndOwnerScoped()
    {
        var simulation = TestData.NewSkirmish(aiProfile: TestData.M3AiProfile);
        var snapshot = simulation.GetSnapshotFor(1);
        var ai = new SkirmishAi(TestData.M3AiProfile, TestData.M3Rules, TestData.TwinBasins, 1);
        var beforeHash = simulation.ComputeStateHash();

        var first = ai.Decide(snapshot, 10);
        var second = ai.Decide(snapshot, 10);

        Assert.Equal(first, second);
        Assert.NotEmpty(first);
        Assert.All(first, command => Assert.Equal(1, OwnerIdOf(command)));
        Assert.Equal(beforeHash, simulation.ComputeStateHash());
    }

    [Fact]
    public void AI03_CompletesBuildOrderWithLegalEconomy()
    {
        var simulation = TestData.NewSkirmish(aiProfile: TestData.M3AiProfile);
        var expected = TestData.M3AiProfile.BuildOrder
            .GroupBy(id => id, StringComparer.Ordinal)
            .ToDictionary(g => g.Key, g => g.Count(), StringComparer.Ordinal);
        var complete = false;
        var negativeCredits = false;

        for (var i = 0; i < 12000; i++)
        {
            simulation.AdvanceOneTick();
            if (simulation.CreditsFor(1) < 0) negativeCredits = true;

            var buildings = simulation.GetSnapshot().Buildings
                .Where(b => b.OwnerId == 1)
                .GroupBy(b => b.TypeId, StringComparer.Ordinal)
                .ToDictionary(g => g.Key, g => g.Count(), StringComparer.Ordinal);
            if (expected.All(pair => buildings.TryGetValue(pair.Key, out var count) && count >= pair.Value))
            {
                complete = true;
                break;
            }
        }

        Assert.False(negativeCredits);
        Assert.True(complete, "AI did not complete build_order within 12000 ticks.");
    }

    [Fact]
    public void AI04_HarvestsAndMaintainsDesiredHarvesters()
    {
        var simulation = TestData.NewSkirmish(aiProfile: TestData.M3AiProfile);
        var sawUnload = false;
        var sawSecondHarvester = false;

        for (var i = 0; i < 12000; i++)
        {
            simulation.AdvanceOneTick();
            foreach (var evt in simulation.DrainEventsFor(1))
            {
                if (evt.Kind == "harvester_unloaded" && evt.OwnerId == 1)
                {
                    sawUnload = true;
                }
            }

            var harvesters = simulation.GetSnapshot().Units
                .Count(u => u.OwnerId == 1 && u.TypeId == TestData.M3AiProfile.HarvesterUnitId);
            if (harvesters >= TestData.M3AiProfile.DesiredHarvesters)
            {
                sawSecondHarvester = true;
            }

            if (sawUnload && sawSecondHarvester) break;
        }

        Assert.True(sawUnload, "AI did not produce any harvester_unloaded event for owner 1.");
        Assert.True(sawSecondHarvester, "AI did not maintain desired harvesters.");
    }

    [Fact]
    public void AI05_TrainsWithinCombatLimitAndRespectsTech()
    {
        var simulation = TestData.NewSkirmish(aiProfile: TestData.M3AiProfile);
        var gatechTick = -1;
        var mediumTick = -1;
        var maxAliveCombat = 0;

        for (var i = 0; i < 12000; i++)
        {
            simulation.AdvanceOneTick();
            foreach (var evt in simulation.DrainEventsFor(1))
            {
                if (evt.Kind != "production_completed" || evt.OwnerId != 1) continue;
                if (evt.Detail == "gatech" && gatechTick < 0) gatechTick = evt.Tick;
                if (evt.Detail == "a_medium_tank" && mediumTick < 0) mediumTick = evt.Tick;
            }

            var snapshot = simulation.GetSnapshot();
            var aliveCombat = snapshot.Units.Count(u =>
                u.OwnerId == 1 &&
                TestData.M3Rules.Units.TryGetValue(u.TypeId, out var spec) &&
                spec.WeaponId.Length > 0);
            if (aliveCombat > maxAliveCombat) maxAliveCombat = aliveCombat;
            if (simulation.GetMatchOutcome(1) != "ongoing") break;
            if (mediumTick >= 0) break;
        }

        Assert.InRange(maxAliveCombat, 1, TestData.M3AiProfile.MaxCombatUnits);
        if (mediumTick >= 0)
        {
            Assert.True(gatechTick >= 0 && mediumTick >= gatechTick,
                "a_medium_tank was produced before gatech completed.");
        }
    }

    [Fact]
    public void AI06_OnlyTargetsVisibleEnemies()
    {
        var simulation = TestData.NewSkirmish();
        var ai = new SkirmishAi(TestData.M3AiProfile, TestData.M3Rules, TestData.TwinBasins, 1);
        var hiddenSnapshot = simulation.GetSnapshotFor(1);
        var full = simulation.GetSnapshot();
        var hiddenEnemyIds = full.Units.Where(u => u.OwnerId == 0).Select(u => u.Id)
            .Concat(full.Buildings.Where(b => b.OwnerId == 0).Select(b => b.Id))
            .ToHashSet();
        Assert.DoesNotContain(hiddenSnapshot.Units, u => u.OwnerId == 0);
        Assert.DoesNotContain(hiddenSnapshot.Buildings, b => b.OwnerId == 0);

        var hiddenCommands = ai.Decide(hiddenSnapshot, 10);
        Assert.DoesNotContain(hiddenCommands.OfType<AttackCommand>(), c => hiddenEnemyIds.Contains(c.TargetEntityId));

        var rifle = full.Units.First(u => u.OwnerId == 1 && u.TypeId == "a_rifleman");
        var enemyCell = full.Units.First(u => u.OwnerId == 0).Cell;
        GridPos? targetCell = null;
        for (var y = 0; y < simulation.Map.Height && targetCell is null; y++)
        {
            for (var x = 0; x < simulation.Map.Width; x++)
            {
                var cell = new GridPos(x, y);
                if (Math.Abs(cell.X - enemyCell.X) + Math.Abs(cell.Y - enemyCell.Y) > 4) continue;
                if (!simulation.Map.IsWalkable(cell) || simulation.Map.Get(cell).OccupantId != 0) continue;
                if (AStarPathfinder.TryFindPath(simulation.Map, rifle.Cell, cell, out _))
                {
                    targetCell = cell;
                    break;
                }
            }
        }

        Assert.NotNull(targetCell);
        Assert.True(simulation.ApplyCommand(new MoveUnitCommand(rifle.Id, targetCell!.Value, 1)).Accepted);
        TestData.AdvanceUntil(
            simulation,
            () => simulation.GetSnapshotFor(1).Units.Any(u => u.OwnerId == 0),
            maxTicks: 1000);

        var visibleSnapshot = simulation.GetSnapshotFor(1);
        var visibleEnemyIds = visibleSnapshot.Units.Where(u => u.OwnerId == 0).Select(u => u.Id)
            .Concat(visibleSnapshot.Buildings.Where(b => b.OwnerId == 0).Select(b => b.Id))
            .ToHashSet();
        var commands = ai.Decide(visibleSnapshot, simulation.TickCount);
        var attacks = commands.OfType<AttackCommand>().ToArray();
        Assert.NotEmpty(attacks);
        Assert.All(attacks, c => Assert.Contains(c.TargetEntityId, visibleEnemyIds));
    }

    [Fact]
    public void AI07_AttackWavesAreBoundedAndActiveAttackersAreNotReissued()
    {
        var simulation = TestData.NewSkirmish(aiProfile: TestData.M3AiProfile);
        var ai = new SkirmishAi(TestData.M3AiProfile, TestData.M3Rules, TestData.TwinBasins, 1);
        var simulationSnapshot = simulation.GetSnapshotFor(1);
        // Advance enough for AI to finish buildings and train up to first_attack_units.
        for (var i = 0; i < 6000; i++)
        {
            simulation.AdvanceOneTick();
            simulationSnapshot = simulation.GetSnapshotFor(1);
            var ownCombat = simulationSnapshot.Units.Count(u =>
                u.OwnerId == 1 &&
                TestData.M3Rules.Units.TryGetValue(u.TypeId, out var spec) &&
                spec.WeaponId.Length > 0);
            if (ownCombat >= TestData.M3AiProfile.FirstAttackUnits) break;
        }

        var ownOnlyUnits = simulationSnapshot.Units
            .Where(u => u.OwnerId == 1)
            .Select(u => u with { Moving = false, AttackTargetId = 0 })
            .ToArray();
        var ownOnlyBuildings = simulationSnapshot.Buildings
            .Where(b => b.OwnerId == 1)
            .ToArray();
        var noEnemySnapshot = simulationSnapshot with
        {
            Units = ownOnlyUnits,
            Buildings = ownOnlyBuildings,
        };

        var wave = ai.Decide(noEnemySnapshot, simulation.TickCount).OfType<MoveUnitCommand>().ToArray();
        Assert.NotEmpty(wave);
        Assert.True(wave.Length <= TestData.M3AiProfile.AttackWaveSize);
        Assert.All(wave, c => Assert.Equal(1, c.OwnerId));

        var attacker = ownOnlyUnits.First(u =>
            u.OwnerId == 1 &&
            TestData.M3Rules.Units.TryGetValue(u.TypeId, out var spec) &&
            spec.WeaponId.Length > 0);
        var targetCell = attacker.Cell;
        var syntheticEnemy = attacker with
        {
            Id = 9001,
            OwnerId = 0,
            Cell = targetCell,
            PrevCell = targetCell,
        };
        var withVisibleEnemy = noEnemySnapshot with
        {
            Units = ownOnlyUnits
                .Select(u => u.Id == attacker.Id ? u with { AttackTargetId = 9001 } : u)
                .Append(syntheticEnemy)
                .ToArray(),
        };
        var repeat = ai.Decide(withVisibleEnemy, simulation.TickCount).OfType<AttackCommand>().ToArray();
        Assert.DoesNotContain(repeat, c => c.UnitId == attacker.Id);
    }

    [Fact]
    public void AI08_WinsBothMapsAgainstPassivePlayerAndStopsAfterTerminal()
    {
        foreach (var mapId in new[] { "m3_twin_basins", "m3_iron_crossing" })
        {
            var simulation = TestData.NewSkirmish(mapId, TestData.M3AiProfile);
            for (var i = 0; i < 12000 && simulation.GetMatchOutcome(1) == "ongoing"; i++)
            {
                simulation.AdvanceOneTick();
            }

            Assert.Equal("victory", simulation.GetMatchOutcome(1));
            Assert.Equal("defeat", simulation.GetMatchOutcome(0));
            var hash = simulation.ComputeStateHash();
            simulation.DrainEvents();
            simulation.DrainEventsFor(0);
            simulation.DrainEventsFor(1);
            for (var i = 0; i < 10; i++) simulation.AdvanceOneTick();
            Assert.Equal(hash, simulation.ComputeStateHash());
            Assert.Empty(simulation.DrainEvents());
            Assert.Empty(simulation.DrainEventsFor(0));
            Assert.Empty(simulation.DrainEventsFor(1));
        }
    }

    private static int OwnerIdOf(Command command)
    {
        return command switch
        {
            MoveUnitCommand c => c.OwnerId,
            HarvestCommand c => c.OwnerId,
            AttackCommand c => c.OwnerId,
            StartProductionCommand c => c.OwnerId,
            CancelProductionCommand c => c.OwnerId,
            PlaceBuildingCommand c => c.OwnerId,
            _ => -1,
        };
    }

    private static void AssertAiRejected(Action<JsonObject> mutate, string expectedPath)
    {
        var node = JsonNode.Parse(TestData.M3AiProfileJson)!.AsObject();
        mutate(node);
        var ex = Assert.Throws<InvalidDataException>(() =>
            SkirmishAiProfile.Parse(node.ToJsonString(), TestData.M3Rules, "invalid_ai.json"));
        Assert.Contains(expectedPath, ex.Message);
    }
}
