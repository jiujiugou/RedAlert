# M3 实施总纲（Single-player MVP）

Status: acceptance complete — M3a/M3b/M3c Step 1–12 已执行并验收 — 2026-12-24
分支状态：实现提交 `11f011a` 已推送 `origin/feat/m3-implementation`，并以合并提交 `5427db3` 合入 `main` 推送；未打 `m3` tag。
前置：M1（tag `m1`）与 M2（tag `m2`）已验收冻结；范围与架构依据 `docs/scope.md`、`docs/tech_architecture.md`、`docs/rules.md`、`docs/asset_pipeline.md`、`docs/vertical_slice.md`。

## 0. 分支与版本控制约定

- M3 全部文档、数据与代码只在 `feat/m3-implementation` 上推进；该分支从 `main` 的 M2 冻结提交 `d481fdf` 切出。`main` 在 M3 验收前保持 `m2` 状态。
- M1/M2 的规则、源码语义与文档视为冻结：
  - 不修改 `data/rules/rules.json`、`data/maps/slice_64x64.json`、`docs/vertical_slice.md` 与 M1/M2 三份执行文档的完成语义。
  - 现有 61 条自动测试（M1 31 + M2 30）必须保持通过；M3 默认新增独立数据文件与可选字段，避免破坏 M2 基线。
- M1/M2 若发现 bug：从对应 tag / `main` 切 `hotfix/...`，合回 `main` 并同步进本分支；不移动已发布 tag。
- M3 验收通过后按 M2 模式合并并发 tag：
  `git switch main && git merge --no-ff feat/m3-implementation && git tag -a m3 -m "M3 single-player MVP"`。
  只有用户明确要求时才 commit / merge / push。
- 推送注意：本机 `http.proxy=http://127.0.0.1:7897` 可能导致 GitHub TLS 失败，必要时用 `git -c http.proxy= ... push`。

## 1. 目标与定位

M3 的目标是交付一个**从主菜单开始、可完整重开和退出、与确定性 AI 对抗的单机 MVP**：

- 1 个可玩 Allied-style 阵营（镜像 AI 使用同一套规则与资产，不做第二阵营）。
- 8 种建筑、6 种单位、2 张自制对局地图，一局目标时长 15–20 分钟，可完整分出胜负。
- 双方各自拥有独立资金、电力、生产队列与矿车经济；AI 与玩家使用同一套 `Command` 合同并支付同样成本。
- 基础 shroud/fog、防御建筑、科技前置、矿石净化加成、小地图、主菜单/暂停/重开、基础程序化动画/反馈与合成音效。
- 稳定性与性能门槛：60+ 活动单位、雾与 AI 同时运行时保持目标桌面 60 FPS 体验（验收口径见 `docs/m3_test_steps.md`）。

**里程碑口径**：M2 = Vertical Slice（已冻结）；**M3 = Single-player MVP**；M4 = Server/Multiplayer（post-MVP，不是 M3 前置）。

## 2. 分段结构

| 段 | 范围 | 验收方式 | 是否开 Godot |
|---|---|---|---|
| **M3a — 规格、内容数据与加载器** | 决策门拍板；冻结 8 建筑/6 单位/6 武器、2 张地图、AI profile、扩展字段；`RulesDatabase`/地图/AI profile 加载校验 | 纯 xUnit：CT/SM/AI01 + M1/M2 回归 | 否 |
| **M3b — Core 多 owner、建筑战斗、雾、AI 与胜负** | Protocol/Core 所有权与多 owner 经济；防御建筑自动开火；矿石净化；可见性系统与投影；Skirmish 胜负；确定性 AI | 纯 xUnit：CB/OE/FG/SK/AI/DT 新增 + M3a 11 与 M1/M2 原 61 全绿（103 条）；边界静态检查 | 否 |
| **M3c — 资产、客户端表现与 MVP 验收** | 21 个运行时模型与 P1 视觉门；合成音效；主菜单/HUD/暂停/结果；小地图、雾渲染、程序化动画/FX；性能优化；MV01–MV13 | xUnit 全部 106 条全绿 + 客户端构建 0 warning + MV 交互验收 + 性能记录 | 是 |

切分理由：M3 的风险一是多 owner/AI/雾的确定性，二是 P1 资产与表现层范围失控。M3a/M3b 不开 Godot 先把规则、语义和测试冻结；M3c 只做表现与集成，避免边做画面边改契约。

## 3. MVP 内容冻结候选

### 3.1 建筑（8）与单位（6）

