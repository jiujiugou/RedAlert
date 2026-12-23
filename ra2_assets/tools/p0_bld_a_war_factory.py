"""P0 3D asset: a_war_factory (Allied war factory, 22x18 m, ~12 m tall)."""
from __future__ import annotations

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

HALL_X0, HALL_X1 = -10.0, 7.0
HALL_Y = 7.9
Z0 = 0.5
WALL_TOP = 9.2
RIDGE_Z = 11.3
ROOF_Y = 8.35
ROOF_X0, ROOF_X1 = HALL_X0 - 0.35, HALL_X1 + 0.65
ROOF_RISE = RIDGE_Z - 9.25
ROOF_LEN = math.sqrt(ROOF_Y ** 2 + ROOF_RISE ** 2)
ROOF_ANG = math.atan2(ROOF_RISE, ROOF_Y)
BAY_X0, BAY_X1 = HALL_X1, HALL_X1 + 2.8
BAY_Y = 6.5
BAY_TOP = 6.6
BAY_ROOF = 6.8


def strut(name, p1, p2, r, mat, vertices=8):
    p1, p2 = Vector(p1), Vector(p2)
    v = p2 - p1
    rot = v.to_track_quat("Z", "Y").to_euler()
    return pc.add_cyl(name, (p1 + p2) * 0.5, r, v.length, mat, vertices=vertices, rot=rot)


def rail_run(name, p1, p2, z0, mat="STEEL_LIGHT", height=0.95):
    x1, y1 = p1
    x2, y2 = p2
    along_x = abs(x2 - x1) >= abs(y2 - y1)
    length = abs(x2 - x1) if along_x else abs(y2 - y1)
    n = max(1, int(round(length / 1.3)))
    for i in range(n + 1):
        t = i / n
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        pc.add_box(f"{name}_post{i}", (x, y, z0 + height * 0.5), (0.09, 0.09, height), mat)
    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    if along_x:
        pc.add_box(name + "_top", (cx, cy, z0 + height), (length + 0.12, 0.1, 0.09), mat)
        pc.add_box(name + "_mid", (cx, cy, z0 + height * 0.52), (length, 0.07, 0.07), mat)
        pc.add_box(name + "_kick", (cx, cy, z0 + 0.08), (length, 0.05, 0.16), "STEEL_DARK")
    else:
        pc.add_box(name + "_top", (cx, cy, z0 + height), (0.1, length + 0.12, 0.09), mat)
        pc.add_box(name + "_mid", (cx, cy, z0 + height * 0.52), (0.07, length, 0.07), mat)
        pc.add_box(name + "_kick", (cx, cy, z0 + 0.08), (0.05, length, 0.16), "STEEL_DARK")


def window_y(name, x, yface, z, w, h, sign=1):
    pc.add_box(name + "_frame", (x, yface + sign * 0.04, z), (w + 0.3, 0.18, h + 0.3), "STEEL_LIGHT", bevel=0.02)
    pc.add_box(name + "_glass", (x, yface + sign * 0.1, z), (w, 0.12, h), "GLASS")
    pc.add_box(name + "_mv", (x, yface + sign * 0.15, z), (0.08, 0.08, h), "STEEL_LIGHT")
    pc.add_box(name + "_mh", (x, yface + sign * 0.15, z), (w, 0.08, 0.08), "STEEL_LIGHT")
    pc.add_box(name + "_sill", (x, yface + sign * 0.14, z - h * 0.5 - 0.16), (w + 0.5, 0.24, 0.13), "ALLIED_BLUE")


def window_x(name, xface, y, z, w, h, sign=1):
    pc.add_box(name + "_frame", (xface + sign * 0.04, y, z), (0.18, w + 0.3, h + 0.3), "STEEL_LIGHT", bevel=0.02)
    pc.add_box(name + "_glass", (xface + sign * 0.1, y, z), (0.12, w, h), "GLASS")
    pc.add_box(name + "_mv", (xface + sign * 0.15, y, z), (0.08, 0.08, h), "STEEL_LIGHT")
    pc.add_box(name + "_mh", (xface + sign * 0.15, y, z), (0.08, w, 0.08), "STEEL_LIGHT")
    pc.add_box(name + "_sill", (xface + sign * 0.14, y, z - h * 0.5 - 0.16), (0.24, w + 0.5, 0.13), "ALLIED_BLUE")


