# Physics Tuning · 物理调试

**简体中文** · [English](techniques.en.md)

按同一初始状态和时间单位比较。宿主和目标端的物理参数、缓存及更新顺序分别记录。

[调试动骨、布料与刚体配饰](#solve) · [定位侧发钻肩和裙摆踢穿](#swing) · [分层重放并比较时间轨迹](#isolate)

<a id="solve"></a>

## 调试动骨、布料与刚体配饰

**工序**　`physics`　**阶段**　`P13` `P06` `P07`

**做法**　保留主动作。头发固定发根，调动骨的刚度、阻尼、限角与碰撞体。衣物先定约束区，再调布料弯曲和碰撞间距。活动配饰按支点设置刚体关节和限位。

**复查**　每次只改一个参数，从同一初态重新解算。比较关闭物理和开启后的锚点漂移、摆幅、接触与回稳时间。

**失败处理**　关闭物理也异常时先查绑定或版型。只在解算时异常则恢复前一版参数，查单位、重复驱动和旧缓存。禁止用逐帧改顶点或形态键模拟摆动。

**本地配套** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py)

**研究对照**　[P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-D-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-gen-01) · [P13-D-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-d-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="swing"></a>

## 定位侧发钻肩和裙摆踢穿

**工序**　`physics-check`　**阶段**　`P06` `P07`

**做法**　逐帧找第一次跨面的骨段。侧发在肩峰附近漏碰时只试增大中段碰撞半径，或把肩颈碎球换为连续胶囊。前裙先核腿部碰撞，再单独测试前踢方向的跟随或向内限角。

**复查**　同起点复播转头、急停、跑跳与抬腿，检查是否从钻缝变为悬空、卡肩或反折。卸装后再看一次。

**失败处理**　物理全关仍穿先退发型、衣片或权重。只在某一层出现时恢复该层参数，逐一缩小干预。

**本地配套** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py)

**研究对照**　[P06-K-GEN-01](../../daps/references/library/03-头发与衣装/P06-发型、眉睫与附属件.md#p06-k-gen-01) · [P07-K-PRO-01](../../daps/references/library/03-头发与衣装/P07-服装、附件与换装.md#p07-k-pro-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)

<a id="isolate"></a>

## 分层重放并比较时间轨迹

**工序**　`physics-check`　**阶段**　`P13`

**做法**　保留相同主动作与预热，录制全关、各层单开、再全开。标出发根、碰撞中段、发梢或裙前骨轨迹。按任务选待机、急停、落地、深蹲和换装。

**复查**　同一时间采样最大偏移、首次穿插、接触长度和回稳时长。比较目标帧率与另一采样率，检查停用再启用时有无跳变。

**失败处理**　单层正常但合并异常时排查重复碰撞、解算顺序与缓存。回稳速度按目标动作定，不能套固定帧数。

**本地配套** [verification.md](verification.md) · [physics_tune.py](../scripts/physics_tune.py)

**研究对照**　[P13-K-GEN-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-gen-01) · [P13-K-PRO-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-k-pro-01) · [P13-T-01](../../daps/references/library/05-绑定与运动/P13-二级运动与动作验收.md#p13-t-01)
