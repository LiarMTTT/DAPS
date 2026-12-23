# 模拟人工建模实作方法

先选最小部件与允许操作。普通物件按自身轮廓和结构判断。以下均为局部手工实作与测量方法，不能用批量脚本代替手工造型。

[先放体块，再铺受力面](#block) · [眼眶回折和口腔内袋](#mouth) · [在伸展侧留长度，在压缩侧留空间](#hinge) · [补掌弓、虎口和足弓](#grip) · [只动指定的一束](#strand) · [沿版型做衣片和挂点](#cuff) · [布尔和开孔后的局部补面](#cut) · [分辨发底、主束和渲染层](#study) · [核对发束共用关系与截面扭折](#strand-proof) · [在同一比例下复核轮廓与空隙](#form-proof)

<a id="block"></a>

## 先放体块，再铺受力面

**工序**　`mesh`　**阶段**　`P02`

**做法**　用单片和少量截面建立主转折。把容易粘合的指缝、袖腋和衣身分开，保留可编辑控制网。只在无依赖的试块比较体素草模与非破坏细分的效果。

**复查**　关掉细分和材质，对照三向剪影、背侧厚度与负形。换成最终平滑方式再看棱线。

**失败处理**　细分后塌陷时调整支撑边和弧线。已有权重或键时，停止对整件做体素重采样。

**本地配套**　[form.md](form.md) · [mesh_guard.py](../scripts/mesh_guard.py)

**研究对照**　[P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P02-D-PRO-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-d-pro-01) · [P02-T-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-t-01)

<a id="mouth"></a>

## 眼眶回折和口腔内袋

**工序**　`mesh`　**阶段**　`P03`

**做法**　沿眼裂或唇线找连续边环。实体眼在眶缘向内折出一圈遮缝壁。口腔沿口裂向内逐圈挤出，预留牙舌活动空间。将极点移离上睑中段与口角主折线。

**复查**　单侧显示检查内壁绕序和眼角漏隙。侧看半闭眼、张口与闭唇，确认角膜或牙齿没有穿出。

**失败处理**　先恢复正确的外边界，再调内折深度与局部走线。贴片五官不以开洞作为默认步骤。

**本地配套**　[cavities.md](cavities.md)

**研究对照**　[P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P03-K-PRO-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-pro-01) · [P03-D-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-d-gen-01) · [P03-D-GEN-03](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-d-gen-03) · [P03-T-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-t-01)

<a id="hinge"></a>

## 在伸展侧留长度，在压缩侧留空间

**工序**　`mesh`　**阶段**　`P04`

**做法**　以关节弯曲面标出外弧与内窝。在外侧增加分担弧长的边带，往内侧逐渐收束，把转线和极点放到低形变区。三圈对一圈只作为试片之一。

**复查**　用局部枢轴试弯，比较外弧是否拉平、内侧是否叠层和中段截面是否突然变细，回零查接缝。

**失败处理**　内窝挤成一团时先减少拥挤的环。折线始终偏离骨点时交绑定核对轴心。

**本地配套**　[muscle-flow.md](muscle-flow.md)

**研究对照**　[P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P04-D-GEN-02](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-d-gen-02) · [P04-T-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-t-01)

<a id="grip"></a>

## 补掌弓、虎口和足弓

**工序**　`mesh`　**阶段**　`P05`

**做法**　掌心先做横纵两道弧，再从斜向拇指基座桥接虎口。分配指根环时保留屈曲空间。脚与鞋帮先沿足背和前掌支撑线定截面，再沿鞋口收束。

**复查**　用实际握柄观察指尖和虎口，检查松手状态。鞋帮在脚踝旋转与踮脚时复查脚背和鞋底。

**失败处理**　腕口数量不同先设计过渡带，避免强拉指缝凑数。鞋跟单独保形，脚的原网不要为穿鞋永久裁去。

**本地配套**　[form.md](form.md)

**研究对照**　[P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P05-D-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-d-gen-01) · [P05-D-GEN-02](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-d-gen-02) · [P05-T-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-t-01)

<a id="strand"></a>

## 只动指定的一束

**工序**　`mesh` `hair-model`　**阶段**　`P06`

**做法**　用耳屏和发根标出目标。在保存副本用 strand_scope.py 查共享数据或保护点连通。网格片单显连通范围，按根、中、梢几道截面逐段挤出并调转面。曲线优先调本束控制点半径与倾斜。开比例编辑时限定连通区域。

**复查**　关掉参考看发底漏缝，恢复其他层看遮挡。对照左右、侧后与仰视，检查耳后、脸颊及共享截面的其他发束。

**失败处理**　单束改宽却带动邻束时撤回。先拆分需要独立的曲线数据，或固定共享截面只改局部半径。目标与保护层连在一起就显式限定选区。

**本地配套**　[hair-modeling.md](hair-modeling.md) · [strand_scope.py](../scripts/strand_scope.py)

**研究对照**　[P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P06-T-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-t-01)

<a id="cuff"></a>

## 沿版型做衣片和挂点

**工序**　`mesh`　**阶段**　`P07`

**做法**　依肩缝、袖窿、领口和折线排出边带，保留内外层独立边界。可选布料试样先检查缝合边配对和法线，再从起始状态顺序解算。金属扣优先试稳定三点或独立骨挂接。

**复查**　在抬臂和弯腰下核对腋下净空、翻领内侧和扣件刚性。确认接缝没有跨层粘死，三点挂接不会因三点趋于共线而翻转。

**失败处理**　领口抖动先回查裁片长度、碰撞厚度和初始相交。扣件拉扁改用独立变换，保留原面与纹样。

**本地配套**　[refinement.md](refinement.md)

**研究对照**　[P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P07-D-GEN-03](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-d-gen-03) · [P07-D-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-d-pro-01) · [P07-T-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-t-01)

<a id="cut"></a>

## 布尔和开孔后的局部补面

**工序**　`mesh`　**阶段**　`P08`

**做法**　保留未应用的切割体与控制网。只在副本比较切口，沿缺口重接短边和针状面，顺高光方向布窄支撑环。补口腔等设计开口时先确认真正需要封闭的位置。

**复查**　复查邻面方向、极点、截面和受光，开关细分看夹痕。分别比较原网和求值面型。

**失败处理**　对角线造成夹痕时改用手工分带连接。操作影响原有键、接口或锁区就恢复切口前版本。

**本地配套**　[failures.md](failures.md) · [mesh_guard.py](../scripts/mesh_guard.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="study"></a>

## 分辨发底、主束和渲染层

**工序**　`hair-study`　**阶段**　`P06`

**做法**　只读记录发底包覆、主发束路径、挑丝遮挡与材质分层。通过共点、共边、岛和重复位置识别看似连在一起的层，沿根中梢量截面。

**复查**　去掉材质和高光，确认分束是否仍成立。曲线检查导向与变形依赖，网格检查实际纵边。

**失败处理**　无法确认结构时保留两种假设，用原创单束试片验证，避免把别人的母网当生产件。

**本地配套**　[hair.md](hair.md) · [hair_flow.py](../scripts/hair_flow.py)

**研究对照**　[P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P06-D-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-d-gen-01) · [P06-D-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-d-pro-01)

<a id="strand-proof"></a>

## 核对发束共用关系与截面扭折

**工序**　`hair-review`　**阶段**　`P06`

**做法**　用 strand_scope.py 核实原网连通范围，或检查样条、倒角和收尖对象是否与邻束共用。网格量测固定起点、终点与两侧纵边，用 hair_review.py 与 strand_profile.py 对照根中梢的宽厚、截面朝向和纵边转角。

**复查**　只问共用关系时，核对同一数据块的使用者、受倒角和收尖影响的对象后即可结束。查扭折时，对照两侧斜视与近乎垂直于截面的视角。投影变窄但实际厚度稳定时先判遮挡。

**失败处理**　路径跳到邻束、截面分叉或点序变化时重新取样。真折点先顺主弧，再微调扭转和尖端。

**本地配套**　[hair-review.md](hair-review.md) · [strand_scope.py](../scripts/strand_scope.py) · [hair_review.py](../scripts/hair_review.py) · [strand_profile.py](../scripts/strand_profile.py)

**研究对照**　[P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P06-T-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-t-01)

<a id="form-proof"></a>

## 在同一比例下复核轮廓与空隙

**工序**　`shape-review`　**阶段**　`P02` `P03` `P04` `P05` `P06` `P07`

**做法**　锁同一正交标尺、轴向和原点，分别描目标外轮廓与邻层负形。按原工件确定局部关键点，记录最宽、最窄、切向转折和未覆盖部分。

**复查**　用反侧或侧后视图排除遮挡。对比同尺前后图和各截面，最坏位置单列，防止平均值掩盖局部错形。

**失败处理**　姿势、画幅或同名对象对不上先重配准。只保留能按同一基准复现的差异，不以脚本数值代签。

**本地配套**　[shape-review.md](shape-review.md) · [shape_review.py](../scripts/shape_review.py)

**研究对照**　[P01-K-GEN-01](../../daps/references/library/01-设计与造型/P01-比例与相机配准.md#p01-k-gen-01) · [P02-K-GEN-01](../../daps/references/library/01-设计与造型/P02-粗模与造型定稿.md#p02-k-gen-01) · [P06-K-PRO-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-pro-01) · [P07-K-GEN-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-gen-01)