def build_foundation():
    pc.add_box("Foundation", (0, 0, 0.25), (22.0, 18.0, 0.5), "CONCRETE_DARK", bevel=0.08)
    pc.add_box("FoundationStep", (0, 0, 0.56), (21.5, 17.5, 0.2), "CONCRETE", bevel=0.04)
    pc.add_box("Apron", (10.3, 0, 0.15), (1.4, 8.4, 0.3), "CONCRETE", bevel=0.04)
    for i, y in enumerate((-3.6, 3.6)):
        pc.add_box(f"ApronStripe{i}", (10.3, y, 0.31), (1.2, 0.18, 0.03), "HAZARD")


def build_hall():
    cx = (HALL_X0 + HALL_X1) * 0.5
    lx = HALL_X1 - HALL_X0
    pc.add_box("HallBody", (cx, 0, (Z0 + WALL_TOP) * 0.5), (lx, HALL_Y * 2, WALL_TOP - Z0), "CONCRETE_LIGHT", bevel=0.06)

    # base skirt
    for s in (-1, 1):
        pc.add_box(f"SkirtY{s}", (cx, s * (HALL_Y + 0.03), 1.33), (lx + 0.12, 0.2, 1.4), "CONCRETE_DARK", bevel=0.03)
        pc.add_box(f"BlueLineY{s}", (cx, s * (HALL_Y + 0.05), 4.9), (lx + 0.1, 0.12, 0.28), "ALLIED_BLUE_DARK")
    pc.add_box("SkirtBack", (HALL_X0 - 0.03, 0, 1.33), (0.2, HALL_Y * 2 + 0.1, 1.4), "CONCRETE_DARK", bevel=0.03)
    pc.add_box("BlueLineBack", (HALL_X0 - 0.05, 0, 4.9), (0.12, HALL_Y * 2 + 0.05, 0.28), "ALLIED_BLUE_DARK")

    # top blue cornice
    for s in (-1, 1):
        pc.add_box(f"CorniceY{s}", (cx, s * (HALL_Y + 0.06), 8.85), (lx + 0.2, 0.24, 0.55), "ALLIED_BLUE", bevel=0.03)
    pc.add_box("CorniceBack", (HALL_X0 - 0.06, 0, 8.85), (0.24, HALL_Y * 2 + 0.1, 0.55), "ALLIED_BLUE", bevel=0.03)

    # pilasters (both long sides)
    for s in (-1, 1):
        for i, x in enumerate((-9.0, -5.0, -1.0, 3.0)):
            pc.add_box(f"PilasterY{s}_{i}", (x, s * (HALL_Y + 0.12), 4.85), (0.58, 0.34, WALL_TOP - Z0), "IVORY", bevel=0.03)
            pc.add_box(f"PilasterCapY{s}_{i}", (x, s * (HALL_Y + 0.17), 8.35), (0.68, 0.42, 0.32), "ALLIED_BLUE", bevel=0.03)
        # corner quoins
        for j, xc in enumerate((HALL_X0, HALL_X1)):
            pc.add_box(f"QuoinY{s}_{j}", (xc - 0.28 if xc > 0 else xc + 0.28, s * (HALL_Y - 0.3), 4.85), (0.78, 0.78, WALL_TOP - Z0), "CONCRETE_DARK", bevel=0.04)

    # gable end steps (front and back)
    widths = [13.98, 10.56, 7.14, 3.72, 0.55]
    for j, gx in enumerate((HALL_X1 - 0.1, HALL_X0 + 0.1)):
        for i, w in enumerate(widths):
            zc = WALL_TOP + 0.42 * i + 0.21
            pc.add_box(f"Gable{j}_{i}", (gx, 0, zc), (0.4, w, 0.42), "CONCRETE_LIGHT", bevel=0.03)
        # gable trim strip under roofline
        pc.add_box(f"GableBand{j}", (gx + (0.22 if j == 0 else -0.22), 0, WALL_TOP + 0.12), (0.1, HALL_Y * 2 - 0.3, 0.26), "IVORY")

    # roof panels
    for s in (-1, 1):
        ang = -s * ROOF_ANG
        pc.add_box(f"RoofPanel{s}", ((ROOF_X0 + ROOF_X1) * 0.5, s * ROOF_Y * 0.5, (RIDGE_Z + 9.25) * 0.5),
                   (ROOF_X1 - ROOF_X0, ROOF_LEN + 0.3, 0.34), "STEEL", bevel=0.04, rot=(ang, 0, 0))
        pc.add_box(f"EaveFascia{s}", ((ROOF_X0 + ROOF_X1) * 0.5, s * (ROOF_Y + 0.05), 9.2), (ROOF_X1 - ROOF_X0 + 0.1, 0.3, 0.46), "ALLIED_BLUE", bevel=0.03)
        pc.add_box(f"Gutter{s}", ((ROOF_X0 + ROOF_X1) * 0.5, s * (ROOF_Y + 0.24), 9.02), (ROOF_X1 - ROOF_X0 + 0.1, 0.26, 0.18), "STEEL_DARK")
        # roof seam ribs (horizontal battens along slope)
        for k, t in enumerate((0.3, 0.62, 0.9)):
            yy = s * ROOF_Y * t
            zz = RIDGE_Z - ROOF_RISE * t + 0.2
            pc.add_box(f"RoofRib{s}_{k}", ((ROOF_X0 + ROOF_X1) * 0.5, yy, zz), (ROOF_X1 - ROOF_X0 - 0.2, 0.14, 0.1),
                       "STEEL_DARK", rot=(ang, 0, 0))
    pc.add_box("RidgeCap", ((ROOF_X0 + ROOF_X1) * 0.5, 0, RIDGE_Z + 0.12), (ROOF_X1 - ROOF_X0 + 0.1, 0.62, 0.3), "STEEL_DARK", bevel=0.04)

    # skylights on both slopes
    nx_y = ROOF_RISE / ROOF_LEN
    nx_z = ROOF_Y / ROOF_LEN
    for s in (-1, 1):
        for i, sx in enumerate((-8.9, 1.2)):
            yy = s * 3.7
            zz = RIDGE_Z - ROOF_RISE * (3.7 / ROOF_Y)
            ang = -s * ROOF_ANG
            pc.add_box(f"SkylightFrame{s}_{i}", (sx, yy + s * 0.02, zz + 0.06), (2.15, 2.45, 0.12), "STEEL_DARK", rot=(ang, 0, 0))
            pc.add_box(f"SkylightGlass{s}_{i}", (sx, yy + s * 0.05, zz + 0.13), (1.85, 2.15, 0.1), "GLASS", rot=(ang, 0, 0))
            pc.add_box(f"SkylightBar{s}_{i}", (sx, yy + s * 0.08, zz + 0.19), (0.1, 2.15, 0.06), "STEEL_LIGHT", rot=(ang, 0, 0))

    # ridge vents
    for i, vx in enumerate((-4.2, 5.4)):
        pc.add_box(f"VentBase{i}", (vx, 0, 11.45), (1.6, 1.95, 0.85), "STEEL_LIGHT", bevel=0.05)
        pc.add_box(f"VentBand{i}", (vx, 0, 11.1), (1.72, 2.05, 0.16), "ALLIED_BLUE", bevel=0.02)
        pc.add_cyl(f"VentStack{i}", (vx, 0, 12.08), 0.5, 0.55, "STEEL", vertices=16)
        pc.add_cyl(f"VentRing{i}", (vx, 0, 11.9), 0.56, 0.1, "STEEL_DARK", vertices=16)
        pc.add_cone(f"VentCap{i}", (vx, 0, 12.5), 0.74, 0.1, 0.32, "STEEL_DARK", vertices=16)

    # long-side windows
    for s in (-1, 1):
        for i, x in enumerate((-7.0, -3.0, 1.0, 5.0)):
            window_y(f"WinSide{s}_{i}", x, s * HALL_Y, 6.0, 2.2, 1.35, sign=s)
    # front clerestory windows (above bay roof)
    for s in (-1, 1):
        window_x(f"WinFront{s}", HALL_X1, s * 4.9, 8.35, 2.5, 0.95, sign=1)

    # back wall: big door + man door + pipes
    pc.add_box("BackDoorRecess", (HALL_X0 - 0.02, 0, 2.75), (0.14, 4.5, 4.5), "BLACK")
    for i in range(7):
        zc = 0.98 + i * 0.535
        pc.add_box(f"BackSlat{i}", (HALL_X0 - 0.13, 0, zc), (0.14, 4.45, 0.5), "STEEL_LIGHT" if i % 2 else "STEEL")
    pc.add_box("BackDoorBar", (HALL_X0 - 0.15, 0, 0.7), (0.2, 4.45, 0.34), "ALLIED_BLUE")
    for s in (-1, 1):
        pc.add_box(f"BackJamb{s}", (HALL_X0 - 0.14, s * 2.6, 3.0), (0.56, 0.62, 5.1), "IVORY", bevel=0.04)
    pc.add_box("BackHeader", (HALL_X0 - 0.14, 0, 5.42), (0.56, 5.85, 0.62), "ALLIED_BLUE", bevel=0.04)

    # back man door
    pc.add_box("SideDoorFrame", (HALL_X0 - 0.04, 5.35, 1.85), (0.2, 1.55, 2.5), "IVORY", bevel=0.03)
    pc.add_box("SideDoor", (HALL_X0 - 0.09, 5.35, 1.75), (0.16, 1.22, 2.2), "ALLIED_BLUE_DARK")
    pc.add_box("SideDoorGlass", (HALL_X0 - 0.18, 5.35, 2.2), (0.06, 0.55, 0.6), "GLASS")
    pc.add_box("SideDoorStep", (HALL_X0 - 0.45, 5.35, 0.16), (0.7, 1.8, 0.32), "CONCRETE", bevel=0.03)

    # pipes on back wall
    for i, y in enumerate((-5.9, -5.45)):
        pc.add_cyl(f"PipeV{i}", (HALL_X0 - 0.18, y, 4.6), 0.13, 8.1, "RUST", vertices=12)
        pc.add_cyl(f"PipeCollar{i}", (HALL_X0 - 0.18, y, 6.2), 0.17, 0.14, "STEEL_DARK", vertices=12)
    pc.add_cyl("PipeH", (HALL_X0 - 0.18, -4.0, 3.2), 0.11, 6.6, "RUST", axis="Y", vertices=12)
    pc.add_box("MeterBox", (HALL_X0 - 0.16, -1.1, 3.2), (0.2, 0.8, 0.9), "STEEL_LIGHT", bevel=0.03)

    # downpipes at back corners
    for s in (-1, 1):
        pc.add_cyl(f"Downpipe{s}", (HALL_X0 - 0.2, s * 7.35, 4.85), 0.1, 8.5, "STEEL_DARK", vertices=10)
        pc.add_box(f"DownpipeElbow{s}", (HALL_X0 - 0.2, s * 7.35, 0.78), (0.26, 0.26, 0.3), "STEEL_DARK", bevel=0.03)

    # AC / vent boxes on +Y wall
    for i, x in enumerate((-7.0, 1.0)):
        pc.add_box(f"AC{i}", (x, HALL_Y + 0.25, 3.15), (1.6, 0.5, 0.9), "STEEL_LIGHT", bevel=0.04)
        for k in range(4):
            pc.add_box(f"AC{i}_grille{k}", (x, HALL_Y + 0.52, 2.88 + k * 0.17), (1.25, 0.05, 0.07), "STEEL_DARK")
        pc.add_box(f"AC{i}_top", (x, HALL_Y + 0.25, 3.63), (1.7, 0.56, 0.08), "STEEL_DARK")

    # wall ladder on -Y wall (rear)
    for i, x in enumerate((-9.55, -9.2)):
        pc.add_cyl(f"LadderRail{i}", (x, -HALL_Y - 0.26, 4.95), 0.045, 8.6, "STEEL_LIGHT", vertices=8)
    for k in range(19):
        pc.add_box(f"LadderRung{k}", (-9.375, -HALL_Y - 0.26, 1.0 + k * 0.44), (0.4, 0.06, 0.055), "STEEL_LIGHT")

    # emblem above bay: disc + star
    pc.add_cyl("EmblemRim", (HALL_X1 + 0.13, 0, 8.05), 1.32, 0.1, "ALLIED_BLUE_DARK", axis="X", vertices=28)
    pc.add_cyl("EmblemDisc", (HALL_X1 + 0.18, 0, 8.05), 1.15, 0.2, "IVORY_LIGHT", axis="X", vertices=28)
    pc.add_star("EmblemStar", (HALL_X1 + 0.34, 0, 8.05), 0.86, 0.14, "ALLIED_BLUE", points=5, rot=(0, 0, math.radians(90.0)))


