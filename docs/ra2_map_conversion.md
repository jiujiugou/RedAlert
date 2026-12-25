# 红警原版地图 → Godot Terrain3D 连续地形转换（当前首图）

> 状态：**当前地图实现**（`feat/map-design` 分支，2026-12-25）
> 结论：没有继续自行设计地形布局，而是直接采用 **Westwood Studios 原版《红色警戒 2》官方地图 "Official Tournament Map A"** 的真实 tile / 高度 / 资源 / 物件数据，转换为 192×192 m 连续高度场后交给 Terrain3D 渲染。
> 配套：`docs/map_design_reference.md` 仍保留 CoH3 / 战雷的地形方法论、192 m 尺度换算、坡度语义、控制图打包与 6 层 GL 预算等通用约束；本文件只记录「原版地图来源 → 解码 → 转换为 3D」的实际做法与结果。

---

## 1. 为什么改成转换原版地图

之前的「十字岭 / 双桥中央岛」是自创布局，存在两个问题：地形语言不像红警（大块台地与海岸/岛屿/矿区结构缺失），且材质与构图需要反复主观调参。红警 2 的地图是**真实的等距 tile 地图**，`map.bin` 里直接带有：

- 每个格子的模板 + 子瓦片编号（可精确解析出 Clear / Rough / Road / DirtRoad / Cliff / Water / Shore 等地表类别与模板类别）；
- 每格真实高度层 `0..14`（本图 2–10）；
- 每格资源类型（矿/宝石，`Resources` 层）；
- 地图 `Actors`（`tree01..24`、`tibtre`、`mpspawn`、`caoild` 等，树与出生点位置）。

因此转换后能保留原版地图的真实布局、台地/悬崖形态、道路走向、矿区与出生点，不再依赖主观“审美”重画。

### 1.1 候选原版地图调研（OpenRA/ra2 仓库，均为 Westwood Studios 原作）

来源：`https://github.com/OpenRA/ra2` 的 `mods/ra2/maps/`、`mods/ra2/tilesets/*.yaml`（OpenRA 将原版 RA2/YR 地图转换为可读的 `map.bin + map.yaml`）。

| 地图 | 网格 / 边界 | 地形要点 | 选/弃原因 |
|---|---|---|---|
| **Official Tournament Map A**（`tournament-2A`） | 87×134 / Bounds `2,5,83,122` | 海岛 + 8 座小台地 + 中央高台，四周海水/沙滩，4 个矿田，2 出生点，树 266 actor | **采用**：真实赛图、180° 对称、水陆岩矿路齐全，aspect 0.68 适配 |
| South Pacific（`south-pacific`） | 105×190 / `5,4,95,178` | 双岛、跨海桥、沙滩、矿田 | 备选；更窄长、桥多，后续可做第二张 |
| Malibu Cliffs（`malibu-cliffs`） | 101×256 | 河谷、崖壁、瀑布、道路 | 备选；长条 0.39 aspect，方图内会留过多海面 |
| Dustbowl（`dustbowl`） | 70×152 | 沙漠河谷、双层台地 | 备选；高差仅 1/5 两层，色调单一 |
| Golden State Freeway（`golden-state-freeway`） | 93×230 | 高速路、连续高度 2–9、大量树 | 备选；过长 |
| Arctic Circle（`arctic-circle`） | 155×166 | 雪地环形海+中央岛 | aspect 最好但雪地 + 高度仅 0/1，缺起伏 |
| Little Big Lake / Pinch Point | 40×160 / 120×140 | 湖泊 / 峡谷台地 | Pinch Point 无水且较单调；Little Big Lake 过窄 |

> 结论：`Official Tournament Map A` 同时具备 **真实原版身份（Title/Author: Westwood Studios）**、**180° 公平对称**、**海+沙滩+悬崖+矿田+树** 的红警视觉语言与可接受的方形适配度（世界 130.6×192 m 置于 192×192 m 世界中，两侧余量由外海自然填充）。

