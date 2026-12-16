# 视觉迭代记录 · v1 → v2 → v6（final）

> 所有对比图均来自 **Godot 4.7.1 stable / Forward+** 的实际运行视口，不是 Blender 渲染帧或概念图。
> 对照图：`artifacts/iteration/v1_v2_comparison.png`（v1/v2 专版）与
> `artifacts/iteration/v1_v2_final_comparison.png`（v1/v2/final 三列）。

## 第 1 轮：v1 发现的问题

v1 截图目录：`artifacts/iteration/v1/`
v1 场景：`source/blender/yongdong_v1.blend`、`yongdong_v1_merged.blend`
v1 运行时资产：`artifacts/iteration/v1/yongdong_city_v1.glb`

| # | 发现的问题 | 截图证据 |
|---|---|---|
| 1 | 雪面与冰面过曝，地形、积雪和冰裂隙细节被白光吃掉；整体缺少冷暖层次 | `v1/01_overview.png`、`v1/03_main_axis.png` |
| 2 | 主街铺装/中央铭文带与两侧雪地对比不足，南门—圣所—王像的轴线在全景中不够清楚 | `v1/01_overview.png`、`v1/09_plan_top.png` |
| 3 | 王像甲片使用大尺寸砌砖感贴图，远看像石墙；金属和冰-铁复合语言不明确 | `v1/05_king_hero.png`、`v1/06_king_contact.png` |
| 4 | 王像与北墙的接触关系主要靠“站在墙前”的视觉错觉，肩部/大腿处缺少可见的墙体生长与嵌合块 | `v1/05_king_hero.png` |
| 5 | 环形圣所符文环几乎不可见；横幅贴图在合并后出现坐标错误 | `v1/04_sanctuary.png`、`v1/03_main_axis.png` |
| 6 | 远景山体是光滑的团块，冰港纹理重复且对比过强，船只像扁平小舟 | `v1/01_overview.png`、`v1/07_harbor.png` |

## 第 1 轮修改 → v2

v2 截图目录：`artifacts/iteration/v2/`
v2 场景：`source/blender/yongdong_v2.blend`、`yongdong_v2_merged.blend`
v2 运行时资产：`artifacts/iteration/v2/yongdong_city_v2.glb`

- 降低方向光能量、环境光和曝光；压低雪/冰材质的基础色，提高对比度与雾的层次。
- 调整建筑/装甲的世界空间 UV 密度：城墙 6 m、铺装 5 m、铁器 2.6 m，减少“砖块糊脸”。
- 新增 **lamellar 鳞甲贴图**（`armor_plates_*`）：小甲片、铆钉、划痕与霜。
- 王像增加胸甲分片、肩甲叠层、腹甲、裙甲/tassets、手部与膝甲；姿态向内收，减少“四肢张开”的雕像感。
- 北墙增加 grip piers、跨肩石肋、大腿融合块和接触暗缝；王像与墙体变为真实几何互穿。
- 城门区增加两侧营房、沿街房屋；南门外增加低胸墙、外堡塔与拒马/尖桩。
- 山体改为有雪顶的尖锐低多边形峰；港口增加积雪斑块、船只艏楼/艉楼和栏杆。
- 修正符文环与横幅的 UV 保留逻辑（根因见下），抬高符文环避免与圣所压顶圆盘 z-fighting。

### v2 复验结论

- 曝光和雪面细节明显改善，城门区、主街、圣所、冰港的分区可读性提升。
- 复验同时暴露两个新问题：
  1. 合并后对整城再次执行 `cube_project`，把符文环、横幅、地形的 **自定义 UV 覆盖掉了**；
  2. 王像金属度较高，在缺少反射探针的环境里仍然偏黑，甲片细节看不清。
- 因此没有把 v2 作为最终交付，继续第 2 轮修正。

## 第 2 轮：v3 → v4 → v5 → v6

| 版本 | 修改与复验 |
|---|---|
| **v3** | 删除合并后的二次 UV 重投影；符文环恢复 0–1 环形 UV 并提高自发光，环形圣所符文清晰可见。王像材质降低镜面反射、补充正面冷光。 |
| **v4** | 尝试按材质组烘焙王像图集；发现 `DIFFUSE COLOR` 烘焙会把金属甲的 diffuse 成分压黑，且多组烘焙在同一进程中不稳定。改为 **一次性合并王像 + 单一 2048 图集**。 |
| **v5** | 改用 **Emission override → bake EMIT** 烘焙 base color，正确保留金属甲亮度；修复材质槽索引在 `materials.clear()` 后归零的问题，王冠/冰/雪/面甲恢复各自材质；修复删除旧 UV 层后引用失效导致的 Blender 崩溃。 |
| **v6（final）** | 王像甲片 UV 纹理尺度放大到约 4 m  tiled 源；面甲改为上宽下窄的单块无特征暗冰；外城区新增 14 栋低体量房屋，填补城门—圣所之间的空地并保持中央轴线净空。最终渲染复验通过。 |

最终截图：`artifacts/final/screenshots/`
最终场景：`source/blender/yongdong_v6.blend`、`yongdong_v6_merged.blend`
最终运行时资产：`assets/models/yongdong_city.glb`、`king_wall_fusion.glb`、`king_character.glb`

## 融合关系的可检查证据

- `artifacts/geometry_verification.json`：王像与 47 个北墙/拱券/融合块对象存在 **4,016 个 BVH 接触面候选**；
  包括 `KingWall_GripPier_-1/1`、`KingWall_CentralMass`、`KingWall_LowerGrip_-1/1`、
  `KingWall_GripShoulder_-1/1`、`KingWall_ThighFusion_-1/1` 等。
- `artifacts/final/screenshots/06_king_contact.png`：肩/臂与石肋、墙墩的近景接触阴影。
- 引擎中开启 SSAO、方向光阴影与接触暗缝材质；不是把独立人物摆在建筑前面。

## UV / 贴图证据

- 全城 **1,945 个网格对象全部有 UV**，缺失数 0（见 `geometry_verification.json`）。
- 王像合并为单一 `King_Character` 网格，UV0 为 **0–1 非重叠图集布局**，2048×2048 base-color 烘焙。
- `artifacts/uv/king_uv_layout.png` 为实际 UV 线框导出。
- 材质贴图：冰砖、寒铁、鳞甲、雪、冰、铺路石、冻木、旗帜、铭文带、符文环；均含 basecolor / normal / roughness，金属材质另含 metallic。
