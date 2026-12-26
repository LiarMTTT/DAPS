# Mesh Assessment · 网格体评估

**简体中文** · [English](techniques.en.md)

把判断和试修分开。仅评估时使用已有证据，无法操作副本就明确未试。

[比较局修和重做的总成本](#budget) · [评估网格结构和形变](#accept) · [从一处关节判断能否保形重铺](#salvage)

<a id="budget"></a>

## 比较局修和重做的总成本

**工序**　`assess`　**阶段**　`P00`

**做法**　按头、身、衣、发列出可直接用、需补齐和不确定部分。对每条路径分别记录造型偏差、复用前提、会失效的贴图、键、绑定与目标端测试。

**复查**　使用同一镜头和同一动作评估。计入隐蔽部件的返工和已认可表情的重做，不把报告工时当报价。

**失败处理**　证据不足时给出最影响决策的小试验和不确定项，先保留可用的分件。

**本地配套**　[intake.md](intake.md) · [decision.py](../scripts/decision.py)

**研究对照**　[P00-K-PRO-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-pro-01) · [P04-D-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-pro-01) · [P06-D-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-d-pro-01)

<a id="accept"></a>

## 评估网格结构和形变

**工序**　`assess`　**阶段**　`P02`

**做法**　按选区、部件或整件统计面数、面型、密度、边界和连接关系。对照控制网和修改器结果，检查弯折处布线和装配间隙。角色检查指缝、袖腋、发根和领口是否粘死。观察遮挡后的背面和可活动空间，区分错形、粘连与仅贴图错误。

**复查**　静态物件对照同尺轮廓和接缝，活动件在目标姿势检查变形与回零。已有权重用现成副本，粗模才考虑临时旋转试姿。已有自动分件时单独统计头身接口、面型和 UV 重排成本，不套生成工具案例的面额。

**失败处理**　局部粘连只列相关部件重铺，主形持续偏离则给出保留比例参考、重做局部与整件重建的差别。

**本地配套**　[intake.md](intake.md) · [geometry.md](geometry.md) · [assess.py](../scripts/assess.py)

**研究对照**　[P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P02-K-PRO-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-pro-01) · [P02-D-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-d-gen-01) · [P02-T-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-t-01) · [P09-D-PRO-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-d-pro-01)

<a id="salvage"></a>

## 从一处关节判断能否保形重铺

**工序**　`assess`　**阶段**　`P08`

**做法**　区分控制网、求值结果和导出三角。盘点每个形态键的活动区、边界和可映射锚点，选择最坏弯曲点与一段平缓区对照。

**复查**　单点试验用于查原因和估算成本。全身按相同分区对照原问题、相邻带与平缓对照区。先查焊接、跨缝边流、突然收线和左右试弯。底模确认后再核对权重及键映射。逐侧复播起弯、中段、极限、组合和回零，定位最先起棱及最严重的边。

**失败处理**　评估中止于明确的成本差异。缺映射、越界或关键表情不可复现时退回可编辑源，改提分件替换或保留。

**本地配套**　[geometry.md](geometry.md) · [assess.py](../scripts/assess.py) · [review.md](review.md) · [review.py](../scripts/review.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01)