### 1.2 选定地图原始信息

| 字段 | 值 |
|---|---|
| 标题 / 作者 | `Official Tournament Map A` / `Westwood Studios` |
| 源路径 | `mods/ra2/maps/tournament-2A/map.bin`、`map.yaml`（OpenRA/ra2 @ master） |
| Tileset | `TEMPERATE`（`mods/ra2/tilesets/temperat.yaml`） |
| 源 MapSize / Bounds | `87×134` / `2,5,83,122`（最终栅格 `83×122`） |
| 原始高低层 | `2`（低地/海平面基准）… `10`（中央高台顶端），高度层分布见 §3.1 |
| 源资源层 | 陆地资源 220 格（只落在岛西侧两个 12×22 格矿区）；原版预览图显示 4 个对称矿区（见 §3.4 的镜像修复） |
| 源物件 | 树 actor 266 个、`tibtre` 若干、`mpspawn` 2 个、`caoild` 2 个 |
| 许可提示 | 地图设计/数据版权属 EA/Westwood；仓库只保存转换后的派生 JSON，不保存原版地图文件。OpenRA/ra2 代码为 GPLv3，仅作格式参考。 |

复现下载（不放入仓库，自行下载到 `data/ra2_maps/raw/openra/`）：

```bash
base=https://raw.githubusercontent.com/OpenRA/ra2/master/mods/ra2
mkdir -p data/ra2_maps/raw/openra/tournament-2A
for f in map.bin map.yaml map.png; do
  curl -sL -o data/ra2_maps/raw/openra/tournament-2A/$f "$base/maps/tournament-2A/$f"
done
curl -sL -o data/ra2_maps/tilesets/ra2_temperat.yaml "$base/tilesets/temperat.yaml"
```

---

## 2. 源格式解码（踩坑记录）

OpenRA `Map` 二进制格式 `Format=2`：

| 偏移 | 内容 |
|---|---|
| 0 | `uint8` Format = 2 |
| 1 | `uint16` width（本图 87） |
| 3 | `uint16` height（本图 134） |
| 5 | `uint32` tilesOffset、`uint32` heightsOffset、`uint32` resourcesOffset |
| 网格 | 每格 **3 字节**：`uint16 templateId` + `uint8 tileIndexInTemplate`；高度 **1 字节**/格（0..14）；资源 **1 字节**/格 |

**关键坑：网格是列优先（column-major）**，格 `(x, y)` 的下标是 `x * height + y`，不是行优先。按行优先读取会把地形读成随机横纹（表现为“地图是噪点”）。踩坑时通过统计 Water/Cliff/Road 的连通域数量确认：行优先得到 109/299/114 个碎片，列优先（转置）后 Water 合并为 9 个、Cliff 121 个、Road 60 个，才是真实地形。高度与资源层同样按列优先下标读取。

### 2.1 tileset 语义映射

`temperat.yaml` 的 `Templates -> Template@<id>` 给出 `Categories`（如 `LAT Grass`、`Cliff Set`、`Ramps`、`Water`、`Shore Pieces`、`Paved Roads`、`DirtRoads Straight`、`LAT Sand`、`Lat Grass` 等）与 `Tiles -> <tileIndex>: <Terrain>`（`Clear`/`Rough`/`Road`/`DirtRoad`/`Cliff`/`Water` 等）。转换规则（`tools/MapConverter/convert_ra2_map.py::classify_surface`）：

