# 永冻城 · 霜铁之王 — 3D 关卡与角色资产交付

**G12 永冻城 / IRON_UR_01 霜铁之王**  
引擎：**Godot 4.7.1 stable · Forward+**（工程 feature 锁定 `4.7` / `Forward Plus`）  
单位：**1 unit = 1 m**；北 = `+Y`（Blender）/ `-Z`（Godot）

本目录包含实际可打开的 3D 场景、模型、UV、PBR 贴图、Godot 工程、运行截图、
v1/v2 迭代对比与可复现构建脚本。**不是设计提案、概念图或单纯渲染帧。**

- 📷 **最终截图总览**：`artifacts/final/contact_sheet.jpg`
- 🧭 **带尺寸总平面图**：`docs/yongdong_site_plan.png`
- 🧱 **PBR 纹理板**：`docs/texture_board.jpg`
- ✅ **需求逐项追踪（机器可读）**：`artifacts/requirement_trace.json`

---

## 1. 快速打开 / 运行

### Godot 工程（推荐）

```bash
# Godot 4.7.1 stable
godot --path /mnt/tos/workspace/YongdongCity/godot
```

主场景：`res://scenes/YongdongShowcase.tscn`（已设为 run/main scene）。

操作：

- `1`–`9`、`0`：切换机位（全城、城门、主街、圣所、王像、接触近景、冰港、晶塔、平面）
- 鼠标左键拖拽：环视；滚轮：推拉
- `W/A/S/D`、`Q/E`：飞行平移；`Shift`：加速
- `L`：显示/隐藏分区标注；`H`：显示/隐藏标题 HUD；`F12`：保存当前机位截图
- `Esc`：退出

### 独立角色检查场景

```bash
godot --path /mnt/tos/workspace/YongdongCity/godot \
  res://scenes/KingInspection.tscn
```

### 自动截图 / 复验

```bash
bash /mnt/tos/workspace/YongdongCity/tools/capture_all.sh
```

脚本使用 `xvfb-run` + Vulkan（llvmpipe）实际运行 Godot，输出到
`artifacts/final/screenshots/`。本机验证环境无 GPU，使用 Mesa llvmpipe；
截图与 `engine_validation.json` 均来自真实 Forward+ 渲染，而不是离线渲染器。

### 从源码重建 Blender 资产

```bash
blender -b --factory-startup \
  -P /mnt/tos/workspace/YongdongCity/source/blender/build_yongdong.py -- --version v6
```

会重建：

- `assets/models/yongdong_city.glb`（整城合并，21 个材质 primitive）
- `assets/models/king_wall_fusion.glb`（王像 + 北墙/拱券/嵌合构件）
- `assets/models/king_character.glb`（独立角色，唯一 UV0 + 2048 烘焙图集）
- `assets/models/kit_gatehouse.glb`、`kit_sanctuary.glb`（模块化场景件）
- `source/blender/yongdong_v6.blend`、`yongdong_v6_merged.blend`（可检查源文件）

贴图由 `source/textures/generate_textures.py` 程序化生成；
`king_atlas_basecolor.png` 由 Blender Cycles base-color bake 生成。

---

## 2. 目录结构

```text
YongdongCity/
├── godot/                         # 独立 Godot 4.7 Forward+ 工程
│   ├── project.godot
│   ├── scenes/
│   │   ├── YongdongShowcase.tscn   # 关卡展示 / 自动截图 / 碰撞
│   │   └── KingInspection.tscn     # 角色独立检查
│   ├── scripts/showcase.gd
│   └── assets/{models,textures,fonts}
├── assets/
│   ├── models/*.glb               # 运行时资产 + 模块件
│   └── textures/*.png             # 43 个 PBR 源贴图（≤2048²）
├── source/
│   ├── blender/                   # 构建脚本 + .blend 源文件
│   └── textures/                  # 贴图生成脚本
├── docs/
│   ├── yongdong_site_plan.png     # 带尺寸/分区/轴线的平面图
│   ├── site_plan.json             # 平面图坐标真源
│   └── ITERATION.md               # v1→v2→v6 问题/修改/复验
├── artifacts/
│   ├── final/screenshots/         # 最终引擎内截图 + engine_validation.json
│   ├── iteration/v1,v2,...        # 历史截图、v1/v2 GLB、对比图
│   ├── uv/king_uv_layout.png      # 王像 UV 线框
│   ├── geometry_verification.json # 接触/UV 审计
│   ├── asset_budget.json          # 面数/材质/贴图预算实测
│   └── integration_bigvoyage/     # 嵌入附件 BigVoyage client 的运行证据
└── tools/
    ├── capture_all.sh
    ├── asset_budget.py
    ├── make_comparison.py
    └── ...
```

