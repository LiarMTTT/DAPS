# 从标准头模拟合角色脸型

此入口对应 `base-identity`，只写入 `head`。只能使用用户选定的原头副本和设定。身体、共享绑定与接颈不随脸型求解。眼口与下颌保留造型自由，按局部几何和表情复查。目标混合或头身已焊接时停止写入。

只在当前任务指定的头身配对和本地可编辑副本上做。先核实项目的母图、已选设定、头模版本、原表情和各身体档位。没有合适头模就保留缺口。角色数按独立设计计，表情差分、算法版本、身体档位和原型均不能充当第二位角色。

## 读图与配准

1. 母图决定神态，头部设定补正面、斜侧和两侧，表情页单独校验开合。先确认是否同一版本、同一角色和同一表情。为每张图记录原像素坐标、朝向和遮挡。发顶高于颅顶，无法从图确定的发厚、镜头和身高要列为估计。
2. 一次定义眼裂内外角、主睫毛、上睑弧、下睑、虹膜中心、眉弓、鼻尖、唇缝、颏尖和下颌转折。左右按角色自身命名。侧面轮廓只约束可见的分量。被发束遮挡的位置降低权重或留空。保留部分未参与求解的点，另用指定高度与投影轮廓的交点比较下颌。三维顶点会随曲面和视角进出剪影。
3. 固定同一正交相机、无发模型和表情。眼口的开合用作者原键单独控制。原材质、灰模、线框可切换。颜色差异另记。把造型判断、插值误差和接颈误差分栏记录。

## 本地数值工具

[fit_identity.py](../scripts/fit_identity.py) 适用于左右对称、中性脸、近似正交的分件头。输入为 NumPy NPZ 和两个 UTF-8 JSON。独立运行只依赖 Python 与 NumPy，输出目录应在已核实的任务目录内且尚不存在。

```powershell
python -B scripts/fit_identity.py --fit-target head --mesh $mesh --plan $plan --grid $grid --out $newFolder
```

- 网格 `p` 是局部坐标米制的 N×3 Basis，`edges` 是按原顺序保存的 E×2 整数索引。角色左侧为 +X，前方为 −Y，上方为 +Z。新拓扑或不同基础形状先重做对应，禁止沿用旧点号。
- 计划的 `schema` 为 `daps.identity.1`，`fit_target` 必填 `head`。`basis_sha256` 用 `fingerprint(p,edges)` 计算。`source_blend` 和 `references` 分别记录源件与所选图稿的 SHA-256。`origin_mm` 选在对称面上，所有求解点为 `1000*p-origin_mm`。`locked` 为颈口等保护点索引。`support_mm` 的四行分别为外下界、内下界、内上界、外上界，每行 XYZ。X 方向对称，锁区在外界之外。
- 每个 `cameras` 条目有 `axes` 两个正交单位向量，分别指向画面右和下，另有 `pixels_per_mm` 与 `origin_px`。投影为 `origin_px + pixels_per_mm * axes @ point_mm`。每个 `measurements` 条目给出 `vertex`、`label`、`camera`、`xy_px`、`weight` 和 `role`。看不清的一轴填 `null`。先定好测量和留检分组，检查点不参与求解。
- `base` 为共同控制点，至少约束三轴。`joint` 补充不同视图或重复观察，由联合解通过 Huber 权重降低矛盾观察的影响。`check` 只读出残差。误差按可见坐标分量计算，不能从少量标记推断角色已获认可。
- `cage_shape`、`cage_origin_mm`、`cage_pitch_mm` 定义从 X=0 起的半边三次 B 样条控制笼。`smooth_mm` 规定高斯核的 XYZ 宽度。关键点法以主标记为核中心，局部保形法另惩罚原边向量和离散拉普拉斯坐标的变化，联合解再加入多视图约束。各方法都保留中心线左右对称。
- 网格配置 `size`、`step_mm`、`center_mm` 定义三轴采样数量、步长和局部中心。控制笼覆盖全部活动区域，边缘留足两个网格间距。输出 `solve.json` 为装入前的读数，`solve.npz` 为控制点及预估坐标。体积方向检查是抽样。发现翻折先核侧深符号、权重、影响范围与矛盾点，不能只追正面残差。

## 装入独立工程

用 [fit_identity_blender.py](../scripts/fit_identity_blender.py) 的 `place` 放到原骨架前，原形态键会先计算。将两个脚本所在目录加入 Blender 后台进程的模块路径。`head` 是已匹配的本地副本，`method` 为 `cage`、`landmarks`、`surface`、`multiview` 之一。 `source` 指向只读原件，`body` 为需要保护的身体对象，确实没有时才用 `None`。`regions` 给出 `neck`、`eyes`、`mouth`、`jaw` 四组原网格点号。颈口及相邻一圈锁定，其他三组按实际眼口和下颌连通面登记，检查边长、面积和法线变化。

```python
from fit_identity import fingerprint
from fit_identity_blender import place
from fit_source import coords
import numpy as np

p = coords(head.data.vertices)
edges = coords(head.data.edges, 'vertices', 2, np.int32)
if fingerprint(p, edges) != plan['basis_sha256']:
    raise ValueError('需重新核对基形和对应关系')
with np.load(result, allow_pickle=False) as a:
    layer, scope = place(head, 'FIT · face', a['size'], a['step'],
                         a['center'] + plan['origin_mm'], a['grid_'+method],
                         fit_target=plan['fit_target'], protected_object=body,
                         protected_vertices=regions, source=source)
```

一次只开一个候选。强度 0 应回原头，1 对应拟合头。三次插值会跨格影响颈口，锁点所支持的控制点也要锁定。换体型时按档位核对基础网格、颈端差异和头位。只有已证明脸部同点序、仅头位平移且接颈差异完全在锁区内，才可按平移量搬控制笼。控制笼对象跟随头对象的对象级放置，避免单独移动其中一个。

保存单个候选及返回的 `scope` 测量记录，在独立后台进程关闭自动执行并重开候选。用 [reopen_blender](../scripts/fit_scope.py) 核对 `scope`、原件、候选，将返回值作为同版报告的 `fit_scope`。核实正、侧、斜视与表情回零。锁区偏移、口腔外露、眼球或下颌错位立即退回原件。

## 重开、表情与交回

- 从新进程重开保存件。逐一核实原始顶点、边面、面角 UV、材质分配、原图字节、原形态键、骨架、眼骨、权重与原动作曲线。测量各方法的求解、装入、复测耗时，人工标点、调整与重绑分开记。没有重绑时报告 0 次，未知工时不估填。
- 正面、斜侧与左右侧复看，试左右视线、半眨、闭眼、微笑、张嘴和回零。检查眼线下的虹膜露出、眼皮穿插、牙舌、唇缝、局部面积压缩，以及颈口各面角法线。用真实骨架复测低头往返。若关闭或重开表情轨，检查时间线上实际键值。持续损伤表情或轮廓时退回原头，记录需重建的局部。
- 同一角色、原绑定、原图嵌入、分件头、四法对照，可按 [identity_report.py](../scripts/identity_report.py) 的 `daps.identity-fit.1` 格式交回。报告和同目录的证据 JSON、离线页均需同版。证据包括计划、保存前指纹、重开实测、四种方法与原型的统一测量、重绑记录。总线用 `handback <回执> --fit-target head --source <原件> --candidate <候选>` 核对独立的源件、候选与附件摘要。仅记技术复核，身份、动作、美术、目标端与再分发由各自证据决定。
