# Terrain3D 与地表 CC0 素材清单

本清单记录 `feat/map-design` 分支中落位的 Terrain3D 插件及 6 套地表 PBR 材质的来源、许可与打包约定，供后续连续地图（Terrain3D）实现使用。所有素材均为 **CC0 1.0 Universal（公有领域贡献）**，可商用、可再分发、无需署名（此处仍如实记录作者以便追溯）。

## 1. Terrain3D 插件

| 项目 | 值 |
| --- | --- |
| 名称 / 版本 | Terrain3D `1.1.0-stable`（`plugin.cfg` 中 `version="1.1.0"`） |
| 作者 | Cory Petkovsek & Roope Palmroos（及 Contributors） |
| 许可证 | MIT License，见 `src/desktop/addons/terrain_3d/LICENSE.txt`（Copyright (c) 2023-2026 Cory Petkovsek, Roope Palmroos, and Contributors） |
| 来源 | Terrain3D v1.1.0-stable 发布包（本机已验证副本 `.workbuddy/tmp/terrain3d_spike/addons/terrain_3d/`） |
| 安装路径 | `src/desktop/addons/terrain_3d/`（199 个文件，`61,258,949` 字节 ≈ 58.4 MiB，含 `bin/` 各平台 GDExtension 动态库与 `csharp/` 绑定） |
| 启用方式 | `src/desktop/project.godot` 新增 `[editor_plugins]`：`enabled=PackedStringArray("res://addons/terrain_3d/plugin.cfg")` |
| 实测环境 | Godot 4.8 + `gl_compatibility`，headless 与窗口冒烟均已通过（来自本机 spike） |

`.gitignore` 已加白名单，确保 `src/desktop/addons/terrain_3d/`（特别是会被通用 `bin/` 规则误伤的 GDExtension 二进制）与 `src/desktop/assets/terrain/textures/*.png` 不被忽略；`**/.godot/` 仍保持忽略。

## 2. Terrain3D 纹理通道约定

参照插件自带 demo 的 `demo/data/assets.tres`（`ground037_alb_ht.png` / `ground037_nrm_rgh.png`、`rock023_alb_ht.png` / `rock023_nrm_rgh.png`），每套材质打包为两张 **1024×1024 RGBA PNG**：

| 文件后缀 | R | G | B | A |
| --- | --- | --- | --- | --- |
| `*_alb_ht.png` | Albedo R（sRGB） | Albedo G | Albedo B | Height / Displacement（线性） |
| `*_nrm_rgh.png` | Normal X | Normal Y（OpenGL +Y） | Normal Z | Roughness（线性） |

- 通道来源：Poly Haven 1k PNG 的 `Diffuse`、`nor_gl`、`Rough`、`Displacement`。
- 16 位灰度源图（部分资产的 `Displacement` / `Rough` 为 `I;16`）按 `0..65535 → 0..255` 线性归一化后写入 Alpha，避免直接转换为 8 位时被截断。
- 法线由 `nor_gl` 解码后重新归一化为单位长度（OpenGL +Y，与 Godot 一致），不做 Y 轴翻转。
- 1024×1024 兼顾显存与 GL Compatibility 的 16 texture units 限制；Terrain3D 单层 4~8 套材质混合时纹理单元可控。

## 3. 六套地表材质（均为 Poly Haven CC0 1.0）

许可声明：Poly Haven 全部资产按 [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/) 发布，见 <https://polyhaven.com/license>。API 来源：`https://api.polyhaven.com/assets?t=textures` 与 `https://api.polyhaven.com/files/<asset_id>`。

> 说明：任务提示中的部分示例 ID（如 `grass_path`、`Ground037`、`Gravel043`、`Rock051`、`Ground048`）在当前 API 中不存在，已通过 API 查询替换为下列真实可下载资产；6 套全部下载成功，无失败或降级。

