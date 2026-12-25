# 连续地形地图设计参考与首图规格


## 1. 参考对象拆解

### 1.1 Company of Heroes 3：战术地形语言

CoH3 的地图不是「一张好看的地表」，而是由**区域布局（area layout）→ 掩体与射界 → 美术主题**三层叠加的战术结构。

1. **先定区域布局，再塑造地形** `[官方]`：Relic 开发日志明确说明，地图先以纸面/数字方案经设计师与美术委员会投票，进入编辑器后先用立方体、阻挡体等占位物测试「区域布局」，**围绕区域塑造地图，而不是把区域硬塞进已有地图**；并强调「越早决定区域布局，地图上的争夺通常越激烈」「地图越艺术化，越难做主要布局改动」。
   - `[本项目适配推断]`：本作先冻结控制点/脊线/道路控制表（第 3 章），再由确定性高度场函数生成地表，最后才铺 CC0 PBR 材质；禁止先铺材质再改高度。
2. **掩体是方向性、分级的战术资源** `[官方/数据]`：CoH3 掩体分轻掩体（植被、木栅栏、弹坑：提升命中抗性与压制抗性，对 AoE 无效）与重掩体（岩石、瓦砾、石墙、残骸：额外 50% 减伤），且**大部分掩体是方向性的**，必须位于单位与火力来源之间；小队需半数以上模型进入掩体才显示护盾 `[数据]`。建筑驻防（Garrison）是独立强点，可被手榴弹/爆破/破墙（Breach）清除 `[官方]`。
   - `[本项目适配推断]`：虽然当前无步兵与掩体运行时，地形仍需预置「掩体带」几何：四个象限的岩石露头（对应重掩体）、土埂与浅洼（对应轻掩体），并在离线地图元数据里以 `cover_belt` 标注位置与类型，供后续玩法阶段直接绑定，不重新改地形。
3. **Height Gameplay：高地同时改变视线、弹道与交战结果** `[官方]`：CoH3 地形本身阻挡 Line of Sight（TrueSight 含地形遮挡）与射击；占据高度优势的单位获得武器精度加成，并**抵消敌方掩体加成**；摧毁建筑有「阻挡视线/仅作掩体/完全铲平」三态，直接改变射界 `[官方]`。
   - `[本项目适配推断]`：中央枢纽 +6.4 m 相对河谷 -2.6 m 的 9.0 m 高差，是「制高点 + 视线阻断」的双重结构；出生点 LOS 屏蔽完全由连续地形本身完成，不依赖建筑或树线资源。
4. **领土点分级控制争夺密度** `[官方]`：燃料/弹药点回归 CoH1 的 +5 / +10 / +16 分级，设计师可在不改变总收入的前提下调整点位数量，并用高价值点突出关键区域（如 Twin Beaches 的 Bacon Hill 值 +16 燃料）`[官方]`；coh3stats 收录 65 张地图，逐点列出资源点、收入与尺寸（如 Red Ball Express 8p 为 576×384，可玩 468×275，21 个可争夺点，总燃料 40/min）`[数据]`。
   - `[本项目适配推断]`：本阶段不实现经济，但用「价值分级」决定地形争夺重心：中央枢纽 = 高价值（+16 等价）、两条对角路中继鞍部 = 中价值（+10）、四象限掩体带 = 低价值（+5）。中央枢纽因此必须同时具备可达性、视野与掩体边缘，而不是孤峰。
5. **道路与障碍的节奏：车道（lane）决定打法** `[社区]`：社区地图指南指出，线性地图上的单一燃料车道偏向早期侵略，宽地图多燃料点偏向合成兵种灵活调配，小巷密集城市图抬高英军阵地与重武器作用；经典 lane map（Crossing in the Woods）的燃料时机与切断（cut-off）决定大部分对局；Cliff Crossing 因垂直高差让火炮/迫击炮更强但需要视野控制；Bologna 强调「瞄准线是关键，守住广场与庭院，防备废墟间侧翼」`[社区]`。
   - `[本项目适配推断]`：避免「单一胜负车道」——十字岭提供 1 条正面主路、1 条侧翼河谷路、4 条象限自由机动带，使任何一侧都不存在唯一必经点。

### 1.2 War Thunder：载具地形语言

War Thunder 的地图以「载具机动性 + 俯角/装甲角 + 出生保护」为硬约束，其官方地图迭代有清晰的可核验记录。

1. **高度差与 hull-down（卖头）**：hull-down 指把车体藏在反斜面或矮障碍后，仅露出炮塔，以俯角与炮塔正面装甲换取防护并减小被弹面积 `[社区/术语]`；具体可行性受俯角硬约束：Tiger 有 8° 俯角、炮塔正面近 150 mm，适合 hull-down；Leopard 系列 9° 俯角被推荐用于 Poland/Maginot 等丘陵图；T-26 的 -6° 被明确写为「无法有效从地形后方的 hull-down 位置开火」`[官方/社区]`。
   - `[本项目适配推断]`：本设计在十字岭反斜面（坡度 8–14°）与四象限 0.9 m 土埂处布置 hull-down 位；以中央枢纽 +6.4 m、谷地 -2.6 m、60 m 水平距离计算，俯角 `atan(9.0/60) ≈ 8.5°`，正好落在 8–9° 这一经典 hull-down 俯角区间。
2. **坡度、翻车与机动性** `[官方]`：Gaijin 在 Kuban 的改动是「平滑西部整体地形以便车辆通行」「移除西北山丘改为可直穿沟谷」「用岩石标记陡坡，让玩家更早看到陡降」；Red Desert 削弱压倒性高处点位、保留高处火对抗概念，并降低出生点周边地形以遮挡出生后火力；Vietnam 沼泽干涸、道路更顺畅、对比度提高以便认图 `[官方]`。
   - `[本项目适配推断]`：本作将坡度显式分级（见 2.2 与 3.4），其中 >35° 为载具禁行且**强制铺岩石/崖壁材质**，复刻「用岩石提前预告陡坡」的视觉语言。
3. **天然走廊与瓶颈，以及反教训** `[官方/社区]`：Vietnam Hills 官方按三块设计——北部岩山深谷 + 长弯路通向开阔高台（重装正面硬碰）、中部沼泽植被（轻车侧翼但减速且被高地压制）、中心城镇窄街（线性撞团但可绕外围）`[官方]`；社区高赞批评则是「最差的图像 WoT/MOBA，只有 3 条 lane，其余都是死地」，以及 2026 年对「填平起伏、封死路线、变成窄走廊二维竞技场（WoTification）」的持续不满 `[社区]`。Volokolamsk 官方点出「中央村庄小丘上的毁房能轻松击毁来敌，但周围几乎没有掩体」，即**强点必须附带代价** `[官方]`。
   - `[本项目适配推断]`：十字岭的中央枢纽是强点，但四条上山坡道均 ≤6° 且两侧有 1.4–2.0 m 岩坎作为掩体带，避免「无掩体强点」；同时保留象限内 20–30 m 宽的软机动带，不做硬墙式三车道。
4. **出生点保护与视线阻隔（有官方数值）** `[官方]`：Normandy、Stalingrad 封堵了「从可玩区边缘出生点对射」，Alaska 封堵了通向林中山丘的爬坡，Maginot 为出生区加了可靠保护，Iberian Fortress 因出生点旁一栋房子被判定为「一队可用且异常有效的点位」而直接移除 `[官方]`；出生保护判定「Spawn Camping」的官方阈值是**出生后 ≤20 s 且离出生点 <40 m**（官方注明数值可能调整），蹲守者小地图标记 ~5 s，RB 中每 2 s 刷新一次带随机误差 `[官方]`。社区对保护时长/半径的经验说法不一致（20 s / 20 m、10 s / 10 m 等），官方未公布完整规则表 `[社区]`。
   - `[本项目适配推断]`：本阶段**不实现**出生无敌与蹲守标记机制，仅采用其地形结论——两出生点之间必须 100% 无直视线（由中央枢纽 +6.4 m 与边界山脊 +7.0 m 双重保证），并留直径 28 m 平坦基地平台。20 s / 40 m 仅作为后续玩法阶段的参考阈值，不作为本设计文档的实现承诺。
