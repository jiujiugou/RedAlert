# P3 写实重建（P0 质感）+ 角色骨骼绑定

> 面向执行 agent 的作业规范，同时作为最终交付文档。

## 1. 背景与目标

`data/ra2_assets/p3_3d` 共 342 个素材：

| 类别 | 数量 | 现状 | 本次动作 |
|---|---:|---|---|
| 建筑 building | 309 | 绝大多数是从缩略图反推的 `MAT_P3Q_*` 色块阶梯占位体；唯一例外 `cawash13` 已是 P0 级成品 | **按 P0 平涂硬表面建筑风格全部重建**（`cawash13` 保留不动）；建筑无骨骼 |
| 角色 infantry | 33 | 色块占位体，已有简易平滑蒙皮 | **全部重建为 P0/P1/P2 角色水准并重新绑定**（21 人形 + 12 动物） |

P3 **没有载具/飞行器**（载具在 P1/P2），所以本次"载具骨骼"无对象；骨骼工作 = 33 个角色（人形 18 骨、动物 17–19 骨）。

参考基准：
- 视觉基准：`data/ra2_assets/p0_3d/<id>/preview.png`（`a_war_factory`、`a_power_plant`、`a_barracks` 等建筑；`a_rifleman` 等人形）；`p1_3d`（`gapowr/gapile/gadept/...` 建筑）；`p2_3d`（`caairp/cahosp/cathosp/...` 建筑、`pentgen/slav/ssrv/vladimir` 人形）。
- 原始 RA2 缩略图（**唯一外观真值，构建前必看**）：`.workbuddy/tmp/p3build/ref/<id>_0.png`（建筑通常 1–4 张；角色为 4 个朝向 `_0.._3.png`）。图很小（约 60–120 px），请用 PIL 放大 3–5 倍另存再看：
  ```python
  from PIL import Image
  im = Image.open(r".workbuddy/tmp/p3build/ref/canewy05_0.png").convert("RGB")
  im.resize((im.width*4, im.height*4), Image.LANCZOS).save(r".workbuddy/tmp/p3build/zoom/canewy05.png")
  ```
- 范例脚本：
  - 建筑：`data/ra2_assets/tools/p3_bld_example.py`（`cahse01` 红砖联排住宅，268 件）+ `data/ra2_assets/tools/p3_bld_kit.py`。
  - 人形：`data/ra2_assets/tools/p3_char_example.py`（`civa` 平民，63 件，已平滑绑定 18 骨）+ `data/ra2_assets/tools/p3_char_kit.py`。
  - 动物绑定：`data/ra2_assets/tools/p3_rig_animals_x.py`。

## 2. 建筑重建规范（`p3_bld_kit.py`）

### 2.1 坐标与质感
- 1 单位 = 1 米；**+X = 正门/主立面方向**，+Z 向上，底面落 Z=0，平面以原点居中（x∈[-lx/2,lx/2]）。
- 只用色板材质名，禁止贴图、禁止 `MAT_P3Q*`。每栋建筑 ≥ 3 种材质。
- P0 质感公式：踢脚底座（`base`）+ 墙体（`walls`）+ 立面层次（`cornice`/`band`/`band_all`/`wall_panels`/`pilaster`）+ 窗（`window_grid`/`window_row`/`window_unit`，带窗框/窗台/窗棂/凹玻璃）+ 门（`door_unit`，带门框/门板/门把/雨棚/台阶）+ 屋顶（`gable_roof`/`hip_roof`/`flat_roof`+`parapet`/`mansard`/`dome`/`spire`）+ 屋顶杂物（`chimney`/`roof_ac`/`roof_vent`/`roof_tank`/`skylight`/`antenna_mast`）+ 门面细节（`storefront`/`awning`/`signboard`/`blade_sign`/`flagpole`）+ 场地（`stairs`/`plinth_front`/`railing`/`bench`/`tree`/`hedge`/`lamp_post`）。
- 零件数参考：小型道具 15–60；住宅/店铺 150–350；中型楼 250–450；地标/大塔 350–700。颜色取自原缩略图主色（砖/石/灰泥/屋顶色/招牌色）。

