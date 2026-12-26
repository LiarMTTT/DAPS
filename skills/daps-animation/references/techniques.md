# 3D Animation · 三维动作

**简体中文** · [English](techniques.en.md)

曲线与重定向采用本技能现有实现。研究对照用于补充关节、接触、表情与跨端回读边界。

**进入项目**　进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。

**方案边界**　除非用户明确允许，严禁提出或制作顶点动画，包括逐帧改点、形态键序列、VAT 和网格缓存。只为主控编排动作。动骨交给宿主实时解算，定姿时维持自然重力并继续回稳。

[从接触事件排关键姿势](#curve) · [跨比例迁移动作](#reach) · [全开动骨核对主动作](#play) · [验证交付动作的时间与落点](#playback)

<a id="curve"></a>

## 从接触事件排关键姿势

**工序**　`animate`　**阶段**　`P13` `P12`

**做法**　分别标左右脚接触窗、重心转移和制动时刻。支撑时固定接触区，腾空时释放。挥手用前臂转动带掌面，腕部换向，拇指对掌和各指张合分开排。保留可编辑主控曲线。

**复查**　原速看片，检查脚底、重心、肩肘腕、指根到指尖和收手的先后。用实际受权指骨相对掌骨或前一节的转动排除被动跟转。

**失败处理**　只改发生错误的相邻关键帧和切线。重心错误回到关键姿势，不能用附加抖动掩盖。

**本地配套**　[verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py) · [motion_windows.py](../scripts/motion_windows.py)

**研究对照**　[P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="reach"></a>

## 跨比例迁移动作

**工序**　`retarget`　**阶段**　`P13` `P11` `P05`

**做法**　先对齐源与目标的单位、朝向和参考姿态。分开转移骨旋转、根位移与手脚目标。以肩或髋为局部原点按有效链长换算，再用地面或道具锚点约束接触段。

**复查**　支撑窗内固定落脚处，检查不同鞋跟下的离地高度。末端距离与肘膝弯曲投影分开量，另查手掌朝向和握持点。

**失败处理**　够不到时先调整根轨迹、肩胯姿势或接触时间，不能无记录地拉长骨骼。方向错回查参考轴。

**本地配套**　[verification.md](verification.md) · [motion_curves.py](../scripts/motion_curves.py) · [motion_windows.py](../scripts/motion_windows.py)

**研究对照**　[P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="play"></a>

## 全开动骨核对主动作

**工序**　`motion-check`　**阶段**　`P05` `P11` `P12` `P13`

**做法**　重开独立副本，确认全部原始动骨均在解算。按相同时间对照控制器、变形骨与各链输出，跟踪脚、手、眼、嘴和根部，检查支撑、转向和插值中点。

**复查**　每次着地重新取锚点，分开看水平漂移、陷入和悬空。按腕指相对转角与姿势查手势。动骨全开，区分移动收势和约定回零。

**失败处理**　从控制曲线、绑定输出和动态响应中找出最先偏离的一项，记录部件和帧段。无法确认原配置完整运行时报告阻塞，不重配。

**本地配套**　[verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py) · [motion_windows.py](../scripts/motion_windows.py)

**研究对照**　[P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="playback"></a>

## 验证交付动作的时间与落点

**工序**　`motion-check`　**阶段**　`P14` `P15`

**做法**　记录源片段范围、帧率、根运动方式及步点。在空工程重导后用相同秒数匹配接触点，逐项核对导入器的重采样、骨树和约束烘焙。

**复查**　并排看时长、接地、握持、表情和循环末端。缩放错误先对照静置身高与根轨迹。涉及性能时在同一机器和同一画面自行比较，区别曲线采样率与实际播放速度。

**失败处理**　若源正确而输出错，仅重导有问题的片段，保留源曲线。目标端未试播时单列待验。

**本地配套**　[verification.md](verification.md) · [motion_check.py](../scripts/motion_check.py)

**研究对照**　[P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P15-K-GEN-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-k-gen-01) · [P15-T-01](../../daps/references/library/06-输出与维护/P15-交付、复开与回归.md#p15-t-01) · [P12-D-PRO-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-d-pro-01)
