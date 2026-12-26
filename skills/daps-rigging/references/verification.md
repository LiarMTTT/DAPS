# 绑定工具与复测

## 适用范围

从源码仓库根目录运行 `python -B skills/daps/scripts/bus.py plan rig` 或 `plan rig-check` 查看计划。总线只路由。下列工具在 Blender 5.3.1 独立后台进程上实测，采用局部 FK、同名控制骨到变形骨的世界空间复制变换、单位对象矩阵、单网格线性蒙皮。IK、NLA 叠加、驱动、形态键、布料和多修改器需按原依赖另作验证。

所有路径以接手时核实的项目版本为准。将项目测试根、临时目录、缓存和 Blender 配置指向本次独立批次，检查源件与输出目录的实际路径。脚本不操作用户当前打开的 Blender。使用 `--factory-startup --disable-autoexec --offline-mode`，不要把待测工程作为 Blender 启动文件。

## 建立绑定

在独立工程脚本里导入 [bind_copy.py](../scripts/bind_copy.py)。输入 `mesh` 应为本地、单用户、对象模式、无父物体、无约束、无修改器且无形态键和对象动画的网格。保留原选区的顶点组，组名不能占用骨名。为已有试绑建立新候选时，先单独保全旧文件与映射，再明确哪些数据可以在新副本上重新建立。

```python
from bind_copy import bind
ctrl, deform = bind(mesh, bones, rows, prefix="DAPS", max_influences=4)
```

- `bones` 为父骨在前的有序列表。第一项 `parent` 为 null，其余引用已有骨名。每项给出唯一 `name`、`group`、`side`、`role`、`head`、`tail`。角色左、中、右约定 1、0、−1。根可用 `origin` 或 `deform`，其他为 `deform`。骨头和骨尾是骨架空间中的三维点。骨长方向为局部 Y。
- `axis` 为骨架空间的局部 Z 参考方向。先投影到垂直骨长的平面，再与 `matrix_local` 第三列对照。缺省时参考全局 Z，近竖直时用负 Y。工作时宜显式给出，避免镜像侧翻转。形状 `widget` 可选 `ring`、`ball`、`diamond`，`radius` 为正数。
- `rows[i]` 是点号 i 到非零权重的字典，例如 `{"hips": 0.25, "thigh.L": 0.75}`。只允许变形骨，逐点总和偏差不超过 1e−5，每根变形骨应有实际权重。限额按交付目标设置。
- `bind` 在内存中建立两套骨架，不推测关节、不自动保存。控制骨用于编动作，变形骨约束指向同名控制骨。建立归零起止的测试动作，手动确认后以新名称保存。试绑可先用独立的合成面片和两根骨骼，确认归零姿势、控制骨运动与区域权重后，再用同一套检查核对目标网格。

## 准备 profile.json

UTF-8，`schema` 为 `daps.rig.profile.1`，`signoff` 为 null。以下字段来自该版工程与项目要求。不要从实际权重反推允许清单。

| 字段 | 如何取得 |
| --- | --- |
| `input_sha256`、`candidate_sha256` | 独立输入与候选 .blend 的完整 SHA-256 小写摘要，分别在保存完成后计算 |
| `object`、`controller`、`armature` | 同名输入与候选网格对象、候选控制骨对象与变形骨对象的实际名称 |
| `bones`、`vertices` | 建骨时的有序表与网格顶点总数 |
| `first`、`last`、`fps` | 首尾均包含，至少 3 帧。持续秒数为帧号差除以帧率，视频通常还展示一次末帧 |
| `max_influences`、`tolerance` | 每点允许的变形骨数和位置、矩阵误差限。按实际尺寸设定，正数且不超过 0.001。身高归一模型可先试 0.000002 |
| `regions` | 每项含唯一 `name`、非空点号列表 `vertices`、允许的变形骨名列表 `allow`。不重叠且覆盖所有点，过渡区列出两侧允许骨 |
| `holds` | 每项含独立 `name`、`vertices`、闭区间 `start` 和 `end`。默认 `fixed` 对比静置原点。模式 `floor` 另给世界高度 `z`。不要求固定时可传空列表，此时没有相关证据 |