另外，附件代码冻结包的可运行副本已放在：

```text
/mnt/tos/workspace/BigVoyage/client/
  assets/models/                 # 同步的 GLB
  assets/textures/               # 同步的 PBR 贴图
  scenes/yongdong/               # 集成后的 showcase / inspection 场景
```

在该工程中可直接运行：

```bash
godot --path /mnt/tos/workspace/BigVoyage/client \
  res://scenes/yongdong/YongdongShowcase.tscn
```

为使该副本通过 4.7.1 的脚本解析，顺带修正了两个既有 GDScript 类型推断问题
（`OpsDirector.gd` 的 lambda 参数类型、`LlmGateway.gd` 的 `name` 显式类型）；
未改动战斗/经济逻辑。

---

## 3. 关卡分区与轴线（对应 IN-02 要求）

平面图：`docs/yongdong_site_plan.png`；机器可读坐标：`docs/site_plan.json`。

| 功能分区 | 实际位置 / 构成 |
|---|---|
| **① 城门区** | 南墙 `y=-100`；双闸门塔、主拱城门、寒铁闸门、吊桥、 moat、门外低胸墙与两座外堡塔；门内两侧营房与街道房屋 |
| **② 主街 / 中央轴线** | `x=0`，南门 `y≈-104` → 主街 `y=-96…-24` → 圣所 `center (0,14)` → 王像北墙 `y=96`；街宽 22 m，中央为铭文带，两侧柱阵、破损旗帜与雪堆 |
| **③ 圣所 / 祭坛核心区** | 圆心 `(0,14)`，三层圆形台基（最大半径 38 m）、12 根环形柱廊（部分残破）、断裂额枋、符文环、八边形祭坛与冰晶主祭器 |
| **④ 外围防御结构** | 四面冰砌主城墙（高 16 m、厚 7 m）、8 座角/间隔塔、垛口、箭缝、扶壁、外胸墙、尖桩与 moat；北墙中央为 36 m 高王像壁龛 |
| **⑤ 冻结航道 / 冰港** | 城东 `x≈88…205`、`y≈-92…98`；冰面、码头、起重机、仓库、3 艘冻结/破损船只、积雪斑与冰裂隙 |

**主轴线**与平面图一致：南门吊桥 → 闸门 → 南北向主街 → 环形圣所南阶梯 →
祭坛/冰晶 → 北端霜铁之王。平面相机截图：
`artifacts/final/screenshots/09_plan_top.png`、`09_plan_top_zones.png`。

### IN-02 标志性结构：5/5

- [x] 冰砌主城墙与城门（真实拱洞布尔开挖 + 拱券石）
- [x] 寒铁闸门与吊桥（提升的铁栅、木桥面、铁链）
- [x] 冰晶尖塔群（城西/城北/塔顶多组六棱晶簇）
- [x] 环形圣所（同心圆台基、柱廊、符文环、中央祭坛）
- [x] 冻结航道 / 冰港（城东冰面、码头、船骸）

> **关于 IN-02 图则与第五章预算：** 附件 ZIP 中未包含名为 `IN-02` 的图则文件，
> 也未包含任务所述“第五章”的具体预算表。本交付依据附件中的 G12 永冻城设定、
> 《美术圣经》《船员角色设定集》和任务列出的标志结构，建立了上述可度量坐标与
> 保守预算。若后续提供 IN-02 原图，可在 `docs/site_plan.json` 与构建脚本常量
> （`GATE_Y / NORTH_Y / SANCT_Y`）上做一次坐标校准。

---

## 4. 环境细节（超过“最少 2 类”）

