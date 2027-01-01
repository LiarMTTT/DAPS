# 版本记录

**简体中文** · [English](CHANGELOG.en.md)

## DAPS v1.4.0

**2027-01-01 · [DAPS 1.4.0](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/DAPS-1.4.0.zip) · [PCME 1.6.1 · Windows x64 与 SDK](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/PCME-1.6.1-Windows-x64.zip)**　[发行附件与校验值](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0)

升级时先保存工程并退出旧工作台。将两个压缩包分别解压到新目录，更新 `DAPS_PCME_ROOT`，让 Agent 使用新 SDK。用 [`pcme status`](skills/daps/references/pcme.md) 核对运行中的 `version` 和本机 `sdk_version` 均为 `1.6.1`。

- 总技能和 13 个专项接入 PCME，覆盖 33 道工序。新增设定集、物理及相关复核。21 道只读，1 道只改选区，11 道可在指定阶段试改。
- 总线可直接启动工作台、核对在线工程，查询原生工具、建模状态、视口和扫描，试算精确变换、物件、网格和形态编辑。
- PCME 在普通 GPU 视口和四视图中实时计算工程光照与阴影，支持最多 16 盏平行光、点光、聚光或圆盘面光。底栏可查看显卡、帧率及投影状态。AMD 与 NVIDIA 共用 Direct3D 11 路径，已实测 AMD Radeon RX 7900 XTX，尚未在 NVIDIA 显卡上验证。
- 编辑阶段从计划、候选、提交传递到回执和工单。阻止省略阶段的新编辑与跨阶段提交。旧回执保留阶段未核实标记。
- 未知实尺时继续核对 UV、权重、材质和原始点位。设定集增加轮廓点配准，物理增加原配置全链碰撞统计。控件、动作与 UV 复查补充只读证据。

## DAPS v1.3.1

**修复 DeepSeek Harness 接入 PCME 时拒绝 `--actor dsh` 的问题。** DAPS、SDK、Windows 宿主和回执复核现在都能识别 `dsh`。DSH 可以提交自己的候选并重放回执。相同请求重试只生成一份回执，其他客户端标识不能代交。

请同时更新以下两份安装包，关闭旧工作台后，将 `DAPS_PCME_ROOT` 指向新版的 `PCME` 目录。