5. **地图对称与公平性** `[社区/方法论]`：社区高赞的三条好图标准是「任何出生点都不能直接射击另一个出生点或另一个占领点；两出生点的主要与次要优势必须平衡；占领点不应过于开放、不能只从一侧边缘通道进攻」；正面例子 Advance to the Rhine、Mozdok 体现在「可从多角度攻击」「车道分离清晰」`[社区]`。Attika 被作为反面教材：3 个点都在碗内，南队进碗坡更缓、能真正坐 hull-down，北队坡更陡必须翻脊才能取得俯角；由此形成检查清单「出生点到点的时间 / 某队是否天然拥有狙击优势 / 是否存在半安全接近路线」`[社区]`。对称方法论指出：旋转对称在**公平感**上直观占优，但要求对侧战斗区一一匹配、重复度更高；镜像对称可容纳更多不同战斗区 `[社区]`。
   - `[本项目适配推断]`：首图采用 180° 旋转对称，严格保证 `h(x,z) = h(-x,-z)`，从而两侧坡度、接近时间、俯角、掩体数量完全等价；针对「重复度高」的代价，只在**不改变高度与通行性**的细节层（材质噪声相位、次级碎石带）引入微差异。
6. **地形质感与尺度感** `[官方]`：Red Desert 的 A 点高地被铲平，改放在「宽敞的天然洼地」，使中心战斗更激烈；Darwin Hill 强调无树平原、崎岖岩岸与黄灌木的层次；Falklands 用更准确的真实高度图与卫星影像重做地表，使地形更自然 `[官方]`。
   - `[本项目适配推断]`：192×192 m 属于「一眼能看全」的近景尺度，不能靠大尺度地貌作弊，必须靠 1–4 m 级的草地/泥土/碎石/岩石纹理过渡与 0.35 m 级微起伏建立真实感；材质按真实物理尺寸平铺并开启 macro variation 防 tiling。

### 1.3 两者如何互补

| 维度 | CoH3 提供 | War Thunder 提供 | 本作落地形式 |
|---|---|---|---|
| 构图逻辑 | 先定区域布局再塑地形；点位分级 | 出生点保护、逐点修正压倒性点位 | 控制点表 + 分区坐标 + 180° 对称 |
| 垂向设计 | 高地抵消掩体、阻挡视线与弹道 | 俯角、hull-down 反斜面、坡度禁行阈值 | +6.4 m 枢纽 / -2.6 m 谷地 / 8.5° 俯角 / ≤3°、>35° 分区 |
| 水平节奏 | 掩体方向性、侧翼、切断 | 天然走廊、瓶颈、反「三车道」 | 2 条对角主路 + 4 条软机动带 + 象限掩体带 |
| 视线控制 | 建筑/树线/地形 TrueSight | 出生点对射封堵、强点须带代价 | 中央枢纽 + 边界山脊 + 对角屏障土丘 |
| 公平性 | 点总数与收入平衡 | 双方坡度/时间/俯角对称，反单侧天然优势 | 严格旋转对称 + 可玩性验证清单（3.8） |
| 视觉语言 | 地中海/北非主题层次 | 岩石预告陡坡、真实地表质感 | CC0 PBR 5 层，坡度/高度/道路距离驱动 |

**核心互补结论**：CoH3 回答「玩家要争什么、怎么绕、在哪躲」，War Thunder 回答「载具能不能过去、能不能卖头、会不会一出生就被打」。本作当前只做独立地图，因此把两者共同的交集——**高度场、坡度、道路、视线遮挡、材质过渡**——作为第一优先级，把建筑/单位/经济留作离线元数据。

---

## 2. 尺度与坐标系换算

### 2.1 坐标与格换算

- 世界原点 `(0, 0, 0)` 为地图几何中心；地形覆盖 `x, z ∈ [-96, 96]`，可玩区 `x, z ∈ [-80, 80]`。
- 对角坐标（用于主路与河谷）：`s = (x + z) / √2`（SW→NE 轴），`t = (x − z) / √2`（NW→SE 轴）。
- 180° 旋转对称变换：`(x, z) → (−x, −z)`，等价于 `(s, t) → (−s, −t)`。
- 原 4.0 m/cell 逻辑格**退出运行时**，仅作离线设计参考：192 m / 4 m = 48 格/边；可玩 160 m / 4 m = 40 格/边；Terrain3D 实际顶点间距 0.75 m（见 5.1），即 **1 个旧逻辑格 ≈ 5.33 个地形顶点跨度**。

### 2.2 关键尺度表

| 项目 | 参考游戏量级 | 本作 192×192 m 规格 | 依据 / 标注 |
|---|---|---|---|
| 地形总边长 | CoH3 1v1 数百 m 级；WT 4×4 km 级 `[数据/官方]` | 192 m（可玩 160 m，缓冲 16 m/边） | 既定基线 |
| 总起伏 | CoH3 高差地形（Cliff Crossing）；WT 丘陵/山脊 | 10.3 m（设计区间 8–12 m；最低 -2.8 m，最高 +7.5 m） | 基线 + 本设计 |
| 出生点对角距 | WT 出生保护判定阈值 40 m `[官方]` | 181.0 m：`(-64,-64)` ↔ `(64,64)` | 基线「~180 m」的精确化 |
| 平地 / 可建造 | — | 坡度 ≤3°；主基地平台直径 28 m、中央平台直径 24 m | 基线 + `[本项目适配推断]` |
| 载具禁行 | WT 陡坡以岩石标记 `[官方]` | 坡度 >35°；强制岩石/崖壁材质 | 基线 + `[官方]`手法 |
| 主路宽度 | 主路 8–10 m（基线）；WT 城镇窄街线性撞团 `[官方]` | D1 主路 9.0 m、D2 侧翼路 8.0 m；路肩 1.5–4.0 m | 基线 |
| 车辆尺度 | WT T-72/M1 约 10 m 含炮管 `[社区]` | 未来载具包络 3.0 m 宽 × 7.0 m 长 × 2.5 m 高（含炮管 ~10 m） | `[本项目适配推断]` |
| 步兵尺度 | CoH3 小队模型级 | 1.8 m 高、0.6 m 肩宽 | `[本项目适配推断]` |
| 遮挡物尺度 | CoH3 轻/重掩体、树线、建筑 `[官方/数据]` | 土埂 0.9 m（轻掩体/hull-down）；岩坎 1.4–2.0 m（重掩体）；屏障丘 +2.8 m；十字岭脊 +4.0 m；边界脊 +7.0 m | `[本项目适配推断]` |
| 视距分层 | CoH3 TrueSight 地形遮挡 `[官方]` | 近景遮挡 12–25 m（土埂/岩坎）；中景遮挡 35–60 m（岭臂）；出生点直视 0 m（100% 屏蔽） | `[本项目适配推断]` |
| 制高俯角 | WT Tiger 8° / Leopard 9° `[官方/社区]` | 中央枢纽 → 谷地：9.0 m / 60 m ≈ 8.5° | `[本项目适配推断]` |
| 行军时间 | WT Attika 检查清单「出生点到点时间」`[社区]` | 假设 20 Hz 下未来载具 8 m/s、步兵 3 m/s：出生→中央 90.5 m ≈ 11.3 s / 30.2 s；出生→敌方出生 181 m ≈ 22.6 s / 60.3 s | `[本项目适配推断]`（当前无单位运行时） |
| 20 Hz 位移 | — | 载具 0.40 m/tick；步兵 0.15 m/tick；相当于每 tick 0.53 / 0.20 个地形顶点 | `[本项目适配推断]` |

### 2.3 坡度分级与用途

| 坡度区间 | 语义 | 视觉材质 | 后续玩法语义（离线元数据） |
|---|---|---|---|
| 0–3° | 可建造 / 平整 | 草地、基地压实泥土、碎石路面 | `buildable=true` |
| 3–15° | 常规机动 / 缓坡 | 草地为主，混泥土 | `vehicle_ok=true, infantry_ok=true` |
| 15–25° | 降速机动 / 岭肩 | 泥土 + 稀疏草 + 碎石露头 | `vehicle_slow=true` |
| 25–35° | 轻载受限 / 掩体岩坎 | 碎石 + 岩石露头 | `vehicle_restricted=true, heavy_cover=true` |
| >35° | **载具禁行 / 崖壁** | 岩石/崖壁（强制） | `vehicle_blocked=true` |

---

