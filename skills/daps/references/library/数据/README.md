# Blender 角色建模全流程生产知识与数据包（P00–P15）说明文档

## 1. 文件架构与表间追溯规范

本数据包包含 6 个独立 UTF-8 文件，所有数据表每一行均严格具备唯一主键 id、阶段号 stage（P00–P15）、深度层级 level（general 通用 / pro 专业）以及证据追溯列 source_ids（多源以分号 ; 分隔，指向 sources.csv 的 id；sources.csv 自身的 source_ids 填自身 id）：

- README.md：字段定义、物理量单位规范、软件版本条件与明示缺口清单。

- sources.csv：多语种（中/日/英/韩）原始证据源表，ID 格式 P<00-15>-S-<序号>。

- resources.csv：外部数据集、官方样机与开源扩展授权表，ID 格式 P<00-15>-R-<序号>。

- knowledge.jsonl：操作卡与专业成败案例库（JSON Lines 格式），ID 格式 P<00-15>-K-<GEN|PRO>-<序号>。

- data.csv：单变量带显式单位的结构化定量数据表，ID 格式 P<00-15>-D-<GEN|PRO>-<序号>。

- tests.csv：可复现实验与阶段回归验收用例表，ID 格式 P<00-15>-T-<序号>。

## 2. 核心字段与物理量单位字典

- data.csv 列定义：id,stage,level,object_or_part,process,variable,value,unit,condition,locator,status,source_ids

  严禁在同一数值列混塞无单位异构量。标准 unit 枚举：cm, mm, m, ratio（无量纲比值）, heads（头身单位）, deg（度）, px（像素）, px_per_m（纹素密度 px/m）, MB（兆字节）, tris（三角形数）, quads（四边面数）, verts（顶点数）, bones（骨骼/变换节点数）, loops（拓扑环数）, count（组件/槽位/文件计数）, fps（帧每秒）, hours（实录工时）, pct（百分比）。

  status 状态枚举：measured（官方规范硬限制或公开测量值）、case_logged（一线项目/作者实录值）、derived（由实测数据严格算术推导）、empirical（行业验证经验目标值）、pending_local（本地私有待测空槽，脱机绝不臆造数值）。

- resources.csv 六维独立授权列：perm_view（查看）、perm_download（下载）、perm_edit（编辑改作）、perm_commercial（商业使用）、perm_redistribute（再分发）、perm_ai_train（AI 训练）。枚举值：allow、allow_with_credit、non_commercial、prohibited、conditional、unknown（原文未明示，默认按未获授权谨慎处理）。

## 3. 适用软件版本条件

- Blender 主力基线：Blender 4.5 LTS（4.5.18，支持至 2027-07）与 Blender 5.2 LTS（5.2.6，支持至 2028-07）。5.0+ 文件向 4.x 回退须经 4.5 LTS 转存；4.2+ EEVEE Next 使用 Dithered / Blended 渲染方法配合 Greater Than 节点替代旧版 Alpha Clip。

- 目标终端基线：VRChat SDK（Unity 2022.3 LTS）、Unity 6.5–6.6（URP 17.5）、Unreal Engine 5.4–5.9（Interchange / KawaiiPhysics）、VRM 1.0 官方规范（VRMC_vrm-1.0）。

## 4. 未完成私有待测项与公开证据边界缺口（Explicit Gaps）

- 本地私有待测条目（已在 data.csv 留空 value 并标为 pending_local）：

  P00-D-GEN-03：本地现有 SFW 与 NSFW 双套标准素体的顶点数、点序一致性与原始许可证文本。

  P04-D-GEN-03：本地现有 SFW 与 NSFW 双套标准素体的颈口、腕口、踝口精确边界环边数。

  P14-D-PRO-02：本地目标引擎自定义卡通着色器的顶点色 RGBA 通道语义映射表。

- 公开资料已知缺口声明：

  Arc System Works《ギルティギアシリーズのアニメ調キャラモデリングTIPS》在线文档仅公开提取了第 1–23 页详细文字，第 24–90 页斜侧脸与法线实操已采用 Byking 工作室公开技术文章及日本建模师闭眼法线转写实录交叉补齐。

  商业游戏（如《赛马娘》《GUILTY GEAR Xrd》）不分发源网格文件，其面数、骨骼数与控制贴图通道严格引自官方技术大会披露数据，绝不从渲染图猜测未公开的布线与权重。
