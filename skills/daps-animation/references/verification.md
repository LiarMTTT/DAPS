# 主动作检查

## 编排和复播

按秒排段，再转为共同的整数帧。含首尾采样的时长为 `(末帧 − 首帧) / 帧率`。首尾是同一姿势时循环播放器可只显示一次接缝帧。核对导入后的起始帧，不以默认偏移推测首帧。

- `Channel(frames, values)` 使用相邻时间间隔求切线，端点和反向处取零切线，`at(f)` 评估，`bezier(fc)` 写入已对齐的原生 F 曲线。连续移动段应作为一条曲线处理，避免每段停住。该工具属于[动作曲线模块](../scripts/motion_curves.py)，由作者指定关键时刻与数值。
- `retarget_point(point, source_origin, source_basis, target_origin, target_basis, scale)` 使用按行传入的三个单位轴。两端都须右手正交。手腕目标和肘方向一起映射，掌面旋转与轴向扭转另查。固定脚和接触道具要保留目标世界锚点。报告原长度、目标长度、缩放后的可达范围、求解间隙与回零，不把骨链测试写成角色或引擎实测。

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
5. `report.json` 的 `daps.motion.1` 绑定原件、候选、`profile.json` 与 `samples.json`。[判定模块](../scripts/motion_contract.py) 重算全部统计。`needs_correction` 要回查异常帧，`needs_visual_review` 只表示已测数值没有越限。另附迁移测试、导出回读与实际平台证据。