| 用途 | 资产 ID | 站点 | 作者 | 原始分辨率（下载源） | 打包后文件名 | 文件大小 |
| --- | --- | --- | --- | --- | --- | --- |
| grass（草地/草皮） | `grass_ground` | Poly Haven | Charlotte Baglioni | 1024×1024（1k PNG，4 通道） | `grass_alb_ht.png`<br>`grass_nrm_rgh.png` | 2,641,610 B (2.52 MiB)<br>3,248,171 B (3.10 MiB) |
| dirt（泥土/裸土） | `brown_mud_leaves_01` | Poly Haven | Rob Tuytel | 1024×1024（1k PNG，4 通道） | `dirt_alb_ht.png`<br>`dirt_nrm_rgh.png` | 2,950,911 B (2.81 MiB)<br>3,464,630 B (3.30 MiB) |
| gravel（碎石路肩/土路） | `gravel_ground_01` | Poly Haven | Rob Tuytel | 1024×1024（1k PNG，4 通道） | `gravel_alb_ht.png`<br>`gravel_nrm_rgh.png` | 3,194,790 B (3.05 MiB)<br>3,016,419 B (2.88 MiB) |
| road（压实路面/碎石路） | `gravel_road` | Poly Haven | Amal Kumar | 1024×1024（1k PNG，4 通道） | `road_alb_ht.png`<br>`road_nrm_rgh.png` | 2,038,467 B (1.94 MiB)<br>2,374,465 B (2.26 MiB) |
| rock（岩石/崖壁） | `cliff_side` | Poly Haven | James Ray Cock（Photography）、Jenelle van Heerden（Processing）、Dario Barresi（Photography） | 1024×1024（1k PNG，4 通道） | `rock_alb_ht.png`<br>`rock_nrm_rgh.png` | 2,258,793 B (2.15 MiB)<br>2,488,331 B (2.37 MiB) |
| sand/mud（河床/湿地/浅滩） | `mud_forest` | Poly Haven | eye-candy.xyz | 1024×1024（1k PNG，4 通道） | `sand_mud_alb_ht.png`<br>`sand_mud_nrm_rgh.png` | 2,468,143 B (2.35 MiB)<br>3,285,378 B (3.13 MiB) |

打包后目录：`src/desktop/assets/terrain/textures/`（12 张 PNG，合计 `33,430,108` 字节 ≈ 31.88 MiB）。全部已校验为非空、RGBA、1024×1024，且 Alpha 通道与源 Displacement/Roughness 逐像素一致。

### 3.1 逐套来源链接与通道映射

以下每套均由 4 个真实下载的 PNG 通道合成；资产页为 `https://polyhaven.com/a/<asset_id>`，许可证均为 CC0 1.0。

**grass — `grass_ground`（Grass Ground）**
- 资产页：<https://polyhaven.com/a/grass_ground>
- Diffuse → `grass_alb_ht.png` RGB：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/grass_ground/grass_ground_diff_1k.png>
- Displacement → `grass_alb_ht.png` A：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/grass_ground/grass_ground_disp_1k.png>
- nor_gl → `grass_nrm_rgh.png` RGB：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/grass_ground/grass_ground_nor_gl_1k.png>
- Rough → `grass_nrm_rgh.png` A：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/grass_ground/grass_ground_rough_1k.png>

**dirt — `brown_mud_leaves_01`（Brown Mud Leaves 01）**
- 资产页：<https://polyhaven.com/a/brown_mud_leaves_01>
- Diffuse：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/brown_mud_leaves_01/brown_mud_leaves_01_diff_1k.png>
- Displacement：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/brown_mud_leaves_01/brown_mud_leaves_01_disp_1k.png>
- nor_gl：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/brown_mud_leaves_01/brown_mud_leaves_01_nor_gl_1k.png>
- Rough：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/brown_mud_leaves_01/brown_mud_leaves_01_rough_1k.png>

**gravel — `gravel_ground_01`（Gravel Ground 01）**
- 资产页：<https://polyhaven.com/a/gravel_ground_01>
- Diffuse：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_ground_01/gravel_ground_01_diff_1k.png>
- Displacement：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_ground_01/gravel_ground_01_disp_1k.png>
- nor_gl：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_ground_01/gravel_ground_01_nor_gl_1k.png>
- Rough：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_ground_01/gravel_ground_01_rough_1k.png>

**road — `gravel_road`（Gravel Road）**
- 资产页：<https://polyhaven.com/a/gravel_road>
- Diffuse：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_road/gravel_road_diff_1k.png>
- Displacement：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_road/gravel_road_disp_1k.png>
- nor_gl：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_road/gravel_road_nor_gl_1k.png>
- Rough：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/gravel_road/gravel_road_rough_1k.png>

**rock — `cliff_side`（Cliff Side）**
- 资产页：<https://polyhaven.com/a/cliff_side>
- Diffuse：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/cliff_side/cliff_side_diff_1k.png>
- Displacement：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/cliff_side/cliff_side_disp_1k.png>
- nor_gl：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/cliff_side/cliff_side_nor_gl_1k.png>
- Rough：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/cliff_side/cliff_side_rough_1k.png>