- **地形基底**：起伏雪岛、城市冰砖基座、城外冰原、远山与海岸冰 floes。
- **积雪堆积**：墙顶/垛口/柱顶/屋顶/肩膀/膝盖/船甲板的雪层与雪堆；道路中央 cleared、两侧堆积。
- **冰体裂隙**：冰港、moat、主街边缘的分叉裂缝管线，少量冷青微光裂缝。
- **防御构件**：垛口、箭缝、扶壁、寒铁闸门、吊桥铁链、外胸墙、尖桩、路障、攻城残骸。
- **叙事道具**：
  - 多面破损、冻结的旗帜（几何撕破下摆 + 专属徽记贴图）；
  - 3 艘冻结船骸，带断桅、撕裂船帆、艏楼/艉楼、缆绳与冰雪覆盖；
  - 王像前 8 名跪拜/小型守卫剪影，用于尺度参照；
  - 城墙与甲片上的重复 oath 铭文带。

所有细节使用统一的冷灰蓝、铁银、霜白与少量冷青发光；没有暖色生活光源，
避免抢走王像与圣所的视觉焦点。

---

## 5. 霜铁之王 · 身份保留与融合

### 保留的设定身份

- **坐姿**：骨盆后嵌、大腿前伸、双手置膝、小腿垂下、双足踏在平台上。
- **半嵌城墙**：背部/骨盆进入北墙，肩部与大腿被城墙 grip piers、石肋和 lower grip 覆盖。
- **寒铁甲片语言**：层叠胸甲、腹甲、肩甲、tassets、臂甲、greaves；专属 lamellar 贴图、铆钉、磨损与霜。
- **头部冰晶冠状结构**：7 片从头盔顶/肩部生长的不规则冰晶，不是世俗王冠/冠圈。
- **无面容**：整块上宽下窄的暗冰面甲，无眼睛、无发光眼缝。
- **整体静止、无动态配件**：无骨骼、无动画、无飘带/布料/粒子挂件；旗帜与雪属于环境，不属于角色。
- **无王座、权杖、暖色光**：座位是城墙/平台本身，没有王权道具。

### 真实几何嵌合与接触阴影

- 北墙中央质量体、左右 grip pier、grip shoulder、跨肩石肋、大腿融合块均与王像网格 **实际互穿**。
- `artifacts/geometry_verification.json`：与 **47 个墙/拱/融合构件**存在 **4,016 个 BVH 接触面候选**。
- 接触区另设近黑 crevice 网格、积雪与方向光阴影；Godot 中开启 **SSAO**、方向光阴影和接触暗部。
- 近景证据：`artifacts/final/screenshots/06_king_contact.png`。
- 联合资产：`assets/models/king_wall_fusion.glb`；整城资产中也已包含同一融合关系。

### 角色资产质量

- `king_character.glb`：**9,550 tris / 6 material primitives / 1 张 2048 base-color 图集**。
- 合并为单一角色网格，UV0 为 **0–1 非重叠 atlas**；UV 线框：
  `artifacts/uv/king_uv_layout.png`。
- 图集由原始世界坐标 UV 的 base color 通过 Cycles emission-override bake 生成；
  保留 iron / dark iron / crystal / face ice / snow / oath 六类材质的 PBR 参数。
- `.blend` 源文件保留全部可编辑部件、材质与修改器。

---

## 6. 实测技术预算

来自 `artifacts/asset_budget.json`（直接解析最终 GLB，不是估算）：

| 资产 | 三角形 | Mesh primitives | 材质 | 嵌入贴图 | GLB 大小 |
|---|---:|---:|---:|---:|---:|
| `yongdong_city.glb` | **236,566** | 21 | 21 | 28 | 42.5 MiB |
| `king_wall_fusion.glb` | 16,338 | 73 | 10 | 8 | 11.3 MiB |
| `king_character.glb` | **9,550** | 6 | 6 | 1 | 6.8 MiB |
| `kit_gatehouse.glb` | 16,252 | 159 | 6 | 10 | 6.9 MiB |
| `kit_sanctuary.glb` | 16,370 | 92 | 6 | 14 | 8.7 MiB |
| `kit_crystal_cluster.glb` | 252 | 12 | 2 | 1 | 0.6 MiB |
| `prop_shipwreck.glb` | 5,270 | 70 | 6 | 10 | 4.5 MiB |

