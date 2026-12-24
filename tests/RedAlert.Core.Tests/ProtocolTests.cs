using System.Text.Json;
using RedAlert.Core;
using RedAlert.Protocol;

namespace RedAlert.Core.Tests;

public sealed class ProtocolTests
{
    [Fact]
    public void C01_Commands_RoundTripThroughJson()
    {
        var move = new MoveUnitCommand(17, new GridPos(3, 4));
        var moveBack = JsonSerializer.Deserialize<MoveUnitCommand>(JsonSerializer.Serialize(move))!;
        Assert.Equal(move, moveBack);

        var place = new PlaceBuildingCommand(2, "a_power_plant", new GridPos(10, 12));
        var placeBack = JsonSerializer.Deserialize<PlaceBuildingCommand>(JsonSerializer.Serialize(place))!;
        Assert.Equal(place, placeBack);

        var start = new StartProductionCommand(0, "a_power_plant", new GridPos(12, 8));
        Assert.Equal(start, JsonSerializer.Deserialize<StartProductionCommand>(JsonSerializer.Serialize(start)));
        var cancel = new CancelProductionCommand(0, "building:a_power_plant");
        Assert.Equal(cancel, JsonSerializer.Deserialize<CancelProductionCommand>(JsonSerializer.Serialize(cancel)));
        var harvest = new HarvestCommand(3, new GridPos(22, 12));
        Assert.Equal(harvest, JsonSerializer.Deserialize<HarvestCommand>(JsonSerializer.Serialize(harvest)));
        var attack = new AttackCommand(2, 5);
        Assert.Equal(attack, JsonSerializer.Deserialize<AttackCommand>(JsonSerializer.Serialize(attack)));
    }

    [Fact]
    public void C02_SimulationSnapshot_RoundTripsThroughJson()
    {
        var original = new SimulationSnapshot(
            Tick: 42,
            MapWidth: 64,
            MapHeight: 64,
            BlockedCells: new[] { new GridPos(1, 2), new GridPos(3, 4) },
            OreCells: new[] { new GridPos(22, 12) },
            Units: new[]
            {
                new UnitSnapshot(1, 0, new GridPos(5, 6), new GridPos(4, 6), 100, 100, Moving: true, OreLoad: 8, TypeId: "a_ore_truck"),
            },
            Buildings: new[]
            {
                new BuildingSnapshot(2, 0, "a_power_plant", new GridPos(10, 10), new Footprint(2, 2), 750, 750, DockedHarvester: true),
            },
            ProductionQueues: new[]
            {
                new ProductionSnapshot("infantry", "a_rifleman", 5, 30),
            },
            Resources: new ResourceSnapshot(1800, 100, 50, false));

        var back = JsonSerializer.Deserialize<SimulationSnapshot>(JsonSerializer.Serialize(original))!;

        Assert.Equal(original.Tick, back.Tick);
        Assert.Equal(original.MapWidth, back.MapWidth);
        Assert.Equal(original.MapHeight, back.MapHeight);
        Assert.Equal(original.BlockedCells, back.BlockedCells);
        Assert.Equal(original.OreCells, back.OreCells);
        Assert.Equal(original.Units, back.Units);
        Assert.Equal(original.Buildings, back.Buildings);
        Assert.Equal(original.ProductionQueues, back.ProductionQueues);
        Assert.Equal(original.Resources, back.Resources);
    }

    [Fact]
    public void C03_CommandResult_ExposesAcceptedAndReason()
    {
        var accepted = new CommandResult(true);
        Assert.True(accepted.Accepted);
        Assert.Equal("", accepted.Reason);

        var rejected = new CommandResult(false, "invalid_footprint");
        Assert.False(rejected.Accepted);
        Assert.Equal("invalid_footprint", rejected.Reason);
    }

    [Fact]
    public void C04_SendCommand_BeforeAdvanceTick_DoesNotMutateUnitOrTick()
    {
        IGameSession session = Simulation.CreateGrayboxScenario(GrayboxConstants.DefaultSeed);
        var before = session.GetSnapshot();
        var unit = before.Units.OrderBy(u => u.Id).First();
        var target = new GridPos(unit.Cell.X + 3, unit.Cell.Y);
        Assert.InRange(target.X, 0, before.MapWidth - 1);
        var idleUnit = before.Units.OrderBy(u => u.Id).Skip(1).First();
        var blockedTarget = before.BlockedCells[0];

        var result = session.SendCommand(new MoveUnitCommand(unit.Id, target));
        Assert.True(result.Accepted);
        var noPath = session.SendCommand(new MoveUnitCommand(idleUnit.Id, blockedTarget));
        Assert.False(noPath.Accepted);
        Assert.Equal("no_path", noPath.Reason);

        var afterSend = session.GetSnapshot();
        Assert.Equal(before.Tick, afterSend.Tick);
        var unchangedUnit = afterSend.Units.Single(u => u.Id == unit.Id);
        Assert.Equal(unit.Cell, unchangedUnit.Cell);
        Assert.Equal(unit.PrevCell, unchangedUnit.PrevCell);
        Assert.False(unchangedUnit.Moving);
        Assert.Equal(idleUnit, afterSend.Units.Single(u => u.Id == idleUnit.Id));

        session.AdvanceTick();

        var afterTick = session.GetSnapshot();
        Assert.Equal(before.Tick + 1, afterTick.Tick);
        var movedUnit = afterTick.Units.Single(u => u.Id == unit.Id);
        Assert.NotEqual(unit.Cell, movedUnit.Cell);
        Assert.Equal(idleUnit, afterTick.Units.Single(u => u.Id == idleUnit.Id));
    }

    [Fact]
    public void C05_GetSnapshot_ReturnsDefensiveArrays()
    {
        var simulation = Simulation.CreateGrayboxScenario(GrayboxConstants.DefaultSeed);
        var first = simulation.GetSnapshot();
        var expectedBlocked = first.BlockedCells[0];
        var expectedUnit = first.Units[0];
        var expectedBuilding = first.Buildings[0];

        first.BlockedCells[0] = new GridPos(63, 63);
        first.Units[0] = expectedUnit with { Cell = new GridPos(0, 0), Hp = -1, Moving = true };
        first.Buildings[0] = expectedBuilding with { Hp = -1 };

        var second = simulation.GetSnapshot();

        Assert.NotSame(first.BlockedCells, second.BlockedCells);
        Assert.NotSame(first.Units, second.Units);
        Assert.NotSame(first.Buildings, second.Buildings);
        Assert.Equal(expectedBlocked, second.BlockedCells[0]);
        Assert.Equal(expectedUnit, second.Units[0]);
        Assert.Equal(expectedBuilding, second.Buildings[0]);
    }
}