**sand_mud — `mud_forest`（Mud Forest）**
- 资产页：<https://polyhaven.com/a/mud_forest>
- Diffuse：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/mud_forest/mud_forest_diff_1k.png>
- Displacement：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/mud_forest/mud_forest_disp_1k.png>
- nor_gl：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/mud_forest/mud_forest_nor_gl_1k.png>
- Rough：<https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/mud_forest/mud_forest_rough_1k.png>

## 4. 两套 ambientCG 补充材质（CC0 1.0）

许可声明：ambientCG 全部资产按 [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/) 发布，见 <https://docs.ambientcg.com/license/>。API 来源：`https://ambientcg.com/api/v2/full_json?id=<asset_id>&include=downloadData`，下载源为 `1K-PNG` 压缩包。

| 用途 | 资产 ID | 站点 | 来源链接 | 打包后文件名 | 文件大小 |
| --- | --- | --- | --- | --- | --- |
| dirt / path 备选层（泥土+草+卵石混合） | `Ground030` | ambientCG | <https://ambientcg.com/a/Ground030> | `ac_ground030_alb_ht.png`<br>`ac_ground030_nrm_rgh.png` | 2,194,910 B (2.09 MiB)<br>3,096,551 B (2.95 MiB) |
| rock / 崖壁备选层（灰色岩壁） | `Rock030` | ambientCG | <https://ambientcg.com/a/Rock030> | `ac_rock030_alb_ht.png`<br>`ac_rock030_nrm_rgh.png` | 2,478,577 B (2.36 MiB)<br>3,456,571 B (3.30 MiB) |

打包通道与第 2 章约定完全一致：`Color → RGB`、`Displacement → A`、`NormalGL → RGB`、`Roughness → A`，1024×1024 RGBA PNG。

**当前地图激活层（2026-12-25 起，转换自原版 RA2 官方地图 `Official Tournament Map A`，见 `docs/ra2_map_conversion.md` §3.3，共 6 层，`assets/terrain/ra2_tournament_assets.tres`）：**

| Layer ID | 名称 | 素材前缀（`assets/terrain/textures/`） | 来源 | 用途 |
|---|---|---|---|---|
| 0 | grass | `grass_*` | Poly Haven `grass_ground` | 草地基底 |
| 1 | dirt | `dirt_*` | Poly Haven `brown_mud_leaves_01` | 干草/裸土、路肩 |
| 2 | road | `road_*` | Poly Haven `gravel_road` | 原版 DirtRoad 路网 |
| 3 | rock | `ac_rock030_*` | ambientCG `Rock030` | 崖壁/岩台 |
| 4 | sand | `gravel_*`（暖沙色 tint） | Poly Haven `gravel_ground_01` | 沙滩/水边沙地、水下格 |
| 5 | ore | `ac_ground030_*`（金色 tint） | ambientCG `Ground030` | 矿田金色地表 |

未激活的 2 套（`rock_*` = Poly Haven `cliff_side`、`sand_mud_*` = Poly Haven `mud_forest`）作为备选变体保留（此前「十字岭」5 层配置已随旧图移除；6 层在 GL Compatibility 16 texture units 实测通过）。

## 5. 复现方式

打包脚本：`tools/pack_terrain_textures.py` 与 `tools/fetch_ambientcg_terrain.py`（需 Pillow + numpy，使用 `D:/Python/python.exe` 执行）。原始下载 PNG / ZIP 缓存于 `.workbuddy/tmp/terrain_textures_raw/`，不进入仓库；Poly Haven 元数据清单缓存于 `.workbuddy/tmp/terrain_textures_manifest.json`。

```bash
D:/Python/python.exe tools/pack_terrain_textures.py
D:/Python/python.exe tools/pack_terrain_textures.py --size 1024 --source-res 1k
D:/Python/python.exe tools/pack_terrain_textures.py --only grass --force
D:/Python/python.exe tools/fetch_ambientcg_terrain.py
```

脚本通过两站公共 API 动态解析真实下载链接，支持重试、文件校验（PNG 可解码、非空、RGBA/尺寸/非平坦 Alpha 断言）与可选 `--manifest` 输出；重复执行默认复用缓存，不重复下载。

最终纹理目录共 **16 张 RGBA PNG**（8 套材质 × 2 张），合计约 47.5 MiB。
