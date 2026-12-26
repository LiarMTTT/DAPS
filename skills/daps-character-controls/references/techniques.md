# Character Controls · 角色控件

**简体中文** · [English](techniques.en.md) · [返回入口](../SKILL.md)

<a id="route"></a>

## 按内容和交付目标选择控件体系

**工序**　`controls-route`　**阶段**　`P11`

**做法**　确定镜头或运行时、已有绑定及交付目标。查离线路线图，分出核心与选配控件，明确制作架、解算器、采集信号、通道语义和目标端的职责。

**复查**　给首选路线和有条件的替代方案，说明输入如何到达输出、用哪个动作验收、还有哪些接口没测。分别标记原厂资料、同类架试动及直接实测。

**失败处理**　缺少宿主或映射信息时，列条件对比可行路线。选型保持只读，用户要求检查现有绑定时再进入专项试动。

**本地配套**　[routes.md](routes.md) · [route.py](../scripts/route.py)

**研究对照**　[P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01)

<a id="layout"></a>

## 从抓取位置设计控件与跟随关系

**工序**　`controls`　**阶段**　`P11`

**做法**　画出输入控件、约束或驱动、变形输出的单向关系，核对同目标多链和已有开关。按总控、躯干、四肢、手指、脸部和附件分组。区分末端平移、朝向和肘膝极向。联动增量先于原可达范围限制求值。表情滑杆保留中性值、左右独立和组合输入。

**复查**　先以新增控件处在中性位重放原动作，再单开一个输入。对照末端、另一侧和锁定对象。确认手柄可见、可选，选中后能区分当前轴与空间，保存后重开再试。

**失败处理**　若中性姿势改变，回到原副本核约束顺序、空间换算及重复驱动。若末端未跟到先查可达范围。保护原位、权重和现有动作，避免再叠一套解算。

**本地配套**　[workflow.md](workflow.md) · [add_offset.py](../scripts/add_offset.py) · [body.md](body.md) · [hands.md](hands.md) · [face.md](face.md) · [flex.md](flex.md) · [picker.md](picker.md)

**研究对照**　[P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-D-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-pro-01)

<a id="response"></a>

## 只读复核选择、切换与回零

**工序**　`controls-check`　**阶段**　`P11`

**做法**　仅限离线时不启动宿主或调用许可。对 Maya ASCII 只读 HumanIK 同一角色的输入、求解和关节连线，到此停止。允许试动时再查可见性、骨集合与独显、禁选、通道锁、约束和驱动。记录故障帧，临时单独拖动手柄，比较末端、弯曲平面和邻近部位。不保存或插帧。

**复查**　离线查重名、未解析引用与插槽，注明未求值。试动时同帧切换再切回，复核前后相邻帧。以实际初始值复位，记录世界位移、朝向夹角、非目标漂移。原本有关键帧的通道回到当帧求值。未试动的控件只报结构。

**失败处理**　手柄动而变形骨不动时，检查影响值、驱动开关、目标指向和约束优先级。近直肢体沿用上一个有效极向。若依赖插件、驱动或外链缺失，列出缺口，保留原工程。

**本地配套**　[workflow.md](workflow.md) · [ik-fk.md](ik-fk.md) · [inspect_controls.py](../scripts/inspect_controls.py) · [inspect_maya_ascii.py](../scripts/inspect_maya_ascii.py) · [probe_limb.py](../scripts/probe_limb.py) · [channels.md](channels.md) · [probe_channels.py](../scripts/probe_channels.py)

**研究对照**　[P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)
