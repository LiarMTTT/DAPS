---
name: daps-character-controls
description: Character Controls · 角色控件。按内容选择 Rigify、ARP、mGear、Control Rig、AdvancedSkeleton、HumanIK、CAT、Biped 和面捕通道。为 Blender 角色制作、整理或检查可选的姿势控件、手脚目标和极向、IK/FK 对齐、父空间切换、表情滑杆与联动总控。定位控件难选、拖不动、切换跳变和回零残留。 Choose rigging workflows, build or audit IK/FK, full-body contacts, splines, B-Bones, twist, pickers and face controls.
metadata:
  version: "0.3.0"
  parent: daps
---

# Character Controls · 角色控件

P11 的 `controls-check` 用 `pcme rig --revision R --query pose` 只读补充姿势证据，原宿主另查极向、约束与回零。

**PCME 1.2.0+**　优先用[原生总线](../daps/references/pcme.md)。在本专项目录执行 `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill daps-character-controls`。以下子命令均接在同一条 `bus.py` 命令后。用 `plan controls --stage P11` 核对范围。

用 `pcme status` 确认当前工程与权限，将返回的 `revision` 赋给 `$v`。选区或工程变化后重新读取。在 P11 用 `pcme rig --revision "$v" --query bones` 查真实骨名，核对目标和极向点。

获准试改后，将本次 `pose_fk`、`pose_ik`、`pose_switch` 步骤的 JSON 数组文本赋给 `$steps`，每步含 `tool`、`version`、`params`。用 `pcme edit --revision "$v" --task controls --stage P11 --rig-steps "$steps"` 生成候选。复核末端偏差、肘膝方向、切换前后关节与复位，保存后重放工程对，再由人签收。

**简体中文** · [English](SKILL.en.md) · [实作方法](references/techniques.md)

**PCME 1.1.0+**　已绑定角色按[原生雕刻工序](../daps/references/pcme.md#原生雕刻与形态键迁移)核对迁移。写回前用 `pcme sculpt --revision "$v" --query keys` 查各键，写回后用完整工程对做 `key-compare`。拓扑变化要核对 `sculpt_lineage`，另查逐键位移、蒙皮和同姿试弯。P12 只回查，艺术表现由人签收。

接手角色时，先问清画师或动画师想抓住哪里、哪一部分要跟、哪一部分应留在原地。从已选工程和反馈恢复这些信息。对照一帧具体姿势再决定要加控件、修约束还是只整理可见性。

- **选方案、学标准、规划交付**　走 [controls-route](references/techniques.md#route)。先看[路线图](references/routes.html)或[路线规范](references/routes.md)。用内容、宿主、现有资产与交付目标缩小范围，指出关键验收动作及未验证接口。仅做选型不需要启动 Blender。
- **建控件或整理现有面板**　走 [controls](references/techniques.md#layout)。在独立副本上工作。对已绑定角色，先查原控件与输出骨的关系。保留原动作、形态键、权重及导出层级。
- **检查、接手或参考学习**　走 [controls-check](references/techniques.md#response)。只读盘点。试动仅用临时状态，禁止保存试姿、插帧或执行来源模型附带脚本。Maya ASCII 工程可做 [HumanIK 离线连线检查](references/workflow.md#maya)，只读文本，不启动宿主或访问许可证。若只要求检查，交回原因、证据和建议后停止。
- **操作分工**　骨架轴向、蒙皮、基础骨链和导出交给 daps-rigging。动作节奏、接地时序交给 daps-animation，动态解算交给 daps-physics-tuning。此处负责操作者能选到什么、操作怎样传到目标、切换能否保姿。脸部控件接已有表情通道，缺少目标形状时反馈给角色建模。Live2D 参数交二维专项。

## 从参考提炼可复用做法

涉及手脚、IK/FK 或极向时，先读[四肢控件辨认与试动](references/ik-fk.md)。先查各工具的常见布局，再对照源绑定。把显示外形、实际枢轴和生效开关分开。用输入隔离试动确认开关方向，保姿还要量肘膝、末端朝向和扭转输出。

按用户指定范围同时查看素材库和工程参考。用[盘点工具与试作说明](references/workflow.md)找出输入、解算与输出。按角色和绑定家族比较，相同生成器或同源改版单列。每个样本至少区分原始骨架、操控层、变形层和附加物。没有可操作层的样本也有参考价值。

先追一条能证实的链路，例如腕部目标经 IK 影响前臂和手，再对照另一份不同绑定。记录控件默认值、有效范围、局部轴、从属空间、界面位置和禁改区。复用操作原理与检查方法，保留来源工程中的专属外形、脚本和资产。参考库只读，工作副本与报告放本次独立目录。

## 按现象选专项

- [全局、躯干和头颈](references/body.md) · [多点接触与可达范围](references/flex.md#multi) · [持物、空间切换和手指](references/hands.md)
- [表情、口型与眼神](references/face.md) · [长链、柔性、扭转及附属](references/flex.md) · [图形选控与变换恢复](references/picker.md)
- 对非四肢通道、跨架或组合试动，用[多通道检查](references/channels.md)。比较操作意图、实际输入、解算骨、分段和形态键。关键部位再看求值网格，单帧结果不能证明连续动画。

## 制作与交回

用 Blender 原生操作和已验证的 DAPS 工具。控件形状可沿用当前工程已有部件。遵守制作规则，禁止临时脚本造网格、改点代替美术制作。手柄应能在常用视角区分左右与功能。考虑遮挡、缩放、选中高亮和单手操作。先完成一条可试动的链，再扩展到其他部分。

交回可重开的副本、控件名称与选择路径、允许的轴、操作和复位方式、同姿对照及未测项。手柄位置、解算后末端和画面接触分别记录。自动数据不能替代人工手感与视觉验收。