| ID | 显示名 | 类型 | 模型 phase | M3 角色/机制 |
|---|---|---|---|---|
| `a_construction_yard` | Construction Yard | 建筑 | P0 | 初始基地核心；不可作为常规建造按钮（UI 7 个可建建筑） |
| `a_power_plant` | Power Plant | 建筑 | P0 | 提供电力；低电按 owner 影响生产速度 |
| `a_ore_refinery` | Ore Refinery | 建筑 | P0 | 矿车卸货点；owner 作用域 |
| `a_barracks` | Barracks | 建筑 | P0 | 生产步兵（`infantry` 队列） |
| `a_war_factory` | War Factory | 建筑 | P0 | 生产车辆（`vehicle` 队列） |
| `gapill` | Pillbox | 建筑 | P1（视觉门） | 防御建筑：`weapon_id=pillbox_gun`，自动索敌开火、无生产队列 |
| `gatech` | Battle Lab | 建筑 | P1（视觉门） | 科技前置：`a_medium_tank` 的必要前置（数值由 M3a 数据冻结） |
| `gaorep` | Ore Purifier | 建筑 | P1（视觉门） | 被动经济：`ore_bonus_percent > 0`，按 owner 提高卸矿收入 |
| `a_rifleman` | Rifleman | 步兵 | P0 | 基础步兵，已有 `rifle` |
| `a_rocket` | Rocket Soldier | 步兵 | P0 | 反装甲步兵，已有 `rocket_launcher` |
| `a_grenadier` | Grenadier | 步兵 | P0 | 新步兵，使用 `grenade` |
| `a_ore_truck` | Ore Truck | 车辆 | P0 | 采矿/卸载；`OreCapacity>0`、无武器 |
| `a_light_tank` | Light Tank | 车辆 | P0 | 新车辆，使用 `light_cannon` |
| `a_medium_tank` | Medium Tank | 车辆 | P0 | 新车辆，使用 `medium_cannon`；需 `gatech` 前置 |

- 武器共 6 个：`rifle`、`rocket_launcher`（沿用并写入 M3 规则口径）、`grenade`、`light_cannon`、`medium_cannon`、`pillbox_gun`。数值、射程、装填、护甲倍率与成本/建造时间全部在 M3a 的 `data/rules/m3_rules.json` 中冻结，且必须为自制值或真实提取值，不得伪称原版数值。
- **M3 不做第二阵营**：AI 镜像使用同一 `a_*`/`gapill`/`gatech`/`gaorep` 名单；P0 中现有 Soviet 模型留待后续，不进入 MVP 运行时。
- 三种新建筑默认复用 P1 低模 `gapill`、`gatech`、`gaorep`，但必须通过 M3c Step 9 的视觉门（见 3.2）。P3 的 342 个预览派生低模禁止进入核心战斗名单。

### 3.2 资产策略与运行时集合

- 运行时模型集合严格限定为 **21 个**：
  - M2 已有 15 个：5 P0 建筑 + 3 P0 单位 + 4 地形瓦片（`t_grass_00`、`t_dirt_00`、`t_ore_00`、`t_pave_00`）+ 3 FX（`fx_explosion_small/medium/large`）。
  - M3 新增 6 个：`a_grenadier`、`a_light_tank`、`a_medium_tank`（P0）与 `gapill`、`gatech`、`gaorep`（P1）。
- 建筑 footprint 只来自 `m3_rules.json`，不得从 `asset_inventory.json` 的 `dimensions_m` 推导；P1 资产实际尺寸差异（如 `gapill` 4.512×4.404×2.371 m、`gatech` 11.302×11.326×14.26 m、`gaorep` 14.976×15.186×7.313 m）只用于 `AssetSync` 尺度/朝向校验。
- P1 视觉门（M3c 开始前）：导入后抽检 + 截图对比，要求与 P0 在同一镜头下不躺倒、不悬空、尺度不突兀、基础颜色/明暗可接受；若未过门，必须先做模型归一化或手写 P0 风格替代模型，再进入 UI 集成，禁止带病验收。
- 不导入全量 631 模型；不把 P2/P3 加入 MVP；`AssetSync` manifest 由 15 更新为 21，并记录 P0/P1 phase 与 source inventory 路径。
- 程序化动画/反馈默认使用现有静态 GLB：不要求授权骨骼 clip；如 M3a 决定补 clip，仅作为增强，不得阻塞 MVP 主体。

### 3.3 地图

- 2 张自制对局地图，不放静态胜利目标、不使用 `player_spawn`/`enemy_targets` 语义：
  - `m3_twin_basins`：64×64，基地对角、双方各具备近矿与中央通道。
  - `m3_iron_crossing`：96×96，更长行进距离与侧翼矿区，用于压力与地图尺度验证。
- 地图目录 `data/maps/m3_maps.json` 列出显示名、相对文件名、宽高；客户端菜单从目录读取，不把地图列表硬编码在 UI。
- 公平性要求：双方初始资产完全相同（1 Construction Yard + 1 Ore Truck + 2 初始战斗单位），双方主基地到最近矿格的可达距离一致或镜像对称；地图必须验证从每个 owner 基地到矿格、到敌方基地/攻击集结区的连续可走路径。
- 新地图文件 schema 见第 5 节；M2 `slice_64x64.json` 保持不变。

### 3.4 AI（镜像、确定性、同规则）