### 2.2 尺度（按"建筑尺度"，不要照抄旧体素尺寸）
旧 `dimensions_m` 是缩略体素的错位包围盒（大量 7×12×8），**不可作为尺寸依据**；重建后 `asset_inventory` 会按新 GLB 重新计算。建议：
- 街边小道具/摊位/电话亭/邮筒/旗杆等 1.5–4 m；路灯/交通灯/看板 4–8 m；喷泉/花坛/棚屋 3–8 m。
- 联排住宅/农舍/小屋：占地 6–11 m，檐高 5–9 m（+屋顶 2–4 m），总高 8–13 m。
- 店铺/餐馆/加油站/小办公楼：占地 9–16 m，2–4 层，总高 9–18 m。
- 市区中层楼/公寓：占地 12–18 m，4–8 层，总高 16–30 m。
- 摩天楼/地标塔（canewy、cacity、caseat 太空针、carus02g 钟楼、castrt 等）：占地 10–18 m，总高 22–45 m（不要超过 45 m）。
- 地标建筑按 RTS 地图观感缩放：白宫 ~18×12×11 m、国会/纪念碑 ~10×10×24 m、五角大楼 ~22×20×9 m、自由女神（含基座）~8×8×24 m、吉萨金字塔 ~16×16×11 m、巨石像/雕像 4–8 m 高、金门大桥分段塔/桥面 14–26 m、悉尼歌剧院 ~20×22×12 m、克里姆林塔 ~14 m 高。
- `finish(aid)` 已按建筑加大取景（`margin=1.75`），高建筑不会被裁切。

### 2.3 墙面函数速查（`import p3_bld_kit as k`）
`surface` 一律传**正数**（墙到中心的距离，如 `lx/2` 或 `ly/2`），朝外方向由 `facing`（`"+X","-X","+Y","-Y"`）自动决定；`along` 为该墙横向坐标（±X 墙用 y，±Y 墙用 x，0 为墙中点）。