- 全城合并为 **1 个 MeshInstance3D / 21 个材质 surface**，显著降低 draw call；运行时另生成 trimesh collision。
- 贴图：**43 个 PNG**，最大 **2048²**，其余多为 1024²；源 PNG 共 26 MiB。
- 城市场景嵌入贴图按未压缩 RGBA8 + mip 估算约 **213 MiB**；Godot 导入后使用 VRAM 压缩，实测引擎 video memory 约 **494 MiB**（含引擎/阴影/渲染目标），低于 PC 4 GB 档。
- 保守验收线：全城 ≤300k tris、角色 ≤30k tris、贴图 ≤2048²；均通过。

---

## 7. 引擎运行验证

- 引擎：`4.7.1.stable.official.a13da4feb`
- 渲染：`Forward+` / Vulkan，设备 `llvmpipe (LLVM 15.0.7, 256 bits)`（CPU 软件 Vulkan）
- 实际窗口/截图：**1920×1080**
- 验证 JSON：`artifacts/final/screenshots/engine_validation.json`
  - `render_method = forward_plus`
  - `frames_rendered > 200`
  - `draw_calls_last_frame`、`primitives_last_frame`、`video_mem_used_mb` 均有记录
- BigVoyage 集成运行证据：
  `artifacts/integration_bigvoyage/01_overview.png` 与 `/tmp/bigvoyage_run2.log` 对应的运行输出。

截图清单：

| 文件 | 内容 |
|---|---|
| `00_aerial_wide.png` | 全域鸟瞰（含外围/远山/冰港） |
| `01_overview.png` | 城门—圣所—王像全景 |
| `01_overview_zones.png` | 引擎内分区标注全景 |
| `02_gate.png` | 主城墙、城门、闸门、吊桥 |
| `03_main_axis.png` | 主街中央轴线与横幅柱阵 |
| `04_sanctuary.png` | 环形圣所、符文环、祭坛 |
| `05_king_hero.png` | 霜铁之王坐姿与北墙融合 |
| `06_king_contact.png` | 肩臂—墙体接触近景 |
| `07_harbor.png` | 冰港、码头、船骸 |
| `08_crystals.png` | 冰晶尖塔群 |
| `09_plan_top.png` / `09_plan_top_zones.png` | 正射平面 / 分区标注平面 |
| `10_king_asset.png` | 独立角色资产检查图 |
| `contact_sheet.jpg`（上一级目录） | 9 张关键截图的总览联系表 |

---

## 8. 视觉迭代

完整记录：`docs/ITERATION.md`。

- **v1**：首版全城与王像；发现过曝、轴线弱、王像材质/融合不清、符文与横幅 UV 错误、山体/冰港表现弱。
- **v2**：第一轮修改；压曝光、改 UV 密度、加鳞甲/建筑/外围工事/融合构件/山体/船楼。
- **v3–v5**：修复合并后 UV 被二次投影覆盖的问题；修复王像烘焙过暗、材质槽丢失、UV 层引用崩溃。
- **v6 final**：放大甲片纹理、锥形无特征面甲、补全外城区房屋、最终复验。

对比材料：

- `artifacts/iteration/v1_v2_comparison.png`
- `artifacts/iteration/v1_v2_final_comparison.png`
- `artifacts/iteration/v1/`、`artifacts/iteration/v2/`（截图 + 对应 GLB）

---

## 9. 可复用性与已知边界

**可复用：**

- 城门、圣所、王像融合组、角色均有独立 GLB；
- 城墙/塔/房屋/晶体/船骸由参数化构建函数生成，可在 Blender 中继续模块化拼接；
- 贴图为独立 PNG，材质命名稳定（`M_IceBrick`、`M_KingArmor`、`M_RuneRing` 等）；
- 场景单位、坐标与平面图 JSON 一致。

**当前边界（如实说明）：**

- 未制作角色骨骼/动画——这是设定要求的“整体静止”，不是遗漏。
- 碰撞为 Godot 运行时由视觉网格生成的 trimesh；未导出导航网格/LOD。
- 远山为风格化低多边形背景；本交付聚焦可游玩城区与王像。
- 由于环境无物理 GPU，性能数据来自 llvmpipe，不能代表真实显卡帧率；但 Forward+ 渲染路径、材质、阴影、SSAO、雾和粒子均已实际运行。