- AI 控制 owner 1，玩家为 owner 0；M3 仅一个难度 profile（Normal），`data/ai/skirmish_normal.json`。
- **纯决策、无内部可变状态**：`SkirmishAi.Decide(ownProjectedSnapshot, tick)` 只读自己的投影快照与静态地图上下文，返回 `Command` 列表；相同输入产生逐项相同命令。
- **不作弊**：AI 的建造/训练命令通过同一 `Simulation.ApplyCommand` 校验，支付自己的 credits、遵守前置/队列/地形/可见性；不直接写 Core 私有状态，不从 Godot 读状态，不使用非确定性随机/时间。
- 信息边界：AI 只拿 `GetSnapshotFor(1)`（自己全部实体 + 当前可见敌军；其他 owner 实体不可见），但可使用静态地图知识（双方初始基地坐标、矿格/阻挡布局）做寻路与推进；不得读取实时敌方隐藏单位。
- 初始提案 profile（M3a Step 1 冻结字段名与初始值，调平衡可改数值但保持 provenance）：
  - `decision_interval_ticks=10`（20Hz 下每 0.5s）、`first_attack_units=4`、`attack_wave_size=3`、`max_combat_units=24`、`desired_harvesters=2`。
  - `build_order`: `a_power_plant → a_ore_refinery → a_barracks → a_power_plant → a_war_factory → gapill → gaorep → gatech`（列出次数即目标数量，电厂目标 2）。
  - `train_order`: `a_rifleman → a_grenadier → a_rocket → a_light_tank → a_medium_tank`，按可用性/队列空闲/低计数均衡选择。
- 行为闭环：
  1. 按 `build_order` 逐项补建（已存在+在建计入目标数；被毁则重建）；低电优先补电厂；在己方基地附近按确定性扫描顺序找合法 footprint；资金/前置/队列/位置不满足时等待而非跳过前置。
  2. 先保证 `desired_harvesters` 个矿车；然后按 `max_combat_units` 上限（含初始战斗单位）、生产队列空闲与低计数优先训练战斗单位。
  3. 矿车空载且静止 → 发 `HarvestCommand` 到快照内最近矿格（距离相同按 y/x）；满载由 Core 自动回最近己方精炼厂。
  4. 有可见敌军 → 静止战斗单位对最近可见敌军发 `AttackCommand`（距离相同按 EntityId）；已攻击同一目标不重复发令，避免重置装填。
  5. 无可见敌军且己方战斗单位数 ≥ `first_attack_units` → 每次最多 `attack_wave_size` 个空闲战斗单位向敌方基地附近的确定性可达集结格发 `MoveUnitCommand`（集结格从静态敌方基地坐标按固定顺序选未被阻挡且可走者）；进入视野后由第 4 条接管。
- AI 命令在 `AdvanceOneTick` 中于 tick 起点、执行本 tick 待处理命令之前生成，并以当前 tick 的 AI 投影快照计算；到期定义为 `_tick % decision_interval_ticks == 0`（`_tick` 在 tick 起点先自增，默认 interval=10 时首次决策在 tick=10），比赛结束后不再决策；生成命令追加在玩家已入队命令之后，按 FIFO 执行。AI 无持久化决策状态，状态哈希不需要额外 AI 内部状态。

### 3.5 Shroud / fog（基础实现）

- 目的：让单机 MVP 具备可感知的侦察与战争迷雾；不做高级视线遮挡。
- 每 owner 维护 `Explored`（永久）与 `Visible`（当前 tick）：
  - 视线源：自己的单位（`UnitSpec.SightCells`）和已建成建筑（`BuildingSpec.SightCells`，建筑按 footprint 格到观察格的最小整数平方距离判定）。
  - 判定：`dx*dx + dy*dy <= sight*sight`；`sight=0` 不贡献；不做地形/建筑遮挡（M3 明确简化）；视野数组按行优先（y 外层、x 内层）输出。
  - `Explored |= Visible`；建筑/单位被毁后失去其贡献，但 `Explored` 保留。
- `GetSnapshotFor(viewer)` 过滤：
  - 始终包含 viewer 自己的全部单位/建筑、自己的资源与生产队列、自己的 `VisibilitySnapshot`。
  - 仅当敌军单位所在格可见，或敌军建筑任一 footprint 格可见，才加入投影的单位/建筑列表。
  - `OreCells` 与 `BlockedCells` 保留全图几何（渲染与寻路/表现方便），客户端用 `VisibilitySnapshot` 覆盖 shroud；这是 MVP 明确限制，M4 再按观察者裁剪地图数据。
- 战斗索敌/命中不使用 fog 做权威遮蔽：防御建筑与已下达的 `AttackCommand` 仍按 Core 权威状态/射程结算；fog 是观察投影与 AI 感知边界。此简化写入文档与测试，避免宣称完整战争迷雾。

### 3.6 表现、输入、菜单与音频

- 主流程：启动进入主菜单（标题、地图选择、`Start Skirmish`、`Quit`）→ 对局 HUD → `P` 暂停（Resume / Restart / Main Menu）→ 结果覆盖层（VICTORY / DEFEAT / DRAW，Play Again / Main Menu）。
- 对局输入保持 M2 语义并扩展：
  - `1–7`：选择 7 种可建建筑（Construction Yard 除外）；`F1–F6`：训练 6 种单位；左键点选/框选；右键移动/采集/攻击；`Esc` 取消建造/清空选择；`P` 暂停/恢复；`M` 静音切换（SFX）。
  - 建造/训练请求仍只发 `Command`；Core 拒绝时显示原因，客户端不自行扣费/改状态；`LocalGameSession` 校验命令 `OwnerId` 必须等于本地 viewer 0。
  - 菜单/暂停/结果层拦截鼠标并禁用对局输入；暂停时不再 `AdvanceTick`，但渲染继续。
