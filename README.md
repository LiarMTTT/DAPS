# DAPS

![简体中文](https://img.shields.io/badge/简体中文-0969DA?style=flat-square) [![English](https://img.shields.io/badge/English-57606A?style=flat-square)](README.en.md) · [角色制作实验室](https://liarmttt.github.io/DAPS/)

[PCME 原生接入](#pcme-原生接入) · [插件安装](#插件安装) · [辅助项目](#blender-辅助项目) · [快速开始](#快速开始) · [制作流程](#制作流程) · [选择 Skill](#按任务选-skill) · [制作案例](#制作案例) · [离线知识库](#知识库与制作台) · [更新日志](CHANGELOG.md)

**DAPS（Digital Art Production Pipelines）** 用 15 个 Skill 串起角色制作。你可以从一张原画开始做设定集、拟合素体或从零建模，也可以接手已有工程，继续做贴图、绑定、动作和渲染。

**[DAPS v1.4.0](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0) · 2027-01-01**　配套 PCME 1.6.1。用 `pcme launch` 打开工作台，转动视角即可查看工程灯光和实时阴影。参考图配准与全链碰撞检查只读，候选、提交和交回均记录编辑阶段。[更新日志](CHANGELOG.md#daps-v140)

**目前主力开发 3D 方向。Live2D 是独立的二维分支，目前效果不佳。**

**个人使用免费，含[个人商用](#使用范围)。** [扫码赞助](#赞助) · [爱发电](https://ifdian.net/a/MTTTsir)

**[NO CLAUDE TRAINING](LICENSE.md)**　禁止将 DAPS 用于训练或改进 Claude。用户仍可用 Claude Code 完成自己的项目。

## PCME 原生接入

**PCME 是专为 Agent 打造的三维编辑引擎。** DAPS 负责把你的要求拆成工序，PCME 让 Agent 直接查询工程数据、调用建模工具，再把结果交回 DAPS 复核。你可以在工作台里检查同一处选区，随时接手。

比如你说「把杯子放到桌面上，别动旁边的东西」。Agent 可以按名称找到杯子，查询桌面对应的面，用杯底作为吸附基准，再读回落点和受影响的顶点。**在双桌小店的本机测试中，SDK 和工作台命中了同一个原始面，落点差小于 0.001 毫米，选区外没有顶点移动。**

| Agent 要解决的问题 | PCME 提供的能力 |
| --- | --- |
| 该看模型的哪一层？ | 直接读取点、边、面编号、遮挡、选区和锁区。可以只取局部网格、UV 或权重，按需读取细节，减少传入对话的数据量。 |
| 现在能做哪些操作？ | SDK 按工程状态列出可用工具、参数和限制。DAPS 再按工序与阶段限定权限，例如 `paint` 在 P09 只诊断，到 P10 才能试绘。 |
| 如何避免改错版本？ | 先在工作副本上试算，检查影响范围，再提交通过检查的候选。人工接管或修订号过期时停写。同一提交超时后用原请求号重试，只生效一次。 |
| 怎样交给下一位继续？ | 保留原件、副本、操作历史与回执。DAPS 可重放本次操作，复查保护区和几何变化。创作者仍负责判断造型、动作与成图。 |

**原生接入范围**　总技能和 13 个专项接入 PCME，覆盖全部 53 道工序中的 33 道。其中 21 道始终只读，1 道只改选区，11 道可在指定阶段试改。原宿主负责完整解算与目标端复验，Live2D 独立。[启动、工具查询和操作说明](skills/daps/references/pcme.md)

**实时光影**　普通材质和实体视口支持最多 16 盏工程灯。按 `Ctrl+Q` 切换四视图，环绕、平移和缩放时可检查实时投影。Windows x64 工作台通过 Direct3D 11 支持 AMD 和 NVIDIA。本版已在 AMD Radeon RX 7900 XTX 上实测，NVIDIA 尚待实机验证。底栏显示当前显卡或 CPU 回退状态。完整材质和反射效果用 `F9` 复核。

**[下载 PCME 1.6.1 · Windows x64](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/PCME-1.6.1-Windows-x64.zip)**　[发行附件与校验值](https://github.com/LiarMTTT/DAPS/releases/tag/v1.4.0)

1. 将完整压缩包解压到可写目录。双击 `交付/PCME.exe` 打开工作台与空间沙盒，按 F3 搜索工具。保留同级的 `engine` 和 `扫描方案`。
2. 要让 Agent 连接工作台，按[接入指南](skills/daps/references/pcme.md)配置包内的 Python SDK，将 `DAPS_PCME_ROOT` 指向含 `pcme_sdk.py` 的 `PCME` 目录。SDK 也支持无窗口沙盒。
3. [DAPS 1.4.0 Skill 包](https://github.com/LiarMTTT/DAPS/releases/download/v1.4.0/DAPS-1.4.0.zip)提供工序适配器。已有 Blender 工作流可独立使用。角色生成参数库未随本次发行提供。

**DeepSeek Harness（DSH）**　从 DAPS 总技能目录运行 `python -I -B -X utf8 scripts/bus.py pcme --actor dsh status`。每次调用 PCME 都要带上 `--actor dsh`，省略时默认使用 `codex`。试改和提交必须使用同一客户端标识。

在源码根目录运行下面两条命令即可离线查看工序与权限。使用 Skill ZIP 时去掉路径开头的 `skills/`。

```sh
python -I -B -X utf8 skills/daps/scripts/bus.py pcme workflows --skill 角色建模
python -I -B -X utf8 skills/daps/scripts/bus.py plan model --stage P14 --available pcme
```

## 插件安装

安装会给所选客户端的用户级全局规则文件加入一段可读、可移除的 [DAPS 美术制作规则](skills/daps/scripts/art_rules.py)。**禁止偷懒、跳过原图对照或用脚本构造网格。制作美术资产只用 DAPS 和用户已安装且核实可靠的 Skill、插件、扩展。** 只读测量与检测可以使用脚本。素体拟合一次只选头部或身体，另一侧只读。异常直接回到最近可用版本。

进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。

先准备 Python 3.11+ 和相应客户端的命令行工具。克隆源码或解压[源码 ZIP](https://github.com/LiarMTTT/DAPS/archive/refs/heads/main.zip)，进入有 `scripts/` 和 `skills/` 的目录。Windows 可以用 `py -3` 代替 `python`。

```bash
git clone https://github.com/LiarMTTT/DAPS.git DAPS
cd DAPS
```

**只运行对应客户端的一条命令。** 前三种调用客户端原生插件命令，可在末尾添加 `--dry-run` 查看操作和规则路径。保留作为本地插件市场来源的源码目录。

| 客户端 | 安装命令 | 默认全局规则 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md) | `python -I -B scripts/install.py codex` | `~/.codex/AGENTS.md`，已有非空 `AGENTS.override.md` 时优先使用后者 |
| [Claude Code](https://code.claude.com/docs/en/memory) | `python -I -B scripts/install.py claude` | `~/.claude/CLAUDE.md` |
| [Google Antigravity（AGY）](https://antigravity.google/docs/rules/) | `python -I -B scripts/install.py agy` | `~/.gemini/AGENTS.md` |
| [DeepSeek Harness（DSH）](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/context/agent-instructions/README.md) | `python -I -B scripts/install-dsh.py "<项目根目录>"` | `~/.dsh/AGENTS.md` |

使用 Claude Code 前，请核对[数据使用政策](https://code.claude.com/docs/en/data-usage)。个人账号请在[隐私设置](https://claude.ai/settings/data-privacy-controls)中关闭用于改进模型的数据共享。使用组织账号时，请确认组织未授权将 DAPS 内容用于训练。安装器不会替你更改这些设置。

DSH 将所选版本的全部 Skill 安装在指定项目的 `.dsh/skills/`，遇到同名副本会停止。其他客户端安装为插件。安装后开新会话调用 DAPS，核对客户端读到的版本与规则。安装器只管理 DAPS 标记区块，重复写入规则不会叠加，标记损坏会停下。文件检查只说明规则已写入，客户端是否加载、模型是否执行需分别验证。

**已安装插件、只更新规则或手动复制时**，从新版源码目录执行下列命令。原生市场按钮和直接复制目录不会调用 DAPS 安装器。把示例里的 `agy` 换成实际客户端名，可选 `codex`、`claude`、`agy`、`dsh`，另支持 [Gemini CLI](https://geminicli.com/docs/reference/configuration/) 的 `gemini`。规则操作不会安装或卸载插件。

```bash
python -I -B skills/daps/scripts/art_rules.py install --client agy
python -I -B skills/daps/scripts/art_rules.py check --client agy
```

移除规则时把 `install` 换成 `remove`。升级前把旧版备份移出技能目录，避免载入同名副本。

<details>
<summary>手动安装 · 发行包或源码 ZIP</summary>

- [正式发行记录](https://github.com/LiarMTTT/DAPS/releases)：请核对版本和校验值。Skill 发行包的各专项和总入口目录在解压根目录，规则命令从该处运行时去掉 `skills/` 前缀。独立的 Blender 附加组件包不含 Skill。
- [随 main 更新的源码 ZIP](https://github.com/LiarMTTT/DAPS/archive/refs/heads/main.zip)：各 Skill 目录在解压后仓库的 `skills/` 下，含新的客户端适配文件。

把同一版本的全部 Skill 目录并排放入客户端的技能目录，不要只复制 `SKILL.md`。DSH 项目级路径是 `.dsh/skills/`；AGY 如不用插件，可按[官方 Skill 文档](https://antigravity.google/docs/skills/)放入 `.agents/skills/`。插件安装和手动安装任选一种，避免同名副本。中文 `SKILL.md` 与英文 `SKILL.en.md` 共用脚本。

</details>

AGY 原生插件还随附[常驻规则](rules/daps-art.md)，用于启用插件时提醒制作限制。它与用户级明文规则分别管理。只移除用户级规则时，启用中的插件仍可能提供相同指引。详见 [AGY 插件规则](https://antigravity.google/docs/build-plugins/)。

### Blender 辅助项目

以下四个项目均为可选项，需单独获取。使用 Blender 时，**推荐安装与你的制作任务相符的工具**。

| 项目 | 适合的任务 |
| --- | --- |
| [BlendRelay MCP](https://github.com/shefq/blendrelay-mcp) | 把 Blender 视口、当前选区和手绘批注交给 AI，指出要修改的部位。 |
| [Blender Research MCP](https://github.com/Haiyang-Bian/blender-research-mcp) | 核对选区与遮挡，试展开 UV，必要时回退操作。 |
| [Mesh Workbench](https://github.com/shakystar/mesh-workbench) | 在网格副本上查看深度、法线和截面，尝试局部修形。 |
| [OmniFaceRig](https://github.com/facebookresearch/omnifacerig) | 研究面部结构、口腔分层和表情形态键。[项目资料](https://omnifacerig.github.io/)仅供非商业研究。 |

[查看四个项目的搭配方式与使用边界](skills/daps/references/blender.md)

## 快速开始

把想做的事告诉 AI。有图就附图，有工程就用副本。在 Codex 中输入 `$daps`，在 Claude Code 插件中输入 `/daps:daps`，在 AGY 输入 `/daps`，在 DSH 说「使用 daps Skill」，再接下面任意一句。

| 现有材料 | 可以直接这样说 |
| --- | --- |
| 一个想法 | 我没学过建模，想做一个半身角色。先帮我定脸和发型，看看还要补哪几张图。 |
| 正面立绘 | 想把她做成 3D。先标出头身比、眼线和发际线。侧脸看不准的地方给我两种方案。 |
| 已绑模型 | 保留这张脸、表情和骨架，按新设定改身材。先给我看改前、改后的正面和侧面。 |
| 现有控件 | 切换 IK/FK 时手腕跳变。只读检查手腕和肘部的姿势，找出跳变原因。 |
| PCME 工程 | 用 PCME 查一下这束头发和眼睛之间的距离。先给我看选中了哪些面，别改模型。 |

示例角色、素体和原始工程不随包提供。画图需要你自己的绘图工具。三维制作按工序使用 PCME 或 Blender，依赖原绑定、物理解算或目标引擎的工作仍需相应环境。只查[知识库](#知识库与制作台)用浏览器就够了。

## 夏菲的 NPR + PBR 渲染对比

第一张是夏菲在 Blender 里的默认柔光渲染。后三张是用 [TA（技术美术）Skill](skills/daps-technical-art/SKILL.md) 把同一个模型转成 **NPR + PBR** 后的效果。

<a href="assets/showcase/shading.jpg"><picture>
  <source media="(max-width: 560px)" srcset="assets/showcase/shading-mobile.jpg">
  <img src="assets/showcase/shading.jpg" alt="夏菲同机位对比，原始默认柔光、TA02 轻度转换、TA03 标准转换和 TA04 渲染特调">
</picture></a>

脸和头发保留动画里的分块明暗（NPR），衣料和金属则按各自的材质反光（PBR）。[看面部近景和灯光对比](#技术美术)

## 制作流程

[![角色设定集生产流程图](assets/showcase/MTTT.sir-角色设定集生产流程图-2026-12-18.png)](assets/showcase/MTTT.sir-角色设定集生产流程图-2026-12-18.png)

[![3D 角色制作路线图](assets/showcase/MTTT.sir-3D角色制作路线图-2026-12-20.png)](assets/showcase/MTTT.sir-3D角色制作路线图-2026-12-20.png)

## 按任务选 Skill

[DAPS · 数字艺术生产管线](skills/daps/SKILL.md) 支持中英文调用，例如 `$daps Character Modeling` 或 `$daps 角色建模`。

### 3D

#### 角色设定与建模

[看发型正背面对比](#角色建模)　·　[看头部六视图和脸型拟合](#从立绘到头部模型)

- **[Character Reference Sheets · 角色设定集](skills/character-reference/SKILL.md)**　从一张原画生成[全套角色设定集](skills/character-reference/references/techniques.md#register)。已有整套设定集时，整理好直接使用。
- **[Character Modeling · 角色建模](skills/character-modeling/SKILL.md)**　角色特化的手工建模，制作头脸、身体、手足、[头发](skills/character-modeling/references/techniques.md#strand)、服装和配饰。
- **[Mesh Assessment · 网格体评估](skills/daps-mesh-assessment/SKILL.md)**　只读评估网格结构、面数、布线和[变形表现](skills/daps-mesh-assessment/references/techniques.md#salvage)。[比较重铺前后两版](skills/daps-mesh-assessment/references/review.md)，检查原问题、邻区、接口和关节。
- **[Base Mesh Fitting · 素体拟合](skills/daps-base-mesh-fitting/SKILL.md)**　每轮[只拟合头部或身体](skills/daps-base-mesh-fitting/SKILL.md#一次只拟合一个部位)，保护另一侧。检查颈口与表情。[用同一原头比较拟合方案](skills/daps-base-mesh-fitting/references/techniques.md#face)
- **[General Modeling · 通用建模](skills/daps-general-modeling/SKILL.md)**　[手工建模](skills/daps-general-modeling/references/techniques.md#block)的全局兜底，可独立制作各类物件，也可与其他 Skill 混合使用。

#### 网格与画面

[看网格高亮](#接手生成模型)　·　[看材质试光](#技术美术)

- **[Retopology · 拓扑优化](skills/daps-topology-optimization/SKILL.md)**　[在高模表面重铺全身底模](skills/daps-topology-optimization/references/rebuild.md)，减面并保留细节。核对[主环与转线](skills/daps-topology-optimization/references/techniques.md#flow)、细分和关节试弯，底模确认后再还原形态键。也可指定局部返修。
- **[Mesh Repair · 网格纠错](skills/daps-mesh-repair/SKILL.md)**　高亮退化面、交穿和断边，在副本试修并复扫。[区分设计开口与破洞](skills/daps-mesh-repair/references/techniques.md#scan)
- **[UV & Textures · UV 与纹理](skills/daps-uv-texture/SKILL.md)**　切缝、展开、补绘图集，追查错位、接缝和动作中的纹样变形。[分清几何拉伸与图案滑移](skills/daps-uv-texture/references/techniques.md#strain)
- **[Technical Art · 技术美术](skills/daps-technical-art/SKILL.md)**　试光、分区着色、烘焙和渲染特调，分别控制脸、眼、头发、衣料与配件。[对比试光效果](skills/daps-technical-art/references/techniques.md#same)

#### 绑定、动作与物理

- **[Rigging & Skinning · 骨骼与蒙皮](skills/daps-rigging/SKILL.md)**　设骨位、轴向、IK 和权重，检查衣袖粘连、肩部塌陷和手腕扭曲。[按关节看形变](skills/daps-rigging/references/joint-review.md) · [查跨层权重](skills/daps-rigging/references/techniques.md#layer)
- **[Character Controls · 角色控件](skills/daps-character-controls/SKILL.md)**　从[交互路线图](skills/daps-character-controls/references/routes.html)按内容选方案，制作手柄和联动总控，检查 IK/FK、换手、表情、长链与复位。[控件试动](skills/daps-character-controls/references/techniques.md#response)
- **[3D Animation · 三维动作](skills/daps-animation/SKILL.md)**　编排迈步、转身和腕指动作，按[左右脚支撑时段与手势](skills/daps-animation/references/verification.md#travel)复查接地、滑步和指节转动。[按臂长迁移手腕目标](skills/daps-animation/references/techniques.md#reach)
- **[Physics Tuning · 物理调试](skills/daps-physics-tuning/SKILL.md)**　保持全套动骨运行，核对[实时回写、碰撞与回稳](skills/daps-physics-tuning/references/verification.md#runtime)。内置[自然重力参考](skills/daps-physics-tuning/references/natural-gravity.json)，按宿主上轴和单位换算，保留原配置。

### Live2D

[看 Live2D 表情](#live2d-表情)

- **[Live2D · 二维角色制作](skills/daps-live2d/SKILL.md)**　独立处理二维分层、遮罩、网格关键形、参数联动与运行包复播。[眨眼时检查中间关键形](skills/daps-live2d/references/techniques.md#rig)

## 制作案例

### 技术美术

标准版给夏菲加了布料织纹和皮肤细节，但嘴唇看起来像涂了口红。特调版保留衣服和配件的材质，减轻嘴周的红色和皮肤纹理。对比时，灯光和机位都没动。

![夏菲正面近景。左侧为 TA03，右侧在相同灯光下保留嘴线、减轻鼻梁高光和嘴周红晕](assets/showcase/skin.jpg)

再切换正面主光、侧光和逆光，检查眼睛在阴影里是否清楚，发丝与耳机的高光能否分开。

![TA04 同一正面机位下的正面主光、侧光与逆光](assets/showcase/lighting.jpg)

[TA Skill](skills/daps-technical-art/SKILL.md) 里的 **TA01** 用于试光和检查缺图、错色、透明层。首图里的 **TA02** 适合轻度调整，**TA03** 适合需要看清织纹和金属细节的近景，**TA04** 可以单独调肤质、眼神和灯光。这里展示的是 Blender 静帧。

### 角色建模

桐敷沙子的发型是[角色建模 Skill](skills/character-modeling/SKILL.md) 在 Blender 中**完全从 0 开始模拟人工建模**做出来的。左侧是设定原图，右侧是正面和背面的实机测试效果。

[![桐敷沙子发型正面，左为设定原图，右为 Blender 单独显示的发型模型](assets/showcase/character-hair-front.png)](assets/showcase/character-hair-front.png)

[![桐敷沙子发型背面，左为设定原图，右为 Blender 实机效果](assets/showcase/character-hair-back.png)](assets/showcase/character-hair-back.png)

### 从立绘到头部模型

桐敷沙子的刘海在正面挡住了鬓角。做 3D 时，需要知道鬓角和眼尾相隔多远，发束从头顶哪里长出来。左边的六视图用来对位置，右边把头发拆开，方便分束建模。

![桐敷沙子头部六视图和发型内外层拆解](assets/showcase/reference.jpg)

这张脸是从现成的 Willa 头模自动化拟合出来的。左边是目标原画，中间是原头，右边是用多个视角共同约束脸型后的结果。

![原画、Willa 原型、联合拟合结果三栏同屏对照](assets/showcase/face.png)

这一例比较了四种拟合方法。沿正面下颌轮廓取十个高度测量，下颌轮廓的均方根误差从 **3.29 像素降至 1.13 像素**。模型沿用了原 UV、骨轴和权重。斜侧眼部仍有偏差，这个数字只说明下颌的贴合程度。

### 接手生成模型

用网格纠错 Skill 检查 Tripo 和混元生成的两份模型。左边的黄圈标出问题位置，隔离相邻面后，黄线标出网格相交的地方。腰饰陷进了衣服需要修，原本就要搭接的包边则可以保留。

![Tripo 与混元的腰饰和包边，分别展示贴图定位与隔离后的网格交线](assets/showcase/mesh.png)

这条路线先评估可复用的部分，再在副本里修网、复查 UV。可编辑源网格优先保留四边面，非必要不用三角面。目标引擎需要三角化时，在导出副本上做并复测动作。

### Live2D 表情

**单眨、笑闭、合齿笑和张口笑分开做。** 先把眉眼和口腔拆成能独立检查的部件，再沿参数从一个表情走到另一个表情，检查半睁时的睫毛、嘴角、牙齿和舌面。

![Live2D 正面局部试作的六组表情，包括单眨、笑闭与张口](assets/showcase/expression.png)

<details>
<summary>放大看合齿笑与张口露齿</summary>

![两种笑容的口腔、正脸和眉眼对照](assets/showcase/smile.png)

正面五官试作使用 55 件素材和 16 个参数。口腔往返检查取了 101 档开度，比较张开和闭合路径上相同开度的画面。这里展示局部联动和运行回放，完整头肩、面捕及目标软件的交付效果仍需单独验证。

[分层与遮挡](skills/daps-live2d/references/techniques.md#layers) · [参数轨迹](skills/daps-live2d/references/techniques.md#motion) · [运行包回放](skills/daps-live2d/references/techniques.md#runtime)

</details>

## 知识库与制作台

[角色建模知识库](skills/daps/references/library/README.md)覆盖从立项到交付的 16 个阶段。可以按[问题](skills/daps/references/library/00-使用与检索/Q-按问题排查.md)查，也可以沿[单图示例](skills/daps/references/library/07-跨阶段专题/A5-单图示例与跨阶段返修.md)看一次返修会牵连哪些工序。下载后双击 `skills/daps/references/library/打开知识库.html` 就能离线阅读。

![离线知识库首页，按阶段、关键词和专项检索操作卡、参数、测试方案与出处](assets/showcase/library.png)

想试试 **DAPS 怎么选专项**，在仓库根目录用 Python 3.11 或更高版本运行下面两条只读命令。无需启动 Blender。

~~~sh
python -I -B -X utf8 skills/daps/scripts/bus.py kb "领口花纹在抬手时被拉长"
python -I -B -X utf8 skills/daps/scripts/bus.py plan dynamic-uv --stage P09
~~~

第一条会找到 [UV 与纹理的动态检查](skills/daps-uv-texture/references/techniques.md#strain)。第二条列出操作步骤、检查依据和本地工具。遇到别的问题，把引号里的话换掉，再看返回的 `primary.plan`。

<details>
<summary>看另外三条实际查询和离线项目制作台</summary>

| 你说的话 | 总技能找到的做法 |
| --- | --- |
| 只有一张立绘，没有模型 | 角色建模 · [先确定相机与比例](skills/character-modeling/references/techniques.md#camera) |
| 耳前鬓角没改，耳后反而动了 | 角色建模 · [核对真正被修改的发束](skills/character-modeling/references/techniques.md#hair) |
| 转身急停后鬓角甩进脸里 | 物理调试 · [全开重放并比较逐链轨迹](skills/daps-physics-tuning/references/techniques.md#isolate) |

[离线制作台](skills/daps/references/project.md#使用离线制作台)分别记录制作、专项复核和创作者确认。比如左肘的权重改过，下一次打开工程就知道还要回看袖口屈肘。下图由仓库内的[示例计划](skills/daps/assets/project-plan.example.json)导出。

![DAPS 示例制作台，分开显示左眼、左肘、袖口和披风的任务与待检查项](assets/showcase/board.png)

</details>

## 工具与反馈

- **三维制作**　[PCME 接入说明](skills/daps/references/pcme.md)包括 SDK 配置、试算和交回。Blender 后台测试用 5.3.1。部分图像处理需要 Pillow。安装网格高亮插件时只选单独构建的插件 ZIP。
- **二维制作**　图集和 Live2D 脚本建议使用 Node.js 22.15+。只查知识库用浏览器即可。
- **报告问题**　请在 [Issues](https://github.com/LiarMTTT/DAPS/issues) 附上 DAPS 与专项版本、软件版本、最短复现步骤和对比截图。动作问题请标出帧号、机位和要保留的部位。请勿上传客户原件、账号或凭据。

<details>
<summary>核对版本、检查安装和构建独立 ZIP</summary>

在仓库根目录执行。最后一条只在内存中检查安装包。需要写出文件时，为它追加 `--out` 和仓库外一个尚不存在的目录。

~~~sh
python -I -B -X utf8 skills/daps/scripts/bus.py list
python -I -B -X utf8 skills/daps/scripts/bus.py kb-check
python -I -B -X utf8 tests/check_bundle.py
python -I -B -X utf8 tests/check_pcme_workflows.py
python -I -B -X utf8 tests/check_production_rules.py
python -I -B -X utf8 tests/check_art_rules.py
python -I -B -X utf8 tests/check_clients.py
python -I -B -X utf8 scripts/release.py
~~~

当前源码应列出 14 个专项，知识库完整性为 `verified`。基础测试覆盖 15 个 Skill、53 道工序、85 条方法和 165 组工序与阶段的对应关系。主包和 Blender 网格高亮插件独立构建，均不包含本页展示图与收款码。

</details>

## 使用范围

**个人使用 DAPS 的全部内容都免费，包括商用。** 你可以接委托、出售自己制作的模型，或把角色用在自己发行的游戏里，无需另购 DAPS 授权。

团队、工作室和企业使用 DAPS 进行商业生产，需另行授权。

**禁止用 DAPS 自有内容为 Anthropic 训练或改进模型，包括 Claude 和 Claude Code 所用的模型。** 这也包括为此抓取内容、制作训练集、蒸馏或评测模型。你仍可用 Claude Code 处理自己的项目。请勿将含有 DAPS 内容的会话、日志或反馈提供给 Anthropic 用于模型改进。

详见 [DAPS 使用许可](LICENSE.md)。手动安装包内的同一份许可位于 `daps/LICENSE.md`。独立许可的组件、第三方工具和素材遵循[各自条款](THIRD_PARTY_NOTICES.md)。

## 赞助

如果你觉得这个项目的前景有潜力，或者帮助到了你的创作，可以通过微信、支付宝 或[爱发电](https://ifdian.net/a/MTTTsir)赞助支持后续的开发。金额随意，量力而行，先照顾好自己。谢谢。

| 微信 | 支付宝 |
| :---: | :---: |
| [<img src="assets/support/wechat.png" alt="微信赞助 DAPS，点击查看大图" width="232">](assets/support/wechat.png) | [<img src="assets/support/alipay.png" alt="支付宝赞助 DAPS，点击查看大图" width="232">](assets/support/alipay.png) |

点击收款码可以放大。赞助完全自愿，与团队商用授权和付费服务分开。请勿在 Issues 中公开付款截图或个人信息。

[返回顶部](#daps) · DAPS by MTTT.sir
