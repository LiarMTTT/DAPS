# 全身走位、躯干与头颈跟随

[English](body.en.md) · [角色控件](../SKILL.md) · [四肢与父空间](ik-fk.md)

<a id="route"></a>

## 按镜头选方案

先标出这一拍谁在动、哪里必须留住、谁承担位移。例如人在车厢里扶着栏杆，鞋底相对车厢地板固定，手掌相对栏杆固定，头朝窗外。世界坐标中的移动可能完全正确。

| 内容方向 | 已有输入与操控入口 | 交回前验证 |
| --- | --- | --- |
| 立绘姿势、对话、单手扶墙 | Blender 现成控制架。用躯干建立重心，胸、骨盆形成相对角度，再接头颈和[四肢控制](ik-fk.md) | 换头部跟随时保持朝向与颈部扭转，扶墙的掌面相对墙不滑 |
| 越过桌面取物、双手攀爬、双脚适应高差 | 多个接触点共同要求脊柱与骨盆让位。先查宿主的全身求解器，再按[多目标测试](#fbik)配置 | 同姿比较固定与放开根部、单目标与多目标。逐个量接触误差、骨盆位移和肢段长度变化 |
| 人形动捕重定向、跨比例修姿 | [Maya HumanIK](https://help.autodesk.com/cloudhelp/2026/ENU/Maya-CharacterAnimation/files/GUID-E87CFCB6-030D-4BC3-A18E-E7390C092A3F.htm) 需要有效骨架定义。核对角色与来源，进入 Maya HumanIK 的控制架，检查目标角色的骨盆、脊柱、颈和两侧四肢对应关系 | 核对接触时段、根位移、左右肢体与操作模式。保留来源和目标映射 |
| 多足、长脊柱、分层步态和上身表演 | [3ds Max CAT](https://help.autodesk.com/cloudhelp/2022/ENU/3DSMax-Character-Animation/files/GUID-06A8019C-8A55-4180-8231-DAF364D726D9.htm) 以 Hub 组织骨盆、胸腔、头和附肢，首个 Hub 是骨架根。用 [CATMotion 与动画层](https://help.autodesk.com/view/3DSMAX/2026/ENU/?guid=GUID-55060A51-4C7A-4A51-B2D0-DC3F87C80784)组合循环和上身动作 | 核对活动层、权重、足部平台与手部目标。[CATParent](https://help.autodesk.com/cloudhelp/2026/ENU/3DSMax-Character-Animation/files/GUID-F6509081-0949-4BBF-8336-6230ADB04706.htm) 管理角色与设置，[Motion Extraction Node](https://help.autodesk.com/cloudhelp/2026/ENU/3DSMax-Character-Animation/files/GUID-ABBAC585-9113-4AA3-A416-DF1C44C77850.htm) 单独承载运动提取 |
| 复用双足步印、现成动作库与落脚修正 | 3ds Max [Biped](https://help.autodesk.com/cloudhelp/2022/ENU/3DSMax-Character-Animation/files/GUID-39A75805-BD60-4912-925B-01279F75FF20.htm) 以 COM 作为根对象。分别查 Body Horizontal、Body Vertical 和 Body Turning。退出 Figure 模式读取 [.bip 动作](https://help.autodesk.com/view/3DSMAX/2025/ENU/?guid=GUID-1985BB2D-CFD2-4E56-A4BC-2DBB68A33594) | 用 [Key Info](https://help.autodesk.com/cloudhelp/2024/ENU/3DSMax-Character-Animation/files/GUID-24693B38-20BD-435D-9816-BE5BDA528506.htm) 查 Planted、Sliding、Free，连同 IK Blend、Join To Previous IK Key、参考对象和支点一起查。Planted 与 Sliding 的 IK Blend 都可为 1，区别之一是是否连接上一 IK 关键帧 |

表中外部宿主按原厂资料说明。下文实测数字来自 Blender 5.3.1 的单帧内存试动。没有执行 Maya、3ds Max 或 Unreal 的原生求解，也未调用素材附带的面板脚本。

<a id="global"></a>

## 区分全局、Root、COG 和局部躯干

按当前帧记录原始通道、开关、活动动作、场景单位、骨架世界矩阵和控制器实际父空间。核对骨集合、手柄显示变换来源、轴锁、驱动和约束目标。用已确认的控件在隔离副本试动，每次复原后再换输入。只读复核不保存、不插帧、不执行素材脚本。

| 操作目标 | 怎么动 | 怎么判断 |
| --- | --- | --- |
| 整体放置 Global | 小幅平移，再单独转向。核对角色对象、骨架、道具、手脚目标和极向各自属于谁 | 应随角色移动的部分满足同一刚体变换。若新旧总控世界矩阵为 G₁、G₀，按 `G₁ × inverse(G₀) × 旧世界矩阵` 预测。外部固定点单列，排查物体与骨骼重复带动 |
| 行进轨迹 Root | 查承载位移与朝向的轨道、导出根骨、父对象。确定原地或带位移，逐轴注明平移、转向、跳跃高度的归属 | 比起止位姿、途中转向和循环接缝。核对导入后的根轨与角色实际行程，防止漏算或重复应用。求解器的根可另选骨盆 |
| 重心控制 COG | 手脚放到能弯曲的姿势，分别侧移、下降、抬高。另用原姿和 FK 对照 | 观察髋、肩联动，分别测量目标、腕踝、肘膝、段长和接触点。COG 是动画师调身位的入口，物理质心需要质量分布另算 |
| 骨盆、胸、脊柱 | 单独转骨盆、胸和整背。检查各自枢轴，再组合反向旋转 | 看髋与大腿根、肩与颈根、各节脊柱角度。选择能产生所需弯曲分布的层。相同转角可因枢轴不同产生不同头部位移 |

- [Auto-Rig Pro](https://www.lucky3d.fr/auto-rig-pro/doc/rig_behaviour_doc.html) 式架上，先查 `c_pos → c_traj → c_root_master.x`。示例中前两者都能带动整个角色，主骨盆同时带躯干，`c_root.x` 单转可动髋而不转胸。`c_spine_master.x` 跨节分配，末节胸控只带上部。提取 Root Motion 涉及逐帧写入，检查阶段只核对轨道与来源。
- [Rigify](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html) 式架上，`torso` 下分 `hips` 和 `chest`。查 `torso_parent`、手脚各自的 `IK_parent` 及独立的极向父级。一例中 `root` 横移 20 mm，断开躯干跟随时胸、头不动，四个目标仍随根移动。单独把左脚目标的父空间改为躯干后，横移躯干 20 mm，左靴取样点移动约 20 mm，右靴约 0.17 mm。按驱动权重找空间，不套用编号。
- [MHX 一类结构](https://github.com/Diffeomorphic/import_daz/blob/master/mhx_tools/mhx.py) 可能共用操控骨与变形骨。先核对手柄、通道与实际用途。实例中 `master` 管整体，`hip` 带动躯干，`pelvis` 可单转。`back`、`neckhead` 分别受 `MhaSpineControl`、`MhaNeckControl` 控制，可能位于隐藏的次级集合。分别试转 8° 时，胸、头分别约转 13.01°、14.48°。多段叠加使输出增大。

**定点怎么量**　以预期参考物的空间记录足跟、前掌或掌面位置和朝向。对移动平台用 `inverse(平台世界矩阵) × 接触点世界位置`。把沿表面的滑动和法向的抬离或穿入分开。只测手柄时注明观测层级。一次在关闭拉伸时将脚目标沿腿向外推 30 mm，踝位置只变 0.0023 mm，踝转 10.94°，同一足部网格低点移动 24.27 mm。换姿时要查拉伸，另一次试动抬骨盆 20 mm，打开拉伸后左踝近乎不动，腿两段合计却增长 19.98 mm。

<a id="follow"></a>

## 头颈跟随与切换保姿

**先辨认参考系。** 用同一开放轴分别转躯干、胸、颈、头，其他输入保持原值。分别记录颈根、颈中段、头的世界位置与朝向、视线目标和实际眼球朝向。旋转隔离时头的位置仍可沿弧线移动。视线目标移动也不保证视线对准。

| 结构线索 | 试动结果和下一步 |
| --- | --- |
| `torso` 上的 `neck_follow`、`head_follow` | [旧版](https://docs.blender.org/manual/en/2.81/addons/rigging/rigify.html)和[新版](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html)手册对头跟随终点的表述不同。原生示教架和同结构素材上，颈为 0、头为 1，转胸 8° 时头朝向不变，转颈 8° 时头跟转 8°。两者均为 0.5，转胸 8° 时头转约 2°。再转 `torso` 验证共同参考系。不要将单轴比例外推为三轴公式 |
| `c_head.x` 上的 `head_free` | 在一例中，值 1 随颈，0 随 `c_traj` 的朝向。两档都跟随颈端位置。分开测属性切换与 [Snap Head Lock](https://www.lucky3d.fr/auto-rig-pro/doc/rig_behaviour_doc.html) 的保姿效果 |
| 骨架对象上的 `MhaNeckFollowsSpine` 与 `MhaGazeFollowsHead` | 实例中前者为 0、0.5、1 时，单转上胸 8°，头约转 0°、4°、8°。后者为 0 与 1 时，头转 8°，视线目标分别移动 0 与 39.66 mm。两项独立核对 |

**在非零姿势下交接。**

1. 做一个低头转身的组合姿势，记录求值后的输入控件、头颈变形链、眼睛、附属物和接触点。直接切换一次，量跳变，再复原。
2. 切到新空间。按颈到头的顺序，把所存控件世界姿势转换为当前骨架的姿态空间，再按新父级和静置轴转换到局部。仅补偿开放通道，每一级都重新求值。存在直接约束时，以实际输出残差检验换算。只校正头的方向可能留下位置误差。
3. 查每一段颈骨的头尾和朝向。曾遇到头部已对齐，第二段颈骨仍扭转 5.92°。仅当剩余旋转几乎全沿骨长轴，且有可用微调时，沿开放轴做小量试动，测有符号角差的变化率，撤回试动，再按 `−原角差 ÷ 变化率` 估算补偿。变化率不稳定、接近零或超限就停止。三套同类架的 36 组复合轴对照中，借已有 `tweak_spine.005` 的局部 Y 旋转，所有变形骨的最大角差从 6.76° 降到 0.00019° 以下。微调集合默认隐藏，界面可选性另验。
4. 核对修正形态键和颈口网格。另一结构的 6 次切换中，逐次校正后所有变形骨的头尾差小于 0.0021 mm、转角差小于 0.0025°，头颈附近 2,404 个网格点的最大位移仍达 3.71 mm，颈部修正形态键的数值差最高约 0.404。各项最大值可来自不同姿势。保留偏差，追踪修正驱动读取的局部通道。再小转新参考物，确认应跟随的部分确实跟随。反向换姿再测，恢复初始通道和开关，检查整架和采样点。单帧补偿不代表连续切换，过渡还要看曲线、前后帧与新增补偿量。

<a id="fbik"></a>

## 哪些动作需要 Full Body IK

先让脚踩稳，向外拉一只手，观察骨盆、胸和另一侧。若只见手臂伸展或肩部跟随，当前证据只支持局部链或联动。多个控制器能一起动，也可能只是共用父级。需要跨链分配动作时，查明哪些骨进入同一个求解器，再做相同输入的对照。

**Maya HumanIK**　从有效角色定义进入 Maya 的 HumanIK 控制架（Control Rig）。另有 Unreal Engine Control Rig，两个宿主的控制图要分别建立和验收。先在 Body Part 移腕，再在 Full Body 重做，对照躯干与固定脚。Selection 可隔离单个效应器。三种模式还会影响键控范围。分别检查 [Pin Translation 和 Pin Rotation](https://help.autodesk.com/cloudhelp/2025/ENU/Maya-CharacterAnimation/files/GUID-735DF85A-331C-4049-8C70-E53EFCDB4B73.htm)，用 [IK Blend T/R](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-D747B5B4-9C15-4770-8B01-2AD8ED0921DA) 控制位移、朝向的 IK 与 FK 占比。重定向另查 [Pull 与 Stiffness](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-EB2A8BB0-801E-4251-8C4C-09986049CCBB) 对远距离伸手和其他关节让位的影响。记录同步状态和接触区间，检查阶段不烘焙。

<a id="hik-static"></a>

**离线工程对照**　用[文本检查器](workflow.md#maya)逐条核对 Maya 2027 随附的 8 个 ASCII 工程。5 个动画示例可沿控制集追到同一个求解器及骨架输出。一个示例的 IK / FK 输入为 26 / 55，回写 55 个关节的 495 个分轴通道。另外四个同系列示例各为 28 / 62、62 个关节和 558 个通道。数字只描述这些文件，不能据此规定其他角色的控件数量。

另 3 个 MotionMaker 资源均含角色定义和求解器，马的资源还含控制集。三个文件中均未见同类 IK / FK 手柄声明，亦未匹配到上述直接关节输出。接手这类资源时，先找实际使用的控制层与外部引用。单凭文件名、求解器或控制集不能确认能否直接摆姿。此次只读文本，未启动 Maya、调用许可证或试动。

**Unreal [Control Rig Full Body IK](https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine)**　适用于动画基础姿势上的多点接触和程序化调整。

1. 在已启用所需插件的 Control Rig 中，将 FBIK 接到 Forwards Solve，选择参与求解的共同根，常在骨盆。为双脚、伸手侧的手部和必要的头部分别设置效应骨，从相应控制器的 Get Transform 接入同空间目标。接入前用输入姿势初始化，外部世界目标先转到求解空间。
2. 先固定支撑点，保留未参与任务的关节自由度。Position Alpha、Rotation Alpha 分别控制目标位置与朝向权重。Strength Alpha 决定目标之间竞争时的牵引强度。Pin Rotation 控制末端骨朝向的参考。权重为 1 仍需量实际残差。
3. 用 Pin to Input 锁定求解根的输入位置和旋转作基准。再与 Free 或 Pre Pull 比较。逐项调骨盆的平移和旋转刚度、肘膝偏好角与各轴限位。检查多余骨是否需排除，记录 Allow Stretch 和迭代次数。Pull Chain Alpha 会按分叉划分链，对复杂约束先做开关对照。
4. 从同一输入姿势依次测单手、双脚加手、再加头、超出可达范围、撤销手目标。必要时检查从当前输入重算或沿用上一次解的差异。比较脚底滑动、掌面误差、根偏移、膝弯曲、段长、朝向与求解耗时。固定点冲突时先保留镜头要求的支撑，放宽次要目标或调整重心，列出仍未满足的目标。

<a id="handoff"></a>

## 跨宿主交回

交回原生可编辑工程的版本、动作来源与帧率，注明单位、轴向、参考姿势、骨名映射、根轨归属、接触空间、切换和复位方法。把原生控件、求值骨骼姿态和目标端实际读取的内容分列。跨宿主有明确制作授权时再烘焙到交付副本，重导入比对根轨、转向、接触与头颈。引擎还需核对 [Root Motion](https://dev.epicgames.com/documentation/en-us/unreal-engine/root-motion-in-unreal-engine) 的提取与应用设置。原生面板、求解器和动画层需在对应宿主验证。分别标记资料参照、实际试动、连续动画、目标端回放和人工验收。
