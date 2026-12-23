import bpy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p0_common as pc

pc.reset_scene()

FZ = 0.45
HX0, HX1 = -6.7, 0.6
HY = 5.4
HZ0, HZ1 = 0.45, 8.35
HXC = (HX0 + HX1) * 0.5
HW = HX1 - HX0
HD = HY * 2.0
HH = HZ1 - HZ0

pc.add_box("foundation", (0, 0, 0.18), (14.0, 12.0, 0.36), "CONCRETE_DARK", bevel=0.06)
pc.add_box("foundation_top", (0, 0, 0.40), (13.7, 11.7, 0.10), "CONCRETE", bevel=0.04)
pc.add_box("foundation_hazard", (6.87, 0, 0.40), (0.06, 11.5, 0.10), "HAZARD")

pc.add_box("hall", (HXC, 0, (HZ0 + HZ1) * 0.5), (HW, HD, HH), "IVORY", bevel=0.07)
pc.add_box("hall_base_band", (HXC, 0, 1.02), (HW + 0.14, HD + 0.14, 1.12), "CONCRETE", bevel=0.04)
pc.add_box("hall_blue_band", (HXC, 0, 6.80), (HW + 0.15, HD + 0.15, 0.50), "ALLIED_BLUE", bevel=0.02)
pc.add_box("hall_cornice", (HXC, 0, 8.10), (HW + 0.40, HD + 0.40, 0.50), "CONCRETE_LIGHT", bevel=0.05)
pc.add_box("hall_roof", (HXC, 0, 8.52), (HW + 0.75, HD + 0.75, 0.35), "CONCRETE_DARK", bevel=0.06)
pc.add_box("roof_trim", (HXC, 0, 8.74), (HW + 0.55, HD + 0.55, 0.10), "CONCRETE", bevel=0.02)


def front_window(name, y, z, w, h):
    pc.add_box(name + "_frame", (0.64, y, z), (0.18, w, h), "STEEL_DARK", bevel=0.025)
    pc.add_box(name + "_glass", (0.72, y, z), (0.07, w - 0.20, h - 0.20), "GLASS")
    pc.add_box(name + "_mv", (0.76, y, z), (0.05, 0.07, h - 0.18), "STEEL_LIGHT")
    pc.add_box(name + "_mh", (0.76, y, z), (0.05, w - 0.18, 0.07), "STEEL_LIGHT")


def side_window(name, x, z, w, h, sy):
    y = sy * HY
    pc.add_box(name + "_frame", (x, y + sy * 0.04, z), (w, 0.18, h), "STEEL_DARK", bevel=0.025)
    pc.add_box(name + "_glass", (x, y + sy * 0.12, z), (w - 0.20, 0.07, h - 0.20), "GLASS")
    pc.add_box(name + "_mv", (x, y + sy * 0.16, z), (0.07, 0.05, h - 0.18), "STEEL_LIGHT")
    pc.add_box(name + "_mh", (x, y + sy * 0.16, z), (w - 0.18, 0.05, 0.07), "STEEL_LIGHT")


def back_window(name, y, z, w, h):
    pc.add_box(name + "_frame", (-6.74, y, z), (0.18, w, h), "STEEL_DARK", bevel=0.025)
    pc.add_box(name + "_glass", (-6.82, y, z), (0.07, w - 0.20, h - 0.20), "GLASS")
    pc.add_box(name + "_mv", (-6.86, y, z), (0.05, 0.07, h - 0.18), "STEEL_LIGHT")
    pc.add_box(name + "_mh", (-6.86, y, z), (0.05, w - 0.18, 0.07), "STEEL_LIGHT")


for dy in (-2.9, 2.9):
    tag = "L" if dy < 0 else "R"
    pc.add_box("door_frame_" + tag, (0.65, dy, 2.65), (0.22, 3.3, 4.4), "STEEL_DARK", bevel=0.03)
    pc.add_box("door_panel_" + tag, (0.74, dy, 2.45), (0.12, 2.85, 3.85), "ALLIED_BLUE", bevel=0.02)
    for k in range(5):
        pc.add_box("door_rib_%s_%d" % (tag, k), (0.82, dy, 0.95 + 0.72 * k), (0.05, 2.85, 0.14), "ALLIED_BLUE_DARK")
    pc.add_box("door_kick_" + tag, (0.81, dy, 0.62), (0.06, 2.85, 0.20), "HAZARD")
    pc.add_box("door_box_" + tag, (0.86, dy + 1.05, 1.55), (0.10, 0.35, 0.50), "STEEL_LIGHT", bevel=0.02)
    pc.add_box("door_lamp_" + tag, (0.68, dy, 5.07), (0.12, 0.62, 0.14), "CYAN_LIGHT")
    front_window("win_front_" + tag, dy, 5.775, 2.4, 0.95)