## 3. 首图「十字岭」完整设计

### 3.1 设计意图一句话

两条正交高岭构成中央「＋」形制高点与视线主轴，两条 45° 对角主路以 S 形缓弯穿过岭臂并交汇于中央枢纽，西北/东南为对角洼地河谷，四象限为土埂与岩坎掩体带，180° 旋转对称保证绝对公平。

### 3.2 180° 旋转对称分区坐标表

全部坐标单位为 m，以 `(0,0)` 为中心；成对列出的点互为 180° 旋转像。

| 分区 | 范围 / 控制点 (x,z) | 目标高度 (m) | 功能 | CoH3 / WT 映射 |
|---|---|---:|---|---|
| 中央十字岭枢纽 C0 | `(0,0)`，平台半径 12 m | +6.4 | 全图制高点、交汇点、高价值争夺区 | CoH3 高价值点；WT 高台须有掩体代价 |
| 岭臂（＋）C1/C2 | `(-20,0)/(20,0)`、`(0,-20)/(0,20)`；沿轴延伸 \|coord\|≤46 | +4.0～+4.8 | 四条视线主轴、分水岭 | CoH3 视线阻断；WT 反斜面 hull-down |
| 中央岩坎环 | 半径 `r ∈ [13.0, 16.0]` | 落差 1.6 m / 3.0 m → ≈39° | 围绕枢纽的 >35° 岩坎，仅 4 条坡道开口 | WT 陡坡岩石预告 |
| 主对角路 D1 | `(-64,-64)` → `(0,0)` → `(64,64)`，沿 `s` 轴 | +1.2 → +6.4 → +1.2 | 正面主路，宽 9.0 m，S 形偏移 ±7 m | CoH3 主车道；WT 正面走廊 |
| 侧翼对角路 D2 | `(-38,38)` → `(0,0)` → `(38,-38)`，沿 `t` 轴 | -2.6 → +6.4 → -2.6 | 河谷侧翼路，宽 8.0 m，S 形偏移 ±6 m | CoH3 侧翼；WT 非硬隔离机动 |
| 河谷洼地 C3 | `(-38,38)` / `(38,-38)`，沿 `s=0` 带 | -2.6 | 两处低洼、视线盆地、侧翼减速带 | WT 天然洼地中心战；CoH3 低位争夺 |
| 出生基地平台 C4 | `(-64,-64)` / `(64,64)`，半径 14 m 平坦 + 8 m 过渡环 | +1.2 | 平整可建造平台、LOS 起点 | WT 降低出生周边地形以遮挡火力 |
| 对角屏障土丘 C5 | `(-44,-44)` / `(44,44)` | +2.8 | 主路 defilade，阻断出生点沿线直射 | WT 封堵出生点对射 |
| 对角中继鞍部 C10 | `(-28,-28)` / `(28,28)` | +3.6 | 中价值点、主路爬坡过渡 | CoH3 +10 价值点 `[本项目适配推断]` |
| 象限掩体带 A C6 | `(-48,-16)` / `(48,16)` | +2.0 | 土埂 0.9 m + 岩坎 1.4 m | CoH3 方向性轻/重掩体 |
| 象限掩体带 B C7 | `(-16,-48)` / `(16,48)` | +2.0 | 同上 | 同上 |
| 河谷侧掩体 C8 | `(-16,48)` / `(16,-48)` | -1.0 | 河谷边缘矮台 | WT 洼地边缘半掩护 |
| 边界山脊 C9 | `\|x\|=96` 或 `\|z\|=96` 一圈 | +7.0（视觉峰值 +7.5） | 自然边界、封堵边缘对射、防穿帮 | WT Normandy/Stalingrad 边缘封堵 |

### 3.3 高度场函数（确定性、可复现）

设 `smoothstep(a,b,v)` 为 `t = clamp((v−a)/(b−a),0,1); t²(3−2t)`；`smooth_max(a,b,k) = 0.5*(a+b+sqrt((a−b)²+k²))`；`fbm2` 为确定性 4 倍频 value noise（种子 `20261224`）。

**对称性保证**：所有解析项只依赖 `x²`、`z²`、`|x|`、`|z|`、`r`、`s²` 或成对的 `±(cx,cz)` 控制点；噪声项取 `h_noise(x,z) = 0.5*(f(x,z) + f(−x,−z))`，强制 `h(x,z) ≡ h(−x,−z)`（浮点误差 ≤1e−5 m）。

```
s = (x + z) / 1.41421356
t = (x - z) / 1.41421356
r = sqrt(x*x + z*z)
d_edge = 96 - max(|x|, |z|)

h_cross = smooth_max(
    4.0 * exp(-(z/12)^2) * (1 - smoothstep(46, 74, |x|)),
    4.0 * exp(-(x/12)^2) * (1 - smoothstep(46, 74, |z|)),
    0.5)
h_hub    = 0.8 * exp(-(r/14)^2)
h_terrace= 1.6 * (1 - smoothstep(13.0, 16.0, r))          // 最大坡度 ≈39° 岩坎环
h_valley = -2.0 * exp(-(s/13)^2) * smoothstep(14, 30, r) * (1 - smoothstep(66, 82, r))
h_basin  = -0.8 * [exp(-((x+38)^2+(z-38)^2)/20^2) + exp(-((x-38)^2+(z+38)^2)/20^2)]
h_shelf  = Σ_i a_i * exp(-((x-cx_i)^2+(z-cz_i)^2)/σ_i^2)  // C5/C6/C7/C8/C10 成对控制点
h_rim    = 6.2 * (1 - smoothstep(2, 14, d_edge))^1.3      // 内缘最大坡度 ≈45°
h_noise  = 0.35 * fbm2(x/28, z/28) + 0.12 * fbm2(x/7, z/7) //  symmetrized

h_raw = h_cross + h_hub + h_terrace + h_valley + h_basin + h_shelf + h_rim + h_noise
```

**控制点高斯参数表（`h_shelf`，成对加入，保证对称）**：

| 成对中心 (cx, cz) | 幅值 a_i (m) | σ_i (m) | 对应编号 |
|---|---:|---:|---|
| `(-44,-44)` / `(44,44)` | +2.2 | 9.0 | C5 屏障土丘（会被道路绕开） |
| `(-28,-28)` / `(28,28)` | +0.9 | 8.0 | C10 中继鞍部 |
| `(-48,-16)` / `(48,16)` | +1.7 | 10.0 | C6 象限掩体带 A |
| `(-16,-48)` / `(16,48)` | +1.7 | 10.0 | C7 象限掩体带 B |
| `(-16,48)` / `(16,-48)` | +1.0 | 9.0 | C8 河谷侧掩体 |

**道路平整与出生平台平整（后处理，保持对称）**：

```
// 主路 D1 中心线：t = f(s) = 7 * sin(pi*s/46) * exp(-(s/70)^2)
// 侧翼路 D2 中心线：s = g(t) = 6 * sin(pi*t/44) * exp(-(t/70)^2)
// 二者均满足 f(-s)=-f(s)、g(-t)=-g(t)，180° 旋转后中心线不变
d_road = min(dist_to_polyline(p, D1), dist_to_polyline(p, D2))
H_road = lowpass(h_raw 沿最近中心线采样, 窗口 ±6 m) 且限制 |dH/ds| ≤ tan(4°)=0.0699
w_road = 1 - smoothstep(4.5, 8.5, d_road)            // 4.5 m 半宽 + 4 m 过渡
h = lerp(h_raw, H_road, w_road)

// 4 条上下枢纽坡道：沿 ±X、±Z 轴从 r=12 到 r=22，宽 7 m，限制坡度 ≤6°
w_ramp = 1 - smoothstep(3.5, 6.0, dist_to_axis_ramp)
h = lerp(h, ramp_grade, w_ramp)                      // 在岩坎环上切出 4 个开口

// 出生平台
d_spawn = min(dist(p, (-64,-64)), dist(p, (64,64)))
w_spawn = 1 - smoothstep(14, 22, d_spawn)
h = lerp(h, 1.2, w_spawn)
```

**预期极值校验**：谷地最低 ≈ -2.8 m（C3 + h_basin），边界脊最高 ≈ +7.5 m（h_rim + h_noise），总起伏 ≈ **10.3 m**，落在 8–12 m 基线内。

### 3.4 坡度分区与空间分布

