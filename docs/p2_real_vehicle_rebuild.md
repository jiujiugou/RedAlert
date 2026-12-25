# P2 写实重建（P0 质感）+ 骨骼绑定

> 面向执行 agent 的作业规范，同时作为最终交付文档。最后更新：2026-12-25。

## 1. 背景与目标

`data/ra2_assets/p2_3d` 共 66 个素材：

| 类别 | 数量 | 现状 | 本次动作 |
|---|---:|---|---|
| 建筑 building | 15 | 已是 P0 风格写实模型 | 不动 |
| 步兵 infantry | 4 | 已是 P0 风格写实模型，平滑蒙皮（18 骨） | 不动（验收即可） |
| 载具/飞行器（体素占位） | 47 | `VXL_RGB_*` 体素材质、无真实分件 | **全部按 P0/P1 设计语言重建为高质感硬表面模型，并刚性绑定** |

参考基准：
- 视觉基准：`data/ra2_assets/p0_3d/<id>/preview.png`（如 `a_medium_tank`、`a_apc`、`s_heavy_tank`、`a_war_factory`）。
- 同类已重建样本：`data/ra2_assets/p1_3d/<id>/preview.png`（车辆 `apoc/mtnk/fv/harv/amcv`，舰船 `aegis/dest/carrier/hyd`，飞行器 `zep/shad/beag/orca/schp/disk`，已重建的出租车 `p2_3d/taxi`）。
- 原体素外形参考（**构建会被覆盖，先看这里**）：`.workbuddy/tmp/p2build/vox_ref/<id>_preview.png` 与 `<id>_top.png`。

## 2. 技术约定（必须遵守）

- 建模工具：`data/ra2_assets/tools/p2_veh_kit.py`（在 `p1_veh_kit.py` 基础上扩展了民用/城市色板与常用总成），底层为 `p0_common.py`。
  - 只使用色板材质名（如 `STEEL_DARK`、`TAXI_YELLOW`、`GLASS_DARK`、`CHROME` …）；不允许贴图。
  - 坐标：**+X 车头/机头，+Z 向上，底面落在 Z=0，水平居中于原点**。1 单位 = 1 米。
  - 每个零件必须按所属骨骼命名（见 §3），否则绑定会归到 `body`。
  - 保存：`finish("<id>")`（来自 `p2_veh_kit`，写入 `data/ra2_assets/p2_3d/<id>/`：`.blend/.glb/preview.png/top.png`，自动删 `.blend1`）。
    **不要用 `p1_veh_kit.finish`**（会写进 p1_3d）。
- 目标尺寸：`data/assets/asset_inventory.json` 里的 `dimensions_m`（x=车长、y=车宽/翼展、z=车高），即原体素包围盒。允许 ±15% 左右；桅杆/天线/旋翼/炮口等外凸件最多外扩 ~20%（验收脚本 `p2_audit.py` 阈值 22%，超过会报 `DIM`）。**不要为了凑高度砍外形，也不要任意放大。**
- 质感标准（对齐 P0/P1）：
  - 硬表面倒角分件：每个大件由若干箱体/圆柱/放样/车削拼装，圆润倒角 `bevel 0.02–0.06`；单资产一般 80–300 个零件。
  - 层次：车壳放样（`hull`/`hull8`/`loft` 梯形截面）+ 玻璃舱（`greenhouse` 或自建玻璃放样）+ 保险杠/格栅/灯组/后视镜/门缝/把手/牌照/排气/备胎/行李架等细节 + 车轮（`wheel(..., torus=True)` 或自建轮毂）+ 底部底盘。
  - 忠于体素参考的**轮廓、配色、阵营特征**（消防车红+银、救护车白+红十字、警车黑白+红蓝警灯、校车黄、军车橄榄/沙色、盟军蓝/苏军红、尤里紫等），但细节按真实载具逻辑补全。