[DAPS 1.3.1](https://github.com/LiarMTTT/DAPS/releases/download/v1.3.1/DAPS-1.3.1.zip) · [PCME 1.5.1 · Windows x64 + SDK](https://github.com/LiarMTTT/DAPS/releases/download/v1.3.1/PCME-1.5.1-Windows-x64.zip)

**DeepSeek Harness（DSH）**　从 DAPS 总技能目录运行 `python -I -B -X utf8 scripts/bus.py pcme --actor dsh status`。每次调用 PCME 都要带上 `--actor dsh`，省略时默认使用 `codex`。试改和提交必须使用同一客户端标识。

## DAPS v1.3.0

**PCME 1.5.0 和空间沙盒随本版公开发布。** [下载 Windows x64 工作台和 SDK](https://github.com/LiarMTTT/DAPS/releases/download/v1.3.0/PCME-1.5.0-Windows-x64.zip) · [原生接入指南](skills/daps/references/pcme.md)

- DAPS 保留 15 个 Skill、53 道工序和 85 条实作方法。总技能和 11 个专项支持原生接入。27 道工序中，15 道只读、1 道只改选区、11 道可在指定阶段试改。
- 空间沙盒让 Agent 读取遮挡层、原面编号、测量结果和受保护的选区。工作台和 SDK 可以核对同一个落点。PCME 新增的 9 组通用工具提供 71 项操作，可在 SDK 中按工程状态查询。
- UV 展开与绘制、分层雕刻、骨架与动画、材质与渲染都可以按阶段查询和试算。工作副本保留操作历史与回执。DAPS 交回时重放并复查，人工接管或工程版本变化时停写。
- 工作台可独立运行。使用 DAPS 原生适配器需配置 Python SDK。原有 Blender 流程可独立使用。角色生成参数库未随包分发。

## DAPS v1.2.0

**按制作阶段接入 PCME。** 本次内部版本的变更合入 v1.3.0 发布。15 个 Skill、53 道工序和 85 条实作方法保持原有分工。接入本机 PCME 0.4.0 后，先按工序核对权限和证据。

- [原生总线](skills/daps/references/pcme.md)新增 `pcme workflows`。默认只给统计，可按专项、工序或阶段查询。直接调用专项和混用专项都要核对各自的阶段。
- 11 道单版检查、3 道双版对照、1 道选区和 5 道可提交副本的工序。已保存版本按稳定点号量测。回执独立重放后仍须复验对应专项和画面。其余 33 道沿用原有工具和证据。
- 角色建模升至 1.1.0，通用建模和拓扑优化升至 0.5.0，素体拟合与骨骼蒙皮升至 0.4.0，网格体评估、网格纠错和 UV 与纹理升至 0.3.0。其余 6 个专项不变。
- PCME 本体和角色参数库独立维护，均不随 Skill 打包。使用原绑定、动作、解算或目标引擎的工序保留原验证要求。

## DAPS v1.1.0

**新增角色控件，升级拓扑、网格评估、蒙皮、动作和物理。** 相比 v1.0.2，Skill 从 14 个增至 15 个，工序从 50 道增至 53 道，实作方法从 82 条增至 85 条。

| 专项 | 版本变化 | 现在可以怎么用 |
| --- | --- | --- |
| [角色控件](skills/daps-character-controls/SKILL.md) | 新增 0.2.0 | 按表演、游戏、直播等用途选方案，在副本搭建手脚、表情和道具控件。切换 IK/FK 或换手时检查姿势跳变，试动后核对复位。 |
| [拓扑优化](skills/daps-topology-optimization/references/rebuild.md) | 0.2.0 → 0.4.0 | 分开处理全身重铺与局部返修。全身重铺先在高模上做底模，核对焊接、主环、细分和关键关节试弯。确认底模后再还原形态键与驱动。 |
| [网格体评估](skills/daps-mesh-assessment/references/review.md) | 0.1.1 → 0.2.0 | 在同一范围对照新旧网格，分别列出原问题、邻区、接口和关节折角的变化，结合批注复查漏报与误报。 |
| [骨骼与蒙皮](skills/daps-rigging/references/rebind.md) | 0.2.0 → 0.3.0 | 分开研习原绑定与独立重绑。对照同姿位移和关节两侧的等权线，逐个判断腿根、膝、肘和肩部表现。位移差衡量复现程度，效果仍需看图。 |
| [三维动作](skills/daps-animation/references/verification.md#travel) | 0.2.0 → 0.3.0 | 分左右脚检查支撑时段、滑步和离地，按相对转角检查腕指动作与肘膝弯向。移动收势和循环回零分开验。 |
| [物理调试](skills/daps-physics-tuning/references/verification.md#runtime) | 0.2.0 → 0.3.0 | 随包提供[自然重力参考](skills/daps-physics-tuning/references/natural-gravity.json)。逐骨核对解算、回写和重复驱动，用转身与急停观察惯性和回稳。 |

[角色控件路线图](skills/daps-character-controls/references/routes.html)解压后可离线打开。用 `plan controls-route` 只读选型，`plan controls` 规划制作，`plan controls-check` 检查现有控件。路线图覆盖 12 个内容方向、14 类控件、15 项工具与接口。外部软件、设备与导出结果需在对应环境验证。

**升级提示**　动画和物理任务全程保持动骨全开，保护完整原配置。缺运行条件时保留原件并说明阻塞。未经本次任务明确授权，严禁顶点动画。已安装用户请按[安装说明](README.md#插件安装)更新整套 Skill 和客户端规则。Blender 网格高亮插件仍为 0.1.0，无需重装。

## DAPS v1.0.2

- 素体拟合每轮只选头部或身体。未选时只登记测量。头部拟合保护身体和颈口，身体拟合保护头脸与表情。接颈、焊接另开工序。
- 新拟合回执要求提供实际工具、版本、原件与候选、保护区测量及重开结果。旧回执可追溯，不能补签。异常直接回退。
- DAPS 安装器在所选客户端的全局规则中明文禁止脚本造网格，只用 DAPS 和用户已安装的可靠 Skill、插件、扩展。手动安装可单独补写、检查或移除规则。

## DAPS v1.0.1

- 增加 Codex 和 Claude Code 原生插件安装，沿用同一个 DAPS 入口和全部 14 个 Skill。
- 增加 Google Antigravity（AGY）原生插件清单，以及 DeepSeek Harness（DSH）项目级安装器。DSH 遇到同名项目副本时停止，不覆盖。
- 中英文安装说明区分可校验的发行 ZIP 和源码 ZIP。建模、知识库、专项 Skill 与 Blender 网格高亮插件不变。

## DAPS v1.0.0

这是 DAPS 独立仓库的首个完整版本。总版本从 0.9.0 进位至 1.0.0。各 Skill 和 Blender 插件独立编号。

- README、14 个 Skill 和 82 条实作方法提供中英文版。`kb` 可识别常用英文问题，`kb` 和 `plan` 可以用 `--lang en` 查看英文方法。原始研究资料保留中文。
- 可用中英文名称调用 Skill。角色建模和通用建模都能独立制作，也可混用。Live2D 单列为二维分支。
- 内置离线知识库和按问题查询的入口。16 个阶段涵盖立项、造型、衣发、拓扑、纹理、材质、绑定、表情、动作、优化、导出与交付复查。
- 50 道工序对应 82 条做法。77 条关联角色研究资料，5 条来自独立的 Live2D 流程。可以按记录编号反查实际使用方法。
- 增加 Blender 发束共享范围和左右表情键重组的只读检查。精确选区工具从同级通用建模专项读取网格模块。
- 知识库的 3 项工程参数保留待测状态。对资源、阈值和使用条件需依据实际项目复核。工具检查结果不代替创作者和目标端验收。

| Skill | 版本 | 重点 |
| --- | --- | --- |
| [DAPS · 数字艺术生产管线](skills/daps/references/techniques.md) | 1.0.0 | 按症状分派任务，按变更范围选复测，查询可见专项版本与实作方法。 |
| [Character Modeling · 角色建模](skills/character-modeling/references/techniques.md) | 1.0.0 | 直接制作头脸、身体、手足、发束与服装，复查形态键和变形。 |
| [Character Reference Sheets · 角色设定集](skills/character-reference/references/techniques.md) | 0.2.0 | 从原画生成全套设定集，已有整套时直接整理复用。 |
| [General Modeling · 通用建模](skills/daps-general-modeling/references/techniques.md) | 0.4.0 | 通用建模可独立使用，也可给其他专项兜底。 |
| [Base Mesh Fitting · 素体拟合](skills/daps-base-mesh-fitting/references/techniques.md) | 0.3.0 | 先判同构和复用条件，再分开处理骨段、软组织、头颈接口与身份偏差。 |
| [Technical Art · 技术美术](skills/daps-technical-art/references/techniques.md) | 0.2.0 | 分开排查脸部碎影、内描边、透明叠层和色差，保持单项对照。 |
| [Retopology · 拓扑优化](skills/daps-topology-optimization/references/techniques.md) | 0.2.0 | 区分源网、求值和导出三角面，按局部走线、键位移和同姿截面复测。 |
| [Mesh Repair · 网格纠错](skills/daps-mesh-repair/references/techniques.md) | 0.2.0 | 辨别设计开口、孤立边与实际坏面，限制误焊范围。 |
| [UV & Textures · UV 与纹理](skills/daps-uv-texture/references/techniques.md) | 0.2.0 | 分层查缝、比较切法与留白，区分几何伸缩、纹样滑移及导出缺面。 |
| [Rigging & Skinning · 骨骼与蒙皮](skills/daps-rigging/references/techniques.md) | 0.2.0 | 区分关节轴心、串层权重与体积损失，核对导出骨和影响数。 |
| [3D Animation · 三维动作](skills/daps-animation/references/techniques.md) | 0.2.0 | 用接触事件对齐姿势、重定向与回放，比较时间和落点。 |
| [Physics Tuning · 物理调试](skills/daps-physics-tuning/references/techniques.md) | 0.2.0 | 调试动骨、布料、刚体关节和碰撞，保留独立主动作。 |
| [Mesh Assessment · 网格体评估](skills/daps-mesh-assessment/references/techniques.md) | 0.1.1 | 评估自建和接手网格的结构、布线、密度、形变与修复成本。 |
| [Live2D · 二维角色制作](skills/daps-live2d/references/techniques.md) | 0.1.1 | 独立整理拆件、关键形、参数轨迹与回放，保留原二维流程。 |

可选 Blender 网格高亮插件沿用 0.1.0。