| 源 tile 类别 | 内部 surface 码 | 3D 表现 |
|---|---|---|
| `Terrain=Water` / 模板含 `Water` | 5 `WATER` | 下切为海床 + 水面平面 |
| 模板含 `Shore Pieces` / `beach`（陆地上） | 4 `SAND` | 沙滩/岸边沙地 |
| `Cliff` / `Cliff Set` / `Cliff/Water` | 3 `ROCK` | 岩石/崖壁材质（坡度过大也强制 rock） |
| `Road` / `DirtRoad` / `Pavement` | 2 `ROAD` | 碎土路材质（本图以 DirtRoad 为主） |
| `LAT Sand` / `Sand Individual` 等 `Sand` | 4 `SAND` | 沙质/干土斑块（材质控制中与 dirt 混合过渡） |
| `Rough` / `GrassRough` | 1 `DIRT` | 干草/裸土材质 |
| 其余 `Clear`（LAT Grass、GrassThick、Ramps、Slope） | 0 `GRASS` | 草地 |

本图最终格数（bounds 内 `83×122 = 10126`）：`grass 1790 / dirt 557 / road 574 / rock 485 / sand 1469 / water 5251`；陆地高度层：`2:3148, 3:98, 4:92, 5:120, 6:1239, 7:12, 8:12, 9:28, 10:126`。使用 `Path.relative_to(Path(__file__))`、`Path.write_text` 等均为标准库，无第三方依赖（预览图可选，需要 Pillow）。

---

## 3. 转换规格

转换器：`tools/MapConverter/convert_ra2_map.py` → 输出 `src/desktop/assets/terrain/maps/ra2_tournament_a.json`（约 50 KiB）。JSON 内容：`grid{w,h}`、`world`（`cell_m=1.573770`、`origin_x_m=-65.31148`、`origin_z_m=-96`、`land_base_m=0.8`、`level_step_m=1.0`、`water_level_m=0`、`water_shallow_m=-0.25`、`water_deep_step_m=0.6`、`water_deep_cells=4`）、`heights[122][83]`、`surface[122][83]`、`resources`、`ore_fields`、`spawns`、`trees`、`specials`、`stats`。

### 3.1 世界映射与高度

- 边界 `83×122` 格按**统一** `cell_m = 192 / 122 = 1.573770 m` 缩放 → 地图 130.62 m × 192.0 m，置于 `[-96,96]²` 可玩世界中心（`x∈[-65.31,65.31]`，`z∈[-96,96]`）；左右两侧 30.7 m 余量 + 外围 `±288 m` context 全部由海洋自然填充。地形非均匀拉伸为零。
- 陆地格高程：`H = land_base_m + (level - 2) × level_step_m = 0.8 + (level-2) m`（level 2..10 → 0.8..8.8 m）。
- 水面 `y = 0.0 m`；海床按到最近陆地的 8 邻域 BFS 距离下切：相邻水格 `-0.25 m`，此后每格 `-0.6 m`，深水（≥4 格）`-2.05 m`；再在近岸低地（距水 1–2 格、level≤3）把地面压低到 `0.40–0.64 m`，形成 ~1.6–2.5 m 宽的缓沙滩。
- 陆地高度做 **1 遍** 3×3 核 `[1 2 1;2 4 2;1 2 1]/16` 平滑（只平滑陆地邻格，不抬升水格），消除 RA2 slope/cliff 拼块的 1 格阶梯毛刺；2 遍会把出生点平台坡度过 5° 阈值，故保持 1 遍。
- 顶点采样：双线性插值 `cellHeight` + 轻微确定性微噪声（`0.045 m × fbm`，仅陆地、随离水高度淡入）。
- 地图外：`HeightAt` 在 `[-96,96]` 外先按边界高度，再用 9 m 过渡到深海峡床 `-2.05 m + 0.10 × fbm`；`OuterHeightAt` 在 `|x|/|z|>96` 时从边界连续过渡到同一海床函数（12 m 内），因此可玩区四边与外围 32 个 region 接缝误差 0。

**实测**：`min=-1.617 m`、`max=8.817 m`、总起伏 `10.434 m`（目标 8–12 m PASS）。

### 3.2 水面与装饰（`RedAlertMapDressing`）