| 区域 | 典型坡度 | 说明 |
|---|---|---|
| 出生平台（半径 14 m）、中央枢纽平台（半径 12 m）、象限掩体带局部台面 | ≤3° | 每处至少 12×12 m 连续可建造面；全图可建造面积目标 22–28% |
| 主路 D1 / D2 路面、4 条枢纽坡道 | 3–6°（上限 8°） | 纵坡受 `|dH/ds| ≤ tan(4°)` 与 ramp ≤6° 约束，横坡 ≈0° |
| 十字岭肩部、河谷侧壁 | 8–25° | 常规机动与 hull-down 反斜面区（8–14° 为最佳反斜面带） |
| 中央岩坎环 `r∈[13,16]`（4 个坡道开口以外）、边界内脊 `d_edge∈[2,14]` | 30–45° | >35° 载具禁行带，强制岩石材质；视觉上形成清晰的「崖壁线」 |
| 象限土埂 | 20–28° | 0.9 m 高 / 2 m 宽，轻掩体与 hull-down 位 |

### 3.5 道路曲线与宽度

| 道路 | 中心线 | 宽度 | 路肩 | 纵坡上限 | 说明 |
|---|---|---:|---:|---:|---|
| D1 主对角路 | `t = 7·sin(πs/46)·exp(−(s/70)²)`，`s ∈ [−90.5, +90.5]` | 9.0 m | 1.5 m 硬肩 + 2.5 m 渐变 | 4°（局部 6°） | S 形缓弯绕开 C5 土丘，形成 defilade，消除 180 m 直线射击走廊 |
| D2 侧翼河谷路 | `s = 6·sin(πt/44)·exp(−(t/70)²)`，`t ∈ [−90.5, +90.5]` | 8.0 m | 1.5 m 硬肩 + 2.5 m 渐变 | 4°（局部 6°） | 沿 NW–SE 洼地穿行，连接两侧谷地，提供不与 D1 重合的侧翼路线 |
| 4 条枢纽坡道 | 沿 ±X、±Z 轴，`r ∈ [12, 22]` | 7.0 m | 2.0 m | 6° | 切开中央岩坎环的唯一通道，构成 4 个可防守瓶颈 |
| 基地出入连接 | 半径 14–22 m 平台过渡环 | 10.0 m（扇形） | — | ≤3° | 与主路 D1 顺接 |

**道路视觉**：路面比两侧地形低 0.05–0.12 m 形成浅车辙边，路缘 1.5 m 为泥土/碎石过渡，禁止用硬直边或棋盘格贴图表现道路。

### 3.6 材质层分布规则（按高度 / 坡度 / 道路距离 / 噪声混合）

5 个激活层（ID 0–4），1 个预留层（ID 5）；Terrain3D 每个顶点只能混合 1 个 base + 1 个 overlay，因此按权重取前二并归一化 blend。

| ID | 材质 | 权重函数 `w_i(x,z)`（先计算，再取 top-2） |
|---|---|---|
| 0 | 草地 `grass` | 基础层：`w0 = 1.0`，在坡度/高度/道路层出现时被压低 |
| 1 | 泥土 `dirt` | `w1 = 0.85·S(6°,18°) + 0.55·(1−S(3.0,8.0,d_road)) + 0.30·N_macro`；出生平台、路肩、岭肩 |
| 2 | 碎石路 `gravel_road` | `w2 = 1.0 − smoothstep(4.2, 6.2, d_road)`；主路/侧翼路/坡道路面 |
| 3 | 岩石/崖壁 `rock` | `w3 = smoothstep(24°, 34°, slope) + 0.9·(1−smoothstep(0, 3.0, d_edge−2)) + 0.45·S(4.8, 6.8, h)`；>35° 强制 `w3 = 1.0` |
| 4 | 稀疏枯草/湿土过渡 `sparse_grass` | `w4 = 0.8·(1−smoothstep(−2.8, −0.6, h)) + 0.4·(1−S(0,10,d_valley))`；河谷洼地与草地之间 |
| 5（预留） | 河床卵石 `river_pebbles` | `w5 = 1−smoothstep(0, 7, d_valley_center)`；仅在 GL sampler 预算测试通过时启用 |

其中 `S(a,b,v) = smoothstep(a,b,v)`，`N_macro = fbm2(x/19, z/19)`（对称化），`slope` 由中心差分计算，`d_road` 为到两条道路中心线的最小距离，`d_valley` 为到 `s=0` 带距离。

**附加控制图参数**：
- `angle`：碎石路层按最近中心线切线角量化到 22.5° 档位，使碎石纹理沿行进方向拉伸；其余层 0°。
- `scale`：以 100% 为基准，按 `N_macro` 取 −20% / 0% / +20% 档位（Terrain3D 支持 −60%～+80%、20% 步进）。
- `macro_variation_enabled = true`（纯噪声，不新增 sampler），`dual_scaling_enabled = false`，`tessellation_level = 0`（首版）。
- 调试视图核对：`show_slope`、`show_control_texture`、`show_control_blend`、`show_texture_height`。

### 3.7 遮挡与射界设计

1. **出生点 ↔ 出生点 100% 无直视线**：出生平台眼高 `1.2 + 1.8 = 3.0 m`，连线中点 `(0,0)` 处视线高度 3.0 m，而中央枢纽地表 +6.4 m，净遮挡 ≥3.4 m；边界山脊 +7.0 m 二次封堵边缘绕射视线。验收时从两平台各取 9×9 采样点做射线-高度场相交，要求 81×81 组合全部被地形遮挡。
2. **出生点 ↔ 中央枢纽**：主路 D1 以 S 形绕过 C5 屏障土丘（+2.8 m），出基地后前 25–35 m 无通视，接近中继鞍部 C10 才逐步获得枢纽视野；避免「出生即狙击中心」。
3. **反斜面 hull-down 位**：岭臂两侧坡度 8–14° 的背坡带（如 `(-14,-24)/(14,24)`、`(-24,-14)/(24,14)`），面向谷地时可隐藏车体仅露炮塔；8.5° 有效俯角匹配 WT 经典 8–9° 区间。
4. **象限掩体节奏**：C6/C7 每处布置 0.9 m 土埂（轻掩体）+ 1.4 m 岩坎（重掩体），间隔 8–12 m，使穿越象限不是无掩体裸奔，也不是连续墙。
5. **强点代价**：中央枢纽四条坡道宽度仅 7 m、两侧 ≈39° 岩坎，攻方必须经瓶颈进入；但枢纽平台内部半径 12 m 平整且四周有 1.6 m 岩坎可作掩体，避免 Volokolamsk 式「无掩体强点」。

### 3.8 可玩性验证清单（离线脚本 / 视图双重检查）

| # | 检查 | 判定阈值 |
|---|---|---|
| V1 | 高度场 180° 对称误差 | `max|h(x,z) − h(−x,−z)| ≤ 1e−5 m`（全 257×257 采样） |
| V2 | 总起伏 | 8.0–12.0 m（目标 10.3 m） |
| V3 | 出生点距离 | 181.0 ± 1 m；双平台半径 14 m 内坡度 ≤3° |
| V4 | 出生点对射 | 两平台各 81 点互射射线 100% 被地形遮挡 |
| V5 | 坡度分区占比 | ≤3° 占 22–28%；>35° 占 8–15%；>35° 区域 100% 为岩石层 |
| V6 | 道路连续性 | D1/D2 全线坡度 ≤8°（目标 ≤4°），无断头、无交叉处高度跳变 |
| V7 | 中央枢纽可达性 | 4 条坡道全部连通出生平台与枢纽，纵坡 ≤6°、宽 ≥7 m |
| V8 | 象限软机动带 | 4 个象限内存在 ≥20 m 宽、坡度 ≤15° 的非道路机动通道 |
| V9 | 遮挡对称性 | 两侧出生点到中央枢纽的路径长度差 ≤0.5 m，最大坡度差 ≤0.5° |
| V10 | 材质合法性 | 每个顶点 base/overlay 均为 0–4 编号，blend ∈ [0,1]，无未分配区域 |

---

## 4. 备选草案（各 1 页要点）

### 4.1 「双河谷」（Twin Valleys）

