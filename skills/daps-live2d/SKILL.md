---
name: daps-live2d
description: Live2D · 二维角色制作。制作、接手和返修 Live2D 角色。适用于从已确认的设定交接分层 PSD、核对素材挂接与遮罩、规划网格关键形、制作试播动作、诊断眨眼口型和转头问题、复查导出及运行包。只画 L01–L05 静态参考时使用 character-reference。 Make or repair Live2D layers, masks, keyforms, expressions and parameter motion. Verify runtime exports and playback.
metadata:
  version: "0.1.1"
  parent: daps
---

# Live2D · 二维角色制作

**简体中文** · [English](SKILL.en.md)　For requests in English, follow the English edition.

**制作边界**　禁止偷懒。分层、绘制与变形只用 DAPS 已有且适用的能力、目标软件原生美术工具，或用户已安装并核实可靠的 Skill、插件与扩展。不得临时自写脚本或套壳批量造网格、改点来代替现场拆件和看图校正。只读检查与 DAPS 明确用途的工具照文档使用；参数数量和工具成功不代替实际画面、动作验收。

**本专项的[实作方法](references/techniques.md)**　从出错姿势回查图层、遮罩和关键形，再把运行包引用与实际播放分开。二维角色按自身参数和画布复核。

按问题选读　[还原遮挡关系](references/techniques.md#layers) · [检查中间关键形](references/techniques.md#rig) · [从描述文件追到实际回放](references/techniques.md#runtime)。

**二维边界**　分层、眨眼、参数和运行包问题沿用本技能。明确出现三维交付时再拆出独立任务。本技能的知识查询只返回 Live2D 工序，不套用 Blender 形态键或网格判据。需要其他工序时再查[知识路由](../daps/references/knowledge.md)，可从总技能目录运行 `python -I -B -X utf8 scripts/bus.py kb --task live2d-check`。

可直接接手工程，也可由 DAPS 调度。先读本项目的最新记录，确定可修改的版本、部位、目标软件和需要交付的证据。保留已认可的造型和原件。冻结工程只读，历史试作、继续修改的许可、某一部位的签收分别记录。只问原因时复现和定位即可。

## 从手里的材料开始

| 当前任务 | 从这里开始 |
| --- | --- |
| 只有立绘或想画九向转头图 | 用 `character-reference` 做标准设定及相应的 L01–L05 静态目标。交接本版确认依据、图号、推定区和版本。新制正式素材按[素材与验收规范](references/Live2D素材集制作与验收规范.md)核对 15 项标准。缺少设定图工具时先列缺项 |
| 已有拆件或分层原画 | 对照母稿核实图层原位、左右、遮挡补绘和透明边缘。用[分层组装](references/layers.md)从透明 PNG 制作 PSD 和合成预览。保留可编辑原稿 |
| 已有工程或运行包 | 直接从故障帧、当前工程或认可版进入。按[素材清单与核对](references/Live2D素材清单与核对.md)查来源、漏件、网格、遮罩和同姿证据。只有运行包时先[核对运行引用](references/Live2D头肩制作规范.md#核对运行引用)，标出缺少的源层和编辑证据 |
| 网格、关键形和绑定 | 按[绑定与变形](references/rig.md)从当前网格和目标点计算位移，先核对局部与中间姿势，再在获准的可编辑副本中试装、重读和比形 |
| 眨眼、口型、转头或肩颈异常 | 用[头肩制作规范](references/Live2D头肩制作规范.md)与[制作细节](references/Live2D制作细节与完成前检查单.md)复现同一输入，查首次异常帧和最差帧。区别线色、源层轮廓、遮罩、变形和实际驱动 |
| 运动节奏、跟随及回正 | 按[动作编排](references/motion.md)核实模型的真实参数与范围，生成试播动作和采样表。播放时对照输入、实际参数和画面。头肩、身体、物理、面捕及目标端各自复测 |

## 运行包交回总线

从本技能目录运行 `node scripts/check-live2d.mjs --model "运行包/model.model3.json" --report "运行核对.json"`。工具以 UTF-8 写入新文件，拒绝覆盖旧报告。若有相邻总线，运行 `python -B ../daps/scripts/bus.py handback "运行核对.json" --source "运行包/model.model3.json"`。总线重新核对当前模型引用，止于待实播。基准、重开导出和解压包的比较另看子工具报告。只有本技能时直接使用报告。

## 交回结果

1. 返修前保留同姿基线。先定位最早出错的一层。只改线色时保护透明度、网格和 UV。改动结构后重新核对受影响的蒙版、关键形、组合动作及相邻帧。原失败动作重测后再回中性位。
2. 按[完成前检查单](references/Live2D制作细节与完成前检查单.md#三完成前检查单)保存项目自己的记录。把版本、输入、产物、故障帧、返修前后和未测项交回创作者或总线。分列文件核对、原生工程重开、官方编辑器往返、独立解压实播、目标端和创作者意见。脚本只报告所查范围。
3. 本目录的工具用 Node.js 22.15+，无需 Blender。仅在传入 `--cap` 复核设定集时需要相邻的 `character-reference`。工具不会代替编辑器绑定、原画补绘或实机验收。用户要求陪练或当前任务已开启时按 [Soul](references/soul.md) 讲解，默认关闭。