| 函数 | 作用 |
|---|---|
| `base(prefix, cx, cy, lx, ly, h=0.35, mat="CONCRETE")` | 建筑底座/人行台 |
| `walls(prefix, cx, cy, lx, ly, z0, height, mat, top_mat=None)` | 实心墙体盒（带可选顶部饰带） |
| `wall_panels(prefix, facing, surface, along0, along1, z0, z1, n, mat, gap=0.06, proj=0.07)` | 墙面竖向壁柱条 n 根 |
| `band(prefix, facing, surface, along0, along1, z, h, mat, proj=0.10)` / `band_all(prefix, cx, cy, lx, ly, z, h, mat, proj=0.12)` | 单面/四面水平腰线 |
| `cornice(prefix, cx, cy, lx, ly, z, mat, h=0.28, proj=0.18, layers=2)` | 墙顶阶梯檐口（z=墙顶） |
| `parapet(prefix, cx, cy, lx, ly, z, h=0.45, t=0.2, mat, merlons=0)` | 女儿墙（可选垛口） |
| `window_unit(prefix, facing, pos, w, h, frame="STONE_DARK", glass="WINDOW_DARK", lit=False, mullion=True, sill=True, sill_mat=None, arch=False, shutter=None)` | 单窗（`pos` 为墙面上的绝对坐标） |
| `window_row(prefix, facing, surface, a0, a1, z, n, w, h, lit_every=0, **kw)` | 一排 n 扇窗，横向 a0..a1 均匀 |
| `window_grid(prefix, facing, surface, a0, a1, z0, floors, floor_h, cols, w, h, lit_every=0, sill=0.85, **kw)` | floors×cols 窗阵：第 f 层窗中心 z = `z0 + f*floor_h + sill + h/2`；`lit_every=k` 每 k 扇亮一扇（`WINDOW_LIT`）；`frame=` 窗框色，`glass="WINDOW_BLUE"/"WINDOW_DARK"/"WINDOW_GREY"`，`shutter="AWNING_GREEN"` 百叶，`arch=True` 拱形窗楣 |
| `door_unit(prefix, facing, surface, along, z0, w=1.1, h=2.2, mat="WOOD_DARK", frame="STONE_MID", canopy=None, steps=0, double=False, knob="BRASS", transom=False)` | 门（门框/门板/把手/可选雨棚 `canopy=(mat,w,depth)`、台阶 `steps=n`）；**门槛底 = z0** |
| `storefront(prefix, facing, surface, along, z0, w=3.0, h=2.5, frame="STEEL_DARK", glass="WINDOW_BLUE", lit=False)` | 商铺大橱窗（踢脚+框+玻璃+竖棂） |
| `awning(prefix, facing, surface, along, z, w=3.0, proj=1.0, drop=0.45, mat="AWNING_RED", stripes=None, valance=True)` | 斜雨棚（`stripes=["AWNING_RED","AWNING_WHITE"]` 出条纹） |
| `signboard(prefix, facing, surface, along, z, w=2.6, h=0.7, mat="SIGN_RED", frame="STEEL_DARK", proj=0.12)` | 墙面招牌板 |
| `blade_sign(prefix, facing, surface, along, z, w=0.25, h=1.4, proj=0.9, mat="NEON_RED", bars=3)` | 外挑竖招牌（霓虹灯块） |
| `gable_roof(prefix, cx, cy, lx, ly, z, rise, mat="ROOF_SLATE", along="X", overhang=0.3, wall_mat=None)` | 双坡屋顶（`wall_mat` 补山墙三角） |
| `hip_roof(prefix, cx, cy, lx, ly, z, rise, mat="ROOF_TILE", overhang=0.3, top=(0,0), ridge_along="X")` | 四坡/攒尖屋顶（`top=(tl,tw)` 为屋脊长） |
| `flat_roof(prefix, cx, cy, lx, ly, z, mat="ROOF_TAR")` + `parapet(...)` + `roof_ac/roof_vent/skylight/antenna_mast` | 平屋顶 + 女儿墙 + 设备 |
| `mansard(prefix, cx, cy, lx, ly, z, h=2.2, mat="ROOF_SLATE", inset=0.9)` | 孟莎屋顶（巴黎风格） |
| `dome(prefix, cx, cy, z, r, mat="ROOF_COPPER", drum_h=1.2, drum_r=None, drum_mat="STONE_LIGHT", ribs=0, finial=True)` | 鼓座+穹顶+顶饰 |
| `spire(prefix, cx, cy, z, r, h, mat="ROOF_SLATE", base_mat=None, finial=None)` | 尖塔 |
| `column / colonnade(prefix, facing, surface, along, z0, z1, n, spacing, r, mat, out)` / `portico(prefix, facing, surface, along, z0, w, h, depth, cols, col_mat, roof_mat, pediment, steps)` | 柱/柱廊/门廊（含山花） |
| `balcony(prefix, facing, surface, along, z, w, proj, mat, rail)` / `railing(prefix, p0, p1, mat, h, posts)` | 阳台/栏杆 |
| `chimney(prefix, x, y, z, w, d, h, mat, cap, pots)` / `roof_ac(prefix, x, y, z, w, d, h)` / `roof_vent(prefix, x, y, z, h, r)` / `roof_tank(prefix, x, y, z, r, h, leg_h, mat)` / `skylight(prefix, x, y, z, lx, ly)` / `antenna_mast(prefix, x, y, z, h, mat, tip)` | 屋顶件 |
| `flagpole(prefix, x, y, z, h, flag="FLAG_RED", flag2=None, ...)` | 旗杆（两色旗用 `flag2`） |
| `tree(prefix, x, y, z=0, h, kind="round"/"conifer"/"palm"/"autumn")` / `hedge(prefix, x0, x1, y, z, h, d, along)` / `bench(prefix, x, y, z, along, mat, w)` / `lamp_post(prefix, x, y, z, h, lamp, style="classic"/"modern"/"double", facing=(1,0))` | 场地件 |
| 基础体：`B(n, loc, size, mat, bevel=0.04, rot=(0,0,0))`、`C(n, loc, r, d, mat, axis="Z", v=16, bevel=0)`、`K` 锥、`S` 球、`T` 圆环、`ST` 星、`tube(n, p1, p2, r, mat)`、`loft(n, rings, mat, bevel=0.03)`、`lathe(n, profile, mat, seg=24, loc, rot)` | 通用件（`R=math.radians`） |
| `finish(aid)` | 保存 blend/glb + 渲染 preview.png/top.png 到 `p3_3d/<aid>/`，自动删 `.blend1` |

