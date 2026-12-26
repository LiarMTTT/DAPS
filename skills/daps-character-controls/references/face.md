# 面部控件、眼神与口型

[English](face.en.md) · [盘点与试动](workflow.md) · [角色控件](../SKILL.md)

从一个可复现的动作开始，例如「角色右眼单独眨，双眼仍看着同一点」。先分清控制眼睑闭合、眼球方向、眼周修形的三条路径。记录角色自身的左右，标明镜像预览。要求检查时走 `controls-check`，只在独立进程临时试动。获准制作时走 `controls`，在可回退副本上接现有输出。

<a id="face-rig"></a>

## Facial Rig · 找到真正控制表情的输入

1. **锁定基准。** 记下帧、动作、父空间、对象与骨集合、显示和禁选、局部轴锁、属性默认值、软范围、限位空间和约束顺序。分别记角色中性姿势、当帧初值和控件复位值。眨眼初值可能为 0，眼神跟随权重可能为 1。已有表情、外观键与左右差异原样保留。
2. **沿一条链检查。** 从可选手柄、姿势骨或自定义属性追到驱动变量、约束、修正键、变形骨和网格。写清对象、数据块和通道。检查形态键相对基准、遮罩、静音、独显，以及动作和驱动对同一输出的占用。面板的上下方向可能是局部 Y、Z 或负方向。
3. **分层测。** 在有效范围内先小移，再测半程、端点、回位。双向轴分正负，二维板另测四角和边中点。固定一个方向后扫强度档。每次只动一处，记录请求输入、约束后的实际输入、键值变化、输出骨转角、目标区和对侧网格位移。再做左单开、右单开、同开、错峰和总控叠加。
4. **决定改哪层。** 同一输入驱动两个眼睑时，先核实联动意图和独立输出。需要加手柄时保留原控件，把总控、左右微调、跟随或覆盖放在可辨认的组。每个输出明确一个合成位置，定义相加、覆盖、衰减或互斥规则。在中性增量下复查原动作。缺目标形状交建模，转轴或权重错误交绑定，发音节奏交动画。
5. **分辨故障。** 将 F-Curve、驱动自身、目标是否存在和实际响应分别核查。维持关闭脚本自动执行。Blender 可求值部分[简单表达式](https://docs.blender.org/manual/en/5.0/animation/drivers/troubleshooting.html)。遇到受阻依赖，记录未验证范围，不执行随附脚本或自行求值表达式。网格直接读到零顶点时先查求值实例，确认来源、世界变换、唯一对应与拓扑顺序后才按索引量差。无法对应时改用已核实的标志点。

**实测反例。** 一个面板的 71 条驱动各自都有让目标形态键达到 1 的样本。左闭眼拉半程时两眼各约 0.5，右闭眼拉半程只有右眼约 0.5，两侧各拉半程变为左 0.5、右 1。口角正向左右独立，负向在限位内却无形变。交付时要写明单侧可用方向和联动条件，驱动总数不能作为独立控件数。

<a id="look-at"></a>

## Look At · 分开测目标、眼球和眼睑

- **定位。** 确认眼球枢轴、注视轴及正负、共同目标、单眼目标和父空间。[Damped Track](https://docs.blender.org/manual/en/latest/animation/constraints/tracking/damped_track.html) 用指定局部轴指向目标。沿约束栈继续查复制、叠加和限转。按工程实际辨认眼骨、瞳孔网格、眼周修形或材质偏移。
- **试动。** 目标放在眼前，避免与枢轴重合。先小幅左右、上下移动总目标，再单移两侧，试轻微聚散。固定目标后独立试眼神属性。检查目标方向与跟踪轴夹角、最终眼骨相对头部的转角、两眼瞳孔位移、眼睑跟随。若输入含头部转动，同时保留世界与头部局部读数。
- **拆开关。** 分别试单眼跟随、自动眼周修形和目标跟头。记录初始档，再测两端和中间档。在同一小幅转头下比较目标留在世界还是随头走。切换应保姿时先换算新空间内的目标位置，在副本上校验切换前后视线。只读检查记录跳变量。
- **看极值。** 左右偏看、抬眼、低头各配一次眨眼。正面看合睑与虹膜，斜侧看眼皮、睫毛、眼球穿插。用接近镜头的目标复核聚散，避免自动注视与手动偏转重复相加。

一次极限侧看中，跟踪骨约转 46° 和 45°，最终眼骨约转 40° 和 30°。关闭自动眼周修形后眼球仍能转。另有名称相似的方向属性只改眼睑，或在当前设置下无响应。依次测目标、跟踪骨、最终眼骨和画面，才能判明哪一层生效。

<a id="visemes"></a>

## 下颌、闭唇与口型组合

| 试动 | 核对要点 |
| --- | --- |
| 眉与眼 | 左右眉头、眉尾、压眉分开试，再叠睁大、眯眼、闭眼。确认成对键、单侧入口及眉弓与上睑的联动 |
| 口角 | 单侧上提、下压、外展、整口平移分开试。区分对侧键被直接激活和连续嘴唇的几何牵动 |
| 下颌与闭唇 | 单开两项，再做 0、¼、½、¾、1 的归一化交叉表。量下颌转角、上牙稳定性、下牙和舌跟随、唇缘距离与穿插。固定下颌，确认闭唇有无前置条件 |
| 口型 | 按资产现有通道逐个试开口、横展、收圆、双唇闭合、唇齿接触与舌位。比较相邻口型各半、口型加下颌、笑脸加发音、说话加眨眼。记录总和、饱和点与未覆盖的发音 |
| 混合与复位 | 对照单开、同开、撤去一项和全部恢复。出现超量时先找共用输出和已有修正，再确定优先级或限幅。保留原口型和导出命名 |

**两种实测组合。** 一套面板的下颌与 A 共用形态键，两项各半就已满权。另一套架的闭唇键在 25 个采样点符合下颌量乘闭唇量，两个半程得到 0.25。该架还有两套各 17 个同后缀口型，两套都让嘴部变形，其中一套的全部端点都未改变主网格形态键。为每个来源单独测量和校准。唇部标记距离只能辅助定位，仍要看轮廓、牙舌和实际接触。

若检查唇面穿插，在中性帧先固定上下唇各自的三角面集合，排除共享顶点与轻微接触，再记录组合后新增和消失的相交面片对。有个样本初始有 120 对，张颌并闭唇各满量时只剩 90 对，但这 90 对与初始集合完全不同。单看总数下降会漏报。复核位置、深度和镜头可见性后再决定是否要修。

<a id="standards"></a>

## 选择工业方案和映射

| 方案 | 适用范围和核对方法 |
| --- | --- |
| [Rigify Facial Rig](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) | 在 Blender 内接手分段面部骨链时，对照共用端点、单眼与总目标、下颌和锁唇。新建时先核[眼球枢轴、唇环汇合点、牙舌](https://docs.blender.org/manual/en/latest/addons/rigify/bone_positioning.html)。按实际生成版本核对可选项 |
| [AdvancedSkeleton Face](https://animationstudios.com.au/help/asBuildRig.html) | Maya 端按 Face Pre、Face Fit、Build AdvancedFace 检查。已有外部身体架可[指定头关节](https://www.animationstudios.com.au/help/facePreAdvanced.html)。[AutoFit](https://www.animationstudios.com.au/help/asFaceAutoFit.html) 只用于识别到的拓扑，仍需核眼睑、嘴唇、下颌。重建前另存并核对保留权重、附加关节、驱动和自定义控件的选项。[创建 ARKit 目标和连接 FaceRig](https://www.animationstudios.com.au/help/facePreARKit.html)分两步验证 |
| [FACS](https://www.paulekman.com/facial-action-coding-system/) | 用动作单元描述观察到的局部动作。先和中性帧比较，再标侧别、强度变化和组合。单帧闭眼不能证明一次完整眨眼。AU 标签不提供绑定通道、表情情绪或数值换算公式 |
| [Apple ARKit BlendShapes](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation) | 系数按脸自身左右，0 为中性，1 为最大动作。单眼眨眼校准镜像。左看时核 `eyeLookOutLeft` 与 `eyeLookInRight` 对应眼睑动作，另验眼球转动。`jawOpen` 和 `mouthClose` 分别代表下颌打开与独立闭唇。校准输入基线、增益、映射范围和目标端组合 |
| [MetaHuman Facial Description Standard](https://dev.epicgames.com/documentation/metahuman/mh-standards-docs) | 按控制曲线逐条核侧别、区域与依赖。例 [eyeBlinkL](https://dev.epicgames.com/documentation/en-us/metahuman/mh-standards-docs/eyeBlinkL) 可表现眨眼或闭眼。[mouthLipsTogetherUL](https://dev.epicgames.com/documentation/en-us/metahuman/mh-standards-docs/mouthLipsTogetherUL) 作用于左上唇，依赖张颌。先定下颌再测分区闭唇。核实目标端曲线与组合后的画面 |
| [VRM 1.0 Expressions](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/expressions.md) | 按实际绑定核选配的 `aa / ih / ou / ee / oh`、独立或双侧眨眼及表情。先查 [LookAt 类型](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/lookAt.md)，骨骼型区分内外转范围，表情型使用双眼方向权重。按 `overrideMouth / overrideBlink / overrideLookAt` 分别试 `none / blend / block` 和二值阈值两侧。自定义口型另验应用支持 |

**交接表每行写清** 来源与版本、动作和角色侧别、输入范围和中性、实际控件与空间、依赖与合成规则、输出键或骨、局部响应、对侧变化、复位误差、待验项。把直接对应、需组合、缺目标、当前无响应和未测分开。跨软件还要在目标端重放单项、组合与回零，核对左右、幅度、时序和丢失通道。文档对照与 Blender 离线测量只覆盖各自证据。手感、镜头效果、音画同步和目标端兼容分别验收。
