# 动画、UE 与 VRC 预设

## 先选目标

三套预设共用一套可编辑的 Blender 控制器。动画母版独立保存。UE 和 VRC 工作副本仍带相同的 IK 操作，只改变交接所需的输出层。映射表按实际骨骼生成，不承诺任意骨架可以直接套用。

| 参数 | 适用范围 | 输出层与验收 |
| --- | --- | --- |
| `animation` | 手工 K 帧、曲线调节、试动、离线回放 | DAPS 命名，`root` 下为 `hips`。按角色保留手指、发束、袖摆和扭转辅助骨。动作工程与导出另验 |
| `ue` | UE 双足 IK Rig 和 IK Retargeter 的自定义骨架 | `root` 下为 `pelvis`，以骨盆为重定向根。完整双手时含 18 条链与 7 根无权重 IK 标记。实际目标需再建 IK Rig、匹配参考姿势并预览 |
| `vrc` | VRChat 角色的 Unity Humanoid 交接 | `Root` 下为 `Hips`。颈和左右肩接 `Chest`。双手完整时映射 51 个槽位，辅助骨单独保留。导入后查骨槽、动作、SDK 与客户端 |

这些是 DAPS 预设。UE 版未复制 Manny 或 Quinn 的骨架，不能直接承诺骨骼资源通用。VRC 版不含现成 Avatar Descriptor、PhysBone、视点、表情配置或上传。动画版是本流水线的创作约定。

## 操作

从源码根运行 `python -B skills/daps-rigging/scripts/presets.py list`。将 `list` 换成 `animation`、`ue` 或 `vrc` 查看标准角色模板。模板不包含任何实际角色文件的验证结果。处理实际角色用 [create_preset.py](../scripts/create_preset.py)，输入为已保存的 DAPS FK 副本或 DAPS 动画母版。先按工作区规则设置临时目录、Blender 配置和输出目录，以下示意中的工程、对象与全新目录按实际替换。

```text
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --python skills/daps-rigging/scripts/create_preset.py -- 绑定副本.blend 新目录A animation --mesh "角色网格"
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --python skills/daps-rigging/scripts/create_preset.py -- 动画母版.blend 新目录B ue --mesh "角色网格"
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --python skills/daps-rigging/scripts/create_preset.py -- 动画母版.blend 新目录C vrc --mesh "角色网格"
```

- 默认读取 `DAPS CTRL` 与 `DAPS DEF`，可用 `--controller`、`--armature` 指定。输出 `<预设>.blend` 和 `profile.json`。检查抽样时刻与点位差，正式交接仍须完整动作复播。保留原件与贴图相对关系。
- FK 有活动动作时默认停止。已决定另做静置副本时才传 `--rest-copy`。旧动作只在副本中脱离并保留，原动画在原件中使用。需要沿用原动作时先对照每帧末端、方向与扭转，另做烘焙转接，禁止直接切换动作。存在 NLA、驱动或非 DAPS 控制层时先专门适配。
- 此适配器支持单用户、局部数据、已知骨名与父链、单位变换、单一骨架修改器的网格。要有准确的关节坐标、左右、骨轴及静置弯曲方向。手脚端骨允许独立移动。已有形态键、复杂约束或多层修改器时保留其依赖，另走兼容流程。
- [presets.py](../scripts/presets.py) 验证父链、指节、重名、映射和额外骨名。[ik_controls.py](../scripts/ik_controls.py) 在控制层建禁拉伸的两段解算、独立轴向旋转、内外可达半径限制和方向控件。[apply_profile.py](../scripts/apply_profile.py) 核对 IK 后再派生导出层，按原组索引维护权重。
- 姿态模式用 G 拖 `IK_hand.L/.R` 或 `IK_foot.L/.R`，R 转掌面或脚掌。用 G 调 `Pole_elbow.L/.R` 和 `Pole_knee.L/.R` 选择弯曲面。L/R 按角色自身判断。避免方向目标、根和末端共线，尤其在近伸直时。手脚控件设置运动极限，超范围时检查肩胯、支撑和步幅。分别试目标、方向、过近、过远与对侧。旋转和位置需要显式打键。
- 导出选网格和输出骨架。保留动作采样、单位、轴向、根节点与帧号。控制器、求解器和缓存不随文件传出。UE 的标记骨无蒙皮，单纯按变形骨过滤会丢失它们。回读时核对 `ik_foot_root`、`ik_foot_l/r`、`ik_hand_root`、`ik_hand_gun`、`ik_hand_l/r` 的父链和轨迹。标记骨需要配合目标工程的解算设置。

## 目标端

**UE**　核对骨盆高度、单位与前向，按 `chains` 创建并匹配源和目标链。对齐 A 或 T 参考姿态，再看根运动、着地、肘膝弯曲方向、手掌位置和手指。必要时设置目标 IK Goal 与求解器。见 Epic 的[双足重定向流程](https://dev.epicgames.com/documentation/en-us/unreal-engine/retargeting-bipeds-with-ik-rig-in-unreal-engine)及[IK Rig 重定向](https://dev.epicgames.com/documentation/en-us/unreal-engine/ik-rig-animation-retargeting-in-unreal-engine)。

**VRC**　先在独立 Unity 工程将副本设为 Humanoid、Create From This Model，暂时关闭 Optimize Game Objects。检查 T 姿态、颈肩、指节和躯干。仅看到 Avatar 有效仍可能缺少 Chest。参照 [Unity Avatar 配置](https://docs.unity3d.com/2022.3/Documentation/Manual/ConfiguringtheAvatar.html)和 [VRChat Avatar 制作](https://creators.vrchat.com/avatars/creating-your-first-avatar/)。

选用 [DapsVrcHumanoid.cs](../scripts/DapsVrcHumanoid.cs) 时，将文件放入独立工程的 `Assets/Editor`。它只在菜单显式触发，不注册自动导入。选中 FBX，打开 `Tools > DAPS > VRC`。

- `Check selected FBX` 只读核对 51 个槽位。当前工具假定 DAPS 完整双手，不把眼、下颌、UpperChest 纳入这 51 槽。缺手指、专用眼颌或自定义限位时应逐项保留，另做适配。
- `Apply DAPS mapping to selected copy` 会改所选副本的 Unity 导入设置，按名称写入 51 个槽、默认关节限位、伸展与位移自由度，再导入检查。原始 FBX 字节保持不变。
- `Apply mapping and bake in-place clips` 额外把全部片段的根旋转和位移烘进姿势。只适合整份文件都是原地动作。位移动作另存，保留其根轨迹。分别测根运动、足部 IK 打开和关闭时的脚骨与鞋底，防止把脚骨位置等同于鞋底几何。

最后在目标环境确认缩放、外观、材质、接地与交互。仅在对应软件中实际回放过的项目才能记录该项实测。