def build_front_bay():
    cx = (BAY_X0 + BAY_X1) * 0.5
    pc.add_box("BayBody", (cx, 0, (Z0 + BAY_TOP) * 0.5), (BAY_X1 - BAY_X0, BAY_Y * 2, BAY_TOP - Z0), "IVORY", bevel=0.06)
    pc.add_box("BayRoofSlab", (cx, 0, BAY_TOP + 0.1), (BAY_X1 - BAY_X0 + 0.24, BAY_Y * 2 + 0.34, 0.2), "CONCRETE_DARK", bevel=0.04)
    for s in (-1, 1):
        pc.add_box(f"BaySkirt{s}", (cx, s * (BAY_Y + 0.04), 1.3), (BAY_X1 - BAY_X0 + 0.1, 0.14, 1.3), "CONCRETE_DARK", bevel=0.03)
        pc.add_box(f"BayBlueBand{s}", (cx, s * (BAY_Y + 0.05), 5.65), (BAY_X1 - BAY_X0 + 0.14, 0.14, 0.5), "ALLIED_BLUE", bevel=0.03)

    # roller door
    pc.add_box("DoorRecess", (BAY_X1 - 0.04, 0, 3.2), (0.12, 6.25, 5.4), "BLACK")
    for i in range(9):
        zc = 0.95 + i * 0.535
        pc.add_box(f"DoorSlat{i}", (BAY_X1 + 0.08, 0, zc), (0.14, 6.2, 0.5), "STEEL_LIGHT" if i % 2 else "STEEL")
    pc.add_box("DoorBottomBar", (BAY_X1 + 0.1, 0, 0.66), (0.18, 6.2, 0.34), "ALLIED_BLUE", bevel=0.02)

    # portal pillars + header
    for s in (-1, 1):
        pc.add_box(f"DoorPillar{s}", (BAY_X1 + 0.15, s * 3.75, 3.45), (0.75, 0.9, 5.9), "CONCRETE_LIGHT", bevel=0.05)
        pc.add_box(f"DoorPillarCap{s}", (BAY_X1 + 0.17, s * 3.75, 6.2), (0.85, 1.0, 0.42), "ALLIED_BLUE", bevel=0.03)
        for k in range(5):
            pc.add_box(f"Hazard{s}_{k}", (BAY_X1 + 0.55, s * 3.75, 0.95 + k * 0.32), (0.07, 0.22, 0.28),
                       "HAZARD" if k % 2 == 0 else "BLACK")
    pc.add_box("DoorHeader", (BAY_X1 + 0.15, 0, 6.22), (0.62, 13.3, 0.72), "ALLIED_BLUE", bevel=0.04)
    pc.add_box("DoorSign", (BAY_X1 + 0.48, 0, 6.22), (0.08, 6.4, 0.42), "IVORY_LIGHT", bevel=0.02)

    # bay flanking windows + bollards
    for s in (-1, 1):
        window_x(f"WinBay{s}", BAY_X1, s * 5.05, 4.45, 1.6, 1.15, sign=1)
        pc.add_cyl(f"Bollard{s}", (BAY_X1 + 0.75, s * 4.8, 1.05), 0.16, 1.1, "HAZARD", vertices=12)
        pc.add_cyl(f"BollardBand{s}", (BAY_X1 + 0.75, s * 4.8, 1.28), 0.175, 0.16, "BLACK", vertices=12)
        pc.add_cyl(f"BollardCap{s}", (BAY_X1 + 0.75, s * 4.8, 1.62), 0.19, 0.06, "STEEL_DARK", vertices=12)

    # roof blister vents on bay top
    for s in (-1, 1):
        pc.add_box(f"BayVentBase{s}", (cx + 0.1, s * 3.3, BAY_ROOF + 0.3), (1.05, 1.05, 0.6), "STEEL_LIGHT", bevel=0.04)
        pc.add_cyl(f"BayVentStack{s}", (cx + 0.1, s * 3.3, BAY_ROOF + 0.82), 0.38, 0.5, "STEEL", vertices=14)
        pc.add_cone(f"BayVentCap{s}", (cx + 0.1, s * 3.3, BAY_ROOF + 1.2), 0.52, 0.08, 0.3, "STEEL_DARK", vertices=14)

    # rooftop railing (front gap in the middle)
    rx = BAY_X1 - 0.25
    rail_run("RailFrontL", (rx, -6.4), (rx, -1.5), BAY_ROOF)
    rail_run("RailFrontR", (rx, 1.5), (rx, 6.4), BAY_ROOF)
    rail_run("RailSideL", (HALL_X1 + 0.08, -6.4), (rx, -6.4), BAY_ROOF)
    rail_run("RailSideR", (HALL_X1 + 0.08, 6.4), (rx, 6.4), BAY_ROOF)