- **地形骨架**：保留 192×192 m、180° 旋转对称、出生点 `(-64,-64)/(64,64)`、总起伏 9.5 m；取消中央「＋」十字岭，改为**两条平行对角河谷**（沿 `t` 轴、中心在 `s = ±22`，谷底 -2.2 m）被一条宽 24 m 的中央台地带（`|s| ≤ 12`，+3.8 m）分隔；边界山脊仍为 +7.0 m。
- **道路**：主路沿中央台地带中央脊线（宽 9 m，S 形 ±5 m），两条河谷各有一条 7–8 m 便道，在 `s ≈ ±55` 处与中央脊以 ≤5° 坡道相连；共 3 条纵向推进线 + 2 处横向连接鞍部。
- **掩体与视线**：河谷侧壁做 1.2 m 土埂与 25–33° 岩坎；中央台地带每 25 m 设 1.5 m 横向土脊打断 100 m 长直视；出生点视线由中央台地带 +3.8 m 与边界脊共同屏蔽（需以 V4 射线验证，必要时把中央台地带抬至 +4.6 m）。
- **与十字岭差异**：高价值制高点从「1 个中心枢纽」变为「1 条中央分水岭」，争夺更线性；侧翼河谷成为主推进路线而非辅助，自由机动面积更大但**中心会战较弱**；材质中泥土/卵石/稀疏草比例上升（约 +15%），草地下降。
- **风险**：沿河谷方向易形成长直射击走廊（WT 社区批评的「走廊化」），必须靠 S 弯与间隔土脊打断；适合作为「强调侧翼包抄」的备选，而非首图。

### 4.2 「城镇隘口」（Town Chokepoint）

- **地形骨架**：中央 `r ≤ 28 m` 为 +2.0 m 平坦废墟城镇平台，四周由两对岩石隘口控制：东西隘口 `(-40,0)/(40,0)`、南北隘口 `(0,-40)/(0,40)`，隘口宽 8–10 m、两侧为 +6.0～+7.5 m 的 >35° 岩壁；外围为 +0.5～+3.0 m 缓丘农田；出生平台 +1.2 m，边界山脊 +7.0 m，总起伏 9.0 m，仍严格 180° 旋转对称。
- **道路**：两条对角主路在 `r≈40 m` 处被岩壁导向四个隘口，通过 6–8 m 窄路段进入中央平台；每个出生点有 2 条可选隘口（经南北或经东西），避免单点封锁。
- **掩体与视线**：当前阶段无建筑模型，**用地形预塑城镇视线**：中央平台内布置 6 组 1.0–1.6 m 高土台/岩基（对应未来建筑与瓦砾占位），间距 10–14 m；隘口两侧岩壁本身提供重掩体与方向性遮挡；出生点视线由中央土台群 + 岩壁共同阻断。
- **与十字岭差异**：掩体密度最高、射距最短（近战/中距为主），瓶颈最明确；自由机动带被压缩到外围农田，侧翼路线依赖 2 条坡度 ≤15° 的绕行岭脊。
- **风险**：最贴近 CoH3「单一燃料车道滚雪球」与 WT「三车道/二维竞技场」两类批评；必须保证每侧至少 2 条等价隘口 + 2 条绕行脊，否则公平性不达标。在当前**无建筑/载具展示**的阶段，视觉密度也明显低于十字岭，故列为备选而非首图。

---

## 5. Terrain3D 实现映射

### 5.1 核心参数对应关系

| 设计要素 | Terrain3D 属性 / API | 取值 | 依据 |
|---|---|---|---|
| 地形范围 192×192 m（可玩） | `region_size = SIZE_128` (128) + `vertex_spacing = 0.75` | 单 region 96×96 m；内 4 个 region 覆盖 `[-96,96]²`，外 32 个连续上下文覆盖至 `[-288,288]²` | `region_size` 为每 region 顶点/像素数，`vertex_spacing` 横向缩放；128×0.75=96 m `[官方]` |
| Region 位置 | `Terrain3DData.add_region_blank(Vector2i)` | 可玩区 `(-1,-1)`、`(-1,0)`、`(0,-1)`、`(0,0)`；外围 `-3..2` 两轴共 36 块 | `floor(x/96)`，四块正好无缝拼满；外围共用全局连续函数保证接缝等高 |
| 分辨率 | 每 region 128×128 像素 = 1 像素/顶点 | 全图 256×256 顶点（0.75 m 间距） | Terrain3D 为顶点绘制系统，1 像素对应 1 顶点 `[官方]` |
| 备选参数 | `vertex_spacing = 1.0` | 单 region 128 m，4 region 覆盖 `[-128,128]²`，外圈 32 m 由边界脊与雾屏蔽 | 若 0.75 m 出现性能/接缝问题时的回退 |
| 网格 LOD | `mesh_size = 48`（可选 32）、`mesh_lods` 默认 | LOD0 = `4·mesh_size+2` 四边形/边（48→194） | `[官方]` API 文档 |
| 高度范围 | `Terrain3DData.import_images(images, offset, scale)`、`calc_height_range()`、`save_16_bit = false` | 32-bit float 直写米值，范围 `-3.0 ~ +7.6 m`；`offset=0, scale=1` | `import_images` **不自动归一化**，须自行 `get_min_max` 调 offset/scale `[官方]` |
| 高度写入 | `set_height(global_position, h)` / 直接改 region height Image + `update_maps()` | 批量生成用后者（逐像素 `set_height` 太慢） | `[官方]` API 建议 |
| 材质层 | `Terrain3DAssets.texture_list`（`Terrain3DTextureAsset`），ID 0–31 | 激活 0–4，预留 5；外部保存为 `.tres` | `[官方]` |
| 控制图 | `Terrain3DData.set_control_base_id / set_control_overlay_id / set_control_blend / set_control_angle / set_control_scale`，或 `import_images` 一次性导入 Control Image | base/overlay ∈ [0,31]，blend ∈ [0,1]，angle 22.5° 步进，scale −60%～+80% 按 20% 步进 | `[官方]` |
| 纹理打包 | `Terrain3D` 菜单 `Pack Textures` | 每层 2 张 PNG：`albedo+height`、`normal+roughness` | `[官方]` |
| 材质开关 | `Terrain3DMaterial` | `macro_variation_enabled=true`、`dual_scaling_enabled=false`、`tessellation_level=0`、`texture_filtering=LINEAR_ANISOTROPIC`、`world_background=NONE`、`max_regions=64` | `[官方]` + GL 预算 |
| 碰撞 | `collision_enabled=true`、`collision_mode=FULL_EDITOR` | 独立地图场景静态展示；`get_surface_height()` 用于后续物体贴合 | `[官方]` |
| Region 接缝 | 4 region 共用同一全局函数 `HeightAt(x,z)` 与 `ControlAt(x,z)` 采样 | 边界 `x=0`、`z=0` 处两侧像素由同一函数给出，无接缝 | `[本项目适配推断]` |

**注意**：`region_size` 变更会重新切片且无 undo；生成前先定稿 `SIZE_128 + 0.75 m`。若出现 `world_background != NONE`，须同时设置 `Terrain3D.cull_margin`，否则世界 AABB 外会被裁剪 `[官方]`。

### 5.2 CC0 PBR 材质层清单与通道打包

全部为 CC0 1.0（Public Domain，无署名要求，仍建议在项目 `CREDITS` 记录来源）。**已实际下载并打包落位** 8 套（Poly Haven 6 套 + ambientCG 2 套），统一 1024×1024 RGBA PNG，存于 `src/desktop/assets/terrain/textures/`；完整逐通道来源与许可见 `docs/terrain_assets.md`。

