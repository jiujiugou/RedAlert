# P1 载具/飞行器高质感重建方法（对齐 P0 设计语言）

状态：40/40 完成（2026-12-25）。P1 剩余 40 个 VXL 体素占位素材已全部替换为 P0 风格手工建模素材。

## 1. 设计方法来源（从 P0 里找到的方法）

P0 不是贴图/写实渲染，而是一套**程序化硬表面建模 + 平涂调色板 + 统一展示**的管线：

| P0 文件 | 作用 | 在本轮重建中的角色 |
|---|---|---|
| `data/ra2_assets/tools/p0_common.py` | 调色板 `PALETTE`、材质 `make_material`、基本体 `add_box/add_cyl/add_cone/add_sphere/add_torus/add_star`、渲染 `finish_asset`（Workbench studio 光 + MATERIAL 颜色 + 正交 3/4 预览 + 顶视图） | 直接复用，未改动；只在运行时扩展调色板（紫/金/海军蓝/甲板灰等派系色） |
| `data/ra2_assets/tools/p0_veh_allied.py` / `p0_veh_other.py` | P0 载具的建模语法：`box/cyl/beam/tube/slope_plate` 组合、履带 `track_loop`、轮组 `wheel_torus/road_wheel`、细节件 `rivets/hatch/grille/exhaust` | 提炼成通用套件 `p1_veh_kit.py` |
| `data/ra2_assets/tools/p0_rig_common.py` / `p0_rig_vehicle.py` | 分件命名 → 骨架（root/body/turret/gun/wheels/tracks）→ 刚性权重 → `rig_pose.png` | 改写为按前缀自动映射的 `p1_rig_veh_real.py` |

P0 风格的要点（也就是"高质感"的来源）：

1. **形体先于细节**：车体用梯形截面 `hull/new hull8` 放样得到倾斜装甲/船壳，炮塔是倒角箱体+顶板+防盾，而不是方块堆叠。
2. **每件都倒角**：所有箱体 0.02–0.26 m 的 1–2 段 Bevel，Workbench 的 cavity/曲率着色会把棱线打亮。
3. **分件命名驱动绑定**：`body_* / turret_* / turret_gun_L/R / track_L/R / wheel_L0 / rotorF` 前缀既是层级也是骨骼依据。
4. **克制的调色板**：阵营主色（盟军 KHAKI+ALLIED_BLUE、苏军 STEEL/OLIVE+CRIMSON、尤里 PURPLE+BRASS）+ 功能色（GLASS/CYAN/ORANGE/HAZARD），金属度与粗糙度来自 `p0_common` 表。
5. **同一套构图**：`finish_asset` 输出 `preview.png / top.png`，渲染参数与 P0 完全一致，混排时不跳戏。

## 2. 新增工具

| 文件 | 说明 |
|---|---|
| `data/ra2_assets/tools/p1_veh_kit.py` | 载具套件：`B/C/K/S/T/ST/tube/beam` 包装、`loft/hull/hull8/tube_loft/wing/lathe` 放样、`wheel/track` 行走机构、`gun` 炮管（套筒+抽气+炮口制退器）、`hatch/grille/crate/antenna/headlight/exhaust/rotor` 细节件、`finish()` 输出到 `p1_3d/<id>/` |
| `data/ra2_assets/tools/p1_real_veh_tanks.py` | 履带坦克 A1：apoc, htnk, mtnk, ltnk, ttnk, ytnk |
| `data/ra2_assets/tools/p1_real_veh_tanks2.py` | 履带/重型 A2：mgtk, sref, tele, tnkd, cmin, harv, smin, bfrt, mind |
| `data/ra2_assets/tools/p1_real_veh_wheel.py` | 轮式/半履带 B：amcv, smcv, pcv, dtruck, fv, v3, htk, robo, caos |
| `data/ra2_assets/tools/p1_real_veh_naval.py` | 舰船/两栖 C：aegis, dest, dred, sub, bsub, carrier, hyd, lcrf, sapc, yhvr |
| `data/ra2_assets/tools/p1_real_veh_air.py` | 飞行器 D：disk, beag, orca, shad, schp, zep |
| `data/ra2_assets/tools/p1_rig_veh_real.py` | 前缀驱动骨架绑定 + `rig_pose.png` |

