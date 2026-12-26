# 主动作检查

**进入项目**　进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。

**Project entry.** Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

## 驱动来源

除非用户明确允许本次任务使用顶点动画，否则严禁把它列为方案、试做、制作、烘焙或交付。回读绑定、动作与导出物，逐项核对网格通道、形态键序列、VAT、网格序列、点缓存和脚本或着色器改点。不得以这些手段驱动表演或摆动。保留原件，可用静态权重、正常骨骼蒙皮和只读几何检查。用户有明确授权时记录部件、用途与范围。要求实时动骨时，主动作不能写入待解算的骨姿，另按[物理调试检查](../../daps-physics-tuning/references/verification.md)证明运行中响应。

Do not propose, prototype, create, bake or deliver vertex animation unless the user explicitly authorizes it for this task. Inspect the source, action and export for animated vertex channels, morph sequences, VAT, mesh sequences, point caches and procedural equivalents. Preserve the original. Static weights, skeletal skinning and read-only geometry checks are allowed. Keep live secondary bones out of the primary clip and verify their response in the runtime.

## 编排和复播

按秒排段，再转为共同的整数帧。含首尾采样的时长为 `(末帧 − 首帧) / 帧率`。首尾是同一姿势时循环播放器可只显示一次接缝帧。核对导入后的起始帧，不以默认偏移推测首帧。

- `Channel(frames, values)` 使用相邻时间间隔求切线，端点和反向处取零切线，`at(f)` 评估，`bezier(fc)` 写入已对齐的原生 F 曲线。连续移动段应作为一条曲线处理，避免每段停住。该工具属于[动作曲线模块](../scripts/motion_curves.py)，由作者指定关键时刻与数值。
- `retarget_point(point, source_origin, source_basis, target_origin, target_basis, scale)` 使用按行传入的三个单位轴。两端都须右手正交。手腕目标和肘方向一起映射，掌面旋转与轴向扭转另查。固定脚和接触道具要保留目标世界锚点。报告原长度、目标长度、缩放后的可达范围、求解间隙与回零，不把骨链测试写成角色或引擎实测。

<a id="travel"></a>

## 迈步、急停与手部表演

移动片段先读原生事件和支撑面，左右脚各自标出连续接触区间。不要把借力转向时的脚跟、前掌和全掌当作同一固定区域。滚脚时分段换到实际受力区。移动平台上先把观测点变换到平台坐标系。每次重新着地以该窗第一帧为锚点，不把步长计作滑步，也不强制有位移的结尾回原点。

[只读工具](../scripts/motion_windows.py)直接消费宿主逐帧读数，保留当前支撑窗的起点和统计量。不要生成可回放的顶点序列。下例的帧号只属于本次 30 fps 样片。换片按实际着地事件定窗，换帧率按秒换算。

```python
from motion_windows import support_windows, hand_motion, bend_direction

left = support_windows(left_samples, [(1, 37), (55, 77), (93, 204)], up="Y")
right = support_windows(right_samples, [(1, 56), (76, 204)], up="Y")
digits = hand_motion(world_rotations, joint_to_reference)
alignment = bend_direction(hip, knee, ankle_target, pole, tolerance=length_epsilon)
```

- 每只脚输入连续的 `(帧, {固定点号: 世界坐标三元组})`。按最终蒙皮后的鞋底取点，保留原有全部影响，避免按导入器默认四权重截断。指定 `floor` 和 `metres_per_unit`。每窗分别给出三维漂移、水平滑动、最低点陷入或悬空的峰值及帧号。窗外给出最低点离地峰值。看足尖、脚跟及接触前后帧，不能只读脚踝目标。
- 手部输入连续的 `(帧, {骨ID: 世界四元数 xyzw})`。映射用实际受权指节指向参考骨，近节相对手掌，其余相对前一受权指节。掌骨可相对前臂另列。Blender 的四元数按 x、y、z、w 属性取值。分别查看起始姿势以来的角度和相邻帧角度。握持时某节静止可以合理，按表演意图复核。
- 固定目标和极向参考同处一个空间。`bend_direction` 把关节与方向点投影到垂直于根至目标的平面。负值提示反向，接近零需看姿势，投影过短返回 `None`。容差按实际链长和单位指定。曾有末端误差不足 0.03 mm 而左侧肘膝反弯的情况，不能按另一副骨架的极向角套用。
- 先核实腕部局部轴和前臂旋转分配，再排掌面朝向、拇指对掌、四指屈伸和张开。样片在 F93 制动、F109 展掌、F116 改变挥手方向、F132 放松。部分指尖比指根迟 1–3 帧，另一只手承担平衡。只把节奏当参考，手部控制器与动骨通道保持互斥。保留主动作结束后的余量，让自然重力下的衣发自行回稳。

