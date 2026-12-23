# 逐束复核

只看图时先报告可见的异常，不推断背后几何。可读网格时，先做下面的检查，测量用来定位。仅诊断不动工程。获准返修再按[建模规范](hair-modeling.md)在副本局部重做。

## 看哪一排

1. **找同一束。** 固定头身、姿态和原稿机位，先看问题出现的角度，再关饰品和散丝。单击或隔离受到质疑的发尖，从尖往根回溯实际纵列，再从根反向找回来。轮换显隐贴脸短束、耳前长瓣、颈侧卷、耳后长束。记录角色左右、前后层、主弧、接触、回卷和分叉。对象名、UV 岛和材质名不够定位。
2. **识别哪一种错误。** 关修改器看低模控制排，同时看前缘、中线、后缘。切换前后相邻排，沿局部发流看横排是否翻转、拧动或夹扁。对照两侧、斜前、斜后，恢复邻束查遮挡。最后开回求值层，查加厚、细分、镜像、绑定改变了什么。换姿态另记结果。
3. **找第一个变化。** 锚点对但包络有折角，先查纵边。双边一起偏向同一边，先查中线。双边相向夹紧又突然分开，先查宽度。沿束看截面连续却在侧面收窄，先查朝向与遮挡。只有开邻片才出现断线，先找发生遮挡交替的两束。单束从根到梢画不通时，别先调纹理。
4. **复查变化。** 在同机位、同层、同束比较修前修后，明确哪一排真的变了。先复核主束从根到梢的双边、中线、截面及邻层，最后再看耳廓可见范围。耳侧露出的面积不能说明长瓣是否顺畅。只在一侧有图时，另一侧可检查自洽，原画相似度记未知。特别留意左右点序可以相反，禁止套另一侧的起边。

## 在 Blender 独立回读

有真实网格时可用 [hair_review.py](../scripts/hair_review.py) 辅助。它从保存过的副本读取数据，不创建或改写网格。编辑中的起片直接看控制网。使用同一对象模式、可见视图层、公制、世界 Z 朝上，正背面沿 Y 看。若项目轴向不同，先对齐观察基准或用[正交轮廓工具](../../daps-general-modeling/references/shape-review.md)，不要移动原角色。运行环境、缓存和日志指向当前项目的测试目录。

在技能目录运行，路径与对象名换成自己的。用 `--inventory` 核对视图层里的可见网格、拓扑摘要和当前帧。`plates` 列出场景里的图像空物体，包含已隐藏的，记录是否打包及当前可见性。相机背景、外链目录与其他场景另查。用 `--locate` 找一个起排。带计划运行可读当前版本，加旧文件时按同一计划比较。

```text
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P scripts/hair_review.py -- current.blend --inventory
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P scripts/hair_review.py -- current.blend --locate Lock.L
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P scripts/hair_review.py -- current.blend --locate Lock.L 1
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P scripts/hair_review.py -- current.blend plan.json
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P scripts/hair_review.py -- current.blend plan.json before.blend
```

读标准输出中以 `DAPS_HAIR ` 开始的 JSON。

### 从一张面找起排

