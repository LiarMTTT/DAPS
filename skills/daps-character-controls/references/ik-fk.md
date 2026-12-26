# 四肢控件辨认与试动

[English](ik-fk.en.md) · [盘点与制作](workflow.md) · [角色控件](../SKILL.md)

## 先看动画师需要做什么

摆臂、踢腿时通常先用 FK 逐段旋转，手撑墙、脚踩地时通常先用 IK 约束末端。抓道具时先决定手要跟世界、身体、道具还是另一只手。一个控制器的轮廓、枢轴、可写通道和真正生效的骨可以分属四个位置。

| 功能 | 视图中找什么 | 一次只试一个输入 |
| --- | --- | --- |
| FK 上臂、前臂、大腿、小腿 | 围绕骨段的环加轴线，或沿肢体的长框。环中心常在段中央 | 转第二段，肘膝位置稳定，腕踝绕它走弧。再转近端核实继承。看实际旋转中心 |
| IK 手脚 | 手背、掌缘或足底的大轮廓、双环、立方框 | 向根部小移，量末端、肘膝和另一侧。另试旋转，区分掌心朝向、腕部自定义枢轴、足底支点 |
| 肘膝朝向 | 离开关节的球、菱形、锥体或上臂与大腿旁的箭头 | 先弯曲，再单动外置极向或转根部手柄。弯曲面改变时测末端。极向控制方向，钉肘钉膝另测 |
| 脚跟、脚掌和趾尖 | 足底主框之外的光标、弧线、球窝或反向脚控件 | 掌根、趾尖、脚跟和两侧分别设观察点。量抬跟、抬趾、侧倾时实际留下的那个点 |
| 模式与选择 | 齿轮、侧栏、对象属性、集合、Picker | 分别查左右、IK/FK、微调和解算层。颜色可能表达侧别，也可能表达模式。看正面和斜侧能否点中，隐藏机构骨与无关组 |