- HUD：
  - 资源栏显示 viewer 的 Credits、Power、LOW POWER；选中面板/生产队列显示 viewer 数据。
  - 底部/侧边指令栏采用两行布局适配 1280×720：上排 7 个建筑按钮、下排 6 个单位按钮，带热键与成本；不得溢出屏幕。
  - 结果覆盖层由快照 `MatchOutcome` 与事件双重保障；重开/返回菜单必须彻底释放旧 `MatchRoot`/节点/音频播放器，不能残留旧 session 更新或重复连接。
- 小地图：`Minimap` Control 绘制地形/阻挡、矿格、己方建筑/单位、可见敌军、未探索/已探索未可见遮罩；左键点击小地图移动相机焦点；不把隐藏敌军画到小地图。
- 3D 雾渲染：`FogOverlay`（合并网格或 MultiMesh）按 `VisibilitySnapshot` 显示未探索黑幕与已探索暗化；不能使用每格一个 Node；仅在可见/已探索变化时重建，渲染开销在性能验收中测量。
- 程序化动画/反馈（默认路线）：
  - 移动朝向按格位移更新；步兵移动轻微上下起伏，车辆移动轻微俯仰/侧倾；静止保持直立贴地。
  - `weapon_fired` 触发可见攻击者的枪口闪光/后坐；`entity_destroyed` 触发既有 `fx_explosion_small/medium/large` 临时实例（单位 small、车辆/建筑按规模选择 medium/large），按类型回收，不得每次事件创建永不释放的节点。
  - 建筑完成短暂弹出/缩放反馈；采集卸载由资源刷新 + 音效/状态提示反馈。**不要求骨骼动画、复杂粒子或最终美术打磨。**
- 音频（默认路线）：无用户提供的授权原始音频时，使用 `tools/generate_m3_sfx.py` 生成确定性的短 WAV 占位音效并写入 `src/desktop/assets/audio/` 与 `audio_manifest.json`，provenance `generated:m3_sfx_v1`；禁止从 MIX 提取/分发原版音频、禁止付费音效服务。
  - 计划 13 个 SFX id：`ui_click`、`build_start`、`build_complete`、`unit_ready`、`rifle_shot`、`rocket_shot`、`cannon_shot`、`explosion_small`、`explosion_large`、`ore_unload`、`victory`、`defeat`、`error`。
  - 客户端 `AudioManager` 只监听 UI/`SimulationEvent`，使用池化 `AudioStreamPlayer`，限制同帧同音效并发；`M` 静音只影响客户端音频，不影响 Core。若用户提供授权音频，可在 M3c 验收前替换映射并记录实际来源。

## 4. M3a 决策门（Step 1 必须拍板并记录）

1. **规则路线**：默认路线 B（无原版文件）→ 新建 `data/rules/m3_rules.json`，`baseline="custom-m3-mvp"`，顶层与每条记录 provenance 为 `custom:m3_mvp_v1`；**不改 M2 `rules.json`**。若用户提供自有 `rulesmd.ini`/`artmd.ini`，改走路线 A 并在每条记录写真实字段路径；两条路线不得混合。
2. **内容名册**：冻结第 3.1 节 8 建筑/6 单位/6 武器 ID、成本/时间/前置/电力/武器参数；任何改动先改数据与测试再改实现。
3. **资产与 P1 使用**：确认 `gapill`/`gatech`/`gaorep` 作为候选，以 M3c Step 9 视觉门为准；若 M3a 已能判定不可用，提前改用手写 P0 风格替代模型，不把问题拖到验收。
4. **动画路线**：冻结为「程序化表现 + 既有 FX」；是否追加骨骼 clip 不阻塞 M3 MVP。
5. **音频路线**：冻结为「本地确定性合成占位 SFX」；用户提供可授权音频时另记来源。
6. **地图**：冻结 `m3_twin_basins`（64×64）、`m3_iron_crossing`（96×96）与目录 schema。
7. **AI profile**：冻结 `data/ai/skirmish_normal.json` 字段名与初始 build/train order（数值可在 M3c 调平衡，但必须更新 profile 并重跑 AI/DT 测试）。
8. **契约**：冻结第 5–6 节的数据 schema、命令/快照/事件扩展、`IGameSession.ViewerOwnerId`、`CreateSkirmishScenario`、胜负与雾口径；冻结后 M3b/M3c 不得改名或暗改语义。

## 5. 数据与 schema 扩展（冻结）

### 5.1 M3 规则文件

- 路径：`data/rules/m3_rules.json`；`schema_version` 保持 `1`（在冻结字段上做**可选追加**，使 M2 数据仍可加载、M2 61 条测试不变）。
- 顶层字段沿用 M2：`schema_version`、`baseline`、`provenance`、`cell_size_m`、`tick_hz`、`starting_credits`、`low_power_speed_percent`、`cancel_refund_percent`、`harvest_ore_per_tick`、`credits_per_ore`、`buildings`、`units`、`weapons`。
- `BuildingSpec` 追加可选字段（JSON 缺失时默认；M3 数据必须显式给出全部建筑 `sight_cells>0`）：
  - `weapon_id`（string，默认 `""`；非空必须存在于 `weapons`；只有防御建筑有武器）
  - `sight_cells`（非负 int，默认 `0`）
  - `ore_bonus_percent`（非负 int，默认 `0`，建议上限 100）