模型需要相对某个中途姿势固定时，另记该时刻的参考坐标。地面检查只找低于给定高度的点，不能发现脚底悬空。支撑期还需看固定点位移。跨步或根运动按实际支撑段分别检查。

## 复开与交回

以下 PowerShell 示例的 `$source`、`$candidate`、`$profile`、`$out` 分别指向明确的输入、已保存的候选、同版清单和一个尚未创建的目录。事先把 `$env:BLENDER_BIN` 指向可执行程序。

```powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python skills/daps-rigging/scripts/rig_check.py -- $source $candidate $profile $out
if ($LASTEXITCODE) { throw "绑定检查未完成" }
python -B skills/daps/scripts/bus.py handback (Join-Path $out 'report.json') --source $source --candidate $candidate
```

[rig_check.py](../scripts/rig_check.py) 核对两个文件的静置坐标、点面连接、缝与锐边、平滑、材质槽名称与面分配、UV 层和钉选。材质节点、烘焙、外链贴图及其他自定义属性另查。随后检查父链、骨轴、约束、控制动作、区域和全帧位移。为保留动作原样，先记录整段动画，再仅在该进程内解除控制动作并清零。单独绕每根骨局部 Z 轴转 0.13 弧度，比较实际移动和本骨加全部子骨的权重范围。此项不能替代其他轴或极端组合测试。

- 读取输出中的 `report.json`、`profile.json` 和 `samples.json`。总线重查原件与候选的摘要和附件指纹，用 [rig_contract.py](../scripts/rig_contract.py) 从样本重算分区、影响范围、峰值与回零。文件版本错配、点序或 UV 变化等会中止检查。改网后先建立新映射。
- `needs_correction` 表示存在问题，按 `issues` 和 `examples` 返回对应点、骨或帧。`needs_visual_review` 表示自动检查范围内未报错。报告不签收，不能从退出码推定外观通过。
- 导出另选网格与变形骨架，排除控制器和辅助显示物。确认约束已经烘到实际通道。空场景验证网格、蒙皮、贴图、帧率与时长。遇到 UV 或法线拆点，按明确的顶点来源比较坐标和权重。记录目标软件实际播放情况、不可见区域及未验项目。

## 如何解释动作对照

固定同版静置形状、镜头、帧率、帧号和全部非目标参数。分别记录角度、顶点位移、接触和外观。比较同四点的另一条对角线时写明是重算的局部折角。若专门隔离布线因素，须固定骨架、配权和点面对应。若比较[重新绑定与原件](rebind.md)，两套骨架和权重正是被测变量。保留两端可重开文件或只读原件定位、摘要与独立练习工程，按同一静置点号和角色空间的动作意图比较。不能由不同骨架的同一局部欧拉角推断同姿势。

对照用 [skin_compare.py](../scripts/skin_compare.py) 单独记同点偏差、两端各自的动作幅度和回零。它不写网格，不改权重，不代替 rig_check、导出回读或人工签收。若两端完全不动，同点差也可为零，须先确认实际骨响应。布局、静置位置或来源不符时，不报告逐点复现分数。

测肘膝两侧的等权点，使用 [skin_bands.py](../scripts/skin_bands.py) 和[同截面取样方法](rebind.md)。原始面与临时三角划分分开记录。标明远端单骨或整条后代链。回放有延迟时先存首次读数，再刷新至稳定并倒序复核。姿势变化后，沿之前记录的面角与重心系数跟踪。

外观按[分关节复核表](joint-review.md)交回。同一张髋膝组合图分别记录腿根和膝盖。屈肘先看中段，抬臂要区分肩部轮廓和肩带是否参与。已有认可只适用于指定角色、部位和姿势。

按初始帧记录已有衣层交线，剔除共边等拓扑相邻误判。按原面号追踪首次新增、最多一帧和已改善帧，单列相同刚性变换造成的浮点抖动。相交线可能藏在衣层内部，零新增也可能漏掉初始就有的穿插或遮挡。用固定视角和局部特写核对。动过一处骨轴、权重或拓扑后，复跑所有受影响动作与导出回读。