- 并行与验证工具：
  - 批量构建：`D:/Python/python.exe data/ra2_assets/tools/p2_build_runner.py <脚本名.py> <id,id,...> [并发数]` → 每行 `OK/FAIL <id> <秒> <错误摘要>`；日志 `.workbuddy/tmp/p2build/<id>.log`。
  - 单资产：`"D:/Blender/blender.exe" --background --python data/ra2_assets/tools/<脚本名>.py -- --only <id...>`；脚本必须支持 `-- --only a,b`，单个失败打印 `BUILD_FAIL <id>` 并继续。
  - 绑定：`"D:/Blender/blender.exe" --background --python data/ra2_assets/tools/p2_rig_veh_real.py -- <id...>` → `RIG_DONE <id> bones=N groups=M verts=V`；失败 `RIG_FAIL`。
  - 验收：`D:/Python/python.exe data/ra2_assets/tools/p2_audit.py <id,id,...>` → 每资产一行，`PROBLEMS: 0` 才算干净（检查：非体素材质、有 skin、刚性绑定混合权重 0%、五件套齐全、尺寸比例）。

## 3. 骨骼命名契约（刚性蒙皮：一个零件 → 一根骨骼）

`p2_rig_veh_real.py` 按**对象名前缀**映射骨骼（忽略大小写）：

| 对象名前缀 | 骨骼 | 说明 |
|---|---|---|
| `body_*`（默认） | `body` | 车体/炮塔座以外的全部主结构 |
| `wheel_L0_*` `wheel_R0_*` … `wheel_L1_*` | `wheel_L0` / `wheel_R0` / `wheel_L1` … | 轮轴编号 0=前轴，1=后轴，依此类推；`data/ra2_assets/tools` 里的 `wheel("wheel_L0", ...)` 会生成 `wheel_L0_tire/_rim/_hub/_b*`，自动归组 |
| `track_L_*` / `track_R_*` | `track_L` / `track_R` | 由 `p2_veh_kit.track("track", "L", ...)` 等直接生成；履带总成（履带板+负重轮+主动轮+诱导轮）全部进这一根骨 |
| `wheel_sprocket_L_*` / `wheel_sprocket_R_*` | `sprocket_L` / `sprocket_R` | 如需单独转主动轮（一般不用，留空即可） |
| `turret_*` | `turret` | 炮塔/回转平台/挖掘臂（除 `turret_gun_*` 外） |
| `turret_gun_*`（或 `body_gun*`） | `gun` | 主炮/炮管/挖掘斗；`turret_gun_l*` → `gun_L`，`turret_gun_r*` → `gun_R`，父骨为 `turret`（有则）否则 `body` |
| `rotorF_*` | `rotorF` | 主旋翼（水平旋翼盘）；固定翼螺旋桨也可用它（见 `prop_*`） |
| `rotorR_*` | `rotorR` | 尾桨（绕 Y 轴转） |
| `prop_*` | `prop` | 螺旋桨盘（绕 X 轴转，所有 `prop_*` 共用一根骨） |

要点：
- `gun()` 生成的对象名形如 `turret_gun_sleeve` / `turret_gun_barrel` / `turret_gun_muzzle` …，只要前缀 `turret_gun` 即可；主旋翼用 `rotor("rotorF", x, y, z, radius, ...)` 生成 `rotorF_hub/_blade*`。
- 履带车辆的**所有行走机构**都命名 `track_L_*` / `track_R_*`（`track()` 已满足；履带上的负重轮对象名是 `wheel_L_r0_*` 等，也会被映射到 `wheel_*` —— 注意：若不想单独给负重轮骨骼，把 `track()` 的输出前缀改为 `track_L` 即可，`track()` 内部生成名是 `track_{tag}_*` 与 `wheel_{tag}_r{i}_*`；后者会映射成 `wheel_L0` 等独立骨，也可接受，但为了控制骨数量建议履带车辆只用 `track_L/track_R` 两根，不要额外出现 `wheel_*`）  
  → 操作方式：`track("track", "L", ...)` 里的负重轮名字是 `wheel_L_r0_tire` → 映射到 `wheel_L0`。若你希望履带总成只有 `track_L/track_R` 骨，可在调用 `track()` 后不额外处理（多出几根负重轮骨不影响验收），但**同一侧 `track_L` 必须存在**。
