---
name: character-modeling
description: Character Modeling · 角色建模。角色特化的手工建模。直接从零起网或续做头脸、身体、手足、发束、服装和配饰，支持角色返修、素体拟合与通用建模配合。 Build or edit characters by hand, including heads, bodies, hands, feet, hair, clothing and accessories. Combine with base fitting and general modeling as needed. 支持 PCME 角色局部、发束和保护区复测。
metadata:
  version: "1.1.0"
  parent: daps
---

# Character Modeling · 角色建模

**简体中文** · [English](SKILL.en.md)　For requests in English, follow the English edition.

**PCME**　已接入时优先走[原生总线](../daps/references/pcme.md)。从本专项目录运行 `python -I -B -X utf8 ../daps/scripts/bus.py pcme workflows --skill character-modeling`，再用同一总线的 `plan <工序> --stage <Pxx>` 确认权限。`model` 在 P02–P08 可试改现有网格，独立发束用 P06 的 `hair-model`。先用 `hair-study` 查连通与 UV 岛，复选目标，试算通过后提交候选，运行 `handback`。`character-review` 按源件选区比对前后位移，`hair-review` 在局部 Z 轴取三个截面。遇到多束或分叉就缩小选区，保留未决处。P12 只对照形态键，P14 只回查交接，仍须看同尺视图和受影响动作。

**制作边界**　禁止偷懒。头脸、身体、发衣等造型与拟合要对照原图和当前可编辑工程；一次拟合只选头脸或身体，锁住另一侧。使用 DAPS 已有且适用的能力、目标软件原生美术工具，或用户已安装并核实可靠的 Skill、插件与扩展。不得自写临时脚本或套壳调用来整件造网格、按公式或坐标表批量改点拟合。DAPS 自带的只读测量和明确限定用途的局部工具按文档使用；每步看图校正，计数和工具成功不代替造型验收。

用当前宿主的原生工具手工制作角色。可从空场景起网、从素体拟合结果续做，或修改已有模型。核对选区后逐片挤出、桥接、调截面，放回整身检查轮廓。需要时与[通用建模](../daps-general-modeling/SKILL.md)混用，沿用同一尺度和锁区。

