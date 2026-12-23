# Retopology · 拓扑优化

**简体中文** · [English](techniques.en.md)

只比较同版、同对象的编辑前后状态。控制网以四边面为主，非引擎用途非必要不留三角面。已有资产以保护形态、点序和有效成果优先。

[判断新三角和缺陷从哪一步出现](#edit) · [绕活动边界规划局部边流](#flow) · [分开处理过密控制笼与输出预算](#density) · [一次只换一处连接](#patch) · [按位移场复查形态键迁移](#keys) · [同骨同姿比较折角和截面](#pose)

<a id="edit"></a>

## 判断新三角和缺陷从哪一步出现

**工序**　`topology-check`　**阶段**　`P08` `P04` `P12`

**做法**　保留编辑前后的控制网快照。按稳定顶点映射比较有序面环、三角面集合、开边与非流形候选。分别开关细分和三角化，定位是源面改变、修改器求值还是显示划分。

**复查**　对照受影响区的面数差、连接差和原有三角位置。即使总数不变也查对角线和保护区。核实设计开口、法线、UV 和形态键。

**失败处理**　没有稳定映射时只报告两版现状。重面、内面转网格纠错，布线变差另建试片。

**本地配套**　[edit-check.md](edit-check.md) · [edit_check.py](../scripts/edit_check.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="flow"></a>

## 绕活动边界规划局部边流

**工序**　`topology-plan`　**阶段**　`P03` `P04` `P07`

**做法**　眼口沿开合方向围环，肩肘膝沿伸展侧保弧长，压缩侧逐步减带。衣层只在贴合段比对下层变形方向。把极点和转线移出主折线、眼角和剪影峰。

**复查**　沿边界走一圈，查边数、朝向、锚点、接缝与形态键影响区。列出每条新增环要改善的动作。

**失败处理**　没有清楚的形变收益就先保留原网。活动区必须改点序时先约定迁移与回零对照。

**本地配套**　[operations.md](operations.md)

**研究对照**　[P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01)

<a id="density"></a>

## 分开处理过密控制笼与输出预算

**工序**　`topology-plan`　**阶段**　`P08` `P14`

**做法**　找回应用细分之前的可编辑笼，按部位画出剪影、关节、键、UV 边界和可减密区。先在平缓低变形区试一条环带。输出端有三角要求时保留独立副本及对角线。

**复查**　同镜头看剪影、高光和远近变化，重算实际导出面量、材质和变形。比较原件与输出件的骨、键和法线。

**失败处理**　若轮廓漂移或关键键失效，恢复该区域。优先减少不可见重复层或另设输出分支。

**本地配套**　[operations.md](operations.md)

**研究对照**　[P00-K-PRO-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-pro-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-D-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-01) · [P14-D-GEN-02](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-02) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="patch"></a>

## 一次只换一处连接

**工序**　`topology-trial`　**阶段**　`P08` `P04` `P07` `P14`

**做法**　固定选区边界与保护点，保存原样，再做一份只改内部对角或一条环带的候选。需要增删点时记录显式新旧映射和对应面角，按同一骨架与姿势比较。

**复查**　重开副本后查边界、相邻法线、UV 接缝和工作形态键。属性校正只能作为插值辅助，必须看实际格线与烘焙。

**失败处理**　发现锁区移动、局部翻折、图案滑移或形态键丢失就退回原样。把几何和权重试验分两次做。

**本地配套**　[patch.md](patch.md) · [optimize.py](../scripts/optimize.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P09-K-GEN-01](../../daps/references/library/04-拓扑与表面/P09-UV、纹理与烘焙.md#p09-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="keys"></a>

## 按位移场复查形态键迁移

**工序**　`key-compare`　**阶段**　`P12` `P08` `P14`

**做法**　同构时核对顺序和语义锚点，逐键比较相对基形的位移。异构时按显式表面映射采样原位移，并分别核权重和接缝两侧，列出未覆盖点。

**复查**　对照零值、半程、单侧、双侧、张口与微笑组合。按点位与最坏偏差记录残差，单独列出锁区。

**失败处理**　未映射点不能填零计为通过。错误集中在口角或眼睑时先查跨层投影，限制到同一表面重配，保留原键。

**本地配套**　[keys.md](keys.md) · [key_compare.py](../scripts/key_compare.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-D-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-d-pro-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P12-T-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-t-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01)

<a id="pose"></a>

## 同骨同姿比较折角和截面

**工序**　`pose-compare`　**阶段**　`P11` `P04` `P08` `P13`

**做法**　用同一动作、局部坐标、点面对应和采样时间对照新旧走线。记录关节两侧边长比、截面和折角变化，保留第一次异常的前后帧。

**复查**　负重、弯曲中段、极值和回零都要看。比较峰值所在位置，确认问题没有移到邻环。

**失败处理**　候选与原件若同时塌陷，先排除骨轴或权重。差异只出现在候选时撤回这一处连接，保留其余已验区域。

**本地配套**　[pose.md](pose.md) · [pose_compare.py](../scripts/pose_compare.py)

**研究对照**　[P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P15-K-PRO-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-pro-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)