1. 不填面号时，先看 `control_z_mm` 与 `evaluated_z_mm`。前者读原控制网，后者包含骨骼等修改器在当前帧的结果。两者相差很大时先核对单位和绑定。选佩戴截面用后者，不要把高度差当作穿插。`high_candidates` 和 `low_candidates` 只列靠近上下边界的四边面。扎发、卷束、封闭体或大网格在现场直接指认目标面。
2. 填入控制网面号，核对 `corners` 和 `adjacent`。每条边给出一种可能的横向延展。用视图确定哪条边横跨发流、哪一面朝梢。看 `choices` 中的起排 `seed` 和第一条边朝梢的面 `face`。若要把前缘统一放在第 0 列，整排倒序时改用 `reverse_face`，仍朝同一端。要反向追向发根，应另选横边另一侧的面。
3. `three_rows` 只说明能否接出三排，`first_step_z_mm` 只说明该边第一步的高差。发根有时先抬起越过发冠，之后才沿头侧垂下。不要用“第一步必须向下”筛选。看 `ends` 区分开边、闭环、非四边面、分支、循环与搜索上限。遇到 `local_limit` 只得到了部分排。闭环还须自己标对侧列。大面跨多束就截取所需的连续列并重新找第一条边的邻面，不把全排当作一瓣。绕头一周的方向也可能追得很长，见[认错发流的例子](hair-examples.md#沿控制排复看一次弯曲)。
4. 先回到控制网验证三排。再把包括起排的实际排数填进 `rows`。在分叉前停下，下一段另选。两侧独立做。若左侧某排从后缘到前缘，右侧从前缘到后缘，先给两边统一标记，不能把同一列号直接叫作后缘。

### 写复核计划

以下用虚构的对象名和高度演示输入格式。先定目标区、姿态和层，左右各自确认真实对象，选覆盖收窄前、变化处与之后的实际高度。

```json
{
  "schema": "daps.hair.review.1",
  "frame": 1,
  "targets": [
    {"part":"耳前主瓣","side":"left","object":"Lock.L","heights_mm":[1415,1405,1395,1385,1375]},
    {"part":"耳前主瓣","side":"right","object":"Lock.R","heights_mm":[1415,1405,1395,1385,1375]}
  ]
}
```

- `part` 写相同的用途，`side` 用角色自身的 `left`、`right` 或真正居中的 `center`。同一组内每侧一项。单侧任务照实填一侧，另一侧列入未测。检查两侧都选了什么，不要把一个整头的范围重复填两次。
- `heights_mm` 为严格递减的世界高度，至少三处。按同一姿态的求值三角面逐层切，按真实边连接。只有一段才读 `span_x_mm` 和 `span_y_mm`。后者是沿 Y 的侧视跨度。多段、共面边、分支、重叠切线或未命中均不合并，保留原读数和原因。分叉前后另选主支，不得跨空隙或删掉不利结果。
- 整个对象太大时，可给目标加 `"region":{"face":14,"attribute":"part_id","value":3}`。从真实面 14 出发，只取指定整型面属性值内的连续共边区域。去掉 `attribute` 和 `value` 则取这一面所在的共边连片。仅支持原网格与求值网点数及有序面表相同的情况。单片连进整头时要先追局部横排。
- 要查弧度、转面或卷束，对每个目标加 `"band":{"seed":[8,9,10,11],"face":12,"rows":6}`。可不填高度。起排从一边沿横向逐点选到另一边，按实际相邻顺序记控制网顶点号。面 12 在第一条边的发梢侧。6 排含起排，至少三排。闭环不要重复首点，另加 `"closed":true,"opposite":2`，以本排第 0 列和第 2 列标同一对特征边。数字只示范格式。
- 有 `region` 或 `band` 时同一目标还要填 `topology_sha256`，值从本版本 `--inventory` 的 `objects` 取。先重认选区，不能仅凭摘要断言同一束。四边面沿对边追排，遇到极点、三角面、分叉、方向不唯一时到此为止，保留未测处。可分段重选或改看真实截面。跨来源、重拓扑或改变点序后重新定位并独立测量，不能用旧面号直接对比。

## 读结果与决定下一步

| 记录 | 能说明什么 | 还要查什么 |
| --- | --- | --- |
| `band.rows` | 控制网原始局部形状经对象世界变换的测量，不含形态键、骨骼变形和细分。排号从 0 开始。中线用每排点的均值近似，`step_mm` 为到上一排的距离 | 排距不同会影响转角。比较同一区间和弧长，避免把疏密差误作折痕 |
| `turn_deg`、`rail_turn_deg`、`max_turn_deg`、`column` | 中线、两条标记边和最急纵列的三维转角及所在列。端排缺相邻段时留空 | 中线顺而某边急折时，定位这一列和前后一排。端部设计硬角、分叉和邻束遮挡另查 |
| `chord_mm`、`rise_mm`、`twist_deg` | 横排投到垂直于中线的平面后，标记两端的弦长、垂直于弦的起伏范围、扣除路径转弯后相对上一排的有向扭角 | 弦长不是弧长，开放片的起伏不是实体厚度。扭角需列方向一致，弯曲与扭转分别看。返回方向不唯一时分段 |
| `band.narrow`、`narrow_y` | 在连续有效读数中定位相对收窄后又展开最明显的一段。用两侧峰值中较小者作分母，保留两峰和谷的索引、相对降幅 | 低模的法截面弦与求值后的水平切片是两次观察。发绳、回卷、造型转折可能有意收窄，空值也不证明顺滑 |
| `comparison.targets` | 控制网与求值网按整个对象或指定区域比较。`band_changed` 单查选中控制排。`sections_changed` 在整项可比时给出截面差异。`cuts` 分列双方都有单段的高度、读数变化的高度与未决高度。跨度相同也可能整段平移 | 对象变、选中排未变时复查目标。拓扑、姿态、范围或读数不一致时先重选或复测。空值和 `unresolved` 保持未决 |

工具保留输入摘要、遮缺原因和未测侧，输出不含可重建的完整点面表。它不判断原画相似度、真实遮挡、穿模、法线、权重或主观质量。用[轮廓采样](../../daps-general-modeling/references/shape-review.md)的 `coverage` 看边界点实际落到谁身上。另看控制网、投影、邻层和实材质。`partial` 表示存在未测项，`inspect_views` 表示可带读数看图。两者均不代签。

[核心测量](../scripts/strand_profile.py)与[测试样例](../scripts/test_hair_review.py)可用纯 Python 独立检查。
