# Mesh Repair · 网格纠错

**简体中文** · [English](techniques.en.md)

诊断不改网，试修限获准范围和独立副本。扫描输出给出候选，需从实际连接和设计用途判断。

[把合法边界和真正坏面分开](#scan) · [限定误焊风险并回看表面](#repair)

<a id="scan"></a>

## 把合法边界和真正坏面分开

**工序**　`mesh-check`　**阶段**　`P08` `P03` `P04` `P06` `P07`

**做法**　全显当前检查对象，分别列出单面边界、没有相邻面的孤立边、超过两面共边、绕序冲突与异常顶点。将眼口、袖口、发片薄边列为设计候选，逐边追踪是否闭合到预期端点。再看退化面、重复面、内部隔板与自交。

**复查**　用剖切、单侧显示和法线方向复看命中点，区分贴身的独立衣层与同件相穿。对照源面编号及求值结果，记录未覆盖项。

**失败处理**　只有轮廓重叠时换视角或看截面。无法判断开口用途时保留边界，只交回定位。新增三角和走线问题转拓扑检查。

**本地配套**　[repair.md](repair.md) · [mesh_review.py](../scripts/mesh_review.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="repair"></a>

## 限定误焊风险并回看表面

**工序**　`mesh-fix`　**阶段**　`P08` `P03` `P04` `P06` `P07`

**做法**　在独立副本按缺陷分批。只合并确认同源的重复点，合并阈值按当前尺度和有效最短间隙试定。内部面先隔离两侧壳，再局部移除多余面并重连，最后检查法线。

**复查**　比较操作前后的连通块、边界环、面角 UV、键映射和锁区。转动高光检查布尔口、细褶与薄片，重新运行原诊断。

**失败处理**　设计开口闭合、唇缝粘连或非目标层变化就撤回该批。缩小到点对或局部边带，不全局并点。

**本地配套**　[repair.md](repair.md) · [mesh_review.py](../scripts/mesh_review.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-D-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-d-gen-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)
