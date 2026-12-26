# Retopology · 拓扑优化

**简体中文** · [English](techniques.en.md)

角色重拓扑从[在高模表面重铺全身底模](rebuild.md)开始。保留源件、形态与功能。新底模按解剖和动作重新组织点序，局部编辑才按原选区及锁点限制操作。控制网以四边面为主，非引擎用途非必要不留三角面。

[在高模表面减面重建并保留细节](#density) · [沿轮廓和动作规划主环与转线](#flow) · [判断新三角和缺陷从哪一步出现](#edit) · [局部试片一次只换一处连接](#patch) · [按位移场复查形态键迁移](#keys) · [同骨同姿比较折角和截面](#pose)

<a id="edit"></a>

## 判断新三角和缺陷从哪一步出现

**工序**　`topology-check`　**阶段**　`P08` `P04` `P12`

**做法**　保留编辑前后的控制网快照。按稳定顶点映射比较有序面环、三角面集合、开边与非流形候选。分别开关细分和三角化，定位是源面改变、修改器求值还是显示划分。

**复查**　对照受影响区的面数差、连接差和原有三角位置。即使总数不变也查对角线和保护区。核实设计开口、法线、UV 和形态键。

**失败处理**　没有稳定映射时只报告两版现状。重面、内面转网格纠错，布线变差另建试片。

**本地配套**　[edit-check.md](edit-check.md) · [edit_check.py](../scripts/edit_check.py) · [flow-check.md](flow-check.md) · [joint-check.md](joint-check.md) · [flow_check.py](../scripts/flow_check.py) · [joint_check.py](../scripts/joint_check.py)

**研究对照**　[P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P08-T-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-t-01)

<a id="flow"></a>

## 沿轮廓和动作规划主环与转线

**工序**　`topology-plan`　**阶段**　`P03` `P04` `P07`

**做法**　在高模表面标出轮廓、折线和接触边界，贴面铺四边面带。眼口沿开合围环，肩胸接腋背，骨盆接腿根，肘膝留出外伸内折的空间，腕踝接到手足与指趾。平缓长段逐步收线。衣层只在贴合段比对下层变形。

**复查**　全身沿主环穿过每个留片接口，核实连续皮面焊接共边、布线方向和间距统一。按批注逐区查面形、疏密、周边回归、细分高光及试弯中段与极值。全身底模确认后再还原形态键。局部返修保护原有键、锚点和边界。

**失败处理**　跨层贴错先隔离目标再投射。折痕或剪影峰出现夹点时移动极点和转线。局部试片只证明该处效果。

**本地配套**　[rebuild.md](rebuild.md) · [body-flow.md](body-flow.md) · [flow-check.md](flow-check.md) · [joint-check.md](joint-check.md) · [flow_check.py](../scripts/flow_check.py) · [joint_check.py](../scripts/joint_check.py)

**研究对照**　[P03-K-GEN-01](../../daps/references/library/02-头脸与身体/P03-头脸与表情预演.md#p03-k-gen-01) · [P04-K-GEN-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P08-K-GEN-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-gen-01)

<a id="density"></a>

## 在高模表面减面重建并保留细节

**工序**　`topology-plan`　**阶段**　`P08` `P14`

**做法**　保留原高模，在高模表面贴面重铺低面数底模。角色默认覆盖全身，明确局部时只在指定边界内施工。按主环和动作分配密度。用几何保留轮廓、接触和活动折线，按目标把微细起伏回投或烘焙。单独的导出预算在输出副本处理。

**复查**　原问题区、邻接带和原本均匀区分开追踪。查密圈过渡、尖扇、极点集中及关节单边折角。必要时给关节加线，逐区复验后算整件与外形层预算。固定机位切换高模、未细分底模和细分预览，查截面、细节、接缝和试弯。全身底模确认后再还原形态键，复核变形和实际输出。

**失败处理**　减面目标未达、仅改局部或丢失细节时，回到高模重排密度与细节承载方式。保护功能内层和接口，单列未迁移的依赖。

**本地配套**　[rebuild.md](rebuild.md) · [rebuild-check.md](rebuild-check.md) · [rebuild_check.py](../scripts/rebuild_check.py) · [body-flow.md](body-flow.md) · [flow-check.md](flow-check.md) · [joint-check.md](joint-check.md) · [flow_check.py](../scripts/flow_check.py) · [joint_check.py](../scripts/joint_check.py)

**研究对照**　[P00-K-PRO-01](../../daps/references/library/01-设计与造型/P00-立项与验收.md#p00-k-pro-01) · [P08-K-PRO-01](../../daps/references/library/04-拓扑与表面/P08-拓扑与网格纠错.md#p08-k-pro-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-D-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-01) · [P14-D-GEN-02](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-d-gen-02) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="patch"></a>

## 局部试片一次只换一处连接

**工序**　`topology-trial`　**阶段**　`P08` `P04` `P07` `P14`

**做法**　固定选区边界与保护点，保存原样，再做一份只改内部对角或一条环带的候选。需要增删点时记录显式新旧映射和对应面角，按同一骨架与姿势比较。

**复查**　重开副本后查边界、相邻法线、UV 接缝和工作形态键。属性校正只能作为插值辅助，必须看实际格线与烘焙。

**失败处理**　发现锁区移动、局部翻折、图案滑移或形态键丢失就退回原样。把几何和权重试验分两次做。

**本地配套**　[operations.md](operations.md) · [patch.md](patch.md) · [optimize.py](../scripts/optimize.py)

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