for sy in (-1, 1):
    tag = "N" if sy < 0 else "P"
    front_window("win_front_tall_" + tag, sy * 4.95, 3.05, 0.55, 3.1)
    pc.add_box("vent_front_" + tag, (0.64, sy * 4.85, 7.38), (0.14, 0.88, 0.55), "STEEL_DARK", bevel=0.02)
    for k in range(3):
        pc.add_box("vent_slat_%s_%d" % (tag, k), (0.72, sy * 4.85, 7.24 + 0.14 * k), (0.04, 0.76, 0.06), "STEEL_LIGHT")

pc.add_box("pilaster_c", (0.665, 0.0, 3.40), (0.22, 0.55, 5.90), "CONCRETE_LIGHT", bevel=0.03)
for sy in (-1, 1):
    pc.add_box("pilaster_e_" + ("N" if sy < 0 else "P"), (0.665, sy * 5.12, 3.40), (0.22, 0.55, 5.90), "CONCRETE_LIGHT", bevel=0.03)

pc.add_cyl("emblem_disc", (0.72, 0, 7.42), 0.42, 0.14, "ALLIED_BLUE", axis="X", vertices=24)
pc.add_torus("emblem_ring", (0.80, 0, 7.42), 0.42, 0.045, "IVORY_LIGHT", rot=(0, math.radians(90), 0))
pc.add_star("emblem_star", (0.82, 0, 7.42), 0.36, 0.09, "IVORY_LIGHT", points=5, rot=(0, 0, math.radians(90)))

for sx in (-5.2, -3.5, -1.8, -0.1):
    side_window("win_side_p_%s" % str(sx).replace(".", "_"), sx, 5.775, 1.0, 0.95, 1)
    side_window("win_side_n_%s" % str(sx).replace(".", "_"), sx, 5.775, 1.0, 0.95, -1)
for x in (-6.45, -3.05, 0.35):
    for sy in (-1, 1):
        pc.add_box("side_pilaster_%s_%s" % (str(x).replace(".", "_"), "P" if sy > 0 else "N"),
                   (x, sy * (HY + 0.05), 3.95), (0.5, 0.20, 6.9), "CONCRETE_LIGHT", bevel=0.03)

for y in (-2.6, 2.6):
    back_window("win_back_%s" % str(y).replace(".", "_"), y, 5.775, 1.3, 0.95)
pc.add_box("back_door", (-6.80, 0, 1.75), (0.16, 1.7, 2.6), "STEEL_DARK", bevel=0.03)
pc.add_box("back_door_panel", (-6.88, 0, 1.75), (0.08, 1.45, 2.3), "IVORY_DARK", bevel=0.02)

pc.add_box("roof_monitor", (HXC, 0, 9.075), (4.8, 4.0, 0.75), "IVORY", bevel=0.05)
pc.add_box("roof_monitor_band", (HXC, 0, 9.36), (4.92, 4.12, 0.22), "ALLIED_BLUE")
pc.add_box("roof_monitor_cap", (HXC, 0, 9.55), (5.15, 4.35, 0.18), "CONCRETE_DARK", bevel=0.05)
pc.add_box("monitor_win_front", (-0.60, 0, 8.98), (0.10, 3.1, 0.44), "STEEL_DARK", bevel=0.02)
pc.add_box("monitor_glass_front", (-0.55, 0, 8.98), (0.06, 2.9, 0.30), "GLASS")
for sy in (-1, 1):
    pc.add_box("monitor_win_side_" + ("P" if sy > 0 else "N"), (HXC, sy * 2.02, 8.98), (2.7, 0.10, 0.44), "STEEL_DARK", bevel=0.02)
    pc.add_box("monitor_glass_side_" + ("P" if sy > 0 else "N"), (HXC, sy * 2.07, 8.98), (2.5, 0.06, 0.30), "GLASS")

for sy in (-1, 1):
    for sx in (-4.55, -3.05, -1.55):
        tag = "%s_%s" % (str(sx).replace(".", "_"), "P" if sy > 0 else "N")
        pc.add_box("skylight_" + tag, (sx, sy * 3.95, 8.77), (1.05, 0.85, 0.12), "GLASS")
        pc.add_box("skylight_frame_" + tag, (sx, sy * 3.95, 8.70), (1.25, 1.05, 0.08), "STEEL_DARK", bevel=0.02)

