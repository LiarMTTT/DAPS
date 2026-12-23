# General Modeling · 通用建模

**简体中文** · [English](techniques.en.md)

[从整体形体到局部结构](#block) · [开孔后补面](#cut) · [复核轮廓与空隙](#form-proof)

<a id="block"></a>

## 从整体形体到局部结构

**工序**　`mesh`　**阶段**　`P02` `P03` `P04` `P05` `P06` `P07`

**做法**　对照尺寸和参考搭出整体体块，定轮廓、截面和厚度，再用挤出、桥接、内插、倒角等操作做结构。重复件可以用镜像或实例。混合建模时保留约定的接口与锁区。

**复查**　换方向比对轮廓，量配合边、壁厚和装配间隙。可动件检查开合两端和中途的干涉。

**失败处理**　回到最后一个可用截面，先改尺度或轮廓，再细分。不要连带修改已经对齐的相邻件。

**本地配套**　[form.md](form.md) · [mesh_guard.py](../scripts/mesh_guard.py)

**研究对照**　[P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P02-D-PRO-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-d-pro-01) · [P02-T-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-t-01)

<a id="cut"></a>

## 布尔和开孔后的局部补面

**工序**　`mesh`　**阶段**　`P08`

**做法**　保留未应用的切割体与控制网。只在副本比较切口，沿缺口重接短边和针状面，顺高光方向布窄支撑环。补口腔等设计开口时先确认真正需要封闭的位置。

**复查**　复查邻面方向、极点、截面和受光，开关细分看夹痕。分别比较原网和求值面型。

**失败处理**　对角线造成夹痕时改用手工分带连接。操作影响原有键、接口或锁区就恢复切口前版本。

**本地配套**　[failures.md](failures.md) · [mesh_guard.py](../scripts/mesh_guard.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="form-proof"></a>

## 在同一比例下复核轮廓与空隙

**工序**　`shape-review`　**阶段**　`P02` `P03` `P04` `P05` `P06` `P07`

**做法**　锁同一正交标尺、轴向和原点，分别描目标外轮廓与邻层负形。按原工件确定局部关键点，记录最宽、最窄、切向转折和未覆盖部分。

**复查**　用反侧或侧后视图排除遮挡。对比同尺前后图和各截面，最坏位置单列，防止平均值掩盖局部错形。

**失败处理**　姿势、画幅或同名对象对不上先重配准。只保留能按同一基准复现的差异，不以脚本数值代签。

**本地配套**　[shape-review.md](shape-review.md) · [shape_review.py](../scripts/shape_review.py)

**研究对照**　[P01-K-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-gen-01) · [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01)