常用色板（完整见 `p3_bld_kit.py` 顶部，全部为 `pc.PALETTE` 名）：
- 墙：`BRICK_RED/BRICK_BROWN/BRICK_TAN/BRICK_DARK/BRICK_BUFF/STUCCO_WHITE/CREAM/PINK/YELLOW/BLUE/GREEN/TEAL/GREY/STONE_LIGHT/MID/DARK/SANDSTONE/LIMESTONE/MARBLE_WHITE/MARBLE_DARK/GRANITE/GRANITE_DARK/PLASTER/CONCRETE/CONCRETE_LIGHT/CONCRETE_DARK`
- 屋顶：`ROOF_SLATE/ROOF_DARK/ROOF_TILE/ROOF_RED/ROOF_GREEN/ROOF_COPPER/ROOF_BROWN/ROOF_TAR/ROOF_METAL/ROOF_TEAL/ROOF_BLUE`
- 窗：`WINDOW_DARK`（深蓝黑）/`WINDOW_BLUE`/`WINDOW_GREY`（不发光），`WINDOW_LIT`/`WINDOW_WARM`（发光），框 `STEEL_DARK/STONE_DARK/IVORY_DARK/WHITE/WOOD_DARK`
- 招牌/雨棚：`AWNING_RED/BLUE/GREEN/YELLOW/WHITE`、`SIGN_RED/BLUE/GREEN/YELLOW/ORANGE/WHITE`、`NEON_RED/BLUE/GREEN/PINK/YELLOW`
- 灯：`LAMP_WHITE/AMBER/RED/BLUE/GREEN`；旗：`FLAG_RED/BLUE/WHITE/YELLOW/GREEN/BLACK/ORANGE`
- 木/金属：`WOOD/WOOD_LIGHT/WOOD_DARK/WOOD_RED/STEEL/STEEL_LIGHT/STEEL_DARK/GUNMETAL/IRON/COPPER/BRASS/SILVER/CHROME/GOLD/RUST/BLACK/RUBBER`
- 植被/水：`LEAF_DARK/LEAF_MID/LEAF_LIGHT/LEAF_AUTUMN/TREE_TRUNK/HEDGE/FLOWER_RED/FLOWER_YELLOW/WATER_BLUE/WATER_LIGHT/SAND_BEACH/DIRT/SNOW/TERRACOTTA`；另有 `OLIVE/KHAKI/CRIMSON/ALLIED_BLUE/IVORY/IVORY_LIGHT/IVORY_DARK/ORANGE/HAZARD/CYAN/CYAN_LIGHT/PURPLE` 等 P0 色。

### 2.4 建筑流程
1. 看原缩略图（放大 4x）→ 读 `.workbuddy/tmp/p3build/groups/<组>.txt` 里的清单（id + 中文名）。
2. 在组脚本里写 `build_<id>()`：`pc.reset_scene()` 开头、`k.finish("<id>")` 结尾，注册 `BUILDERS`，`main()` 支持 `--only a,b,c`（照抄 `p3_bld_example.py` 骨架）。
3. 语法检查 → **并行构建** `D:/Python/python.exe data/ra2_assets/tools/p2_build_runner.py <组脚本> <ids> 2` → `ViewImage` 看 `data/ra2_assets/p3_3d/<id>/preview.png`（必要时 `top.png`）。与参考图对：轮廓/配色/招牌/塔楼/屋顶/院子是否对得上；太素、比例怪、悬空、穿模、裁切 → 改 → 重跑该 id（每台至少 1–2 轮，**必须亲眼看过图**）。
4. 验收：`D:/Python/python.exe data/ra2_assets/tools/p3_audit.py <ids>` → `PROBLEMS: 0`（建筑检查：四件套齐全、无 `MAT_P3Q*`、≥3 材质、高≥2m）。

## 3. 角色重建规范（`p3_char_kit.py`）