**分清绑定与动作**　若衣片一角留在世界原点，先查骨名失配、极小权重和父级空间。示例内领 402 点中只有 18 点获准补一次静态绑定。其他点保持原样。此授权不延续到别的工程。若要拆分整体位移，使用主控变换及其逆补偿，在整数帧和帧间核对世界姿态，排除双重位移。不要用物理骨结果生成主控曲线。

<a id="travel-en"></a>

### Travelling actions

Use the [streaming checks](../scripts/motion_windows.py) above on evaluated soles and weighted finger joints. Specify ground level and metres per host unit. For each shoe supply consecutive `(frame, {stable_id: xyz})` observations and inclusive plant intervals. Anchor each plant separately. Change contact regions for rolling feet and transform to platform space for moving supports. Inspect horizontal drift and vertical clearance separately. Keep full skin influence sets. Do not require a travelling action to reset.

For hands, supply world quaternions in xyzw order per frame and a map from weighted joints to palm or preceding weighted joint. Check palm orientation, thumb opposition, individual finger timing and relaxation. Relative angles remove inherited wrist rotation. Negative bend alignment can expose flipped elbows or knees despite accurate end targets. Degenerate projections return `None`. Recheck nearby poses. Verify world poses between keys after splitting root motion. Diagnose missing bones or tiny weights before editing any binding. Authorization for a previous repair never carries over.

## 原地动作复测

[检查器](../scripts/motion_check.py) 针对 Blender 5 系列的 DAPS 动画母版、原生控制层、单一活动动作、双脚全程支撑、整段回零和左腕同键插值实验。走路、跳跃、腾空和多段 NLA 需要另设接触窗口与参考，不能把容差放大套用。若改的是纯动作，权重变化清单应为空。

1. 输入第一份为原始绑定，第二份为带当前动作的 `animation` 副本。按[预设说明](../../daps-rigging/references/presets.md)取得骨架映射。制作动作后重新记录同版动作名、对象名、帧率、时长与文件 SHA-256。用静置网格点号确定支撑组。
2. 配置 `plan.json` 采用 `daps.motion.profile.1`。`preset` 为实际 `daps.skeleton-profile.1` 映射。`source_sha256` 与 `candidate_sha256` 必须对应本次两份输入，`object`、`armature`、`controller`、`action`、`frames`、`fps` 须与实际一致。`support` 为不重复点号数组，`floor` 为支撑面世界高度，`weight_changes` 为按升序列出的预期权重变化点号，`influence_cap` 指每点骨骼上限。`tolerance` 为位置容差，`solver_tolerance` 为解算容差，均按当前工程单位且上限 0.001。`signoff` 在两层都取 null。禁止在出错后按结果直接放宽范围。
3. 按工作区规则设置隔离目录和缓存，使用全新的输出目录。从源码根执行以下两步。

```text
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --python skills/daps-animation/scripts/motion_check.py -- 原始绑定.blend 动画副本.blend plan.json 新目录
python -B skills/daps/scripts/bus.py handback 新目录/report.json --source 原始绑定.blend --candidate 动画副本.blend
```

4. 检查器只在隔离进程内把同一动作改成线性插值作对照，不保存 Blender 文件。每帧记录四条链、头胸方向、支撑点、控制与输出骨、网格最大位移。左手腕目标的加速度按相邻三帧二阶差分乘帧率平方，统计第 2 至倒数第 2 帧。端点未估算。手腕加速度不能代替手指、肩袖、摆动和视线的检查。

检查器只验证其覆盖的动作通道。启动参数不能加载原生物理插件时，只可静态核查依赖，在完整运行端完成动作验证。用原配置逐链比对已加载、已启用和实际参与解算的集合，同时检查缺失、额外及重复驱动。全程保留全套动骨，主控手指与腕部曲线不得覆盖解算骨。
5. `report.json` 的 `daps.motion.1` 绑定原件、候选、`profile.json` 与 `samples.json`。[判定模块](../scripts/motion_contract.py) 重算全部统计。`needs_correction` 要回查异常帧，`needs_visual_review` 只表示已测数值没有越限。另附迁移测试、导出回读与实际平台证据。
