# Physics Tuning · 物理调试

**简体中文** · [English](techniques.en.md)

按同一初始状态和时间单位比较。宿主和目标端的物理参数、缓存及更新顺序分别记录。

**进入项目**　进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。

**方案边界**　除非用户明确允许，严禁提出或制作顶点动画，包括逐帧改点、形态键序列、VAT 和网格缓存。核对目标部件的权重和回写链。只保留[自然重力](natural-gravity.json)参考，使用主动作本身的加减速观察惯性。只跟随父骨或回放缓存的部件须明确列出。

[调试动骨、布料与刚体配饰](#solve) · [定位侧发钻肩和裙摆踢穿](#swing) · [全开重放并比较逐链轨迹](#isolate)

<a id="solve"></a>

## 调试动骨、布料与刚体配饰

**工序**　`physics`　**阶段**　`P13` `P06` `P07`

**做法**　动骨全开。按原生清单逐一核对锚点、关节、限角、碰撞层、实际解算、骨骼回写与可见权重。已有配置优先。自然重力按世界上轴和解算单位换算，保持恒定。

**复查**　从相同预热起点播放，比较转身、急停和定姿续算时的相对摆角、固定点漂移、碰撞与回稳。无可见权重的原动骨仍须运行。

**失败处理**　刚体动而骨不动时先查回写、约束静音、插件加载与重复驱动。源件确实缺少配置时，只能按明确授权在副本补全。

**本地配套** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py) · [natural_gravity.py](../scripts/natural_gravity.py) · [natural-gravity.json](natural-gravity.json)

**研究对照**　[P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-D-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-gen-01) · [P13-D-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="swing"></a>

## 定位侧发钻肩和裙摆踢穿

**工序**　`physics-check`　**阶段**　`P06` `P07`

**做法**　动骨全开，找第一次跨面的骨段。检查侧发中段碰撞半径、肩颈覆盖和腿部碰撞层，逐帧读取前踢方向和裙骨内向限角。保留原有碰撞体和约束。

**复查**　重放与问题有关的片段，区分原有层间相交、碰撞代理漏挡和最终画面可见的穿插。核对手腕、指尖和袖口间隙。

**失败处理**　分别对照绑定姿势、原始形状、权重和各链解算轨迹。记录误差来源与首个异常帧，只在用户明确授权范围内修改并全开重测。

**本地配套** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py) · [natural_gravity.py](../scripts/natural_gravity.py) · [natural-gravity.json](natural-gravity.json)

**研究对照**　[P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="isolate"></a>

## 全开重放并比较逐链轨迹

**工序**　`physics-check`　**阶段**　`P13`

**做法**　保持动骨全开，在相同主动作和预热下逐骨比对原清单、实际参与与最终回写。记录自然重力、步频和锚点，在停姿后继续解算。

**复查**　核对首个分歧与最大偏差。逐骨查缺项、重复、通道覆盖及回稳。已验收的版本保留原结果，只复查变动影响的范围。

**失败处理**　查重复碰撞、解算顺序与缓存。回稳速度按目标动作判断。清单和实算不符时报告缺项，禁止用替代骨链补数。

**本地配套** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py) · [natural_gravity.py](../scripts/natural_gravity.py) · [natural-gravity.json](natural-gravity.json)

**研究对照**　[P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)
