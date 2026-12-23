# Rigging & Skinning · 骨骼与蒙皮

**简体中文** · [English](techniques.en.md)

新绑定依 presets.md 和 verification.md 选骨架。复用既有模型时保留原轴、约束、控制层和静置姿势。

[先定受力中心再传权重](#center) · [区分轴心误差、跨区权重和体积损失](#volume) · [在接触区复核权重串层](#layer) · [回读导出骨与影响数](#export) · [从同一原骨派生用途预设](#profile)

<a id="center"></a>

## 先定受力中心再传权重

**工序**　`rig`　**阶段**　`P11` `P12` `P05` `P04`

**做法**　以肩峰、肘膝弯折、掌指和踝的真实转轴布置变形骨，控制骨与导出骨分层。IK 极向取自允许的自然弯曲方向。眼、牙、硬鞋跟等刚性件单独指定跟随对象。

**复查**　固定静置姿势，只转一根骨，比较压缩侧、伸展侧和相邻锁区。面部开合时核牙列和眼球锚点，踮脚时看鞋跟是否被趾骨拽弯。

**失败处理**　单骨就折错时先核局部轴、父级和静置矩阵。重新生成绑定仅在独立副本保留生成源与旧控制器。

**本地配套**　[verification.md](verification.md) · [bind_copy.py](../scripts/bind_copy.py)

**研究对照**　[P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P05-K-GEN-01](../../daps/references/library/02-头脸与身体/P05-手足、鞋履与接触.md#p05-k-gen-01) · [P11-D-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-gen-01) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="volume"></a>

## 区分轴心误差、跨区权重和体积损失

**工序**　`rig-check`　**阶段**　`P04` `P11`

**做法**　关掉二级运动，固定异常姿势。在测试副本只改局部旋转中心做一组对照，恢复后只改相邻骨影响做第二组。扭转过于集中再试分段扭转骨，关节前缘塌陷可单独试部分跟随的辅助骨。

**复查**　比较静置、中段、极限、回零的截面和轮廓。检查有无远端骨影响、归一化后空组、锁组变化或辅助骨重复带动。

**失败处理**　恢复表现较差的变量。骨位、蒙皮均合理但仍折成直角时，用相同动作交局部拓扑试片。

**本地配套**　[verification.md](verification.md) · [rig_check.py](../scripts/rig_check.py)

**研究对照**　[P04-K-PRO-01](../../daps/references/library/02-头脸与身体/P04-身体与关节.md#p04-k-pro-01) · [P11-K-GEN-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-gen-01) · [P11-K-PRO-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-k-pro-01) · [P11-D-PRO-02](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-d-pro-02) · [P11-T-01](../../daps/references/library/05-绑定与运动/P11-骨架、蒙皮与控制器.md#p11-t-01)

<a id="layer"></a>

## 在接触区复核权重串层

**工序**　`rig-check`　**阶段**　`P05` `P07` `P12` `P13`

**做法**　裸身稳定后逐层开衣物、发束、附件和表情。限制权重传递的候选面到同一侧、同一层与同一部位，腋窝和并腿处人工核最近面。对硬件、牙和鞋跟单独查看影响骨。

**复查**　逐一抬臂、握持、踮脚、转头和开口。对照内外层对应点的骨配比，确认无远端牵连和刚性件扭曲。

**失败处理**　传递跨层时先恢复原权重，缩小映射面组后再传。静置已经穿插回版型，只有开启物理才错交跟随检查。

**本地配套**　[verification.md](verification.md)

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
