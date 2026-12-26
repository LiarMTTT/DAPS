# Rigging & Skinning · 骨骼与蒙皮

**简体中文** · [English](techniques.en.md)

新绑定依 presets.md 和 verification.md 选骨架。复用既有模型时保留原轴、约束、控制层和静置姿势。对照两版时按[分关节复核表](joint-review.md)记录各自值得保留的部位。

[先定受力中心再传权重](#center) · [区分轴心误差、跨区权重和体积损失](#volume) · [在接触区复核权重串层](#layer) · [回读导出骨与影响数](#export) · [从同一原骨派生用途预设](#profile)

<a id="center"></a>

## 先定受力中心再传权重

**工序**　`rig`　**阶段**　`P11` `P12` `P05` `P04`

**做法**　独立重绑先隔离中性网格和目标答案。按骨盆、肩带、肘膝弯折、掌指与踝的标志布置关节，在正侧面复核深度。控制与变形分层。沿自然弯曲方向定极向。先分开侧胸、内臂、腋底与指间的候选骨，再沿各自表面渐变。眼、牙、硬鞋跟指定刚性跟随。

**复查**　自然垂手、单抬肩与过肩三姿跟同一对点。肘膝分两侧读 20%、50%、80% 权重线，手腕和前臂分别试转。单侧转动后看对侧和锁区。独立练习先保存工程、骨位、权重和输入摘要，再对照作者。

**失败处理**　单骨就折错时先核局部轴、父级和静置矩阵。重新生成绑定仅在独立副本保留生成源与旧控制器。

**本地配套**　[verification.md](verification.md) · [rebind.md](rebind.md) · [joint-review.md](joint-review.md) · [bind_copy.py](../scripts/bind_copy.py)

**研究对照**　[P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P11-D-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="volume"></a>

## 区分轴心误差、跨区权重和体积损失

**工序**　`rig-check`　**阶段**　`P04` `P11`

**做法**　保持全套动骨运行，先查主控是否实际带动目标骨。统一空间输入、点序和机位，逐点扣除各自初始位置。沿肘到腕分段读表面扭转。需归因时分别试骨心、权重、骨内分段、混合方式和驱动键，每试一项恢复并复测。

**复查**　对照静置、半程、极限、组合及回零的原始边线与轮廓。分列控件输入、骨的净转角和皮肤位移。腿根过渡与膝前弧线、膝窝折叠分开看。屈肘先看中段的肘尖和肘窝。肩部轮廓与肩带联动分开验。位移差只量复现程度。查原边与求值三角线、骨架中线、单侧牵连、锁组及辅助骨重复变换。

**失败处理**　保留已认可的部位。单项试改后复查相邻关节和组合姿势，出现退步就回退该次改动。骨位、蒙皮均合理但仍折成直角时，用相同动作交局部拓扑试片。

**本地配套**　[verification.md](verification.md) · [rebind.md](rebind.md) · [joint-review.md](joint-review.md) · [skin_compare.py](../scripts/skin_compare.py) · [skin_bands.py](../scripts/skin_bands.py) · [rig_check.py](../scripts/rig_check.py)

**研究对照**　[P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P11-D-PRO-02](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-pro-02) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="layer"></a>

## 在接触区复核权重串层

**工序**　`rig-check`　**阶段**　`P05` `P07` `P12` `P13`

**做法**　先看作者保存的衣装、遮罩、驱动和修改器顺序，保留原始面号。分开观察身体和各层。权重传递只选同侧、同层和同部位，腋窝与并腿处查朝向和原面。硬件、牙与鞋跟单查。

**复查**　逐一抬臂、握持、踮脚、转头和开口。固定面内重心系数比较两层的骨配比和位移。初始接触、新增交线、遮罩后双方保留、最终画面可见分列。面号对数与越界点数分别统计。

**失败处理**　先辨认设计贴合与可见故障，不自动撑开。确认传错层再回退权重并缩小面组。静置版型和解算跟随分别交对应专项。

**本地配套**　[verification.md](verification.md) · [rebind.md](rebind.md)

**研究对照**　[P05-K-PRO-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-pro-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P12-K-GEN-01](../../daps/references/library/05-绑定与运动/P12-形态键与变形修正.md#p12-k-gen-01) · [P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="export"></a>

## 回读导出骨与影响数

**工序**　`rig-check`　**阶段**　`P14`

**做法**　对照原绑定、输出副本和空场景重导，核骨名、父级、轴、单位和最大影响数。仅在目标明确要求时，在副本限制变形组影响数，清理微小权重并归一化。

**复查**　保存截断前后的同帧差异。查零权重顶点、保护组、手脚接触、扭转辅助和面部骨。

**失败处理**　源件正常而重导异常时先查导出骨集合与坐标变换。仅目标端异常时核导入截断与重定向设置。

**本地配套**　[verification.md](verification.md) · [rig_check.py](../scripts/rig_check.py)

**研究对照**　[P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-D-GEN-02](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-gen-02) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-K-PRO-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-pro-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)

<a id="profile"></a>

## 从同一原骨派生用途预设

**工序**　`rig-presets`　**阶段**　`P11` `P14`

**做法**　固定原绑定和单位，为目标按需建立动画、UE 或 VRC 独立工作副本。显式映射主干、肢体、手脚 IK、极向、附加骨与导出层，不用案例骨数反推当前角色。

**复查**　分别拖动控制器，复核左右方向、膝肘翻转、足底与视点。比较导出树和实际可用的约束。

**失败处理**　若目标端不支持某约束，回到对应副本验证替代或烘焙，保留母本的控制层。

**本地配套**　[presets.md](presets.md) · [apply_profile.py](../scripts/apply_profile.py)

**研究对照**　[P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P11-D-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-pro-01) · [P14-K-GEN-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-k-gen-01) · [P14-T-01](../../daps/references/library/06-输出与维护/P14-优化、导出与回读.md#p14-t-01)