这些是实现实例。[Rigify 四肢](https://docs.blender.org/manual/en/4.5/addons/rigging/rigify/rig_features.html)支持根部旋转与外置极向两种方式。[mGear 手臂](https://github.com/mgear-dev/mgear/blob/master/release/scripts/mgear/shifter_classic_components/arm_2jnt_01/__init__.py)的 FK 与 IK 都可以用框，方向控用菱形。[Epic 形状库](https://dev.epicgames.com/documentation/en-us/unreal-engine/control-shapes-and-control-shape-library-in-unreal-engine)支持位置、形状和颜色定制。设计自己的控件时，保持同类操作的轮廓与位置一致，让非活动层退让，给切换和复位留清楚入口。

## 接手陌生工程

1. 先用[静态盘点](workflow.md)找到角色对应骨架和绑定网格，追踪控制输入 → 约束与驱动 → 求解结果 → 变形骨。多套架按对象与骨名配对。检查失效的子目标、空父级、驱动和禁用脚本造成的依赖缺口。不要自动修复。
2. `visible_shapes` 仅考虑骨与集合。`potential_handles` 再排除视图层与对象不可见、禁选、未显示自定义外形和三轴缩至零。仍需看遮挡、局部视图、曲线外形与实际可选性。隐藏的外形源对象可继续作为手柄使用。
3. 从 `motion_settings` 和驱动路径找属性所有者。按下表生成候选，逐一验证端点。数字、大小写、左右后缀和有效轴以工程为准。

| 识别线索 | 属性候选 | 在相应样本中试过的操作 |
| --- | --- | --- |
| c_ 控制层 | c_hand_ik.l 或 c_foot_ik.l 上的 ik_fk_switch | 0 用 IK，1 用 FK。c_forearm_fk.l 只开放局部 Z 旋转，手部两种模式可能共用外形。脚滚光标局部 X 控前后支点，Z 控侧倾，c_foot_01.l 控掌根 |
| ORG、MCH、DEF 分层 | upper_arm_parent.L 或 thigh_parent.L 上的 IK_FK | 0 用 IK，1 用 FK。pole_vector 关闭时试根部 Y 旋转，开启后试外置球。IK_parent 和 pole_parent 分查。切到 FK 后检查对应集合 |
| 点分隔的 .fk、.ik，带 Mha 属性 | 骨架对象上的 MhaArmIk_L、MhaLegIk_L | 0 用 FK，1 用 IK。追踪 foot.ik.L 至 ankle.ik.L，区分 foot.rev.L 的掌根和 toe.rev.L 的趾尖。注意局部旋转限制 |
| 独立目标架或仅预备骨架 | 查外部控制对象和可用约束 | 只有 IK 就只测目标与极向。无控件的骨架保留为结构参考 |

[Maya 原生 IK Blend](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-8B0B343A-B00A-427C-8C79-E2B9008C4A88) 与 [Auto-Rig Pro](https://www.lucky3d.fr/auto-rig-pro/doc/rig_behaviour_doc.html) 的数值方向相反。自定义面板可能反转映射。

## 隔离试动

在已隔离配置、临时目录和缓存的独立后台进程使用 [probe_limb.py](../scripts/probe_limb.py)。先读盘点再替换示例名字。指定输出链的三根骨头端，对应肩肘腕或髋膝踝。只操作已核实的控件。工具在内存改变明确指定的通道，复位后退出，不插帧、不保存工程。

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 source.blend --python scripts/probe_limb.py -- --rig Rig --chain ORG-upper_arm.L ORG-forearm.L ORG-hand.L --watch DEF-hand.L --watch ORG-hand.R --ik hand_ik.L --fk forearm_fk.L --fk-axis X --pole upper_arm_ik_target.L --swivel upper_arm_ik.L --switch-owner upper_arm_parent.L --switch-property IK_FK --out limb.json
```

- `--switch-owner` 可填骨名、`@object` 或 `@data`。按真实范围指定 `--values 0 1`，依次试两个数值。固定 IK 同时省去两项开关参数和 FK 参数。跨架时指定 `--output-rig`，`--watch` 可多次指定该输出架上的变形骨和对侧骨。
- 每个数值单独测试 IK 内收和 FK 局部旋转。默认 `--inset .03` 取起点至末端距离的 3%，`--degrees 6` 可改带符号角度。测极向与根部旋转前先让目标内收，固定其位置。受约束时核对实际输入。只开放部分平移轴、轴角控件、未知多段链另拟手动检查。
- 对照三次同帧更新的 `passes`、末两次差值 `last_change` 和全架 `reset_max`。若读数持续变化，先查求值次序、驱动和循环依赖。单位为 NONE 时毫米按场景比例估算，同时报相对肢长。这里只测数据通道，点选和保姿各自另验。
- 检查平移的 `requested_world_mm`、`input_world_mm` 和 `input_vector_error_mm`。两个向量等长也可能指向不同方向。骨骼关闭 Local Location 时，没有生效的直接约束就用姿态到局部的空间转换。空目标的 Child Of 可能还留在列表中。若 `translation_mapping` 是 `fixed_parent_estimate`，先核对估算与实移向量，再解释关节响应。输入偏差大时停止归因，单独测父级、约束和控制空间。

## 保姿及接触

### 先弄清谁去对齐谁

在 Blender 5.3.1 内置 Rigify 的 Basic Human 上，单帧 Snap 标签的左边是**被改写的控件**，右边是用来对齐的姿势。已在干净生成架的双侧手脚和两种极向模式下复核。不同版本、插件或自定义面板先查实际写入对象，勿按箭头猜测。

| 当前在用 | 要交给 | 这个生成架的单帧 Snap | 确认接手组已就位后 |
| --- | --- | --- | --- |
| FK | IK | `IK→FK`，把 IK 目标和弯曲方向对齐到当前 FK | 将设置骨的 `IK_FK` 从 1 调到 0 |
| IK | FK | `FK→IK`，把各段 FK 对齐到当前 IK 解算结果 | 将 `IK_FK` 从 0 调到 1 |

这两个操作本身保留滑块数值。切换前分别记录两套输入、关节和变形链。点 Snap 后先核对哪套输入变了，再切滑块核对输出，最后小动接手控件并复位。若只读输入通道，报告这一层证据。不要为确认按钮而运行陌生工程的内嵌脚本。

### 检查接手后的输出

- **FK 交给 IK**　记录求值后的肩肘腕或髋膝踝、朝向、变形链与父空间。用绑定时的相对矩阵补偿控件偏置，再转到控制骨实际局部空间。处理非本地位移、Child Of 逆矩阵、腕枢轴、脚滚和脚趾。极向可按中关节偏离首尾连线的方向布置。近直时使用上次稳定方向或原预弯，禁止把接近零的投影当可靠方向。[Maya 极向翻转](https://help.autodesk.com/view/MAYAUL/2026/ENU/?guid=GUID-73C8C5B2-B0F8-4B96-9BB3-8AD257747E3D)
- **IK 交给 FK**　换一个有转向的新姿势再反测。按近到远重算局部变换，逐级更新。若求解链有尺度变化，检查 FK 允许的缩放。若手腕被限位，记录可达到的角度，把扭转分给前臂仅作备选并复查扭转骨。保留原限位。
- **换跟随对象**　切换前记录世界位姿，在新父空间补偿，再动父级一次验证确实跟对对象。目标和极向分开试。滑块、单帧匹配、区间烘焙分别检查，动画还看切点前后帧与曲线连续性。[CloudRig](https://studio.blender.org/tools/addons/cloudrig/rig-ui) · [Epic 空间切换](https://dev.epicgames.com/documentation/unreal-engine/reparent-control-rig-controls-in-realtime-in-unreal-engine)
- **记录失败**　曾遇到脚踝只偏 0.033 mm 而膝偏 23.49 mm。检查 IK 根部可写缩放后，同姿膝偏降至约 0.69 mm。另一例两段总长相同仍有 2.09 mm 膝偏。必须分段量长，检查弯曲面和扭转。按项目尺度与镜头自定容差，不把本例数值或某次缩放写成预设。

## 容易误诊的特殊情况

- **FK 下拖 IK 仍有响应**　先比较肩或髋的世界矩阵。实例中手目标向肩内收 14.87 mm，跟肩旋转 0.48°，FK 腕随动 4.62 mm。按新肩矩阵乘旧肩逆矩阵预测手腕，位置残差小于 0.01 mm。先查跟随空间和独立旋转设置，保留联动。
- **保姿时肩也在动**　若手目标驱动肩控的父级，先记录肩和手臂的求值姿态。放置目标后，用已确认开放的肩控旋转在新父空间还原肩姿，再求极向或根部方向。检查肩、臂、扭转、躯干、对侧与复位。一套架的 12 组试验中，最大肘偏从 25.39 mm 降到 0.042 mm。连续动画还需检查新增肩旋转的过渡。没有可写肩控时报告残差。
- **改变拉伸开关后没区别**　把目标从可达范围以内推到边界以外，分别记录手柄、限距后目标和实际骨链长度。一个实例在关闭拉伸时限距为原肢长的 103.5%，只试到 102% 看不出差别。另一个即使放开目标限距，骨链仍然定长。不要把示例比例写入工程。
- **同姿左右不同**　同号局部欧拉角未必对应镜像。对照静置骨方向，在角色对称平面反射相对姿态，再核对两侧有符号限位。先比实际到达的 IK 姿态，再比较 FK 接管结果。不能用对侧放宽限位。
- **位置全对仍有跳变**　绕骨长轴扭转可以保持头尾位置。复查臂、腕和扭转骨四元数。若控制存在额外复制旋转，测一次小量输入对输出转角的影响，仅在开放轴上试补偿。若补偿只把误差转给另一根变形骨，保留未通过项。

交回控件图、可写轴、两端实测响应、父空间、接触与回零。把自编匹配、原装按钮、逐帧结果和动画师验收各自标明。