- 直升机：机身 `body_*`，主旋翼 `rotorF_*`，尾桨 `rotorR_*`；固定翼螺旋桨机用 `prop_*`；喷气机不需要旋转骨（全 `body_*`）。
- 挖掘机/工程车：下车体+履带 `track_*`，回转台 `turret_*`，动臂+铲斗 `turret_gun_*`（或把动臂放 `turret_arm_*`→归 `turret`、铲斗 `turret_gun_bucket*`→归 `gun`）。
- 舰船：船体/上层建筑 `body_*`；有炮塔/舰炮的可选 `turret_*` + `turret_gun_*`；无活动件则只需 `body`（armature 仍有 root/body）。
- 所有零件 **不允许**凭空出现别的骨骼名；未知前缀会被归到 `body`。

## 4. 分组与目标尺寸

| 组 | 脚本 | 资产（id：名称 | 目标 长×宽×高 m） |
|---|---|---|
| A cars_a | `p2_veh_cars_a.py` | car 汽车 3.83×1.58×1.25；cop 警车 3.83×1.58×1.42；taxi 计程车 3.08×1.25×0.92（**已完成，范例**）；ycab 黄色计程车 3.25×1.33×1.33；bcab 黑色计程车 3.25×1.33×1.33；euroc 汽车 3.17×1.42×1.33；stang 汽车(跑车) 3.58×1.58×1.00；limo 豪华轿车 6.08×1.58×1.33；wini 休旅车 2.50×1.17×1.33 |
| B cars_b | `p2_veh_cars_b.py` | suvb 汽车(SUV) 3.42×1.50×1.42；suvw 汽车(SUV) 3.42×1.50×1.42；pick 小货车(皮卡) 4.67×1.58×2.08；ptruck 小货车 3.83×1.42×1.50；doly 摄影车 2.25×0.92×1.75；jeep 军用吉普/卡车 3.75×1.67×1.58；propa 宣传车 4.83×1.58×2.25 |
| C trucks | `p2_veh_trucks.py` | ambu 救护车 4.58×1.67×1.83；bus 校车 6.08×2.17×1.92；ddbx 双层巴士 4.58×1.50×2.17；ftrk 救火车 5.25×1.92×2.00；trucka 卡车 4.00×1.75×1.75；truckb 卡车（载货） 4.67×1.58×2.08；cblc 有轨电车 4.17×1.25×2.00 |
| D indus | `p2_veh_indus.py` | cmon 超时空采矿车 5.00×2.42×2.83；smon 超时空采矿车（未装载） 5.00×2.42×2.83；cona 挖土机 4.25×2.00×3.17；horv 武装采矿车 5.25×2.25×3.17；howi 榴弹炮 5.33×2.58×2.67；utnk 未使用坦克 4.17×2.83×1.67；xcomet 位置标定器 4.17×2.83×1.67 |
| E naval | `p2_veh_naval.py` | cdest 海岸巡防艇 8.58×3.83×3.58；cruise 游轮 14.67×2.83×3.75；tug 拖船 5.42×1.67×2.42；vlad 维拉迪摩指挥舰 10.08×3.58×4.00 |
| F helis | `p2_veh_air_helis.py` | apache 阿帕奇 4.00×1.08×1.00；hind 雌鹿运输直升机 7.25×7.00×2.67；schd 武装直升机 7.75×4.25×4.17；cmisl 飞弹 2.67×0.67×0.58；dmisl 飞弹 2.83×1.00×1.00；v3rocket V3 火箭 5.50×1.50×1.67 |
| G planes | `p2_veh_air_planes.py` | asw 鹗式运输机 2.92×3.83×1.67；bpln 米格战机 5.83×3.58×1.42；cargoplane 运输机 7.25×9.42×2.67；civp 民航机 7.25×9.42×2.67；hornet 黄蜂 2.25×2.08×0.83；pdplane 运输机 7.25×9.42×2.67；spyp 侦察机 6.67×9.58×1.75 |

