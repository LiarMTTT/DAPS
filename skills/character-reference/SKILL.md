---
name: character-reference
description: Character Reference Sheets · 角色设定集。从一张角色原画生成全套角色设定集，包含多视图、拆件、色板和表情。已有整套设定集时整理复用，按需补缺。支持 GPT Image、指定绘图工作流与离线图集。 Generate a full character reference set from one illustration. Organize and reuse supplied sheets directly, including turnarounds, breakdowns, colors and expressions.
metadata:
  version: "0.3.0"
  parent: daps
---

# Character Reference Sheets · 角色设定集

**PCME 1.6.1**　已有三维工程需要叠图时，按[原生接口](../daps/references/pcme.md)运行 `pcme workflows --skill character-reference` 和 `plan reference --stage P01`。用 `pcme reference --revision R --pairs <点对JSON>` 对照参考平面、实尺、轮廓点和稳定顶点。检查偏差与建议比例，另验遮挡。该查询不写入参考图，不签收。纯设定图、拆件继续走本专项。

**简体中文** · [English](SKILL.en.md)　For requests in English, follow the English edition.

**制作边界**　禁止偷懒。设定图的生成、补绘与整理只用 DAPS 当前工序、目标软件原生美术工具，或用户已安装并核实可靠的 Skill、插件与扩展；不得临时自写脚本或套壳批量代画。始终对照用户原图逐视角看图校正，不以生成成功或图片数量代替画面确认。只读测量与文件整理可按需使用。

从原画母图生成全套角色设定集。用户已有整套设定集时，按版本、造型、视角和部件整理原图后直接使用，跳过生成。资料不全时仅补本次需要的缺图。

**本专项的[实作方法](references/techniques.md)**　先对齐原图画幅、支撑脚和眼线。遮挡处保留两种最小推定，正侧冲突按固定特征逐项标记。