| ID | 用途 | 已落位资产（实下） | 同用途备选（已落位） | 打包文件名 |
|---|---|---|---|---|
| 0 | 草地 | Poly Haven `grass_ground` — https://polyhaven.com/a/grass_ground | — | `grass_alb_ht.png` / `grass_nrm_rgh.png` |
| 1 | 泥土 | Poly Haven `brown_mud_leaves_01` — https://polyhaven.com/a/brown_mud_leaves_01 | ambientCG `Ground030` — https://ambientcg.com/a/Ground030 | `dirt_alb_ht.png` / `dirt_nrm_rgh.png`（备选 `ac_ground030_*`） |
| 2 | 碎石路面 | Poly Haven `gravel_road` — https://polyhaven.com/a/gravel_road | Poly Haven `gravel_ground_01`（路肩） | `road_alb_ht.png` / `road_nrm_rgh.png`（路肩 `gravel_*`） |
| 3 | 岩石/崖壁 | Poly Haven `cliff_side` — https://polyhaven.com/a/cliff_side | ambientCG `Rock030` — https://ambientcg.com/a/Rock030 | `rock_alb_ht.png` / `rock_nrm_rgh.png`（备选 `ac_rock030_*`） |
| 4 | 湿土/谷地过渡 | Poly Haven `mud_forest` — https://polyhaven.com/a/mud_forest | — | `sand_mud_alb_ht.png` / `sand_mud_nrm_rgh.png` |
| 5（预留） | 碎石路肩 | Poly Haven `gravel_ground_01` — https://polyhaven.com/a/gravel_ground_01 | ambientCG `Ground030` | `gravel_alb_ht.png` / `gravel_nrm_rgh.png` |

源图通道：Poly Haven `Diffuse / Displacement / nor_gl / Rough`；ambientCG `Color / Displacement / NormalGL / Roughness`。首图激活 ID 0–4 共 5 层，ID 5 不激活（保留作后续或降级替换）。

**通道打包（严格按 Terrain3D 规范 `[官方]`）**：

- `*_albedo_height.png`：`RGB = Albedo（sRGB）`，`A = Height/Displacement（Linear 灰度）`
- `*_normal_rough.png`：`RGB = Normal（OpenGL，+Y，Linear）`，`A = Roughness（Linear）`
- AO：用 Terrain3D 自带 `Pack Textures` 烘入法线向量，公式 `unpacked_normal_vector * (sqrt(ao) * 0.5 + 0.5)`；若源图给的是 ARM（AO/Rough/Metal）或 ambientCG 的 Roughness，先确认是 Roughness 而非 Smoothness（干土/干岩应接近 1.0 白，若是光滑度须反相）`[官方]`。
- 法线方向：Poly Haven 优先下载 `nor_gl`；ambientCG 用 `NormalGL`；若只有 DirectX 法线，翻转 G 通道。
- Godot 导入设置：`Mode: VRAM Compressed`、`High Quality: On`（BPTC，显存吃紧时关掉改用 DXT5）、`Normal Map: Disabled`、`Mipmaps Generate: On`；所有 albedo 层尺寸/格式一致，所有 normal 层尺寸/格式一致（因合成 `Texture2DArrays`）`[官方]`。
- 物理平铺尺寸 `[本项目适配推断]`：草地/泥土/稀疏草 3–4 m/tile，碎石路 2.5–3 m/tile，岩石 4–6 m/tile；以资产页标注的实际物理宽度校准 `uv_scale`，并设 `detile = 0.3–0.6` 打散重复。

### 5.3 GL Compatibility 的 16 texture units 约束与层数上限

- GLES3 规范保证单片段着色器至少 **16 个 texture sampler**；Godot 核心（阴影、环境、屏幕缓冲等）通常占用 7–11 个，自定义着色器可用余量约 5–7 个 `[官方/规范/社区]`。
- Terrain3D 把材质层合并为 **2 个 `Texture2DArrays`**（albedo+height、normal+roughness），因此**层数不按 N 个 sampler 线性增长**；但仍需与 region height map 数组、control map 数组、color map 数组、阴影贴图共享预算。
- **本作硬上限：激活材质层 ≤5（ID 0–4），绝对上限 6（需实测通过才可开 ID 5）**。约束：
  1. 不使用 `shader_override` 增加任何 `sampler2D`；需要变化时用纯数学噪声或 `macro_variation_enabled`。
  2. 首版 `dual_scaling_enabled = false`、`tessellation_level = 0`（二者会增加采样/位移缓冲开销）。
  3. 场景只放 **1 盏投射阴影的 DirectionalLight3D**（Compatibility 多阴影灯走多 pass）；不用 SDFGI、体积雾、SSAO、TAA（Compatibility 不支持）`[官方]`。
  4. 若运行时报 `Sampler location or component exceeds max allowed` 或出现棋盘格/材质丢失：先将层降到 4（合并 ID 4 到 ID 0/1 的权重），关闭 `macro_variation_enabled`，再关 `High Quality` 改 DXT5；每一步复测。

### 5.4 数据驱动生成方案（函数签名与伪代码，本阶段不写实际 C# 文件）

**管线**：`tools/MapGen`（纯 C#，无 Godot 依赖，确定性固定种子）→ 输出 4 组 `height / control / color` 图像 + 元数据 JSON → Godot 编辑器脚本调用 `Terrain3DData.import_images()` 写入 4 个 region → 保存 `.tres` 资产资源与独立场景。

```csharp
namespace RedAlert.MapGen;

public readonly record struct CrossRidgeParams(
    float HalfExtentM   = 96f,      // 地形半边长
    float PlayableHalfM = 80f,      // 可玩半边长
    float VertexSpacingM= 0.75f,    // 与 Terrain3D.vertex_spacing 一致
    int   RegionSize    = 128,      // 与 Terrain3D.region_size 一致
    float SpawnHeightM  = 1.2f,
    float HubHeightM    = 6.4f,
    int   Seed          = 20261224);

public readonly record struct SurfaceSample(
    float HeightM, float SlopeDeg, float RoadDistM, float ValleyDistM,
    float EdgeDistM, int BaseId, int OverlayId,
    float Blend, float AngleDeg, int ScalePct);

public static class CrossRidgeGenerator
{
    public static float HeightAt(float x, float z, in CrossRidgeParams p);
    public static float SlopeDegAt(float x, float z, in CrossRidgeParams p, float eps = 0.75f);
    public static (int BaseId, int OverlayId, float Blend, float AngleDeg, int ScalePct)
        ControlAt(float x, float z, in CrossRidgeParams p);
    public static SurfaceSample Sample(float x, float z, in CrossRidgeParams p);
    public static IReadOnlyList<Vector2i> RegionLocations(in CrossRidgeParams p); // (-1,-1),(-1,0),(0,-1),(0,0)
    public static void BuildRegions(in CrossRidgeParams p, string outDir);        // 写 height/control/color 图 + metadata.json
    public static ValidationReport Validate(in CrossRidgeParams p);               // 执行 V1–V10
}
```

`HeightAt` 伪代码（与 3.3 公式一一对应）：

```
function HeightAt(x, z, p):
    s = (x + z) / SQRT2;  t = (x - z) / SQRT2
    r = hypot(x, z);      d_edge = p.HalfExtentM - max(|x|, |z|)
    h = smooth_max(4.0*exp(-(z/12)^2)*(1-smoothstep(46,74,|x|)),
                   4.0*exp(-(x/12)^2)*(1-smoothstep(46,74,|z|)), 0.5)
      + 0.8*exp(-(r/14)^2)
      + 1.6*(1 - smoothstep(13.0, 16.0, r))
      - 2.0*exp(-(s/13)^2)*smoothstep(14,30,r)*(1-smoothstep(66,82,r))
      - 0.8*(gauss(x,z, -38, 38, 20) + gauss(x,z, 38, -38, 20))
      + sum(a_i * gauss(x,z, cx_i, cz_i, sigma_i))         // 成对对称控制点
      + 6.2 * pow(1 - smoothstep(2, 14, d_edge), 1.3)
      + 0.35*fbm2(x/28, z/28, p.Seed) + 0.12*fbm2(x/7, z/7, p.Seed)
    // 道路平整：先求最近道路中心线，再沿线低通 + 纵坡限幅
    d1 = distToPolyline(D1(t = 7*sin(pi*s/46)*exp(-(s/70)^2)))
    d2 = distToPolyline(D2(s = 6*sin(pi*t/44)*exp(-(t/70)^2)))
    d_road = min(d1, d2)
    h_road = gradeLimitedLowpass(HeightRawAlongCenterline, window=6m, maxGrade=tan(4deg))
    h = lerp(h, h_road, 1 - smoothstep(4.5, 8.5, d_road))
    // 4 条枢纽坡道开口
    h = lerp(h, rampGrade(r), 1 - smoothstep(3.5, 6.0, distToAxisRamp(x,z)))
    // 出生平台
    d_spawn = min(hypot(x+64, z+64), hypot(x-64, z-64))
    h = lerp(h, p.SpawnHeightM, 1 - smoothstep(14, 22, d_spawn))
    return h
```