- 水面：`BuildWater` 的 `PlaneMesh`（1400×1400 m，`y=0`）使用 GL Compatibility 可用的内联 spatial shader：不修改法线、不采样屏幕/深度纹理，只做浅蓝 `(0.085,0.38,0.47)` → 深蓝 `(0.03,0.16,0.34)` 的视角 fresnel 渐变 + 极慢大尺度色差，`base_alpha=0.995`（近不透明）。**为什么不透明**：半透明时能透出下方 Terrain3D 海底材质的区域格纹；加密到 0.995 后海面干净无格纹，也更接近 RA2 蓝色平涂海面。
- 树：不是随机撒点，而是从 `map.yaml` 的 `tree*` / `tibtre*` actor 坐标换算为网格格位（见 §3.4），吸附到最近 3×3 合法地面格，去重后 147 个种植点；`BuildTreesAt` 用同一个低模针叶树网格（单 MultiMesh，3 层锥冠 + 六棱树干，顶点色 + 逐实例色调/缩放/倾角）实例化。树冠色已调亮为 `(0.23,0.42,0.19)` 系列，避免黑刺感。
- 矿田水晶：`BuildOreFields` 在 4 个矿田内生成 75 簇 / 281 根金色水晶 + 39 片碎矿（MultiMesh，金色 `(1.0,0.76,0.20)`；`rich=false` 时无青色宝石）。金色地表 + 细碎金晶叠出 RA2 矿田的识别度。
- 该地图**没有桥**（源地图无桥），因此 `BuildBridges` 未调用；它保留在 dressing 中供 South Pacific 等带桥地图复用。

### 3.3 材质层与 Terrain3D 控制图（6 层）

激活层（`MapShowcase.cs::Layers`，`assets/terrain/ra2_tournament_assets.tres`，共 6 层，在 GL Compatibility 16 texture units 预算内）：

| ID | 名称 | 纹理 | 物理平铺（2/uv_scale） | 用途 |
|---|---|---|---|---|
| 0 | grass | Poly Haven `grass_ground` | 3.6 m | 草地基底 |
| 1 | dirt | Poly Haven `brown_mud_leaves_01` | 3.6 m | 干草/裸土斑块、路肩 |
| 2 | road | Poly Haven `gravel_road` | 4.4 m | 原版 DirtRoad 路网 |
| 3 | rock | ambientCG `Rock030` | 4.4 m | 崖壁/岩台 |
| 4 | sand | Poly Haven `gravel_ground_01`（暖沙色 tint） | 4.0 m | 沙滩/水边沙地；水下格也归此层 |
| 5 | ore | ambientCG `Ground030`（金色 tint） | 4.0 m | 矿田金色地表 |

材质权重在 `Ra2OfficialMapGenerator.ControlAt` 中按 **“遮蔽式优先级”** 计算，而不是对 6 个权重直接取 top-2：

1. 用 **chamfer 距离变换**（正交 1、对角 √2）从源 tile 掩码得到 `dRoad / dRock / dDirt / dSand / dWater / dOre`（单位：格）；相比 Chebyshev(BFS) 距离，矿区/沙地边界从方块台阶变为圆滑曲线。
2. 计算 `mRock`（坡度 25–35° 渐变 + 崖壁 tile 距离）、`mRoad`、`mOre`（矿资源格距离 ≤1.55 格 + 路面避让）、`mSand`（离水距离 ≤1.55 格）、`mDirt`（源 dirt/sand tile + 路肩 + 崖脚 + 大尺度噪声）。
3. 按 `rock → road → ore → sand → dirt → grass` 顺序互相遮蔽：后一层的有效权重乘以前面层的 `(1 - 0.92×m)`，再取权重最大的两层作为 `BaseId / OverlayId`，`Blend = wB/(wA+wB)`。这样任一位置只有一个主要过渡层，避免 top-2 丢失第三层导致的“碎拼布”式跳变；矿区内部为纯金地表、路面连续、崖壁为纯岩石。
4. 硬规则：坡度 >35° 强制 `rock`；`HeightAt < waterLevel-0.03` 强制 `sand`（水下）；地图外 / 外海 `OuterControlAt = sand`。
5. `Sample(x,z)` 返回 `SurfaceSample`（高度、坡度、路距、离水距、离边界距、base/overlay/blend/angle/scale）。`MapShowcase.WriteRegionMaps` 与之前一致，把 `ScalePct` 经 `ScaleIndex` 映射到 3 bit；`AngleDeg` 恒 0。