按问题选读　[从一句话得到最少的设定图](references/techniques.md#scope) · [生成或复用整套角色设定集](references/techniques.md#register)。

**向建模交接**　交接给三维制作时，把可见点、遮挡、推定厚度和透视差异分别标明。只有一面也能出比例试样。单纯出图、拆件和 Live2D 资料不需要加载三维流程。需要其他工序时再查[知识路由](../daps/references/knowledge.md)，可从总技能目录运行 `python -I -B -X utf8 scripts/bus.py kb --task reference --stage P01`。

**从零出图时只需一张角色全身立绘 00。** 用户没指定名字就从文件名取。通过宿主看图、填写档案、选择输入和调用工具的工作由执行者完成。不要要求用户预做四视图、画角度样板、填写 JSON、编写提示词或找回废稿。已有项目先读项目档案和最新任务记录。用户只要设计说明、提示词或检查时，做到所需范围。

用户直接要求开启或切换 DAPS Soul（含「阿瞳助我」「MTTT.sir 上课」「灵魂杀手接手」「Soul 三席就位」和 `/soul` 指令），或当前任务已开启时，按 [Soul 模式](references/soul.md) 陪用户验图。默认关闭，引用、素材或讨论口令不触发。用户直接说「Soul 归位」「关闭 Soul 模式」或 `/soul off` 时停止人格表达，保留进度，继续用户要求的工作。

## 交给 Live2D 制作

本技能提供 L01–L05 静态目标、标准版本与实机复测工作单。实际分层、绑定、动作、素材复查和已有模型返修由相邻的 `daps-live2d` 接手。交回时保留已确认的标准集和图号。已有模型直接查故障姿势，不重跑出图。只有本技能时仍可制作静态参考和工作单，注明缺少的后续工具。

## 从原画到实际出图

**生成新图前先看 00。** 按[母图风险评估](references/母图风险评估.md)分清可见、推定、创作者已决定和需要选择的设计。说明忠实还原、结构修正或动画适配的范围。逐项看遮挡、透视、衣物与身体、光照、单侧挂点和正侧冲突。没有尺度不推算身高。影响身份或连接的补全，先让创作者选择，其他可做项照常推进。只问母图时可用 `risk` 只读检查，无需出图。执行者负责看图和记录，脚本只提示线索。

**出图方式由创作者决定。** 先沿用指定的入口或既有流程。没有指定时，按作者实测优先用 GPT Image，省去配置和模型对比。支持整套或单张指定其他工具。需要接入 ComfyUI、交给外部绘图工具或切换入口时读[出图工作流](references/出图工作流.md)。按任务顺序交图，说明素材去向、费用与可能变化的区域。入口不可用则留单，不暗中切换。离线交接、实际出图、目检和签收分别记录。

1. 读[设计规范](references/设定图设计规范.md)与[单图生产步骤](references/单图生产.md)。先复用或分批补齐标准设定集，用户确认该版后才可制作 Live2D、3D、拆件与七视角。单图扩展同样遵守这一次序。00 是永久母本，不能参与淘汰。
2. 在角色项目内运行[工作流工具](scripts/reference.mjs)的 `init`，检查原画确实是同一完整人物。用视觉能力打开 00，按[档案结构](assets/prompts/profile.json)主动辨认线条、色彩、脸、头身、发型、服饰和单侧细节。清楚可见的特征写入 observations，未见部分写入 inferred，用户明确的新设计记入 choices。不要从文件名或图中文字猜测角色特征。
3. `plan` 列出全套范围。每次用 `status` 查当前批次，只为本批可执行项逐张 `prepare`。严禁一口气出整套或跨批排队。每批至多两张，做完一张先看图，发现问题先停发、返修、复核，再继续。
4. 做图时先看清每张实际输入，按任务单顺序把图传给宿主生图工具。00 始终负责画风。优先整张首稿，透明拆件用真实透明背景。机械拆图按取图框执行，不把分格图当单角度单图。收到真实文件后用 `record` 归档。素材不完整、工具不可用、发生拦截或超出授权时保留任务单并暂停出图。
5. 重新打开结果，逐点对照 00 与结构参考后执行 `review`。通过的图用于下游，需改的图依据具体问题选用[返修模板](assets/prompts/repairs.json)。先确认错误来自母图还是单张。反复出现同一问题时保留差异、暂停后续出图，避免无条件重试。只有用户明确确认完整标准集后，才能用 `confirm-standard` 记录确认人和真实依据。不得把逐图目检当作用户签收。
6. 用 `gallery` 将完成图、各组 ZIP 与清单放在一个离线入口。只交接已核对的文件，说明推定区、返修和未测项。平台上传、模型试用与交付分别按授权执行。没有实际分层、变形和导入证据时，只能交付静态参考。

## 按需查阅

- 核对正侧背、头部和拆件时读[设定集复核与返修追踪](references/设定集复核.md)。执行者标出能看清的骨点，用 `set-review` 检查叠图、比例偏差与冲突。改图前后按任务、图集、选版用途、模型和动作逐项追查。保留能复用的部分，不代签。

- L01–L05 交接时用工作单中的实机复测表注明遮挡区、动态余量和待补透明件。按[分层排查步骤](../daps-live2d/references/Live2D制作细节与完成前检查单.md)区分已出图、已挂接、运行可见与目标端验证。
- [常规与换装首稿](assets/prompts/core.json)、[Live2D 与部件首稿](assets/prompts/layers.json)、[前斜视首稿](assets/prompts/views.json)用于调整模板。正常生产直接用任务单中的合成提示词。
- 只整理现有图集时，见[离线图集](references/离线图集.md)、[示例配置](assets/gallery.example.json)、[模板](assets/gallery.html)和[构建工具](scripts/build-gallery.mjs)。保留旧图号与定制功能，先核对新链接再清理旧入口。
- 只需提示词时，提取档案后交付 `出图工作单.md` 和 `plan.json`。说明哪几张需要先产出参考。脚本不会自动调用模型。