- `UnitSpec`/`WeaponSpec` 字段名不变；M3 数据中所有建筑/单位/武器 `provenance` 按路线统一。
- 加载期校验扩展：未知建筑 `weapon_id` 报字段路径；负 `sight_cells`/`ore_bonus_percent` 报字段路径；建筑前置图必须无环；每个单位的 `queue_key` 必须至少有一座建筑以 `produces_queue_key` 提供生产者；每个非空武器必须覆盖所有 armor 类型（沿用 M2）；单位/建筑前置与生产者引用必须存在；M3 内容还必须满足第 3.1 节角色约束（由 CT 测试保证）。
- 固化语义：`ore_bonus_percent` 对同 owner 所有已完成建筑取**最大值**（不叠加）；卸矿收入为
  `gross = OreLoad * CreditsPerOre`，`gain = gross * (100 + maxBonusPercent) / 100`（整数向下取整）。

### 5.2 Skirmish 地图与目录

`data/maps/m3_maps.json`：

```json
{
  "schema_version": 1,
  "maps": [
    { "map_id": "m3_twin_basins", "display_name": "Twin Basins", "file": "m3_twin_basins.json", "width": 64, "height": 64 },
    { "map_id": "m3_iron_crossing", "display_name": "Iron Crossing", "file": "m3_iron_crossing.json", "width": 96, "height": 96 }
  ]
}
```

`data/maps/m3_*.json`：

```json
{
  "schema_version": 1,
  "map_id": "m3_twin_basins",
  "width": 64,
  "height": 64,
  "blocked_cells": [ { "x": 0, "y": 0 } ],
  "ore_cells": [ { "x": 0, "y": 0, "amount": 60 } ],
  "initial_buildings": [ { "type_id": "a_construction_yard", "owner_id": 0, "x": 8, "y": 8 } ],
  "initial_units": [ { "type_id": "a_rifleman", "owner_id": 0, "x": 12, "y": 8 } ]
}
```

（以上坐标仅示意 schema，不是定稿地图布局；实际坐标 M3a 冻结。）

- 解析与创建校验：`schema_version=1`；尺寸 >0；blocked 不重复；ore 不重复、不与 blocked 重叠、`amount>0`；初始 owner 只能为 `0/1`；每个 owner 必须有一座 Construction Yard；初始建筑 footprint 全部在界内且不重叠 blocked/ore/其他建筑；初始单位格必须可走、无占用、不重复、不与建筑或矿格冲突（以最终规则 footprint 校验）；M3a 另以测试验证两张图连通性与公平性。
- `SkirmishMap` 不包含 `enemy_targets`；`SliceMap`/`slice_64x64.json` 保持原样用于 M2 回归。

### 5.3 AI Profile

`data/ai/skirmish_normal.json`：

```json
{
  "schema_version": 1,
  "id": "normal",
  "display_name": "Normal",
  "provenance": "custom:m3_mvp_v1",
  "decision_interval_ticks": 10,
  "first_attack_units": 4,
  "attack_wave_size": 3,
  "max_combat_units": 24,
  "desired_harvesters": 2,
  "harvester_unit_id": "a_ore_truck",
  "power_building_id": "a_power_plant",
  "build_order": [
    "a_power_plant", "a_ore_refinery", "a_barracks", "a_power_plant",
    "a_war_factory", "gapill", "gaorep", "gatech"
  ],
  "train_order": [
    "a_rifleman", "a_grenadier", "a_rocket", "a_light_tank", "a_medium_tank"
  ]
}
```

- 加载校验：字段齐全且 provenance 非空；`decision_interval_ticks>0`、`first_attack_units≥1`、`attack_wave_size` 在 `1..max_combat_units`（不强制 ≤ `first_attack_units`）、`max_combat_units≥first_attack_units`、`desired_harvesters≥1`；所有 `build_order` ID 必须是 `RulesDatabase.Buildings` 中存在且 `cost>0` 的建筑（允许重复表示目标数量）；`train_order` ID 必须是存在、`cost>0`、`weapon_id` 非空的单位；`harvester_unit_id` 必须是存在且 `OreCapacity>0`、`weapon_id` 为空的单位；`power_building_id` 必须存在、`cost>0`、`power_produced>0`。违规抛带字段路径的异常。

## 6. 冻结的类型契约（M3 在 M2 上增量扩展）

### 6.1 Protocol