补充角色说明（以体素预览图为准，先看图再动手）：
- `apache`：长机身+窄短旋翼（体素原样，旋翼别做成 3m 大桨，≤1.3m 翼展）、串列座舱、机头机炮、短翼挂架、起落架；主旋翼 `rotorF_*`，尾桨 `rotorR_*`。
- `hind/schd`：双/单旋翼武装直升机，`hind` 体素较大（7.25×7.0），`schd` 顶部有雷达/短翼挂架；均含 `rotorF_*`、`rotorR_*`、可选 `turret_gun_*`（机头炮）。
- `cmisl/dmisl`：巡航导弹/反舰导弹（弹体+助推器+尾翼），小尺寸；`v3rocket`：V3 火箭（竖立或平放由体素参考决定，体素预览是平放弹体+尾翼+弹头），可只做 `body_*`，或把弹体做成 `body_*` + 尾部 `prop_*`（不必）。
- `asw`（鹗式运输机）：黄色倾转旋翼/运输机（看体素参考：黄色机身、蓝黑细节，是盟军运输机风格），`bpln` 米格（红/灰战机，三角翼/后掠翼）、`hornet`（小黄蜂舰载机，橙/蓝）、`spyp`（U2 式高空侦察机，细长机身+大展弦比机翼，红白/灰）、`cargoplane`/`pdplane`（同一 7.25×9.42×2.67 运输机机体，鹗式/运输机——两者体素外观可能不同，各自看参考）、`civp` 民航客机（白/灰机身+蓝条）。
- `utnk`/`xcomet`：体素相同尺寸；`utnk` 为未使用坦克/双管或防空型，`xcomet` 为位置标定器（看体素：带红色/蓝色设备箱的履带车），按参考建；均带 `track_L/R` + `turret`/`turret_gun`（若体素有炮塔）。
- `cmon/smon` 超时空采矿车（盟军蓝/黄+紫）、`horv` 武装采矿车（苏军红/灰，重型履带+前铲/炮）、`howi` 自行榴弹炮（长身管、履带）、`cona` 挖土机（黄+黑履带+大臂+铲斗）。
- `cblc` 有轨电车（红白，车顶集电杆，可用 `body_*` + 4 轮 `wheel_L0/R0/L1/R1`）。
- `ddbx` 双层巴士（红）；`bus` 校车（黄）；`ambu` 救护车（白+红十字+红条）；`ftrk` 消防车（红+银色设备+警灯）；`jeep`（军绿吉普/小卡车，敞篷+防滚架+备胎）。
- `propa` 宣传车（车顶一排大喇叭/音响箱）；`doly` 摄影车（小尺寸双轮/四轮推车+摄影机/摇臂）；`ptruck` 小货车；`pick` 皮卡带货物箱（体素参考）；`truckb` 带篷货箱卡车；`trucka` 平板卡车。
- 舰船：`cdest` 蓝/白海岸巡防艇（体素含蓝黄细节）；`cruise` 白色游轮（多层甲板+烟囱+救生艇）；`tug` 拖船（红黑船体+驾驶室+烟囱）；`vlad` 维拉迪摩指挥舰（红/灰战舰，主炮+防空炮+桅杆，可 `turret_*`+`turret_gun_*`）。
- 所有"可动件"：炮管 `turret_gun_*`、炮塔 `turret_*`、车轮 `wheel_*`、履带 `track_*`、旋翼 `rotorF/rotorR`、螺旋桨 `prop_*`；其余全部 `body_*`。

## 5. 每个资产的作业循环（必须按序）