[眼口内壁](references/techniques.md#mouth) · [身体关节](references/techniques.md#hinge) · [手足](references/techniques.md#grip) · [发束](references/techniques.md#strand) · [服装](references/techniques.md#cuff) · [肌肉布线](references/muscle-flow.md)

**本专项的[实作方法](references/techniques.md)**　根据输入先做可撤回的比例试样。用同尺灰模、转角和接触姿势定大形，返修先隔离目标与锁区。

按问题选读　[只有一句话时先定辨识点](references/techniques.md#intent) · [单图定相机，多图判冲突](references/techniques.md#camera) · [头体衣发一起定大形](references/techniques.md#mass) · [斜侧眼裂塌陷与纹理脸](references/techniques.md#face) · [先查实际改到哪一束](references/techniques.md#hair) · [拆分左右键并验证组合](references/techniques.md#expression)。

**造型与分件**　先按实尺确认辨识点、要改的部件和不能动的部位。多张图冲突时保留各自视角和不确定区。返修后先对照目标本身，再核整身轮廓。角色部件由本专项直接建模，拟合和纠错按需配合。需要其他工序时再查[知识路由](../daps/references/knowledge.md)，可从总技能目录运行 `python -I -B -X utf8 scripts/bus.py kb --stage P06 --skill character-modeling`。

先读取项目的设计目标、参考、当前工程和续接记录。用任务单写明角色用途、目标平台、可改范围、造型依据、动作与交付要求。缺少关键参考时先标出未知处，做可回退的局部试样。

详细阶段、头颈布线、动作测试和字段化工单见 [建模执行规范](references/建模执行规范.md)。需要逐项检查、生成维护页面或写工具时读取 [结构化规范](references/建模执行规范.json)。JSON 是编号条目的数据源，Markdown 说明如何执行和记录，不另建同内容的清单。

用户直接要求开启或切换 DAPS Soul（含「阿瞳助我」「MTTT.sir 上课」「灵魂杀手接手」「Soul 三席就位」和 `/soul` 指令），或当前任务已开启时，按 [Soul 模式](references/soul.md) 陪用户验收模型。默认关闭，引用、素材或讨论口令不触发。用户直接说「Soul 归位」「关闭 Soul 模式」或 `/soul off` 时停止人格表达，保留进度，继续用户要求的工作。

收到生成网格、旧工程或需要继续投入的高密模型时，优先用 `daps-mesh-assessment` 判断哪些部件值得沿用，再决定 P02 的起点。把已知和计划的所有形态键区域纳入检查。到 P08 前需要改善走线时交给 `daps-topology-optimization`，带上原接口、允许选区、保护区与目标动作，P11–P13 复查实际驱动。

## 起步与造型复核

已有同基形的双侧键和左右拆分键时，可在本技能目录用[左右键重组检查](scripts/check_split.py)只读核对。将示例对象和键名换成当前工程的实际名称。

~~~text
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/check_split.py -- character.blend --object Head --whole Smile --left Smile_L --right Smile_R
~~~

工具计入形态键的顶点组遮罩，以对象局部坐标报告最大重组偏差、最坏点和重叠区域。已有工程容差时可传 `--tolerance`，未传时不自动判合格。仅适用直接相对同一基形的键。双侧数值吻合仍须查看左右单开、叠加、回零和实际驱动。

- 没有可用底模、只有一句描述或一张图时，从[无现成模型的起步流程](references/character-start.md)做比例试样，先展示最影响辨识度的角度。不要让初学者自行凑齐素材。总线入口为 `plan character-start`。
- 角色轮廓、发型研习、分件层次和返修归属由本技能判断。按[角色造型复核](references/character-review.md)把反馈落实到左右、对象、具体范围与保护视角。手工局部操作或拟合交回后，先核实际改动，再把分件放回同一角色复看。总线入口为 `plan character-review`。只要求检查时保持只读。

初次使用时，可用[两片四边面练习](assets/first-review.html)演示怎样选对返修对象。用户无需先做练习。总线 `plan character-start --start image` 从单图进入，其他起点见总线帮助。

在本技能目录用独立后台进程复核已保存的前后版本。把示例名替换为实际对象名，`--target` 和 `--protect` 可重复，报告使用本批次的新文件路径。

```text
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/check_targets.py -- before.blend after.blend --target Front --protect Back --report check.json
```

[部件核对工具](scripts/check_targets.py)按同名对象比较局部基础网格。先查名单与点序变化，再看保护区、漏修及范围外改动。对象增删或重铺时要重建映射。变换、修改器、形态键和材质变化单独复核。没有看到实际画面前，不能据此判断造型通过。

## 制作路线

**自动化建模铁则 · 有图先叠图，按实尺开工。** P01 在起网或续修前把核准稿叠入软件的对应视图，按全身实际尺寸配准。头发、服装和鞋履在同一素体上验证全身落点和局部造型。保留可切换的参考与无遮挡视图，换角度核深度。没有实尺时先注明临时比例，取得尺寸后重核。

**自动化建模铁则 · 不进游戏引擎时，非必要不使用三角面。** 可编辑控制网优先四边面。必要的局部例外记录位置、理由和变形复查结果。已有源件保留原版，禁止一键全模转面。求值、渲染或测量时的临时三角划分单列。游戏引擎需要的三角化在导出副本上按目标验证。

1. 沿 P00–P15 的依赖推进。每阶段先确认输入，再做小步修改，用固定视角和可复现动作检查，留下证据。未通过时按该阶段 `rollback` 返回。
2. P02 先确定头身比、面部特征、剪影和衣发大形。每次操作后看正、侧、背、斜视与需要的顶视或仰视。局部技术检查通过不代表造型已获认可。
3. 头脸可从单片四边面沿眼裂起网，也可在来源清楚、许可适用的标准素体上局部拟合。两条路线都按 H01–H09 检查眼口真实开孔、颧侧连接、颌颈三道线、耳根、眼窝后壁与口腔对应。保留中性基形与修改前副本。
4. 生成模型在 P02 先对齐造型。取得可编辑网格后逐件检查，能用的素体直接续修。P03 从中性唇缝往里查，已有内壁沿原连接拟合，破损只补缺口，缺失才另建。同步查眼窝、衣口和鞋内。P08 复查连接和分件，P09 用当前面组拆 UV、补纹理，P11–P13 重测所需动作。只有截图时保留为外形参考。
5. 身体、掌足、头发和衣物按活动范围留真实接口与余量。肩、腋、袖窿、袖管和衣身面流一起看抬臂与屈肘。形态键锁定点序后做中间值、极值及回零，查局部驱动是否叠加。
6. 交付时分别记录静态网格、视觉比形、动作、干净导入与目标端结果。只有实际做过的检查才能写通过，视觉签收由负责人决定。

## 局部制作与返修

标准素体路线可用[素体拟合专项](../daps-base-mesh-fitting/SKILL.md)登记原版、试体型、定身高与关节中心。每次拟合只选头脸或身体其中之一，锁住另一侧；头身接口在单侧结果复核后另行检查，不能用身体参数带着脸一起改。再把接缝、表情和动态风险交回当前角色工单。跨模板沿解剖标记重建对应，不沿用点号。

通用建模提供可混用的几何操作、UV 交接和 Blender 检查工具。角色局部建模可直接在本专项完成。

P08 确认拓扑后，把同版工程、原面映射、材质层和保护区交给 `daps-uv-texture`。P09 的试展开、新绘与局部补绘分别记录。P10 复查底色和材质，涉及变形的部位回到 P11–P13。已有贴图只需补绘时先核实原件与采样层，避免重复拆分。

P11 先从[骨骼与蒙皮](../daps-rigging/SKILL.md)取得同版骨架、关节轴与顶点归属。分开记录动画控制骨和导出变形骨。逐关节检查对侧、腰部和鞋底，再用同动作对照上臂与衣层。遇到结构阻碍回到 P04 或 P07，形态修正另走 P12。缺少专项时仍按上述范围用原生工具复测。

P11 需要控制器时，先确定[动画、UE 或 VRC 预设](../daps-rigging/references/presets.md)，三套都带四肢 IK。P13 按用途分别用[主动作与迁移](../daps-animation/SKILL.md)和[物理调试](../daps-physics-tuning/SKILL.md)。进入动画或物理项目必须动骨全开，不得只用部分或擅改原配置。对照主控、蒙皮和解算输出，保留同一时刻的对照，再检查输出。

## 执行边界

模拟人工建模从已核对的真实起点逐步操作。首次造型用原生网格工具逐处建立并查看。DAPS 已有工具仅在文档限定的局部用途内复用已核对的操作；新的轮廓、转折和形体拟合逐处做、逐处看片。禁止临时自写脚本或套壳批量生成形状、改点拟合来代替现场美术，禁止事后补写分步过程。参考品仅作观察时，不提取发片、材质或贴图移入角色。

手工路线先按[形体判断](../daps-general-modeling/references/form.md)确定转折、负形和反证角度。P06 先按[角色造型复核](references/character-review.md)确定主束分组、遮挡与刻意留白，再按[发型实作](references/hair-modeling.md)处理原网格。在实尺头身上看完整主弧与双侧走向，主形成立再拆梢、细化并交接 UV 与随动。P07 先看服装受力和鞋楦。设定决定造型，指定的教程与成品样本供研究做法。主形不合格就回到对应部件，不得以技术检查或后续包装消除用户的否决。

保留人工可检查的中间形态、选区与返修。可重复编辑仅限 DAPS 已有工具的明确用途和原生工具中已逐处验证的局部操作，不能扩大为整件造型或跨部位批量拟合。不得用一次整模生成或只看点边面数量代替造型判断。对现有工程先保存可退回版本，不覆盖源件。外部技能、工具或资产可按项目需要引用，其存在不表示已安装、获得许可或通过生产验证。

## 发束选区与实作

修发束前可用[只读范围检查](scripts/strand_scope.py)核实连通与共享关系。在本技能目录运行，名称和从零起算的编号按同版工程替换。

~~~text
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/strand_scope.py -- hair.blend --object SideMesh --seed 7 --protect 26
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/strand_scope.py -- hair.blend --object FrontCurve --spline 0
~~~

网格的 `--protect` 可重复。若目标点与保护点连通，按显式选区限定操作。传统曲线另看样条数、共享数据、倒角与收尖对象。报告仅列风险，节点生成、实例、修改器和发束实际归属另查。没有发现共享数据也要对照原图与邻层。

## 发型建模

角色发型先按[造型复核](references/character-review.md)确认分组和具体目标。局部起网、适配或返修时按[发型建模规范](references/hair-modeling.md)进入对应操作。实尺叠图后，先单显决定轮廓的主束。沿前缘、中线、后缘走完整段，低模中依次定走向、宽度与截面朝向，左右侧各自看，再开邻层和细分。先解决无意的折角、突缩与扭转，再分叉、加发饰和展开。返修回到原投诉的那一束证明变化。

- 需要选连续面、分片、扎发或披发时读[成品对照](references/hair-examples.md)。只观察商业原件时读[网格、UV 和材质层](references/hair.md)。
- 只查发束走向、分层或复核改前改后时读[逐束复核](references/hair-review.md)。正背面或局部测点吻合不能替左右侧签收。只量了邻束、仅改了别处或看不到目标时，保留未解决。