### 3.1 人形（21 个：`civ1,civ2,civ3,civa,civb,civbbp,civbf,civbfm,civbtm,civc,civsf,civsfm,civstm,arnd,clnt,ctech,eins,mumy,pres,rmnv,stln`）
- 用 `import p3_char_kit as c`（已封装 `p0_common` + `p0_inf_allied`：`box(name, loc, size, mat, bevel, rot)`、`ball(name, loc, r, mat, scale, segments, rings)`、`rod(name, p1, p2, r, mat)`、`build_legs(pants, boot, sole, cuff, knee)`、`build_torso(shirt, pants, shoulder_mat, chest_w)`、`build_belt(belt, buckle, z)`、`build_head(skin, ...)`、`build_arm(tag, shoulder, elbow, wrist, sleeve, hand_mat, cuff, ...)`、`arm_down(tag, sleeve, cuff, hand, ...)`、`SH_L/SH_R`、`star_front(...)`、`c.D = math.radians`）。
- **身高 1.80 m**，脚底 Z=0，面朝 **+X**，Y 左右（+Y 为角色左侧 L），居中。照 `p3_char_example.py` 的结构：腿→躯干→腰带→头部→头发/帽子/眼镜等→双臂→手持物/配饰。
- 命名决定骨骼（`p3_char_kit` 顶部文档 + `bone_for_object_p3`）：
  - 可变形身体（自动权重）：`pelvis / torso_lower / chest / shoulder_L|R / thigh_L|R / knee_L|R / shin_L|R / upperarm_L|R / elbow_L|R / forearm_L|R / neck`；以及 `coat_* / dress_* / robe_* / cloak_* / tunic_* / gown_*`（长衣摆随腿摆动）。
  - 刚性装备按关键词归骨：`hair_*/beard*/mustache*/eyebrow*/glasses*/sunglasses*/hat_*/cap_*/helmet*/crown*/mask*/ear*/eye*/nose*/jaw*` → head；`belt*/buckle*/pouch*/holster*/apron*/skirt*/loincloth*/satchel*/hip_*` → pelvis；`pistol*/gun*/briefcase*/suitcase*/cane*/wrench*/tool*/flashlight*/lantern*/basket*/bucket*/bag*/clipboard*/book*/camera*/radio*/club*/staff*/flask*/microphone*`（带 `_L/_R` 后缀）→ hand.L/R；`watch*/wrist*`（带侧）→ forearm；`tie*/lapel*/shirt*/placket*/button*/pocket*/badge*/collar*/scarf*/strap*/vest*/jacket*` → chest。
  - 侧向标记必须是独立 token：`pistol_R`、`watch_L`（不要写 `pistolR`）。
- 细节密度参考 P0/P1/P2 步兵：60–150 个零件；服装层次（衬衫/外套/裙装/工装/西装/白大褂/长袍）、五官（build_head 自带眼眉鼻耳）、发型（ball/box 叠出发际/鬓角/刘海/发髻/马尾/辫子）、帽子（礼帽/棒球帽/厨师帽/安全帽/王冠/军帽/头巾）、配饰（眼镜/墨镜/胡子/领带/领结/围巾/腰带/包/工具/报纸/公文包/雨伞/相机/手电/手枪/扳手…）。
- 不要做"军官类带枪械全套"，平民就是平民；`eins` 是爱因斯坦（乱发+白大褂+胡子）、`pres` 总统（深色西装+领带+国旗徽章）、`rmnv` 罗曼诺夫（深色大衣/制服）、`stln` 施瓦辛格式硬汉（背心/肌肉）、`arnd` 英雄（深色战术装+墨镜）、`mumy` 木乃伊（绷带缠身+露眼、垂手前伸）、`clnt` 克林特式牛仔（牛仔帽+披风/ Poncho）、`ctech` 技师（工装背带裤+工具）、`civsf` 等泳装/夏装平民（看原图）。

### 3.2 动物（12 个，全部**+X 为头**、脚底 Z=0、Y 左右、居中）
| id | 名称 | 建议尺寸（长×宽×高 m） | 造型要点 |
|---|---|---|---|
| adog | 警犬（德牧） | 1.05×0.34×0.82 | 棕褐背+黑背鞍、立耳、黑嘴套、红项圈 |
| dog | 警犬 | 0.95×0.32×0.72 | 同上小号 |
| yadog | 警犬（黄） | 1.00×0.33×0.78 | 黄棕色变异 |
| ydog | 警犬（深色） | 0.95×0.32×0.72 | 深灰/黑为主 |
| all | 鳄鱼 | 2.2×0.7×0.42 | 低伏长身、长吻、锯齿背脊、粗尾 |
| caml | 骆驼（单峰） | 2.3×0.8×2.1 | 长腿长颈、驼峰、浅棕 |
| cow | 乳牛 | 1.9×0.72×1.42 | 白底黑斑或棕白、牛角、乳房、尾 |
| josh | 猴子/黑猩猩 | 0.55×0.40×0.85 | 弓身四足/半直立、长臂、浅脸 |
| polarb | 北极熊 | 2.1×0.9×1.45 | 白色厚体、小圆耳、长颈 |
| wwlf | 狼人/木乃伊（看原图；p3_rig_animals 将其设为 biped 双足） | 0.9×0.6×1.9 | 双足直立怪物（狼人：毛皮+长臂爪；如原图是木乃伊则做绷带木乃伊），用人体比例但归动物组 |
| dnoa | 暴龙 | 6.0×2.2×2.7 | 大头巨口、短前肢、粗尾、双足 |
| dnob | 腕龙 | 9.5×2.4×5.5 | 长颈、柱腿、长尾、小头 |

