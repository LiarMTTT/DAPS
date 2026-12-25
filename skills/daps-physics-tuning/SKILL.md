---
name: daps-physics-tuning
description: Physics Tuning · 物理调试。调试头发、衣物和活动配饰的动骨、布料、刚体关节及碰撞。排查阻尼、回弹、穿插与缓存异常。保持主动作独立，禁止靠顶点或形态键动画代替物理。 Tune dynamic bones, cloth, rigid joints and collisions for hair, clothing and accessories. Investigate damping, clipping and caches independently of body animation.
metadata:
  version: "0.2.0"
  parent: daps
---

# Physics Tuning · 物理调试

**简体中文** · [English](SKILL.en.md)　For requests in English, follow the English edition.

**制作边界**　禁止偷懒。物理资产只用 DAPS 已有且适用的能力、目标软件原生美术工具，或用户已安装并核实可靠的 Skill、插件与扩展。不得临时自写脚本或套壳批量造网格、改顶点拟合来替代现场美术；只读检查与 DAPS 明确用途的工具照文档使用。实际播放、碰撞和回稳须看片复核，计数和工具成功不代替验收。

头发、衣物和活动配饰交给物理解算。[三维动作](../daps-animation/SKILL.md)只提供身体运动。保留主动作和蒙皮，禁止用逐帧改顶点、打形态键或叠加动作曲线模拟物理摆动。

**本专项的[实作方法](references/techniques.md)**　[动骨与布料](references/techniques.md#solve) · [碰撞与穿插](references/techniques.md#swing) · [分层复测](references/techniques.md#isolate)

1. 先确认目标端的解算器、单位、重力、帧率、锚点和碰撞分组。保留源件与缓存，在副本关闭物理重放。仍然异常时先查初始姿态、绑定、几何和版型。
2. **头发**以发根为锚点，用目标端的动骨，或由物理代理驱动骨链。从根到梢检查刚度、阻尼、限角和碰撞体覆盖，避免整条链同时受两套驱动。
3. **衣物**按材质与平台选择布料模拟或动骨。固定衣物连接区，调弯曲刚度、空气阻尼、碰撞距离和自碰撞，复查袖口、裙摆与腿部的间隙。
4. **配饰**按需要使用带支点的刚体关节或动骨。检查质量、重心、限角和碰撞层。固定件随父骨，不额外添加摆动。
5. 一次改一个条件，从相同预热状态重算，分别单开和组合重放。记录首次碰撞、摆幅、回稳时间及未解决的问题。交付到其他软件后用该端实际解算器复测。

[Blender 参数调试](scripts/physics_tune.py)只操作支持的原生物理配置，见[范围与复测](references/verification.md)。在总技能目录运行 `python -I -B -X utf8 scripts/bus.py kb --task physics-check`。
