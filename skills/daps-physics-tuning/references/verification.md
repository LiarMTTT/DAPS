# Physics Tuning · 物理调试

## 调试范围

[physics_tune.py](../scripts/physics_tune.py) 读取已有的 Blender 物理配置。省略 `--set` 和 `--out` 时只列出目标与可调项。修改时一次只调一个数值，输出到新目录。示例中的对象名和数值要换成工程里的实际值。

| --kind | --object | --part | 参数示例 |
| --- | --- | --- | --- |
| bone | 骨架 | 由动态刚体代理驱动的骨骼 | angular_damping |
| cloth | 衣物网格 | 已设置固定组的布料修改器 | bending_stiffness、air_damping、distance_min |
| body | 活动配饰刚体 | 省略 | mass、linear_damping |
| joint | Generic Spring 关节 | 省略 | spring_damping_ang_x、limit_ang_x_upper（弧度） |

在该 Skill 目录，使用独立的 Blender 后台进程运行。

```sh
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/physics_tune.py -- scene.blend --kind bone --object Rig --part Hair.L
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/physics_tune.py -- scene.blend --kind cloth --object Skirt --part Cloth --set air_damping=2 --out trial-01
```

- 动骨代理须通过单个启用的 Copy Rotation、Copy Transforms 或 Damped Track 约束连接到动态刚体。目标端的专用动骨插件请在对应软件中调试。
- 写入前确认该参数没有动画或驱动覆盖，缓存使用未烘焙的内存副本。脚本不清除现有缓存，不改主动作、顶点或形态键。旧版旋转曲线回执仅用于历史核对。
- 打开 `candidate.blend`，与原件从相同预热帧连续播放。记录固定点、碰撞、最大摆幅和急停后的回稳。切换衣物、发型和饰品后再测。只读回参数不代表播放通过。

## Verification

Run the commands above from the Skill folder. Inspect first, then change one listed setting in a new directory. Select a bone constrained to one dynamic rigid body, a pinned cloth modifier, a simulated accessory or an active Generic Spring joint. Use the target application for its own bone solver. Check for animated overrides and use an unbaked memory cache on a working copy.

Reopen the candidate and compare the same warm-up and motion with physics off, each solver alone and all solvers together. Check anchor drift, contacts, swing and settling. The report verifies parameter readback only. Replay and sign-off are separate.

```sh
python -I -B -X utf8 ../daps/scripts/bus.py handback trial-01/report.json --source scene.blend --candidate trial-01/candidate.blend
```