for vx, vy in ((-5.85, -4.35), (-0.45, -4.35), (-0.45, 4.35)):
    tag = "%s_%s" % (str(vx).replace(".", "_"), str(vy).replace(".", "_"))
    pc.add_box("roof_vent_" + tag, (vx, vy, 9.02), (1.2, 0.9, 0.62), "GUNMETAL", bevel=0.04)
    pc.add_box("roof_vent_louver_" + tag, (vx, vy, 9.37), (1.0, 0.72, 0.12), "STEEL_DARK", bevel=0.02)
    pc.add_cyl("roof_vent_fan_" + tag, (vx, vy, 9.47), 0.28, 0.10, "STEEL_LIGHT", vertices=12)

cx, cy = -5.85, 4.35
pc.add_cone("stack_base", (cx, cy, 9.05), 0.62, 0.42, 0.70, "STEEL_DARK", vertices=16)
pc.add_cyl("stack", (cx, cy, 10.38), 0.40, 2.75, "STEEL", vertices=16)
for z in (9.85, 10.75, 11.55):
    pc.add_torus("stack_band_%d" % int(z * 100), (cx, cy, z), 0.41, 0.055, "STEEL_DARK")
pc.add_torus("stack_rim", (cx, cy, 11.76), 0.42, 0.08, "STEEL_DARK")
pc.add_cyl("stack_cap", (cx, cy, 11.79), 0.34, 0.08, "BLACK", vertices=16)

rx0, rx1 = -6.82, 0.72
ry = 5.52
for x in (-6.82, 0.72):
    for y in (-5.52, 5.52):
        pc.add_box("rail_corner_%s_%s" % (str(x).replace(".", "_").replace("-", "m"), str(y).replace(".", "_").replace("-", "m")),
                   (x, y, 9.17), (0.08, 0.08, 0.94), "STEEL")
for i in range(11):
    y = -5.52 + 1.104 * i
    for x in (rx0, rx1):
        pc.add_box("rail_post_x%s_%d" % (str(x).replace(".", "_").replace("-", "m"), i), (x, y, 9.17), (0.07, 0.07, 0.94), "STEEL")

for j in range(7):
    x = -6.82 + 1.2567 * j
    for y in (-5.52, 5.52):
        pc.add_box("rail_post_y%s_%d" % (str(y).replace(".", "_").replace("-", "m"), j), (x, y, 9.17), (0.07, 0.07, 0.94), "STEEL")
for x in (rx0, rx1):
    pc.add_box("rail_top_x" + str(x).replace(".", "_").replace("-", "m"), (x, 0, 9.64), (0.07, 11.1, 0.07), "STEEL")
    pc.add_box("rail_mid_x" + str(x).replace(".", "_").replace("-", "m"), (x, 0, 9.22), (0.05, 11.1, 0.05), "STEEL")
for y in (-5.52, 5.52):
    pc.add_box("rail_top_y" + str(y).replace(".", "_").replace("-", "m"), (-3.05, y, 9.64), (7.6, 0.07, 0.07), "STEEL")
    pc.add_box("rail_mid_y" + str(y).replace(".", "_").replace("-", "m"), (-3.05, y, 9.22), (7.6, 0.05, 0.05), "STEEL")