1. **看参考**：`ViewImage` 看 `.workbuddy/tmp/p2build/vox_ref/<id>_preview.png`、`<id>_top.png`；再看同类 P0/P1 成品 `data/ra2_assets/p1_3d/<相似id>/preview.png`（找不到就看 `p0_3d` 的邻近类别，如 `a_apc`、`s_heavy_tank`、`a_harvester` 等）。
2. 在组脚本里写 `build_<id>()`，开头 `pc.reset_scene()`，结尾 `finish("<id>")`，注册到 `BUILDERS`。可用脚本底部 `main()` 模板（`--only`）。
3. 语法检查 `D:/Python/python.exe -m py_compile data/ra2_assets/tools/<组脚本>.py`。
4. 并行构建 `D:/Python/python.exe data/ra2_assets/tools/p2_build_runner.py <组脚本> <ids> 4~6`；失败看 `.workbuddy/tmp/p2build/<id>.log` 末尾 traceback 修复重跑。
5. `ViewImage` 看 `<id>/preview.png`（必要时 `top.png`）。对照体素参考检查：轮廓、比例、配色、标志性部件（喇叭、云梯、炮管、旋翼、旗帜/条纹…）。**明显不对（缺件/比例崩坏/悬空/穿模/太素）必须改到过关**，一般每台 1–3 轮迭代；某轮只重跑该 id。
6. 绑定：`p2_rig_veh_real.py -- <ids>` → 确认 `RIG_DONE`；`ViewImage` 看 `rig_pose.png`（炮塔/炮管/车轮/旋翼有动作即绑定生效；舰船可能无动作，只需 `RIG_DONE`）。
7. 验收：`D:/Python/python.exe data/ra2_assets/tools/p2_audit.py <ids>` → `PROBLEMS: 0`。若报 `DIM`，调外形尺寸（不是删细节）；`NOT-RIGID`/`NO-SKIN` 说明漏绑；`VOXEL` 说明没重建成或 glb 没覆盖。
8. 全部完成后，回报：脚本路径、逐资产一句话（造型要点 + 骨骼数）、audit 结果、遗留问题。

## 6. 红线

- 只写自己的组脚本（`p2_veh_cars_a.py` 由 cars_a 组负责；taxi 已作为范例存在，可复用其写法但不要破坏 taxi）。**不要改** `p2_veh_kit.py`/`p1_veh_kit.py`/`p0_*.py`/`p2_rig_veh_real.py`/`p2_audit.py`/`p2_build_runner.py`；需要额外辅助函数就在自己脚本里定义。
- 不要动别人的资产目录（`data/ra2_assets/p2_3d/<其他 id>`），不要碰 `p0_3d`/`p1_3d`/`p3_3d`。
- 不要跑 `tools/build_frozen_inventory.py`、不要 git commit/push、不要改 docs（收尾统一做）。
- 构建前先看原体素参考（预览会被新渲染覆盖；`.workbuddy/tmp/p2build/vox_ref/` 是备份，只读）。
- 不要用贴图/图片材质；不要引入 Blender 外部插件；背景运行必须用 `--background`。

## 7. 已知问题与提示

- Blender 5.3，单资产构建 15–90 秒；多进程并发 4–6 路比较稳（机器 8 核）。
- `p2_veh_kit` 导出的 `finish` 已指向 `p2_3d` 并自动删 `.blend1`。
- `wing()` 生成菱形截面翼型沿 Y 放样：`sections = [(y, x_le, x_mid, x_te, z_mid, thickness), ...]`，**y 要带正负号**（左右翼各一次）。
- `tube_loft()` 沿 X 放椭圆机身：`station=(x, cy, cz, ry, rz)`。
- `lathe()` 绕 Z 车削：`profile=[(radius, z), ...]`，配合 `loc/rot`。
- 车轮用 `wheel("wheel_L0", x, y, z, r, w, side, rim=..., hub=..., torus=True)`；`torus=True` 胎体更圆润，胎半径不要超过目标高度的一半（车身底面一般离地 0.2–0.35）。
- 玻璃用 `GLASS_DARK`（深蓝黑）或 `GLASS_LIGHT`；`greenhouse()` 可快速生成轿车玻璃舱（见 taxi 范例）。
- 螺旋桨飞机：`prop("prop", x, y, z, radius, blades=3, ...)` 生成 `prop_*`；喷气机用 `jet_engine()`；直升机主旋翼 `rotor("rotorF", ...)`。
- 车灯：`headlight()` 为前灯（+X 朝向），`taillight()` 为尾灯（-X 朝向），`lightbar()` 警灯，`rooflight_taxi()` 出租车顶灯。
- 每台资产构建后 `preview.png` 自动 800×600、`top.png` 800×800；渲染用 Workbench studio+MATERIAL+cavity，颜色即 `diffuse_color`。
- 若某资产体素参考尺寸与"真实感"冲突（如 apache 旋翼短、cruise 很窄），**以包围盒尺寸为准**，把比例做协调即可。