```csharp
// Commands.cs：Move/Harvest/Attack 追加可选 OwnerId（放末尾，默认 0，M2 调用不破坏）
public sealed record MoveUnitCommand(int UnitId, GridPos Target, int OwnerId = 0) : Command;
public sealed record HarvestCommand(int UnitId, GridPos OreCell, int OwnerId = 0) : Command;
public sealed record AttackCommand(int UnitId, int TargetEntityId, int OwnerId = 0) : Command;
// PlaceBuildingCommand / StartProductionCommand / CancelProductionCommand 保持既有 OwnerId 字段
// PlaceBuildingCommand 仍只用于 graybox；Slice/Skirmish 规则会话一律拒绝 unsupported_command

public interface IGameSession
{
    int ViewerOwnerId { get; }
    CommandResult SendCommand(Command command);
    void AdvanceTick();
    SimulationSnapshot GetSnapshot();
    IReadOnlyList<SimulationEvent> DrainEvents();
}

public readonly record struct UnitSnapshot(
    int Id, int OwnerId, GridPos Cell, GridPos PrevCell, int Hp, int MaxHp, bool Moving,
    int OreLoad = 0, string TypeId = "", int AttackTargetId = 0);

public readonly record struct ProductionSnapshot(
    string QueueKey, string ItemTypeId, int ProgressTicks, int TotalTicks, int OwnerId = 0);

public sealed record SimulationEvent(
    int Tick, string Kind, int EntityId, string Detail,
    int OwnerId = -1, int TargetEntityId = 0);

public readonly record struct VisibilitySnapshot(
    int OwnerId, GridPos[] VisibleCells, GridPos[] ExploredCells);

public sealed record SimulationSnapshot(
    int Tick, int MapWidth, int MapHeight, GridPos[] BlockedCells, GridPos[] OreCells,
    UnitSnapshot[] Units, BuildingSnapshot[] Buildings,
    ProductionSnapshot[] ProductionQueues, ResourceSnapshot Resources,
    int ViewerOwnerId = 0,
    string MatchOutcome = "ongoing",
    VisibilitySnapshot? Visibility = null);
```

- 所有现有构造调用（M2 测试的 4 参数 `SimulationEvent`、旧 `SimulationSnapshot`/`ProductionSnapshot`/`UnitSnapshot`）必须继续编译并保持既有字段；新增值均为末尾可选参数。
- 事件 `OwnerId` 语义：`-1` = 公共事件（`entity_destroyed`、`weapon_fired` 等）；`0/1` = 仅该 owner 相关（生产、卸矿、Victory/Defeat/Draw）。`DrainEventsFor(viewer)` 返回 `OwnerId < 0 || OwnerId == viewer`；`DrainEvents()` 保留全量用于测试/诊断。
- 事件类型新增/沿用：`production_completed`、`production_cancelled`、`production_failed`、`production_rejected`、`harvester_unloaded`、`entity_destroyed`、`weapon_fired`（`EntityId`=攻击者，`TargetEntityId`=目标，`Detail`=weapon id）、`Victory`、`Defeat`、`Draw`。
- `MatchOutcome` 取值固定为 `"ongoing" | "victory" | "defeat" | "draw"`，总是相对快照 viewer 视角；全量 `GetSnapshot()` 以 owner 0 视角兼容 M2。

### 6.2 Core API 与语义

```csharp
// Simulation
public static Simulation CreateSkirmishScenario(
    RulesDatabase rules,
    SkirmishMap map,
    SkirmishAiProfile? aiProfile = null,
    int? startingCredits = null);

public SimulationSnapshot GetSnapshot();              // 全量诊断/测试：全部实体与队列，Visibility=null，Resources/Outcome 以 owner0 兼容
public SimulationSnapshot GetSnapshotFor(int ownerId); // 观察者投影：自己 + 可见敌军，自己资源/队列，Visibility 非空
public IReadOnlyList<SimulationEvent> DrainEvents();
public IReadOnlyList<SimulationEvent> DrainEventsFor(int ownerId);
public string GetMatchOutcome(int ownerId);
public ResourceSnapshot GetResources(int ownerId);
public int CreditsFor(int ownerId);                  // 旧 Credits 属性保留为 owner0
public bool HasVictory { get; }                      // M2 slice 语义保留

// AI
public sealed class SkirmishAi
{
    public SkirmishAi(SkirmishAiProfile profile, RulesDatabase rules, SkirmishMap map, int ownerId = 1);
    public IReadOnlyList<Command> Decide(SimulationSnapshot ownProjectedSnapshot, int tick);
}

// RulesDatabase
public sealed record BuildingSpec(
    string Id, string DisplayName, int Cost, int BuildTicks, int Strength, Footprint Footprint,
    int PowerProduced, int PowerConsumed, string[] Prerequisites,
    string ProducesItemId, string ProducesQueueKey, string Armor, string Provenance,
    string WeaponId = "", int SightCells = 0, int OreBonusPercent = 0);
```