**对称性实现要点**：`fbm2` 不直接取值，而是 `0.5*(fbm2(x,z) + fbm2(-x,-z))`；道路中心线、坡道、控制点均以成对或奇函数形式定义；生成后 `Validate()` 强制检查 V1。

`ControlAt` 伪代码：

```
function ControlAt(x, z, p):
    h = HeightAt(x, z, p); slope = SlopeDegAt(x, z, p)
    d_road = DistToRoad(x, z); d_edge = 96 - max(|x|,|z|)
    w[0] = 1.0
    w[1] = 0.85*S(6,18,slope) + 0.55*(1-S(3,8,d_road)) + 0.30*N_macro
    w[2] = 1 - smoothstep(4.2, 6.2, d_road)
    w[3] = S(24,34,slope) + 0.9*(1-smoothstep(0,3,d_edge-2)) + 0.45*S(4.8,6.8,h)
    w[4] = 0.8*(1-smoothstep(-2.8,-0.6,h)) + 0.4*(1-S(0,10,d_valley))
    if slope > 35: w = [0,0,0,1,0]                       // >35° 强制岩石
    if d_road < 4.5: w[2] = max(w[2], 0.95)              // 路面强制碎石
    (idA, idB) = top2Indices(w)                          // 仅 2 层可混合
    blend = w[idB] / (w[idA] + w[idB])                   // base=idA, overlay=idB
    angle = (idA==2 || idB==2) ? quantize22_5(tangentAngleOfNearestRoad) : 0
    scalePct = 20 * clamp(round(N_macro*2), -3, 4)       // -60%..+80%
    return (idA, idB, blend, angle, scalePct)
```

Godot 编辑器导入伪代码：

```
var terrain: Terrain3D = ...
terrain.region_size = Terrain3D.RegionSize.SIZE_128
terrain.vertex_spacing = 0.75
terrain.mesh_size = 48
terrain.data.add_region_blank(Vector2i(-1,-1), false)   // 其余 3 个 region 同理，最后一个 update=true
for loc in regions:
    terrain.data.import_images([heightImg, controlImg, colorImg],
        Vector3(loc.x*96.0, 0, loc.y*96.0), 0.0, 1.0)   // 不归一化，直写米值
terrain.data.calc_height_range()
terrain.data.update_maps()
terrain.assets.texture_list = load("res://.../cross_ridge_textures.tres")
```

### 5.5 相机、光照、天空、边界

- **相机**（`[本项目适配推断]`）：独立地图展示场景以「读地形」为第一目标。主推 `Camera3D` 透视模式，`fov = 50°`，`position = (0, 115, 135)`、`look_at(0, 1, 0)`（俯角约 40°），可看到完整十字岭、两条对角路与边界山脊；另备 RTS 视角预设 `Projection = Orthogonal`、`size = 200`、旋转 `(-48°, 45°, 0)` 以贴合原 M3 展示习惯。提供 `Orbit`/`Pan` 检查视角，默认视角内不得出现地形裁切边。
- **光照**：单盏 `DirectionalLight3D`，`rotation = (-50°, -35°, 0)`（侧逆光，让十字岭与岩坎投出可读的长阴影，避免顶光抹平起伏），`light_energy = 1.15`，暖白色；`shadow_enabled = true`，PCF，2048–4096 shadow atlas，bias 调至无阴影条纹。GL Compatibility 不追加第二盏投影灯。
- **天空与环境**：`WorldEnvironment` 用 `ProceduralSkyMaterial`（不引入 HDRI 采样器），`background_mode = SKY`，`ambient_light_source = AMBIENT_SOURCE_SKY`，`tonemap_mode = TONEMAP_FILMIC`；轻雾 `fog_enabled = true`（浅蓝灰，near 180 m / far 420 m）柔化边界。禁用 SDFGI / 体积雾 / SSAO / TAA。
- **边界**：内 4 个 region 精确覆盖 `[-96,96]²`，`world_background = NONE`；`d_edge ∈ [2,14]` 的 +7.0 m 山脊与 >35° 岩壁在视觉上「兜住」160×160 m 可玩区。实现时把「低模远山剪影」升级为 **Terrain3D 连续外围上下文**：在 `[-288,288]²` 共 6×6=36 个 region 中，内 4 个为可玩区（全量高度场 + 控制图），外 32 个为不可玩外围（在 `d_edge=0` 与可玩区边界严格等高、再平滑过渡到远丘与雾），彻底消除方边与接缝，视觉上是一整张连续地形。

---

## 6. 验收标准（打开 Godot 独立地图场景时的视觉清单）

打开 `res://scenes/Map_CrossRidge.tscn`（仅含 Terrain3D、相机、光照、WorldEnvironment、远山剪影；**无 M3 建筑/载具/步兵/UI**）后，不用打开调试视图即应能判断：

1. **山脊**：一眼可见中央「＋」形十字岭与 +6.4 m 枢纽平台；四条岭臂向外辐射，山脊与谷地高差（约 9 m）在侧光阴影下清晰可辨。
2. **谷地**：西北与东南两处 -2.6 m 洼地河谷明显低于周边，且颜色更偏湿土/稀疏枯草，与草地过渡自然。
3. **道路**：两条 45° 对角主路（9 m / 8 m）在中央枢纽交汇，S 形缓弯可见，路缘有碎石→泥土→草地的层次，无锯齿、无硬切边、无台阶。
4. **崖壁**：中央枢纽周围岩坎环与地图内缘一圈 >35° 岩石崖壁带可辨识，岩石材质与「陡坡不可通行」的视觉暗示一致。
5. **材质过渡**：草地 / 泥土 / 碎石路 / 岩石 / 稀疏草 5 层按高度、坡度、道路距离平滑混合；无 4 m 棋盘格、无大面积平铺重复纹理、无亮紫/粉色报错材质。
6. **掩体与屏蔽**：四象限土埂与岩坎带可见；出生点与中央之间有屏障土丘，视觉上可理解「出生即被遮挡」。
7. **对称与公平**：旋转视角 180° 后，两出生平台（+1.2 m、直径 28 m）、对角主路、中央枢纽、边界山脊的轮廓与坡度对应一致；无一侧明显更开阔或更陡。
8. **连续无缝**：`x=0`、`z=0` 两条 region 接缝处无高度断裂、无法线接缝、无材质突变；无 Terrain3D 棋盘格（无未加载纹理）。
9. **边界完整**：默认视角及常规平移/缩放范围内看不到地形直切方边或虚空；远山剪影与雾自然衔接。
10. **调试复核**：开启 `show_slope` / `show_control_texture` / `show_control_blend` 可复核 ≤3° 可建造区、>35° 禁行区、base/overlay 分配与 V1–V10 清单一致；20 Hz 模拟配置在场景中不产生任何运行时依赖错误。

---

## 7. 参考来源索引

### CoH3（官方 / 数据 / 社区）
- `[官方]` Relic 多人地图开发日志（中文编译）：https://m.bilibili.com/opus/598144186759097671
- `[官方]` Relic 论坛原帖 `Company of Heroes 3 Multiplayer Maps`：https://community.companyofheroes.com/coh-franchise/company-of-heroes-3/forums/1-general-discussion/threads/1926-company-of-heroes-3-multiplayer-maps?page=1
- `[官方]` 另一转载（含领土点 +5/+10/+16 与 Bacon Hill 示例）：https://www.doyo.cn/article/464644
- `[官方]` CoH3 机制总览（Height Gameplay、TrueSight 地形遮挡、建筑三态、Breach）：https://companyofheroes.fandom.com/wiki/Company_of_Heroes_3
- `[官方/访谈]` TheGamer 专访 Relic（可破坏环境、建筑驻防与废墟掩体）：https://www.thegamer.com/company-of-heroes-3-preview-interview
- `[数据]` coh3stats 掩体基础（轻/重掩体、方向性、半数模型规则、50% 减伤）：https://coh3stats.com/es/wiki/combat/cover-basics
- `[数据]` coh3stats 地图表（65 张地图尺寸与资源点）：https://coh3stats.com/explorer/maps-table
- `[社区]` CoH3 多人地图指南（lane map、Cliff Crossing、Bologna、Bacon Hill）：https://companyofheroes3.wiki/guides/multiplayer-maps
- `[社区]` CoH3 掩体与战斗（高地抵消掩体、侧翼）：https://companyofheroes3.wiki/guides/cover-and-combat
- `[社区/方法论]` Map symmetry: rotation vs reflection：https://www.heroscapers.com/threads/map-symmetry-rotation-vs-reflection.60404/