## 3. 复现

```powershell
# 单资产 / 逗号批量（Blender 5.3，后台）
D:/Blender/blender.exe --background --python data/ra2_assets/tools/p1_real_veh_tanks.py -- --only apoc
D:/Blender/blender.exe --background --python data/ra2_assets/tools/p1_real_veh_naval.py -- --only aegis,dest,carrier
# 绑定（必须紧跟建模；会合并为 <id>_body 并重写 glb/blend/rig_pose.png）
D:/Blender/blender.exe --background --python data/ra2_assets/tools/p1_rig_veh_real.py -- apoc htnk
# 刷新冻结清单
D:/Python/python.exe tools/build_frozen_inventory.py
```

每个资产目录产出与 P0 相同的 5 件套：`<id>.blend / <id>.glb / preview.png / top.png / rig_pose.png`（无 `.blend1`）。
`data/ra2_assets/p1_3d/` 在 `.gitignore` 中，产物不入库；脚本入库即可完整复现。

## 4. 结果与偏差

- 40/40 由单网格 `VXL_RGB_*` 体素替换为多部件平涂材质模型（每台 50–300 个命名部件），GLB 含 1 个 skin（刚性权重）。
- 尺寸按原 VXL 包围盒对齐（`data/assets/asset_inventory.json` 已重建，`dimension_errors=0`，`rigged=167` 不变）；允许天线/桅杆/炮口/螺旋桨比旧包围盒外扩 5–18%。
- 原 `p1_vxl_convert.py` 保留：需要对照或回退体素版本时可直接重转。


## 5. P1 全量骨骼绑定验收（126 资产，2026-12-25 补完）

规则：**人物 = 平滑蒙皮，载具/飞行器 = 刚性蒙皮**（与 P0 `p0_rig_smooth.py` / `p0_rig_vehicle.py` 一致）。

| 类别 | 数量 | 绑定方式 | 脚本 | 验收 |
|---|---:|---|---|---|
| 步兵 infantry | 27 | 平滑：身体部件合并后骨骼权重自动绑定（关节处多骨混合），头部/手/靴/武器/腰带等装备刚性 1.0 | `p0_rig_smooth.py`（P1 复用 `p1_real_inf_lib.finish_one`） | 27/27 含混合权重（GLB 混合顶点占比 4.1%–14.7%，P0 基准 a_rifleman 12.1%） |
| 载具 vehicle（38 台重建 + dlph/dron/sqd 3 台既有写实模型） | 41 | 刚性：每个部件整体 1.0 权重绑到 1 根骨骼（body/turret/gun_L/R/track_L/R/wheel/…；dp 生物/机械为功能分件骨） | `p1_rig_veh_real.py`（前缀映射）、`p1_rig_nature_real.py`（dlph/dron/sqd） | 41/41 单一骨骼权重 |
| 飞行器 aircraft（beag, orca） | 2 | 刚性 | `p1_rig_veh_real.py` | 2/2 刚性 |

- 修复项 1：`yuri` / `yuripr` 的 Blender bone-heat 自动权重求解返回全零，旧流程退化为“最近骨骼”纯刚性填充（混合顶点 0%）。新增 `p1_rig_inf_smooth_fix.py`：重建未绑定模型后重试自动权重，仍失败则对可变形身体顶点做确定性平滑回退（到最近 2 根变形骨段的距离反比^8 权重，次权重 <8% 剪枝，归一化），装备仍刚性。修复后混合顶点占比 yuri 5.4% / yuripr 5.0%（与 boris 4.1%、deso 4.5% 同档），`rig_pose.png` 关节自然弯曲。
- 修复项 2：`dlph`（海豚 5 骨：body/tail/pectoral_N/P）、`dron`（恐怖机器人 13 骨：body/drill/claw_N/P/femur×4/tibia×4）、`sqd`（巨型乌贼 12 骨：body/tentacle_00..09）此前完全无骨架，现按刚性分件绑定并输出 `rig_pose.png`。
- 审计脚本结果：`data/ra2_assets/tools/p1_rig_report_real.json`（infantry 27/27 smooth、vehicle 41/41 rigid、aircraft 2/2 rigid，problems=0）。
- `data/assets/asset_inventory.json` 重建：`rigged=170`、`dimension_errors=0`。