- **场景初始化**：`CreateSkirmishScenario` 按地图初始实体填充双方；`startingCredits` 为 null 时双方使用 `rules.StartingCredits`，非 null 时须 ≥ 0 且双方使用同一值（负值抛 `ArgumentOutOfRangeException`）。
- **所有权**：`MoveUnitCommand`/`HarvestCommand`/`AttackCommand` 的执行与校验要求 `unit.OwnerId == command.OwnerId`；Place/Start/Cancel 使用 `command.OwnerId` 的 owner 状态。`LocalGameSession.SendCommand` 额外拒绝 `command.OwnerId != ViewerOwnerId` 的命令（`invalid_owner`，零副作用），并实现 `ViewerOwnerId = 0`。Core 内部 AI 直接走 `ApplyCommand`（owner 1）。
- **多 owner 经济/生产**：所有 credits、电力、低电、矿车卸货、生产队列、退款均按 owner 隔离；`ProductionOrder`/快照带 `OwnerId`；队列处理排序按 `OwnerId` 升序再 `QueueKey` 字典序（M2 单 owner 顺序不变）；卸矿只找同 owner 已建成精炼厂；矿车/攻击/移动/采集均做 owner 校验。
- **建筑战斗**：`BuildingState` 记录 `WeaponId`（从 spec 读取）与 `AttackCooldown`；每 tick 在单位结算后按 Id 升序处理有武器建筑：按射程自动选最近敌方实体（距离相同按 EntityId 升序），冷却归零时按 `weapon_fired`/伤害/击毁规则开火；不攻击友军；击毁建筑清占用并移除；M2 无防御建筑，行为不改变 M2 测试。
- **Ore Purifier**：按 5.1 公式在 `AdvanceDocking` 卸货时对同一 owner 的 `OreLoad * CreditsPerOre` 应用最大 `ore_bonus_percent`；`harvester_unloaded` 事件 OwnerId 为精炼厂 owner。
- **胜负**：
  - M2 slice：静态 `IsVictoryTarget` 被毁仍触发 `Victory` + `HasVictory=true`（不变）。
  - Skirmish：某 owner 的存活建筑数与存活单位数同时为 0 即被淘汰；仅剩一个存活 owner 时该 owner 快照 `victory`，其他 `defeat`；全部为 0 则 `draw`；结果事件按 owner `Victory`/`Defeat`/`Draw` 各发一次。比赛结束后 `ApplyCommand` 返回 `match_over`，AI 不再决策，不再产生重复结果事件。`AdvanceOneTick` 在结束后不再执行任何游戏动作（客户端停止调用 tick；测试确认状态稳定）。
- **tick 固定顺序（Skirmish/Slice 一致，M2 语义兼容）**：
  1. `_tick++`；
  2. 若比赛进行中且 AI 到期，用 `GetSnapshotFor(1)` 生成命令并入队（追加在已有玩家命令后）；
  3. 按 FIFO 执行本 tick 待处理命令（每条执行时再次校验）；
  4. 推进生产（按 owner 的低电系数与确定队列顺序；完成时生成建筑/单位、发事件/退款）；
  5. 按单位 Id 升序移动；
  6. 按单位 Id 升序结算：攻击优先，其次 docking，其次 harvest（沿用 M2）；
  7. 按建筑 Id 升序结算有武器建筑自动开火；
  8. 判定并一次性发出胜负事件，冻结结果；
  9. 重算所有 owner 的 `Visible`/`Explored`。
  - 初始 `Visible`/`Explored` 在 `CreateSkirmishScenario` 填充实体后先算一次。
- **可见性**：见 3.5；`GetSnapshotFor` 的数组均返回副本（防御性数组），`VisibilitySnapshot.VisibleCells/ExploredCells` 行优先且稳定排序；`Simulation.GetSnapshot()` 不裁剪、`Visibility=null`。
- **确定性/哈希**：`StateHasher.Compute` 扩展包含按 owner 排序的 credits、带 `AttackCooldown` 的建筑状态、生产 owner、explored/visible 状态（或由等价完整状态推导的 explored bitmask）、比赛结果；不包含时间、随机、字典枚举顺序或 AI 可变状态。`ComputeStateHash()` 在相同初态 + 相同命令序列下双跑逐字符相同。
- **SkirmishAi**：无内部可变状态，`Decide` 只读 6.2 参数与静态 `SkirmishMap`（初始基地坐标/阻挡/矿格布局）；所有返回命令 `OwnerId=1`；不直接调用私有集合修改；实际入队由 Simulation 走 `ApplyCommand`。生产/建造校验失败的命令不得破坏状态。

## 7. 文件落地清单

```text
data/rules/m3_rules.json                 # 8 建筑/6 单位/6 武器，optional building fields
data/maps/m3_maps.json                   # 2 张地图目录
data/maps/m3_twin_basins.json            # 64x64
data/maps/m3_iron_crossing.json          # 96x96
data/ai/skirmish_normal.json             # AI profile
tools/AssetSync/                         # M3 扩展到 21 个模型（保留既有工具模式）
tools/generate_m3_sfx.py                 # 确定性生成 13 个 WAV + audio_manifest.json
src/common/Protocol/
  Commands.cs / Snapshots.cs / IGameSession.cs  # 第 6.1 节
src/common/Core/
  RulesDatabase.cs                       # optional building fields + 校验
  SkirmishMap.cs / SkirmishMapCatalog.cs # 地图加载/目录
  SkirmishAiProfile.cs / SkirmishAi.cs   # profile 加载 + 纯决策 AI
  VisibilitySystem.cs                    # per-owner visible/explored
  Simulation.cs / EconomySystem.cs / ProductionSystem.cs / CombatSystem.cs
  Movement / Visibility / MatchOutcome   # 按第 6.2 节语义扩展；StateHasher.cs 更新
src/desktop/scripts/
  Session/LocalGameSession.cs            # ViewerOwnerId=0, CreateSkirmish(mapId), 投影/事件过滤
  Bootstrap/Bootstrap.cs                 # 菜单/对局切换/暂停/重开/清理
  UI/Hud.cs / MainMenu.cs / PauseMenu.cs / ResultOverlay.cs / Minimap.cs
  Input/InputController.cs               # 新增按钮/热键/暂停/菜单拦截
  World/EntityView.cs                    # 程序化动画/FX/血量/反馈
  World/FogOverlay.cs / MapRenderer.cs
  Audio/AudioManager.cs
  World/AssetLoader.cs                   # 21 模型 manifest
src/desktop/assets/
  manifest.json                          # asset_count=21
  models/                                # 只含选择的 21 个模型
  audio/audio_manifest.json + *.wav      # 13 个生成音效
tests/RedAlert.Core.Tests/
  RulesTests.cs / AssetSyncTests.cs / CombatTests.cs / EconomyTests.cs
  ProductionTests.cs / DeterminismTests.cs / ProtocolTests.cs
  M3ContentTests.cs / M3MapTests.cs / M3FogTests.cs / M3AiTests.cs / M3SkirmishTests.cs ...
docs/
  m3_plan.md / m3_dev_steps.md / m3_test_steps.md
  scope.md / asset_pipeline.md / README.md  # 状态与导航同步（M1/M2 冻结文档不改语义）
```