### War Thunder（官方 / 社区）
- `[官方]` Following the Roadmap: refining landscape（封堵出生点对射、移除 Iberian Fortress 强点房）：https://warthunder.com/en/news/8393-?page=6
- `[官方]` Marking spawn campers（20 s / 40 m 判定阈值、5 s 标记）：https://warthunder.com/en/news/8403 、中文：https://warthunder.com/zh/news/1124-
- `[官方]` New Darwin Hill Location and Map Improvements（Red Desert 降低出生周边地形、A 点改洼地）：https://warthunder.com/en/news/10180
- `[官方]` Ground Forces map changes（Kuban 平滑地形/岩石标记陡坡、Karelia 岔路）：https://warthunder.com/en/news/3953--en
- `[官方]` New Location: Vietnam Hills（三分区、地形成本与侧翼）：https://warthunder.com/en/news/5937-?page=10
- `[官方]` Volokolamsk（中央小丘毁房「易杀敌但缺掩体」）：https://warthunder.com/es/news/361--es
- `[官方]` Tiger 载具简介（8° 俯角）：https://warthunder.com/en/news/2641-vehicle-profile-panzerkampfwagen-vi-tiger-ausf-h1-en
- `[社区]` Attika 反面教材与出生→点位检查清单：https://forum.warthunder.com/t/attika-another-example-of-horrible-map-design/198076
- `[社区]` What Is Your General Opinion On The Maps?（好图三条标准）：https://forum.warthunder.com/t/what-is-your-general-opinion-on-the-maps/211776
- `[社区]` What IS a good map?（三车道批评）：https://forum.warthunder.com/t/what-is-a-good-map-who-has-a-list-of-detailed-requirements/64512
- `[社区]` War Thunder Maps Are Losing Their Freedom（WoTification 讨论）：https://forum.warthunder.com/t/war-thunder-maps-are-losing-their-freedom/336051
- `[社区]` Consistent spawn protection mechanics in GRB?（保护时长/半径经验不一致）：https://forum.warthunder.com/t/consistent-spawn-protection-mechanics-in-grb/281174
- `[社区/术语]` 卖头（hull-down 定义与局限）：https://zh.moegirl.org.cn/%E5%8D%96%E5%A4%B4
- `[社区]` Leopard 生存指南（9° 俯角、丘陵图 hull-down）：https://steamcommunity.com/sharedfiles/filedetails/?id=2240812444

### Terrain3D / Godot / CC0 素材
- `[官方]` Terrain3D 1.1.0 发布说明与 Asset Library：https://github.com/TokisanGames/Terrain3D/releases/tag/v1.1.0-stable 、https://godotengine.org/asset-library/asset/5572
- `[官方]` Terrain3D 文档 — Introduction（regions、clipmap、顶点绘制）：https://terrain3d.readthedocs.io/en/stable/docs/introduction.html
- `[官方]` Terrain3D 文档 — Preparing Textures（albedo+height / normal+roughness 打包、AO 公式、导入设置）：https://terrain3d.readthedocs.io/en/stable/docs/texture_prep.html
- `[官方]` Terrain3D 文档 — Supported Platforms（Compatibility/GLES3 自 1.0 完整支持）：https://terrain3d.readthedocs.io/en/stable/docs/platforms.html
- `[官方]` Terrain3D API — `Terrain3D` / `Terrain3DData` / `Terrain3DAssets` / `Terrain3DMaterial`：https://terrain3d.readthedocs.io/en/stable/api/class_terrain3d.html 、https://terrain3d.readthedocs.io/en/stable/api/class_terrain3ddata.html 、https://terrain3d.readthedocs.io/en/stable/api/class_terrain3dassets.html 、https://terrain3d.readthedocs.io/en/stable/api/class_terrain3dmaterial.html
- `[官方]` Godot 内部渲染架构（GL Compatibility 特性与不支持项）：https://docs.godotengine.org/zh-cn/4.4/contributing/development/core_and_modules/internal_rendering_architecture.html
- `[社区/规范]` GLES3 16 sampler 下限与 Godot 占用说明：https://terryl.in/zh-tw/blog/godot-shader-weathering
- `[CC0]` Poly Haven 地表材质库：https://polyhaven.org/zh/textures/terrain
- `[CC0]` ambientCG 地表材质：https://ambientcg.com/a/Ground030

---

## 8. 实现落地记录（`feat/map-design`，2026-12-24）

代码入口与文件：

| 文件 | 职责 |
|---|---|
| `src/desktop/scenes/Map_CrossRidge.tscn` | 独立地图展示场景（已设为 `project.godot` 的 `run/main_scene`；`scenes/Main.tscn` 保留不删，建筑/载具/UI 暂时退出展示入口） |
| `src/desktop/scripts/Terrain/CrossRidgeGenerator.cs` | 纯确定性高度场、控制图与 V1–V10 校验；180° 对称通过解析偶函数 + 对称化噪声严格保证 |
| `src/desktop/scripts/Terrain/MapShowcase.cs` | 36 个 Terrain3D region 写入、5 层 CC0 材质、环境/光照/相机、检查交互与截图 |
| `src/desktop/assets/terrain/cross_ridge_assets.tres` | 保存的 `Terrain3DAssets` 资源（消除编辑器纹理释放警告） |
| `src/desktop/addons/terrain_3d/` | Terrain3D v1.1.0-stable（MIT，含 C# 绑定） |
| `src/desktop/assets/terrain/textures/` | Poly Haven 6 套 + ambientCG 2 套 CC0 PBR 打包纹理（16 张 1024² RGBA PNG） |

激活材质层（ID 0–4，GL Compatibility 预算内）：

| ID | 层名 | 实际资产 | 物理平铺（2/uv_scale） |
|---|---|---|---|
| 0 | grass | Poly Haven `grass_ground` | 3.6 m |
| 1 | dirt | ambientCG `Ground030` | 3.6 m |
| 2 | gravel_road | Poly Haven `gravel_road` | 4.4 m |
| 3 | rock_cliff | ambientCG `Rock030` | 4.4 m |
| 4 | mud_valley | Poly Haven `mud_forest` | 3.6 m |

**实测校验（`F1` 或启动时自动输出）**：

| 检查 | 实测 | 与目标差异 |
|---|---|---|
| V1 对称误差 | `0.000E+000 m` | 严格满足 |
| V2 总起伏 | `-2.013 ~ +6.778 m`，共 `8.791 m` | 落在 8–12 m 基线内，略低于 10.3 m 目标 |
| V3 出生点 | 对角距 `181.019 m`，平台内最大坡度 `0.95°`、100% ≤3° | 满足 |
| V4 出生点对射 | 6561 组射线 100% 被地形遮挡 | 满足 |
| V5 坡度分区 | ≤3° `30.7%` / 3–15° `45.0%` / 15–25° `8.9%` / 25–35° `6.6%` / >35° `8.8%`（岩石覆盖 100%） | 可建造比例偏高 2.7–8.7 个百分点，源于设计公式低地平坦区；岩坎占比达标 |
| V6 道路 | D1 最大纵坡 `4.00°`，D2 `7.50°`，中心交汇高差 `0.014 m` | 满足 ≤8° |
| V7 枢纽坡道 | 最大纵坡 `6.00°` | 满足 |
| V10 材质 | 4225 采样点 0 违规 | 满足 |

**交互**：右键拖动环绕、滚轮缩放、WASD 平移、`1` 全局俯视 / `2` RTS 45° 视角、`F1` 重跑校验报告。默认视角 `yaw=45° / pitch=45° / distance=228 m / fov=50°`，完整 192×192 m 可玩菱形入镜，外围连续地形与雾自然衔接，无方边或虚空。

**已知告警**：`Terrain3D: free_editor_textures requires Assets be saved to a file` 为插件节点初始化期的一条告警，资源已保存为 `.tres`；`dotnet build` 中 85 条 CS86xx 可空性警告全部来自 Terrain3D 官方 C# 绑定源码，本工程代码 0 error / 0 warning。