### 3.4 矿田对称修复与 actor 坐标换算

- **资源层缺镜像**：OpenRA/ra2 的 `map.bin` 资源层只有岛西侧 2 个 12×22 格矿区（220 个陆格，按列相间）；但原版 `map.png` 预览图可见 4 个对称矿区（旋转 180°）。转换器自动从水体掩码拟合出地图的 180° 对称中心 `(41.0, 63.5)`（水陆匹配 96.9%），把缺失的半边矿区镜像补回（新增约 220 个资源格），恢复了公平的 4 个对称矿田。
- `[OverlayPack]` 中的桥、围栏等 overlay 不在 OpenRA `map.bin` 内（本图也没有桥）；`caoild`（油井）2 处仅导出到 `specials` 备查，暂不放中立建筑。
- actor 坐标到格坐标：原版 RA2 actor 的 `Location` 是等距投影坐标系，转换器先按 actor 包围盒中心对齐网格中心，再在 ±8 格范围内搜索使 `tree*` actor 落在陆地上的最优仿射变换：`i = (u+v)/2 + a`、`j = (u-v)/2 + b`，本图 `a=8, b=26`；树 actor 落在陆地/可行走格比例约 92%。266 个树 actor 经 3×3 地面吸附与去重后得 147 个独立种植点；2 个 `mpspawn` 换算为出生点 `(40,43)`、`(40,84)`（bounds 坐标，即世界 `(-1.57,-27.54)`、`(-1.57,36.98)`，位于 h=6 平整台地区）。
  - 注：`mpspawn` 换算后的两出生点间距 64.5 m；这是 OpenRA actor 坐标换算结果，仅用于校验与展示定位，不代表后续玩法最终出生点。

### 3.5 外围**外海**与 36 个 Terrain3D region

- `MapShowcase` 仍保留 4 个 playable region（`(-1,-1)…(0,0)`，精确覆盖 `[-96,96]²`）+ 32 个外围 context region（`[-288,288]²`），共 36 个。
- playable region 使用 `Sample(x,z)`（含材质控制）；外围 region 使用 `OuterHeightAt`（海床，`y<0`）+ `OuterControlAt`（sand 层），与 playable 边界无缝。
- 这样从任意允许视角看，岛外都是连续的海洋与雾化的天际线，不出现方形地图切边或虚空。

### 3.6 相机、光照、环境

- 默认全景：`target=(0,2,5)`、`yaw=20°`、`pitch=45°`、`distance=172`、`FOV=50°`，岛屿+环形海岸居中，海面保留呼吸空间；`2` 键切 RTS 视角：`target=(-8,3,4)`、`yaw=32°`、`pitch=45°`、`distance=95`。
- 曝光/环境：沿用此前验证过的 Filmic 0.96、ProceduralSky（顶 `0.16,0.32,0.56`、地平 `0.55,0.66,0.74`）、深度雾 `240–560 m`（与天空地平线色接近，海平面自然接向天际线）；太阳 `Rotation=(-34,-48)`、能量 1.25、暖白、开启阴影。
- 交互：右键拖动环绕、滚轮缩放（55–400 m）、WASD 平移、`1` 全景 / `2` RTS、`F1` 重打印校验报告；`REDALERT_MAP_PRESET=2` 环境变量可让自动截图为 RTS 视角。

---

## 4. 代码与运行

