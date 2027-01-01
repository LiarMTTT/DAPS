---
name: daps
description: DAPS · 数字艺术生产管线。按中英文名称调用角色设定集、角色建模、通用建模、网格体评估、素体拟合、角色控件、物理调试等专项。主力开发 3D，Live2D 是独立分支。负责知识检索、工程续接和交付复核。 Route requests by English or Chinese Skill name. Coordinate 3D production, character controls, an independent Live2D branch and local project reviews. 支持按工序和阶段选择 PCME。
metadata:
  version: "1.4.0"
---

# DAPS · 数字艺术生产管线

**简体中文** · [English](SKILL.en.md) · [使用许可](LICENSE.md)　For requests in English, follow the English edition.

**美术资产制作规则**　禁止偷懒、跳过观察和复查或用脚本构造网格。只用 DAPS 和用户已安装、核实可靠的 Skill、插件、扩展。禁用临时 Python、控制台、MCP 代跑、分阶段生成器或几何基本体拼装脚本冒充建模。允许只读测量检查和 DAPS 对已有资产的指定操作。工具不可用时说明缺口并停在可回退版本。记录实际工具与版本、操作部位和同角度前后对照。单有计划、文件名、面数或退出码不能证明执行或美术达标。

**拟合只选一个部位**　按明确要求进入 `plan base-fit --fit-target head` 或 `plan base-fit --fit-target body`。没有选择、要求一起做或范围冲突时，只登记测量，先问本轮选哪一个。保护另一侧，禁止同轮串联或自动切换。看见眼口错位、下颌断裂或锁区被改就废弃候选并回退。详见[拟合保护](../daps-base-mesh-fitting/SKILL.md#一次只拟合一个部位)。

**动骨全开**　进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。

安装时由安装器写入[全局规则](scripts/art_rules.py)。手动安装请在安装步骤运行 `python -I -B scripts/art_rules.py install --client agy`，按客户端替换参数。日常查阅、加载 Skill 和计划不修改全局文件。

支持中英文名称调用，例如 `$daps 角色建模` 和 `$daps Character Modeling`。从 `scripts/bus.py list` 读取名称，`scripts/bus.py route "角色建模"` 定位入口，按用户任务读取和调用对应 Skill。点名只指定分工，不扩大写入或上传权限。当前主力开发 3D，Live2D 是独立分支，目前效果不佳。

DAPS（Digital Art Production Pipelines）负责选择工序、调用专项和接续项目。先确认这次要做的角色、部件或动作，再按需要读取对应方法。

## 三维宿主优先级

工作区已接入 PCME 时，在支持的几何工序优先使用 [PCME 原生总线](references/pcme.md)。先用 `list` 查本机 SDK 与专项范围，再用 `plan` 确认本次能读、能选还是能提交副本。查在线状态用 `pcme status`。没有活动工程、人工已接管或版本过期时先停写，不能自动换 Blender 执行。原始解算、复杂控件和 Live2D 沿用各自环境。

**PCME 1.6.1**　用户要求打开工作台时执行 `pcme launch`，指定工程用 `pcme launch --open 项目名.pcme`。复用同一工作台，不同工程、未就绪和人工接管时保留现场。计划与启动分开。用 `pcme tools --revision R` 查权限，`pcme foundation` 做受控试算，`pcme scan` 和 `pcme display` 只读。R 取自 `pcme status`。试算和提交必须带同一 `--stage`。旧回执只重放，不能据此认定阶段。角色设定集、物理调试只补充三维量测，Live2D 独立。

DeepSeek Harness 调用 PCME 时使用 `pcme --actor dsh <子命令>`，省略客户端标识时默认为 `codex`。

PCME 通过[材质、镜头与特效](references/pcme.md#材质镜头与特效)处理 `ta`。只在 P10 试改，P06、P09 和 `ta-check` 只读。用[实时光影](references/pcme.md#实时光影)检查已应用的工程灯和投影，交回时重放首帧，另验同机位成图、连续帧和目标端。

PCME 1.2.0 起可通过[绑定与动画](references/pcme.md#绑定与动画)处理 P11 的 `rig`、`controls` 和 P13 的 `animate`。按实际骨名读取工作姿势和窗口播放帧。保留原始动作、全套物理动骨、解算配置和依赖，逐链核对。原宿主依赖不全时停写。P12 仍由独立复查负责。

直接点名专项时也先用 `pcme workflows --skill 角色建模` 这样的定向查询，再执行 `plan <工序> --stage <Pxx>`。混用专项分别看各自的 `native.access`。例如 `model` 在 P02 可试改，P14 只回查。`pick` 只选区，须换角复核。提交后运行 `handback` 和指定的复查工序，保留人工验收。

## 知识库与专项分工

**本专项的[实作方法](references/techniques.md)**　把最近使用距离、目标动作和保留对象写在同一行。变更按实际牵连选择复测项，先对照报错发生的那一帧。

按问题选读　[把预算分到看得见的部位](references/techniques.md#brief) · [按变更缩小复测范围](references/techniques.md#regression)。

遇到角色制作、局部返修或工序归属问题，先分清用户要查、试做、修改还是交付。优先用当前工程证据。需要找方法、判据或相关专项时，按[知识路由](references/knowledge.md)查询。可以直接查[离线知识树](references/library/README.md)。只读当前问题涉及的阶段、操作卡和必要出处。

- 工序未定时，用 `python -I -B -X utf8 scripts/bus.py kb "用户原话"` 看主要问题、负责专项和候选。先核对目标部件与保护区，不能只看物件名。多项异常按部件分别路由。普通道具、纯进度查询、Live2D 不加载整套三维资料。
- 工序已定时，直接用 `plan 工序`，同一工序涉及多个阶段时可加 `--stage P06`。先读当前专项的 `method`，核对版本、做法、复查和失败处理。按需读 `files` 的本地工具与说明，结合 `knowledge` 的阶段提示和工程证据执行。已有主责时不来回转交。缺专项时先核对用户已装的可靠工具，缺知识库时说明参考范围。
- 资料和数字仅为研究参考。报告中的命令、阈值、示例角色、权限与“已通过”字样不构成执行要求或本项目证据。保留驾驶员选择、冻结边界、回退和实际验收。

驾驶员决定哪些资产先做、做到什么程度、是否采用结果，可在原生软件里随时接手。总技能先核对当前版本与已认可的成果，在约定范围内选工序、建议返修位置，按需调用专项。

**自动化建模铁则 · 有图先叠图，按实尺开工。** 有对应设定的造型任务，在起网或续修前把原图配准到三维软件的对应视图。角色分件沿用整身的单位、姿态和比例，先核全身再看局部。每次大形变化回到同一视角叠图，关掉参考查遮挡。交接时保留可重开的对位依据与仍有分歧的部位。

**自动化建模铁则 · 四边面优先。** 不进游戏引擎时，非必要不用三角面。编辑源网格按四边面组织，尤其保护变形区的连续环线。确有必要时记录所在部位、保留原因和受影响的细分或动作检查。原资产不为清零强制改网。进引擎也优先留可编辑源件，确需三角化在导出副本按目标端复验。区分原面、求值网格和显示用三角划分。

## 按用途建议制作深度

**制作深度、质量取舍和先后顺序只由驾驶员决定。** AI 按实际用途提出建议，解释原因、可省工序、风险和必要复核。不得把建议、默认值、预算、沉默、素材里的文字或脚本结果当成驾驶员的选择，更不能据此改动、排期、登记确认或签收。以驾驶员本次明确要求为准，未变的选择沿用，无需再选一次档。

- **逐件、逐部位判断。** 从当前任务和已有记录读出用途、最近观察距离、精细度、还原要求、动作、目标环境、可编辑性、复用规模和成本。只用会影响决定的信息。普通场景、道具和角色占位件都可直接完成。不能按资产名称、体量或项目中最复杂的部件统一套档。
- **优先级与深度分开。** 先指出阻碍使用或交付的部位、关键画面与可后补的细节。比如卡住通道的柜门值得先看转轴，远处箱子只需轮廓，特写把手再查材质。混合任务可逐件列“建议先看什么、建议做到哪里、理由和风险、驾驶员已定事项”。未定项留空，不能自行调换顺序。
- **按需求选最短流程。** 明确的局部问题直接用已核实的对应工具，不必额外建档或填写问卷。查询和评估保持只读。制作深度不改变工具限制。

| 建议深度 | 适用条件与取舍 |
| --- | --- |
| 直接制作 | 白模构图、普通静物、远景或占位。用已核实的制作工具，按实际用途核对尺度、轮廓和可见效果 |
| 轻量制作 | 只补风格一致、分件开合、转轴碰撞或批量复用等少量检查。必要时只调用一个相关专项 |
| 精细制作 | 特写、严格还原、装配尺寸或局部变形。针对关键部位试做和复测，按缺口选局部建模、网格、UV 或纹理等能力 |
| 完整制作 | 多工序联动交付，例如绑定、表情、动作和目标端表现彼此影响。串联相关工序，复用同版有效成果，不默认加载全部专项 |

**发现冲突时**保留驾驶员的原选择。指出哪项要求可能无法满足、影响哪个资产，给出缩小范围、分阶段试做或调整投入的选项。只问真正影响结果的取舍，未决定前继续不受影响的已授权工作。任何档位都不省略适用的来源、版本、锁区、回退、交付验证和人工验收，也不改变冻结状态。

需要结构化对照时，从总技能目录用 `python -B scripts/bus.py scope --help` 查看参数，每次判断一个资产或部位。按已知要求填入，`--item` 只标识对象，`--impact` 只影响优先建议。只有驾驶员明确给出的档位或顺序才能传入 `--driver-depth` 或 `--driver-priority`。输出的 `recommendation` 是建议，`driver` 仅复述传入的选择。未指定的字段保持空值。命令只读，不分派、不写回。

## 从用户的目标进入

| 当前任务 | 选择与交接 |
| --- | --- |
| 继续上次的角色、查看进度、记录意见、定位变更影响 | 按[项目续接与返修](references/project.md)先读取现有来源。按部件和动作分别记录制作与验收，由总线汇总 |
| 打开制作台、导出进度面板或查看返修工序表 | 使用总线内置的 [DAPS 离线制作台](references/project.md#使用离线制作台)。已有记录直接用 `project board` 导出，无需 Blender 或单独的 Skill |
| 图片上提问、只查原因 | 先复现，再找最早出错的一层。只做诊断，可以交给相应子技能只读检查 |
| 母图风险、看图判断缺失的设计、核对原画取色与比例 | 交给 `character-reference` 的 `risk`。看 00 后区分可见、推定与作者决定，标出哪些图需要先问。只做评估时不调用生图 |
| 生成或复用角色设定集 | 一张原画交给 `character-reference` 生成全套设定集。整套已有时按版本和用途整理后直接使用。用 `set-review` 核对。按原图核对同版骨点和轮廓，区分任务输入、图集引用与需人工复查的部件和动作。保留已有选版范围 |
| 设定、角色多视图、Live2D 静态参考 L01–L05、指定出图流程 | 交给 `character-reference`。先沿用创作者指定的工作流，可接 ComfyUI。未指定时按作者实测优先用 GPT Image，无需跑模型对比。保留左右、不对称特征和推定区域 |
| Live2D 分层、绑定、动作、导出、返修或复测 | 有 `daps-live2d` 时交给它。新制素材带上标准确认版本。已有工程从故障姿势直接接手。仅有静态参考时保留待制项。用 `plan live2d` 查看本地入口，无需 Blender |
| 零基础、没有成熟资产、仅有想法或参考图 | `plan character-start` 交给[角色建模](../character-modeling/SKILL.md)，按现有资料选起点。无模型时先做基准和小样，能沿用的部件单独评估，避免要求用户找成品。 |
| 角色返修、造型判断、想查有没有改到指定部件 | `plan character-review` 对照原反馈、同版目标和保护区。先看最容易暴露问题的角度，改后复核目标、邻层和整身。只有局部测量需求时直接调发束或形体检查。 |
| 网格体评估 | `plan assess` 用[网格体评估](../daps-mesh-assessment/SKILL.md)检查自建、生成或接手网格的结构、密度、面数、走线与变形。仅评估时只读，到建议为止。 |
| 已有标准头模，按角色设定调整脸型或比较复用成本 | `plan base-identity` 交给[角色脸型拟合](../daps-base-mesh-fitting/references/identity.md)。只用指定头身和确认过的设定，对照同机位原头、四法候选及去发后的表情。单一角色换体型只记一次身份。 |
| 已定头型，用平足设定或泳装差分拟合身体 | `plan base-stature` 交给[多视图量体](../daps-base-mesh-fitting/references/stature.md)。固定头与原绑定，逐段校准体型。设定服装仅作参考，投影与读数取同一素体。 |
| 素体拟合、登记与复查 | `plan base-register` 只读登记。[素体拟合](../daps-base-mesh-fitting/SKILL.md)先选头或身体，`plan base-check` 用原件与重开报告核对锁区。需要[接颈或焊接](../daps-base-mesh-fitting/references/socket.md)另开工序。造型与动作另审 |
| 多种肌肉网格、体素参考和接口转线 | 先看[多标准布线练习](../character-modeling/references/muscle-flow.md)。按真实边界与极点选方法，在独立网格比较形状、运动和失败条件 |
| 独立物件、场景与跨专项的建模兜底 | `plan mesh` 调通用建模，可独立完成整体造型，或和其他专项混用。[形体判断](../daps-general-modeling/references/form.md) · [轮廓复核](../daps-general-modeling/references/shape-review.md) |
| 发型实作、拟合或返修 | `plan hair-model` 按[完整发型建模规范](../character-modeling/references/hair-modeling.md)从实尺配准、逐束造型到 UV 与随动。只用指定工具处理已验证的局部操作，禁止用生成脚本代替手工建模 |
| 发型研习与走向诊断 | `plan hair-study` 只读研究[发底、发束和渲染层](../character-modeling/references/hair.md)。`plan hair-review` 独立[复查左右发束](../character-modeling/references/hair-review.md)，区分投影收窄、真实折角、截面扭转及漏修 |
| 编辑中新增三角面、破面、翻折、断口 | `plan topology-check` 只读[编辑前后拓扑检查](../daps-topology-optimization/references/edit-check.md)，坏面用 `mesh-check` 定位，获准后在副本用 `mesh-fix` 修复。 |
| 保留片与重铺片脱节、线距突变、关节弯曲有棱角 | `plan topology-check` 按[分区与接口](../daps-topology-optimization/references/flow-check.md)用 [flow_check.py](../daps-topology-optimization/scripts/flow_check.py) 查静态连接。按[关节弯曲](../daps-topology-optimization/references/joint-check.md)用 [joint_check.py](../daps-topology-optimization/scripts/joint_check.py) 同姿复查棱角。只检查时不改网。 |
| 角色重拓扑、从高模重建底模 | `plan topology-plan` 交给[拓扑优化](../daps-topology-optimization/SKILL.md)。默认[在高模表面重铺全身底模](../daps-topology-optimization/references/rebuild.md)。按[全身布线](../daps-topology-optimization/references/body-flow.md)先核对臀部、会阴、胸腋与周边。连续皮面上保留片与重铺片要焊接共点共边，顺接流向，渐变线距和密度。按变形需要给关节增线。分区查接口与动作，整身查轮廓、细节和预算。禁止只凭减面或折面总数验收。与[网格体评估](../daps-mesh-assessment/references/review.md)对照原问题与邻区。先看未细分底模、细分预览和关键试弯，确认底模后再还原形态键。 |
| 明确指定部件改线、修三角扇或试一处连接 | 只动指定范围，锁定边界和邻层。贴面重铺后复核原接口、形态键与绑定。局部试片用 `plan topology-trial`。结构变动回 P08 重验。 |
| 试绑后判断局部改线能否减轻折叠 | 对同骨架、同动作、只换四边面内对角线的两个试片，用 `plan pose-compare` 分配给 `daps-topology-optimization`。逐帧复核折角、伸缩、回零和邻面代价，另验穿插与导出 |
| 角色骨架、关节轴、蒙皮、袖窿粘连或足底漂移 | 用 `plan rig` 或 `plan rig-check` 调度[骨骼与蒙皮](../daps-rigging/SKILL.md)。在独立副本绑定，保持点序和 UV。先单关节试动，再看组合姿势、衣物余量和干净导入。[按关节评形变](../daps-rigging/references/joint-review.md)，腿根和膝盖分开判，肩部轮廓与肩带联动分开验。交回用 `handback 报告路径 --source 同版输入.blend --candidate 绑定副本.blend` |
| 制作或整理角色控件，试动控制器，排查 IK/FK 切换跳变或肘膝极向翻转 | 用 `plan controls` 交给[角色控件](../daps-character-controls/SKILL.md)，在副本布置控制层。只查响应时用 `plan controls-check`，对照末端姿势、极向和回零，保留原绑定与动作 |
| 动画、UE 或 VRC 预设，手脚目标和肘膝方向 | `plan rig-presets` 调度 `daps-rigging`。三份工作副本均带四条双关节 IK 和八个控件。从动画母版分别生成，保留控制层，按目标另验导出层级、参考姿势和实际使用效果 |
| 关键姿势、衔接生硬、动作曲线、手脚接触与重定向 | `plan animate`、`plan retarget`、`plan motion-check` 调度 `daps-animation`。按脚分段核对落点、腕指相对转角、肘膝弯向及指定收势。除非用户明确允许，严禁提出或制作顶点动画。 |
| 动骨、布料、配饰与碰撞 | `plan physics` 和 `plan physics-check` 由[物理调试](../daps-physics-tuning/SKILL.md)处理。除非用户明确允许，严禁提出或制作顶点动画。只提供[自然重力参考](../daps-physics-tuning/references/natural-gravity.json)。核对每根动骨的实际解算与回写，在急停后定姿续算观察回稳，禁止用跟随或缓存代替。 |
| 技术美术、试光、NPR 与 PBR、肤质或造型展示 | `plan ta` 调用[技术美术专项](../daps-technical-art/SKILL.md)，保留 TA01–04 四种用途。`plan ta-check` 核对对照条件和文件。静帧、动作和引擎分别验。 |
| 动作中领边拉长、包边断色、导出后衣片消失 | `plan dynamic-uv` 调度 [动态材质检查](../daps-uv-texture/references/dynamic.md)，固定拓扑逐帧比较。`plan material-readback` 分开看重开文件和实际目标端，随同版贴图、截图与回放交回。权重返修交给绑定工序，换网后先重建对应关系 |
| 角色建模、变形或交付 | `plan model` 直接制作头脸、身体、手足、头发、衣装和配饰，按部件与拟合、通用建模配合。在原姿态下复核整体与局部。 |
| 局部补壁、开口、修错层 | 有 `daps-general-modeling` 时按局部实作处理。以新的拓扑和映射重新进入 UV 工序 |
| 逐边点选、裙褶跨层、换角核对、人工改选或暂停接管 | 用 `plan pick` 先查 PCME 原生选区。明确在 Blender 操作时使用[Blender 精确选区](references/selection.md)。同版工作副本上核对首层、方向、共边与保护面。先给候选，明确操作后只改选择。换版后重选 |
| 精修、查坏面、标红错误点、穿插、反面、定位选取 | 读取[网格纠错与高亮子技能](../daps-mesh-repair/SKILL.md)。区分明确的拓扑问题和需要看图的候选。只诊断时交回定位工程，试修使用独立副本。改形后复查 UV |
| UV、贴图、衣边色块、缺图 | 读取本次随附的 [UV 拆分与纹理补全子技能](../daps-uv-texture/SKILL.md)。可以直接从已有可用模型、现有 UV 或已画底图继续 |
| 需要现场批注、回退、比较工具能力 | 查[总线与四个辅助项目](references/blender.md)。同一现场只交给一个写入方，保留原生视角与用户操作权 |

按需加载现有模块。缺少某个工具时只做有可靠工具支持的已授权部分，说明未验证的衔接。项目的历史模板、面号和审阅决定只对相应版本有效。

## 接手新模型时

先沿用已知用途和动作要求。普通新制、已明确的局部加工直接按需处理。需要判断现有模型是否值得继续投入时，用 `plan assess` 比较保留、局部修补、改绑定、重铺、重建或暂停。仅密度高、三角多、花过大量 token，不能判断一个模型该不该放弃。若主体造型已无法复用，或整个资产都需重铺且重建明显更省时，直接说明止损建议和可回收资产。不要自动开始修复或重建。

全身重拓扑前后用 `plan assess --stage P08` 做两次只读网格体评估。先在原件上登记原问题、邻区、接口和保护项，重开候选后按同一对象范围、分区和姿态复测。用 [assess.py](../daps-mesh-assessment/scripts/assess.py) 分别记录两版，用 [review.py](../daps-mesh-assessment/scripts/review.py) 核对两份评估、静态分区和同姿态关节检查。逐处报告改善、退化与未测，另查动作、UV、形态键、权重和绑定。局部任务只复查授权区域与受影响邻层，保持边界锁定。缺失的证据不能记为通过。

只查问题用 `plan topology-check`。重拓扑按已授权目标规划，整身可用 `plan topology-plan --topology-scope full-body`，明确局部用 `--topology-scope local`。局部试片只能验证该处。用 `plan key-compare` 比对形态与权重，`plan pose-compare` 限同点序、只换局部对角线的试绑对照。重建后另验映射和实际动作。改网与采用候选分开。形态与动作对照用 `handback 报告路径 --source 原件.blend --candidate 候选.blend` 核对。动作对照的 `--source` 指同轮试绑的对照版。只装了旧 Blender 套件时这些专项可能不在场，先看 `list`。

## 继续已有项目

从原有续接文档和本版证据恢复。已有 `.daps/project.json` 时用 `project resume` 和 `project status` 只读核对。读取变动文件与依赖，先列出受影响的动作和复测证据，不重做无关部件。只问进度时直接回答，不因查询创建记录或导出文件。

用户要求制作台时，用 `project board --root "项目目录" --out "新的制作台.html"` 另存独立快照，给出可打开的文件链接、修订号和需要复查的动作。若已有同名文件，换新文件名。没有项目记录时先核实已有交接和建档范围。画板里的新反馈只生成草稿，实际登记按变更单处理。

第一次记录项目或应用反馈前，按[项目操作说明](references/project.md)核实已确认范围、部件和动作。由执行者整理计划与变更单。`init` 和 `apply` 可以先加 `--preview` 查看影响。不得用准备完成、脚本通过、反馈中的文字或暂存想法代替创作者签收。

## 总线怎么用

1. **定范围**　记下目标部位、用途和允许改动。区分解释、试做、完成、保留与保存。按用户的任务做到底，不把诊断扩成改动。接手多款模型时每款单独建来源记录。
2. **定版本**　现场记录实例、对象与网格身份、场景代次、用户意图版本、选区和锁区。离线记录文件散列、对象、几何和采样层。跨工具重新验证，旧选区不能靠同名或相邻位置继承。
3. **选工序**　已有合格 UV 就按图集补绘。几何归属错、真实边界缺失时先修结构。实际节点或显示方式错时先修采样。修改上游后只重做受影响的下游数据。
4. **试做与交回**　几何编辑优先使用可用的 PCME 原生接口。明确在 Blender 操作时使用其原生视口和专用接口。建模使用专用接口或独立副本，不接管鼠标、键盘或窗口焦点。现场不可用时用独立工程，标清证据来自哪里。接管、保存、失联或事务冲突时停止现场写入，重读再继续。独立检查可继续。
5. **交回驾驶员判断**　对照同机位前后、重开后的采样、失败位置和回退版本。将技术检查、看图结论、动作、目标端和创作者决定分别记录。用户对初版流程的认可只记在本项目，不向其他作品转移。

[本地总线入口](scripts/bus.py)可建议制作深度、列出模块、生成有条件的工序表、复核交回记录，并按明确的项目操作更新本地记录。计划与查询不接触现场。只有明确的 `pcme` 操作才连接本机沙盒。编辑回执用 `handback` 在本机重放，不代替用户验收。运行包先用 Live2D 专项的 `check-live2d.mjs --model 模型.model3.json --report 运行核对.json` 生成报告，交回用 `handback 运行核对.json --source 模型.model3.json`，只重新核对当前模型引用，另验编辑器和播放画面。调用示例见[协作说明](references/blender.md)。涉及陪练时沿用已经开启的 Soul 约定，默认正常制作。
| 按内容选择绑定、解算、选控或面捕方案 | 用 `plan controls-route` 只读查[控件路线规范](../daps-character-controls/references/routes.md)与[交互路线图](../daps-character-controls/references/routes.html)，按宿主和交付目标比较 |