TOWERS = ((4.25, 3.05), (4.25, -1.35))
for ti, (tx, ty) in enumerate(TOWERS):
    tag = "T%d" % ti
    pc.add_cyl(tag + "_foot_ring", (tx, ty, 0.53), 2.55, 0.16, "CONCRETE_DARK", vertices=28)
    pc.add_cyl(tag + "_plinth", (tx, ty, 0.65), 2.40, 0.40, "CONCRETE", vertices=28, bevel=0.04)
    pc.add_cone(tag + "_lower", (tx, ty, 2.55), 2.12, 1.55, 3.40, "CONCRETE_LIGHT", vertices=28)
    pc.add_cone(tag + "_upper", (tx, ty, 6.85), 1.55, 1.95, 5.20, "IVORY", vertices=28)
    pc.add_torus(tag + "_ring_blue", (tx, ty, 4.28), 1.57, 0.10, "ALLIED_BLUE")
    pc.add_torus(tag + "_ring_mid", (tx, ty, 7.00), 1.76, 0.075, "STEEL")
    pc.add_torus(tag + "_rim", (tx, ty, 9.45), 1.95, 0.15, "STEEL_DARK")
    pc.add_cyl(tag + "_throat", (tx, ty, 9.42), 1.84, 0.20, "BLACK", vertices=28)
    pc.add_cyl(tag + "_hub", (tx, ty, 9.66), 0.32, 0.55, "STEEL_LIGHT", vertices=16)
    for k in range(4):
        a = k * math.pi / 2.0 + 0.3
        pc.add_box(tag + "_blade_%d" % k,
                   (tx + math.cos(a) * 0.78, ty + math.sin(a) * 0.78, 9.62),
                   (1.45, 0.30, 0.06), "STEEL", rot=(0, 0, a))
    for k in range(8):
        a = k * math.pi / 4.0
        pc.add_box(tag + "_rib_%d" % k,
                   (tx + math.cos(a) * 2.10, ty + math.sin(a) * 2.10, 1.30),
                   (0.55, 0.26, 1.60), "CONCRETE_DARK", bevel=0.02, rot=(0, 0, a))
    pc.add_box(tag + "_blue_plate", (tx + 1.63, ty - 1.35, 2.35), (0.54, 0.22, 1.5), "ALLIED_BLUE_DARK", rot=(0, 0, math.radians(40)))
    pc.add_box(tag + "_inlet_a", (tx + 1.28, ty + 1.45, 2.15), (0.40, 0.90, 1.5), "STEEL_DARK", bevel=0.03, rot=(0, 0, math.radians(-48)))
    pc.add_box(tag + "_inlet_b", (tx - 0.35, ty - 1.95, 2.15), (0.90, 0.40, 1.5), "STEEL_DARK", bevel=0.03, rot=(0, 0, math.radians(10)))

PZ = 2.62
pc.add_cyl("pipe_feeder", (1.22, 0.85, PZ), 0.34, 1.40, "STEEL", axis="X", vertices=16)
pc.add_cyl("pipe_header", (1.92, 0.85, PZ), 0.34, 4.40, "STEEL", axis="Y", vertices=16)
for sy in (-1.35, 3.05):
    pc.add_sphere("pipe_elbow_%s" % str(sy).replace(".", "_").replace("-", "m"), (1.92, sy, PZ), 0.40, "STEEL_DARK", segments=16, rings=8)
    pc.add_cyl("pipe_branch_%s" % str(sy).replace(".", "_").replace("-", "m"), (3.10, sy, PZ), 0.30, 2.40, "STEEL", axis="X", vertices=16)
pc.add_sphere("pipe_elbow_mid", (1.92, 0.85, PZ), 0.40, "STEEL_DARK", segments=16, rings=8)
for x in (0.95, 1.55):
    pc.add_torus("flange_x_%s" % str(x).replace(".", "_"), (x, 0.85, PZ), 0.36, 0.07, "STEEL_DARK", rot=(0, math.radians(90), 0))
for y in (-0.45, 0.25, 1.55, 2.45):
    pc.add_torus("flange_y_%s" % str(y).replace(".", "_"), (1.92, y, PZ), 0.36, 0.07, "STEEL_DARK", rot=(math.radians(90), 0, 0))
for x, y in ((2.55, -1.35), (3.65, -1.35), (2.55, 3.05), (3.65, 3.05)):
    pc.add_torus("flange_b_%s_%s" % (str(x).replace(".", "_"), str(y).replace(".", "_").replace("-", "m")),
                 (x, y, PZ), 0.32, 0.065, "STEEL_DARK", rot=(0, math.radians(90), 0))
pc.add_box("pipe_support_feeder", (1.25, 0.85, 1.46), (0.55, 0.55, 2.02), "CONCRETE", bevel=0.03)
for y in (-1.35, 3.05):
    pc.add_box("pipe_support_%s" % str(y).replace(".", "_").replace("-", "m"), (3.05, y, 1.41), (0.50, 0.85, 1.92), "CONCRETE", bevel=0.03)
for y in (-1.35, 3.05):
    pc.add_cyl("valve_stem_%s" % str(y).replace(".", "_").replace("-", "m"), (2.30, y, PZ + 0.36), 0.05, 0.42, "STEEL_LIGHT", vertices=10)
    pc.add_torus("valve_wheel_%s" % str(y).replace(".", "_").replace("-", "m"), (2.30, y, PZ + 0.60), 0.24, 0.05, "ORANGE")
    pc.add_cyl("valve_spoke_%s" % str(y).replace(".", "_").replace("-", "m"), (2.30, y, PZ + 0.60), 0.035, 0.44, "ORANGE", axis="X", vertices=8)