| 文件 | 作用 |
|---|---|
| `tools/MapConverter/convert_ra2_map.py` | 解析 OpenRA/ra2 原版地图（map.bin/map.yaml/tileset）→ `ra2_tournament_a.json`（含矿田镜像、actor 换算、可选预览 PNG） |
| `src/desktop/assets/terrain/maps/ra2_tournament_a.json` | 转换后的地形数据（约 50 KiB） |
| `src/desktop/scripts/Terrain/Ra2OfficialMapGenerator.cs` | 读取 JSON，提供 `HeightAt / SlopeDegAt / RoadDistanceAt / Sample / OuterHeightAt / OuterControlAt / Validate` 与校验报告 |
| `src/desktop/scripts/Terrain/MapShowcase.cs` | 36 region 写入、6 层材质、水面/树/矿晶、相机/光照/雾、截图；`run/main_scene` 入口脚本 |
| `src/desktop/scripts/Terrain/RedAlertMapDressing.cs` | 程序化装饰：平静海面 shader、按原版 actor 位置种树、矿田水晶；另保留桥梁生成器供其它原版图复用 |
| `src/desktop/scripts/Terrain/MapDressingTypes.cs` | `IslandBridge`、`IslandOreField`、`MapTreePlacement`、`SurfaceSample` 记录类型 |
| `src/desktop/scenes/Map_Ra2Tournament.tscn` | 当前独立地图展示场景（已写入 `project.godot` 的 `run/main_scene`） |
| `src/desktop/assets/terrain/ra2_tournament_assets.tres` | 保存的 6 层 `Terrain3DAssets` 资源 |

复现：

```bash
# 1) 转换（需先按 §1.2 下载源地图到 data/ra2_maps/raw/openra/）
D:/Python/python.exe tools/MapConverter/convert_ra2_map.py \
  --map-dir data/ra2_maps/raw/openra/tournament-2A \
  --tileset data/ra2_maps/tilesets/ra2_temperat.yaml \
  --out src/desktop/assets/terrain/maps/ra2_tournament_a.json \
  --preview data/ra2_maps/previews/ra2_tournament_a_preview.png

# 2) 构建 + 运行（项目根目录的 start_game.bat 亦等价）
dotnet build src/desktop/RedAlert.Client.csproj -v:q --nologo
"D:/Godot/Godot_v4.8-stable_mono_win64/Godot_v4.8-stable_mono_win64_console.exe" \
  --path src/desktop --quit-after 20

# 3) 窗口模式截图（默认视角 + RTS 视角）
REDALERT_MAP_SCREENSHOT_PATH=D:/Code/RedAlert/.workbuddy/tmp/ra2_tournament_a_final.png <godot> --path src/desktop --quit-after 20
REDALERT_MAP_PRESET=2 REDALERT_MAP_SCREENSHOT_PATH=D:/Code/RedAlert/.workbuddy/tmp/ra2_tournament_a_final_rts.png <godot> --path src/desktop --quit-after 20
```

---

## 5. 验收结果（2026-12-25 实跑）

- `dotnet build`：**0 error**；85 条 CS86xx 警告全部来自 Terrain3D 官方 C# 绑定（`addons/terrain_3d/csharp/`）。
- Godot 4.8 窗口运行（GL Compatibility）：0 error，只有 1 条 Terrain3D 初始化期 `free_editor_textures requires Assets be saved to a file` 告警（`ra2_tournament_assets.tres` 已保存）；海水/树/矿晶着色器无报错。
- `Ra2OfficialMapGenerator.Validate()` 输出：