## 8. 完成定义（DoD）

对齐 `docs/m3_test_steps.md` 的自动测试、确定性门与 MV01–MV13：

- [x] `dotnet build RedAlert.sln -c Debug` 0 error / 0 warning；`dotnet test` 全绿（原 61 条 + M3 新增 45 条 = 106 条，以 `docs/m3_test_steps.md` 清单为准）
- [x] `src/desktop/RedAlert.Client.csproj` 构建 0 error / 0 warning；Godot 启动/切换菜单/对局无 error/warning 洪泛
- [x] 架构边界 `BOUNDARY_OK` / `NO_PACKAGES_OK`；Core/Protocol 无 Godot/ASP.NET/时间/非确定随机/第三方包；AI 不做状态直写
- [x] 8 建筑、6 单位、2 张地图、21 个运行时模型、13 个合成 SFX 全部可从数据加载并有 provenance；无 P2/P3/631 全量运行时资产
- [x] 两名 owner 的资金/电力/生产/矿车/卸矿/退款独立；所有用户/AI 命令所有权校验生效；非法命令零副作用
- [x] 防御建筑、科技前置（`a_medium_tank` 需 `gatech`）、Ore Purifier 加成、shroud/fog 投影、淘汰/胜负/平局与结束后锁定全部通过
- [x] AI 在两张地图上均能通过合法 Command 完成基地建设、采集、训练、侦查推进与攻击；在自动化场景中可击败被动玩家；双跑确定性一致
- [x] 主菜单可选两张地图开始；暂停/恢复/重开/返回菜单；结果覆盖层正确显示 Victory/Defeat/Draw；小地图与雾同步；HUD 两行按钮在 1280×720 不溢出
- [x] 程序化动画/反馈与音效可用，静音切换有效；无节点泄漏/音频泄漏
- [x] MV13 性能门：60+ 单位与雾/AI 同时活动时平均 ≥55 FPS、p95 帧时间 ≤25ms（目标 60 FPS），节点数稳定无持续增长
- [x] `docs/scope.md`、`docs/asset_pipeline.md`、`README.md` 与 M3 文档状态一致；M1/M2 冻结内容未被修改；验收后再按第 0 节合并/tag

## 9. M3 明确不做（Non-goals）

- 多阵营、完整战役/任务脚本/触发器、超级武器、海空军、工程师占领、维修/服务 depot、围墙/地形改造、盟军/苏联全部单位。
- 原版 631 资产运行时导入、P2/P3 核心资产、最终美术/骨骼动画全集、最终平衡、完整音乐/配音。
- 联机、服务器、账号、存档/读档、录像回放、多人同步（M4 及以后）。
- 高级战争迷雾（视线阻挡、单位声音暴露、按观察者地图裁剪）、高级寻路缓存/流场、复杂 UI 主题。

## 10. 风险与应对

| 风险 | 表现 | 应对 |
|---|---|---|
| 多 owner 改造破坏 M2 | 原 61 条测试编译/语义失败 | 可选字段放末尾；M2 `rules.json`/`slice_64x64` 不动；每步跑原有全部测试与 D 组 |
| AI 通过直写或超经济作弊 | 测试出现无来源实体/资金 | AI 只返回 Command 经 `ApplyCommand`；OE/AI 测试检查零资金/事件/队列一致性 |
| fog 范围膨胀 | 变成完整视野/遮挡系统 | 固定为圆形半径 + explored 累积 + 快照过滤；明确不做 LoS 遮挡；先过 FG 测试 |
| P1 模型质量/尺度 | 建筑躺倒、过大、风格突兀 | M3c Step 9 专设视觉门；失败则归一化/替代模型，禁止带病进入 UI/验收 |
| 音频/动画授权或工时 | 无授权素材、无法批量做 clip | 默认本地合成 SFX + 程序化反馈；用户可替换授权素材；骨骼 clip 明确非 MVP 阻塞项 |
| 性能退化（单位/FX/雾/小地图） | 60 单位掉帧、节点增长 | 雾合并网格、小地图重绘节流、FX/音频池化、避免每帧建节点；MV13 度量并优化后验收 |
| 地图/AI 卡死或拖延 | AI 不出兵/不结束对局 | 连通性与公平性测试；AI 里程碑与被动胜测试；AI 无隐藏状态重跑确定性 |
| 范围膨胀 | 顺手加第二阵营/联机/存档 | 一律延后；按第 9 节 Non-goals 拒绝，M3c 结束即冻结 |