- 造型用 `p3_char_kit` 的 `box/ball/rod`（或 `import p0_common as pc` 的 `add_box/add_cyl/add_cone/add_sphere/add_torus/add_loft?` 用 `pc.add_box` 等）；**零件名随意**（动物绑定按网格合并后自动权重），但建议语义化（`body_torso`, `leg_FL`, `head`, `tail_01`…）。
- 写完调 `c.finish("<id>", rig=False)`（只保存 blend/glb/preview/top，不绑）。
- 然后运行动物绑定：`"D:/Blender/blender.exe" --background --python data/ra2_assets/tools/p3_rig_animals_x.py -- <id>` → 期待 `P3_RIG_DONE ...` + `P3_RIG_VERIFY ... ok=True` + `P3_RIG_SUMMARY ok=1 failed=0`。
- 看 `rig_pose.png`：四肢/颈/尾应有弯曲，无零件乱飞/拉丝。绑定是按包围盒比例摆骨（`p3_rig_animals_x.SPECS`）：**造形时尽量贴合上表尺寸与"站姿+水平躯干"**，四足动物让躯干沿 X 位于身高 45%–65% 高度，前后腿分别落在体长 70%/27% 附近、头在 84% 附近（与 `SPECS` 的默认比例一致）；若某物种的特殊比例导致绑定后骨头明显错位（如腕龙颈很长/牛头低），可在自己组脚本里**不要改公共 rig**，而是回报问题，或按 `SPECS` 约定的落点调整模型比例。
- 验收：`D:/Python/python.exe data/ra2_assets/tools/p3_audit.py <ids>` → 动物要求 `17<=joints<=19` 且 `blend>=25%` → `PROBLEMS: 0`。

## 4. 分组、脚本与流程

建筑 11 组（脚本名 `data/ra2_assets/tools/p3_bld_<组>.py`；资产清单见 `.workbuddy/tmp/p3build/groups/<组>.txt`）：

