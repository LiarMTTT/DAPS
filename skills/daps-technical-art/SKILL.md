---
name: daps-technical-art
description: Technical Art · 技术美术。为角色做 Blender 技术美术试光、NPR 与 PBR 分区着色、材质烘焙和渲染特调。用于 TA01 至 TA04 方案选择、已有材质还原、光照和贴图问题定位、同机位单项对照与文件核验。仅有设定图时先确定试片和缺失输入。 Convert character materials to NPR + PBR in Blender, test lighting, diagnose shading, bake textures and compare same-camera renders with TA01–TA04.
metadata:
  version: "0.3.0"
  parent: daps
---

# Technical Art · 技术美术

**简体中文** · [English](SKILL.en.md)　For requests in English, follow the English edition.

**制作边界**　禁止偷懒。材质、光影和着色资产只用 DAPS 已有且适用的能力、目标软件原生美术工具，或用户已安装并核实可靠的 Skill、插件与扩展。不得临时自写脚本或套壳批量造网格、改顶点拟合来遮盖造型问题；只读检查与 DAPS 明确用途的工具照文档使用。按原图和实际渲染看片校正，参数与工具成功不代替视觉验收。

**本专项的[实作方法](references/techniques.md)**　沿用选定的 TA 档位与色彩管理。把原法线、受限法线试片和全着色分开比较，轮换侧光与眼睑状态。描边和透明通道先读当前 Shader。

按问题选读　[隔离脸部碎影、内描边和材质层](references/techniques.md#face) · [定位刘海、眉睫和发梢的透明叠层](references/techniques.md#alpha) · [把遮罩数据与物理材质参数分离](references/techniques.md#mask) · [定位跨端色差与法线偏差](references/techniques.md#engine)。

**单项对照**　沿用已选 TA 方案，固定相机和原材质，对比中性光与目标光。若灰模剪影已不对，先交回造型。样例参数仅作试片起点，静帧结论不外推到引擎和动作。需要其他工序时再查[知识路由](../daps/references/knowledge.md)，可从总技能目录运行 `python -I -B -X utf8 scripts/bus.py kb --task ta`。

在 PCME 工程里先从总线查 `pcme workflows --skill daps-technical-art`。按[原生接入](../daps/references/pcme.md#材质镜头与特效)用 `plan ta --stage P10` 试改镜头和材质。P06、P09 与 `ta-check` 只回查。沿用工程贴图和全部原始动骨。用同帧、同机位、同曝光核对法线、成图和特效，再检查相邻帧。首帧重放通过后保留人工签收。

在 PCME 1.6.1 用 `pcme studio --revision R --query lights` 核对灯具设置。检查带关键帧的灯光时，用 `pcme studio --revision R --query illumination --frame F` 读取目标帧。按[实时光影说明](../daps/references/pcme.md#实时光影)复查已应用的灯光和投影，用 F9 核对反射、透射和完整材质。

先确认画面中要改善的具体部位和要保留的表现，已有要求直接沿用。区分试光、返修、出图、引擎验证和仅查原因。总线 `plan ta` 指引制作，`plan ta-check` 只读复核。独立使用时从手头输入进入。

## 按现有输入开始

- **只有想法或设定图。** 用普通语言说明成片中要看什么，例如“眼睛别被刘海压黑，领带能看出织纹”。从已给的图里指出底色、材质分界、光向和未知面。需要三维试光时，在制作授权内用原生球面、圆柱和折片做小样，分别试皮肤明暗、发丝亮带、布料与硬壳反射。小样只验证受光思路。缺头身的任务交角色建模，单图可用 `plan character-start --start image`。先交回同尺主形和可区分的面组。TA03 整体烘焙还要有对应的 UV，先在独立试片上确认材质方向。无需创作者先购买或提供成品模型。
- **已有灰模或分件小样。** 先看剪影、法线和分区。在副本用常量色试主光和侧光，不必先拆完整 UV。轮廓错、发片相穿、弯曲破面时交回造型或拓扑。需要纹理再查 UV。
- **已有材质或完整工程。** 只读核对绑定、原图与原机位。保留来源和原版，在独立副本增设可关的材质与光照。已有认可效果可直接从相应层复修。

## 四种方案按用途选

| 入口 | 适用目标 | 先做哪组对照 |
| --- | --- | --- |
| TA01 基础试光 | 查灰模感、缺图、错色、透明和投影 | 同机位看无光底色、原受光与中性光，逐层关掉遮挡 |
| TA02 轻度 NPR + PBR | 保留卡通脸和原画辨识度，拉开衣料与配件的材质差别 | 固定脸看衣服，再固定服饰看脸、眼和头发 |
| TA03 标准 NPR + PBR | 需要局部烘焙、近看织纹、皮肤与硬件细节 | 按实际分区对照原图与新图，分开核对法线和着色 |
| TA04 渲染特调 | 只修局部肤质、眼神或定制展示光 | 先同光看修正，再逐项切换着色、灯光、追踪、背板和合成 |

四种方案均可保留。只运行本次需要的部分。按[分层实作与回退](references/workflow.md)检查实际输入、遮罩、采样和开关。局部效果不满意时，回到最后认可的图，找第一个出现问题的层。

## 交回

交付同机位原图与候选、可重开的副本及外部依赖、重现条件、恢复步骤和未测范围。挑一个创作者可调的控件，说清调它会改变哪里、如何切回。已有两张单项对照 PNG 时，可按[清单与核验](references/comparison.md)运行[只读检查](scripts/ta_check.py)。

分别记录文件一致性、看图意见、连续动作、目标端和创作者决定。静帧结论仅覆盖实测角色和条件。若只有对照图而无原端记录，保留可见差异，原端还原度待核。