pc.add_box("transformer_pad", (2.55, -4.85, 0.51), (4.30, 1.90, 0.12), "CONCRETE_LIGHT", bevel=0.03)
pc.add_box("pad_hazard_front", (2.55, -5.80, 0.50), (4.30, 0.07, 0.10), "HAZARD")
for tx in (1.55, 3.25):
    tag = "XF%d" % int(tx * 10)
    pc.add_box(tag + "_body", (tx, -4.80, 1.245), (1.10, 0.92, 1.35), "STEEL", bevel=0.04)
    pc.add_box(tag + "_lid", (tx, -4.80, 1.98), (1.22, 1.02, 0.12), "STEEL_DARK", bevel=0.02)
    pc.add_box(tag + "_skid", (tx, -4.80, 0.64), (1.24, 1.04, 0.14), "STEEL_DARK", bevel=0.02)
    for dx in (-0.40, -0.20, 0.0, 0.20, 0.40):
        for sy in (-1, 1):
            pc.add_box(tag + "_fin_%s_%s" % (str(dx).replace(".", "_").replace("-", "m"), "P" if sy > 0 else "N"),
                       (tx + dx, -4.80 + sy * 0.50, 1.25), (0.08, 0.12, 1.05), "STEEL_DARK")
    pc.add_box(tag + "_plate", (tx + 0.565, -4.80, 1.42), (0.03, 0.34, 0.24), "HAZARD")
    for dx in (-0.32, 0.0, 0.32):
        pc.add_cyl(tag + "_bush_%s" % str(dx).replace(".", "_").replace("-", "m"), (tx + dx, -4.80, 2.16), 0.075, 0.28, "STEEL_LIGHT", vertices=10)
        for k, zz in enumerate((2.10, 2.21, 2.32)):
            pc.add_cyl(tag + "_skirt_%s_%d" % (str(dx).replace(".", "_").replace("-", "m"), k),
                       (tx + dx, -4.80, zz), 0.125, 0.055, "IVORY_LIGHT", vertices=12)
        pc.add_sphere(tag + "_cap_%s" % str(dx).replace(".", "_").replace("-", "m"), (tx + dx, -4.80, 2.44), 0.075, "STEEL_LIGHT", segments=10, rings=6)

pc.add_box("control_cabinet", (4.55, -4.85, 1.09), (0.62, 0.62, 1.04), "STEEL_LIGHT", bevel=0.04)
pc.add_box("control_cabinet_door", (4.87, -4.85, 1.12), (0.05, 0.46, 0.80), "STEEL", bevel=0.02)
pc.add_box("control_cabinet_plate", (4.90, -4.85, 1.38), (0.03, 0.28, 0.16), "ALLIED_BLUE")
pc.add_box("cable_tray", (2.35, -5.45, 0.55), (3.60, 0.22, 0.09), "GUNMETAL")
for x in (1.0, 2.2, 3.4):
    pc.add_box("cable_tray_post_%s" % str(x).replace(".", "_"), (x, -5.45, 0.51), (0.12, 0.30, 0.14), "STEEL_DARK")
pc.add_box("control_conduit_a", (4.55, -5.25, 0.70), (0.14, 0.36, 0.14), "STEEL_DARK")
pc.add_cyl("control_conduit_b", (4.20, -4.85, 0.80), 0.08, 0.70, "STEEL_DARK", axis="X", vertices=10)

for bx, by in ((1.75, -1.15), (1.75, 1.15), (1.75, 4.65)):
    tag = "%s_%s" % (str(bx).replace(".", "_"), str(by).replace(".", "_").replace("-", "m"))
    pc.add_cyl("bollard_" + tag, (bx, by, 0.80), 0.11, 0.70, "STEEL_DARK", vertices=12)
    pc.add_cyl("bollard_tip_" + tag, (bx, by, 1.18), 0.115, 0.14, "HAZARD", vertices=12)

out = pc.finish_asset("a_power_plant", top=True)
scene = bpy.context.scene
mins, maxs = pc._mesh_bounds()
center = (mins + maxs) * 0.5
dims = maxs - mins
direction = pc.Vector((0.95, -1.15, 0.82)).normalized()
cam = scene.camera
cam.location = center + direction * (max(dims) * 3.0 + 8.0)
cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.ortho_scale = max(dims.x, dims.y, dims.z, 1.0) * 1.72
scene.render.filepath = os.path.join(out, "preview.png")
bpy.ops.render.render(write_still=True)
print("OUT", out)