| 检查 | 实测 | 判定 |
|---|---|---|
| V1 源网格 / 世界尺寸 | `83×122` 格，`1.573770 m/格`，地图 `130.6×192.0 m` 置于 192×192 m 世界 | — |
| V2 高度/起伏 | `min=-1.617 m`、`max=8.817 m`、`10.434 m` | PASS（8–12 m） |
| V3 可玩区水域 | `64.4%`（含岛两侧 30.7 m 外海；源 Water 格 5251） | — |
| V4 坡度分区 | `≤3° 72.5% / 3–15° 11.7% / 15–25° 9.3% / 25–35° 2.2% / >35° 4.3%`；`>35°` 岩壁覆盖率 100% | — |
| V5 要素 | `rockCells=485`、`roadCells=574`、`oreFields=4`、`trees=147` | — |
| V6 出生点 | 2 个，间距 `64.52 m`，4 m 半径内最大坡度 `4.65°` | PASS（≤5°） |
| V7 外海接缝 | 四边 `max|HeightAt-OuterHeightAt| = 0.0000 m` | PASS |
| V8 材质违规 | 37249 采样 0 违规（过陡非 rock、水下非 sand、非法层 ID 均计数） | PASS |

- 视觉验收（`/view` 亲验）：
  - `D:/Code/RedAlert/.workbuddy/tmp/ra2_tournament_a_final.png`：全景，真实海岛轮廓、8 座小台地与中央高台、岩石崖壁、绿色草地、金矿田、棕色土路、沙滩环、147 棵针叶树、平静蓝海与雾化天际线；无方格边界、无虚空、无棋盘格。
  - `D:/Code/RedAlert/.workbuddy/tmp/ra2_tournament_a_final_rts.png`：RTS 45° 近景，能辨认中央高台（h=10）与崖壁阴影、矿田水晶、树影与道路交汇。
  - 原始地图预览参考：`https://raw.githubusercontent.com/OpenRA/ra2/master/mods/ra2/maps/tournament-2A/map.png`（OpenRA/ra2）。转换后的顶视调试图：`.workbuddy/tmp/ra2_tournament_a_preview.png`。

---

## 6. 已知限制与后续

1. **资源层镜像**：4 个矿田中 2 个由 180° 对称中心自动补出（源 `map.bin` 资源层只含西侧两个；原版预览图为 4 个对称矿区）。这是为恢复原图公平性做的数据修复，已在上文注明。
2. **actor 坐标换算**：`tree*`/`mpspawn`/`caoild` 的坐标是按“actor 包围盒中心对齐 + 陆地落点最优”搜索得到的近似变换（误差约 ±1 格，92% 树落在可行走地面）；个别树会被吸附到相邻草地/沙地。
3. **未放置中立建筑/油井**：`caoild` 只导出到 `specials`，按当前“地图素材展示、移除建筑载具 UI”的口径，不在场景中生成建筑；后续玩法接线时可据此摆放油井。
4. **高度层与坡道**：RA2 高度层 2–10 线性映射到 0.8–8.8 m，1 遍陆地平滑会略微钝化 1 格宽的台阶；如需更硬朗的崖壁可把平滑粒子上限做成参数。
5. **外围海洋为合成**：源地图仅 130.6×192 m；外围 ±288 m 是海床函数生成的连续海洋，不包含原地图外的东西（本图四周本来就是海，因此视觉上自然）。
6. **多张原版图可复用**：`tools/MapConverter/convert_ra2_map.py` 对 9 张候选地图（South Pacific、Malibu Cliffs、Dustbowl、Golden State Freeway、Arctic Circle 等）均已跑通解码统计；South Pacific 含桥，可复用 dressing 的 `BuildBridges` 做下一张。雪地/城市图需另加 SNOW/URBAN tileset 或更换地表材质层。

---

## 7. 引用