## 8. 完成记录（2026-12-25，7 个并行 agent 组）

- 47/47 体素占位已重建为 P0 质感硬表面模型并刚性绑定；`p2_audit.py` 全量（51 个非建筑 P2 资产：47 重建 + 4 步兵）`PROBLEMS: 0`；`data/ra2_assets/p2_3d` 内无 `VXL_RGB_*` 材质、无 `.blend1`。
- 分组产出脚本（均在 `data/ra2_assets/tools/`）：

  | 组 | 脚本 | 资产 |
  |---|---|---|
  | cars_a | `p2_veh_cars_a.py` | car, cop, taxi, ycab, bcab, euroc, stang, limo, wini（9） |
  | cars_b | `p2_veh_cars_b.py` | suvb, suvw, pick, ptruck, doly, jeep, propa（7） |
  | trucks | `p2_veh_trucks.py` | ambu, bus, ddbx, ftrk, trucka, truckb, cblc（7） |
  | indus | `p2_veh_indus.py` | cmon, smon, cona, horv, howi, utnk, xcomet（7） |
  | naval | `p2_veh_naval.py` | cdest, cruise, tug, vlad（4） |
  | air_helis | `p2_veh_air_helis.py` | apache, hind, schd, cmisl, dmisl, v3rocket（6） |
  | air_planes | `p2_veh_air_planes.py` | asw, bpln, cargoplane, civp, hornet, pdplane, spyp（7） |

- 绑定结果（`p2_rig_veh_real.py`，47 台全部重跑）：轿车/皮卡/卡车/巴士 6 骨（root/body/4 轮）；履带车与采矿车 20–22 骨（body/track_L/R + 负重轮 + 主动轮/诱导轮 + turret/gun）；舰船 2–5 骨（cruise/tug 仅 body；cdest turret+gun；vlad turret+gun_L/R）；直升机 5 骨（body/gun/rotorF/rotorR）；导弹/火箭 2 骨；飞机 2–4 骨 + 每台发动机一根 `prop_*` 骨（asw spyp：prop_L/R；cargoplane pdplane：prop_AL/BL/AR/BR；civp 无桨骨）。
- 绑定脚本改进：`p2_rig_veh_real.py` 把 `prop_<tag>_*` 按发动机分组为独立骨，修掉了多处螺旋桨共用一根骨时 rig_pose 里“绕圈公转”的问题（asw/cargoplane/spyp/pdplane 已重建并重新绑定）。
- 尺寸：全部落在目标包围盒 +0%~+19%（超出来自后视镜、天线、顶灯、桅杆、旋翼等外凸件；`p2_audit` 阈值 22%）。`data/assets/asset_inventory.json` 与 `docs/asset_inventory.csv` 已按新 GLB 重建（`rigged=170`、`dimension_errors=0`）。
- 与体素简报的小偏差：`spyp` 体素实为双涡桨预警机（机背雷达罩），非 U-2；`civp` 体素与 cargoplane 同型深色机，按“民航机”做成白蓝客机 + 4 涡扇；`pdplane` 体素与 cargoplane 逐面相同，改橄榄绿 + 红星区分。
- 说明：`data/ra2_assets/p2_3d/` 在 `.gitignore` 内，产物不入库，脚本可完整复现；未提交 git；未跑 dotnet/Godot 运行时测试；P2 的 15 个建筑和 4 个步兵未改动。体素参考备份在 `.workbuddy/tmp/p2build/vox_ref/`（临时目录）。