| 组 | 数量 | 主题（先看各 id 原图） | 波次 |
|---|---:|---|---|
| ny | 28 | 纽约/芝加哥：canewy 系列塔楼、WTC、自由女神、canwy 住宅、cachig 高楼、cacity 高楼 | 1 |
| ca | 31 | 旧金山/洛杉矶：casanf（金门大桥分段×7、恶魔岛、灯塔、维多利亚式住宅）、cala（好莱坞标志/剧场/影院/车行/便利店/购物中心/看板） | 1 |
| dc | 33 | 华盛顿特区及周边：白宫、五角大楼×4、杰佛逊/林肯/史密森尼/自然历史博物馆、纪念碑、喷泉、城市楼（city01-06）、时间机器 catime、抵抗军地窖 catran、caprs03 博物馆 | 1 |
| world | 34 | 世界地标+海滩：埃及金字塔×2/狮身人面像、玛雅金字塔×2 + 遗迹 camex、油桶/垃圾车/邮筒/水管/V3 导弹、发射台 camoon、摩洛哥 camorr、迈阿密海滩 camsc（热狗摊/遮阳伞/毛巾/营火/小屋/汉堡王/轮胎/靶子/废坦克）、水塔 cawt01、闸门 gagate_a、尤里心灵建筑 napsya/yapppt | 1 |
| rus | 30 | 苏俄：carus 克里姆林城墙/塔/红场/GUM 商场、caarmy 军营×4、cabarr 拒马、cabunk 燃料库×4、cabhut 桥边小屋、cagard 岗哨、caind 工厂、cakrmw 克里姆林墙 | 1 |
| sun | 28 | 美国南部：catexs（白杨木屋、办公大楼）、camiam 迈阿密饭店×7+救生亭+纪念馆、caseat（太空针塔、巨软园区）、casydn（汉堡店、悉尼歌剧院）、camov 广告牌/商店 | 2 |
| eur | 28 | 欧洲：calond（国会/大笨钟/伦敦塔）、capars 巴黎楼×11/电话亭/大教堂、caeur 小屋×3 + caeuro05 雕像、cacolo01 空军学院礼拜堂、caeast02 尤里雕像、calab 爱因斯坦实验室、catech 通讯中心、capol 电话线杆×4 | 2 |
| home | 26 | 住宅与郊野：cahse01-07 住宅/货柜屋（cahse01 已做范例）、cafarm 农庄/贮槽/灯塔、cafrma/cafrmb 农舍/厕所、cafnc 围栏×3、cabarn02/cats01 谷仓、capark 公园长椅/秋千/旋转盘、caurb 电话亭/消防栓/聚光灯 | 2 |
| misc | 16 | cacity01-04 城市楼、cagas01 加油站、castl01-03 楼、castl05a-h 体育馆看台分组 | 2 |
| props_a | 35 | 25 个多彩路灯（每个颜色/时段/天气变体：bluelamp/grenlamp/purplamp/redlamp/yelwlamp/oran/neg/黑白/雪天/温带 早中晚夜…；名字含 Invisible 的仍做出实体灯杆，灯色按名）+ 10 面国旗（古巴/法国/德国/利比亚/波兰/俄国/韩国/英国/美国/美国 calunr02） | 2 |
| props_b | 19 | calit01/02/03 照明设施×10（灯柱/高杆灯/球场灯塔）、castrt01-05 红绿灯/公交站、casin03 施工标志×2、ammocrat 弹药箱堆、calunr01 登月小艇（阿波罗登月舱造型+支架+梯） | 2 |

角色 4 组：
| 组 | 数量 | 脚本 | 资产 |
|---|---:|---|---|
| chars_core | 10 | `p3_char_core.py` | civ1, civ2, civ3, civa（已做范例）, civb, civbbp, civbf, civbfm, civbtm, civc |
| chars_notable | 11 | `p3_char_notable.py` | civsf, civsfm, civstm, clnt, ctech, eins, mumy, pres, rmnv, stln, arnd |
| chars_small | 6 | `p3_char_small.py` | adog, dog, yadog, ydog, all, josh（动物绑定用 `p3_rig_animals_x.py`） |
| chars_big | 6 | `p3_char_big.py` | cow, caml, polarb, wwlf, dnoa, dnob（动物绑定用 `p3_rig_animals_x.py`） |

工具：
- 并行构建：`D:/Python/python.exe data/ra2_assets/tools/p2_build_runner.py <脚本> <id,id> 2` → 每行 `OK/FAIL <id> <秒> <错误>`，日志 `.workbuddy/tmp/p2build/<id>.log`。
- 单个构建：`"D:/Blender/blender.exe" --background --python data/ra2_assets/tools/<脚本>.py -- --only <id>`。
- 审计：`D:/Python/python.exe data/ra2_assets/tools/p3_audit.py <ids>` → 必须 `PROBLEMS: 0`。
- 8 核机器：**并发 worker 用 2**（最多 3），不要开 6。

## 5. 红线

- 只写/改自己的组脚本；**不要改** `p3_bld_kit.py`、`p3_char_kit.py`、`p3_rig_animals_x.py`、`p3_audit.py`、`p2_build_runner.py`、`p0_*.py`、`p1_*`、`p2_*`、docs。需要额外辅助函数就在自己脚本内定义。
- 不动别人的资产目录（`p3_3d/<其他组 id>`），不碰 `p0_3d/p1_3d/p2_3d`；**不要动 `cawash13`**。
- 不跑 `tools/build_frozen_inventory.py`、不 git commit/push、不改 docs。
- 不用贴图/图片材质；不用外部插件；Blender 必须 `--background`。
- 原缩略图只能读 `.workbuddy/tmp/p3build/ref/`（不要改它）。
