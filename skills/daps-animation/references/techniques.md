# 3D Animation · 三维动作

**简体中文** · [English](techniques.en.md)

曲线与重定向采用本技能现有实现。研究对照用于补充关节、接触、表情与跨端回读边界。

[从接触事件排关键姿势](#curve) · [跨比例迁移动作](#reach) · [先复播主动作再拆附件](#play) · [验证交付动作的时间与落点](#playback)

<a id="curve"></a>

## 从接触事件排关键姿势

**工序**　`animate`　**阶段**　`P13` `P12`

**做法**　先标接触、压低、离地和落稳时刻，再排重心与手脚目标。在支撑段固定接触锚点，转向和反转处查看曲线切线。用 motion_curves.py 评估中间值，面部动作另排开口与闭眼重叠区。

**复查**　逐帧检查方向反转、足底滑移、手部穿插和表情突跳。区分有意停顿与切线造成的停滞，保留原始时间轴。

**失败处理**　只改发生错误的相邻关键帧和切线。重心错误回到关键姿势，不能用附加抖动掩盖。

**本地配套**　[verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py)

**研究对照**　[P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="reach"></a>

## 跨比例迁移动作

**工序**　`retarget`　**阶段**　`P13` `P11` `P05`

**做法**　先对齐源与目标的单位、朝向和参考姿态。分开转移骨旋转、根位移与手脚目标。以肩或髋为局部原点按有效链长换算，再用地面或道具锚点约束接触段。

**复查**　逐帧比较支撑脚世界位移、手与把手距离、关节可达和极向翻转，检查不同鞋跟下的落点。

**失败处理**　够不到时先调整根轨迹、肩胯姿势或接触时间，不能无记录地拉长骨骼。方向错回查参考轴。

**本地配套**　[verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py)

**研究对照**　[P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="play"></a>

## 先复播主动作再拆附件

**工序**　`motion-check`　**阶段**　`P05` `P11` `P12` `P13`

**做法**　禁用次级跟随，独立重开动作副本。按同一秒数比较首尾、支撑段、转向、关键姿势与插值中点。跟踪脚、手、眼、嘴和根部，不只比较已有关键帧。

**复查**　检查鞋底漂移、关节折角、曲线超调、表情组合和循环接点。逐层恢复跟随后再找第一帧分歧。

**失败处理**　全关仍错查曲线或绑定。仅叠加出错时保留已通过的主动作并交具体附件和帧区间。

**本地配套**　[verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py)

**研究对照**　[P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="playback"></a>

## 验证交付动作的时间与落点

**工序**　`motion-check`　**阶段**　`P14` `P15`

**做法**　记录源片段范围、帧率、根运动方式及步点。在空工程重导后用相同秒数匹配接触点，逐项核对导入器的重采样、骨树和约束烘焙。

**复查**　并排看时长、接地、握持、表情和循环末端。缩放错误先对照静置身高与根轨迹。涉及性能时在同一机器和同一画面自行比较，区别曲线采样率与实际播放速度。

**失败处理**　若源正确而输出错，仅重导有问题的片段，保留源曲线。目标端未试播时单列待验。

**本地配套**　[verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py)

**研究对照**　[P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P15-K-GEN-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-gen-01) · [P15-T-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-t-01) · [P12-D-PRO-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-d-pro-01)