def build_crane():
    mx, my = 4.2, -8.65
    pc.add_box("CraneBase", (mx, my, 0.78), (1.5, 1.5, 0.56), "CONCRETE_DARK", bevel=0.05)
    pc.add_cyl("CraneBaseCollar", (mx, my, 1.22), 0.62, 0.36, "ALLIED_BLUE_DARK", vertices=16)
    pc.add_cyl("CraneMast", (mx, my, 5.95), 0.33, 9.3, "STEEL_DARK", vertices=14)
    for i, z in enumerate((3.0, 7.0)):
        pc.add_cyl(f"CraneMastBand{i}", (mx, my, z), 0.42, 0.42, "ALLIED_BLUE", vertices=14)
    # slewing hub + cab
    pc.add_cyl("CraneHub", (mx, my + 0.1, 10.82), 0.58, 0.45, "ALLIED_BLUE_DARK", vertices=18)
    pc.add_box("CraneCab", (mx, my + 0.1, 11.5), (1.5, 0.9, 1.05), "ALLIED_BLUE", bevel=0.05)
    pc.add_box("CraneCabRoof", (mx, my + 0.1, 12.06), (1.6, 1.0, 0.12), "STEEL_DARK", bevel=0.03)
    pc.add_box("CraneCabGlass", (mx + 0.77, my + 0.1, 11.62), (0.1, 0.68, 0.48), "GLASS", bevel=0.02)
    pc.add_box("CraneCabSide", (mx - 0.3, my - 0.36, 11.62), (0.5, 0.06, 0.42), "GLASS")
    pc.add_sphere("CraneBeacon", (mx, my + 0.1, 12.2), 0.11, "ORANGE", segments=10, rings=6)
    # jib + counter-jib
    pc.add_box("CraneJib", (6.4, my, 11.12), (8.4, 0.4, 0.46), "ALLIED_BLUE", bevel=0.04)
    pc.add_box("CraneJibChord", (6.4, my, 11.42), (7.6, 0.14, 0.12), "STEEL_LIGHT")
    pc.add_box("CraneJibTip", (10.33, my, 11.12), (0.55, 0.48, 0.52), "HAZARD", bevel=0.03)
    pc.add_sphere("CraneTipLight", (10.42, my, 11.5), 0.11, "ORANGE", segments=10, rings=6)
    pc.add_box("CraneCounterJib", (1.0, my, 11.1), (2.9, 0.4, 0.4), "ALLIED_BLUE", bevel=0.04)
    pc.add_box("CraneCounterweight", (0.35, my, 10.72), (1.5, 1.0, 1.2), "CONCRETE", bevel=0.06)
    pc.add_box("CraneCwBand", (0.35, my, 10.42), (1.58, 1.08, 0.18), "HAZARD", bevel=0.02)
    # apex + tie rods
    pc.add_cone("CraneApex", (mx, my + 0.1, 12.36), 0.36, 0.06, 0.66, "STEEL_DARK", vertices=12)
    strut("CraneTieJib", (mx, my + 0.1, 12.56), (9.6, my, 11.4), 0.055, "STEEL_DARK")
    strut("CraneTieCw", (mx, my + 0.1, 12.56), (-0.25, my, 11.32), 0.055, "STEEL_DARK")
    # trolley, cable, hook
    tx = 7.9
    pc.add_box("CraneTrolley", (tx, my, 10.84), (0.85, 0.62, 0.3), "STEEL_DARK", bevel=0.03)
    pc.add_cyl("CraneCable", (tx, my, 9.28), 0.035, 3.05, "STEEL_DARK", vertices=6)
    pc.add_box("CraneHookBlock", (tx, my, 7.6), (0.34, 0.34, 0.56), "HAZARD", bevel=0.04)
    pc.add_torus("CraneHook", (tx, my, 7.14), 0.2, 0.055, "STEEL_DARK", rot=(math.radians(90.0), 0, 0), major_segments=16, minor_segments=6)


def build():
    build_foundation()
    build_hall()
    build_front_bay()
    build_crane()


def main():
    pc.reset_scene()
    build()
    pc.finish_asset("a_war_factory")


if __name__ == "__main__":
    main()