- OpenRA/ra2 原版地图与 tileset（解码来源）：<https://github.com/OpenRA/ra2>（`mods/ra2/maps/tournament-2A/`、`mods/ra2/tilesets/temperat.yaml`）
- RA2 地图二进制格式（OpenRA `Map.cs` 的 `BinaryDataHeader` / `TileFormat`）：<https://github.com/OpenRA/OpenRA/blob/bleed/OpenRA.Game/Map/Map.cs>
- ModEnc `IsoMapPack5`（原版 `.mpr/.yrm` 格式背景）：<https://modenc.renegadeprojects.com/IsoMapPack5>
- 前述 CoH3 / 战雷尺度与材质约束：`docs/map_design_reference.md`；CC0 纹理来源：`docs/terrain_assets.md`
- 地图预览图（仅参考对比，未入库）：<https://raw.githubusercontent.com/OpenRA/ra2/master/mods/ra2/maps/tournament-2A/map.png>

---

## 8. 官方战役地图批量转换（26 张）

在首图 `Official Tournament Map A` 之外，新增了固定工具链，把 `data/ra2_maps/raw/campaign/` 下 26 张原版战役 `.map`（盟军 12、苏军 12、训练 2）批量转换为可加载的 Terrain3D 场景。

### 8.1 工具链

```powershell
# 1) 解析 + 转换 JSON（全网格，不按 LocalSize 裁剪；waypoints 保留为元数据，spawns 为空）
python tools/MapConverter/convert_ra2_campaign_maps.py `
  --input data/ra2_maps/raw/campaign `
  --tilesets data/ra2_maps/tilesets `
  --out-dir data/ra2_maps/converted/campaign

# 2) Godot 适配器（工具源码在 tools/MapConverter/godot/，不放入项目代码）
#    在 Godot 项目中加载该适配器后执行 headless 烘焙；输出写入 data/ra2_maps/godot/campaign/
#    dotnet build src/desktop/RedAlert.Client.csproj -c Debug --nologo -v q
#    <godot> --headless --path src/desktop res://scenes/BakeCampaignMaps.tscn
```

产物：
- JSON：`data/ra2_maps/converted/campaign/ra2_<map>.json`
- 地形数据：`data/ra2_maps/godot/campaign/terrain/ra2_<map>/terrain3d_*.res`（每图 36 个 region）
- 场景：`data/ra2_maps/godot/campaign/scenes/ra2_<map>.tscn`
- Godot 适配器工具：`tools/MapConverter/godot/`（`Ra2CampaignMapBaker.cs`、`Ra2CampaignMapShowcase.cs`、`BakeCampaignMaps.tscn`）

### 8.2 关键口径

- **不裁剪 LocalSize**：全图预览确认 LocalSize 不是完整内容区（如 all11t 起始基地与 waypoint 0..7 在 LocalSize 之外），因此使用完整网格 `(Size.w, 2*Size.h)`，`source_bounds=[0,0,fw,fh]`。
- **waypoints 不是 spawns**：战役图 waypoint 0..7 是脚本路径点，`spawns=[]`，全部数字 waypoint 写入顶层 `waypoints`（`id/x/z/cell`）。
- **高度归一化**：按每图陆地高度层范围计算 `base_level = min(2, min_land_level)` 与 `level_step_m`，使总起伏落在 8–12 m 验收区间；平坦图不再被强行拉出尖峰。
- **项目代码隔离**：转换工具全部位于 `tools/MapConverter/`，Godot 适配器位于 `tools/MapConverter/godot/`；转换数据位于 `data/ra2_maps/` 子目录，不修改项目代码。

### 8.3 验收结果（2026-12-25 实跑）

- 26/26 转换成功：`unknown=0`、`spawns=0`、`waypoints` 已保留。
- 26/26 headless 烘焙成功：`Ra2CampaignMapBaker: done 26/26`，每图 `regions=36`。
- 26/26 场景加载成功：`Ra2CampaignMapShowcase ready`，`V2 relief` 全部 PASS（9.08–10.17 m）。
- 说明：项目现有 `Ra2OfficialMapGenerator.Validate()` 的 V8 会把地图外海床过渡坡计入材质违规；Godot 适配器如需 V8 全 PASS，可按 `tools/MapConverter/godot/README.md` 的说明处理，不直接修改项目代码。
