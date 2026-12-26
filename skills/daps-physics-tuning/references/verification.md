# Physics Tuning · 物理调试

**进入项目**　进入动画或物理项目时，必须动骨全开并全程保持。模型已有全套物理动骨时，禁止只用部分，禁止擅自修改、简化、替换或重建原配置。逐链核对原始清单和实际解算，排错、预览和导出也不得关层减骨。缺少配置、插件或运行环境时，保留原件并说明阻塞，不得自行降级。

**Project entry.** Enable all existing dynamic bones on entry to any animation or physics project and keep them active throughout. Never use only a subset of a complete setup or change, simplify, replace or rebuild it without explicit user authorization. Check every original chain against the running solver, including during diagnostics, previews and export. If configuration, plugins or runtime are missing, preserve the source and report the blocker. Never silently downgrade.

## 动骨交付前检查

1. 除非用户明确允许本次任务使用顶点动画，否则严禁把它列为方案、试做、制作、烘焙或交付。检查顶点通道、形态键序列、VAT、网格序列、点缓存和自定义节点或着色器。不得以它们驱动表演或摆动。原件保留，静态权重、骨骼蒙皮和只读几何检查可用。
2. 按指定部件从蒙皮权重追到实际驱动骨、关节、锚点和受重力的动态物体。确认主动作、驱动器和约束没有覆盖解算输出。只跟腿、只有其他部件在算、播放预先记录的骨姿都不算该部件实时解算。布料修改器参数检查仅适用于另行指定的布料任务。
3. 自然重力下从相同预热起点连续经过转向或急停。主动作停住，动骨照常解算。读锚点到骨段的相对转动与接触，比较动作中、停稳前后和重开后的状态。记录运行端、实际步频和显示帧率，区分实时、离线重算、缓存回放与成片。

4. 从原生配置列出所有链及其骨、碰撞体、关节和依赖。对照源件、重开副本和运行端实际启用且参与解算的清单，列出缺失、额外、重复、被覆盖和未验证项。不能单凭名称、权重、总数、开关或静止时的位移判断通过。

<a id="runtime"></a>

## 自然重力与实际回写

[唯一预设](natural-gravity.json)给出世界空间向下的重力加速度。先确认解算器的长度单位和正上轴。若解算器使用米，Y 向上取 `[0,-9.81,0]`，Z 向上取 `[0,0,-9.81]`。只有宿主以每秒平方的厘米数接收加速度时才取 981。单位已经在适配器中转换就不要再乘。角色转身时世界重力保持不变。

```sh
python -I -B -X utf8 scripts/natural_gravity.py --up Z
python -I -B -X utf8 scripts/natural_gravity.py --up Y --metres-per-unit 0.01
python -I -B -X utf8 scripts/natural_gravity.py --audit observation.json
```

[工具](../scripts/natural_gravity.py)只输出参考值或检查记录。它不启动模拟，不改场景。已有配置与参考不同时保留原值，注明差异及单位。若原文件只有骨架，先核对插件、预制体、外部配置和运行依赖。只有确认缺失且用户授权补全时，才在副本按原有骨链逐一布置锚点、关节、碰撞分组、限角和回写。保留每条已确认的动骨，包括当前装束没有受权点的骨。区分姿态修正骨和辅助空骨，排除须有来源依据。重开检查原骨树、静态权重和每条链的回写目标。

**从真实运行端取样**　`daps.live-bones.1` 使用以下字段。按动作帧采样，每帧跨度应覆盖至少一个物理步。暂停主动作看回稳时，观察序号继续前进。重复写入保留重复 ID 供核查。用骨架限定路径或稳定 ID 处理重名。

| 字段 | 读取位置 |
| --- | --- |
| `schema`、`up`、`metres_per_unit`、`range` | 格式名、Y 或 Z、每解算单位多少米、含首尾的连续观察序号 |
| `expected`、`primary`、`unweighted` | 原配置或授权补全清单中的全部动骨 ID、主动作实际写入的骨 ID、当前可见网格无权重的动骨 ID，各为独立列表 |
| `samples[].frame`、`solver_step`、`gravity` | 观察序号、宿主累计实际步数、该步世界重力三分量 |
| `samples[].solving`、`written`、`overridden` | 本步参与求解的骨、实际收到解算结果的骨、随后被其他驱动覆盖的骨，各为独立列表。不能从预期清单复制 |

`coverage_observed` 只说明记录中的清单、回写和重力相符。无运行端证据就标未验证，不能从开关或刚体数量推断。若宿主休眠、缺少回写或有多重写入，`needs_review` 给出首末异常帧及涉及骨。结合父骨相对姿态、关节限位与可见蒙皮判读。固定点漂移、碰撞候选和画面穿插分别记录，接触计数不能表示穿透深度。

**实测依据**　同一角色的 106 根动骨中，104 根有可见权重，另两根靴带仍保留解算。被圈出的内层下摆由 6 根原骨共同驱动。另一份素材中 592 个动态刚体都发生位移，509 个能对上名称的候选骨没有随之变化。遇到这种情况先查驱动方向、约束静音与插件依赖。不要靠改重力、加大摆幅或重建已有配置掩盖断链。以上数量仅说明案例。

## 调试范围

[physics_tune.py](../scripts/physics_tune.py) 读取已有的 Blender 物理配置。省略 `--set` 和 `--out` 时只列出目标与可调项。默认只读。只有用户明确授权调整指定参数时才可使用 `--set`，一次只调一个数值，输出到新目录。示例中的对象名和数值要换成工程里的实际值。

| --kind | --object | --part | 参数示例 |
| --- | --- | --- | --- |
| bone | 骨架 | 由动态刚体代理驱动的骨骼 | angular_damping |
| cloth | 衣物网格 | 已设置固定组的布料修改器 | bending_stiffness、air_damping、distance_min |
| body | 活动配饰刚体 | 省略 | mass、linear_damping |
| joint | Generic Spring 关节 | 省略 | spring_damping_ang_x、limit_ang_x_upper（弧度） |

以下命令只核查单项配置。若启动方式无法加载原生解算器，只能用于静态清点。全套运行验证须回到支持原配置的环境。在该 Skill 目录，使用独立的 Blender 后台进程运行。

```sh
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/physics_tune.py -- scene.blend --kind bone --object Rig --part Hair.L
blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P scripts/physics_tune.py -- scene.blend --kind cloth --object Skirt --part Cloth
```

- 动骨代理须通过单个启用的 Copy Rotation、Copy Transforms 或 Damped Track 约束连接到动态刚体。目标端的专用动骨插件请在对应软件中调试。
- 写入前确认该参数没有动画或驱动覆盖，缓存使用未烘焙的内存副本。脚本不清除现有缓存，不改主动作、顶点或形态键。旧版旋转曲线回执仅用于历史核对。
- 打开 `candidate.blend`，与原件从相同预热帧连续播放。记录固定点、碰撞、最大摆幅和急停后的回稳。核对原全套动骨仍在运行。只读回参数不代表播放通过。

## Verification

Forbid vertex animation at planning, trial, production, bake and delivery unless the user explicitly permits it for this task. Check vertex channels, morph sequences, VAT, mesh sequences, point caches and procedural equivalents. Preserve the source. Static weights, skeletal skinning and read-only measurements are allowed.

<a id="runtime-en"></a>

For live dynamics use the sole [natural gravity reference](natural-gravity.json). Use the world down axis with a magnitude of 9.81 m/s². Convert once to the solver's units. Preserve existing settings and report differences. Confirm which dependencies are missing before filling any absent configuration with explicit authorization on a copy. Keep all original chains, including those without visible weights. Trace anchor, joint, collision groups, limits and feedback to each bone.

Use the commands above. The [helper](../scripts/natural_gravity.py) reads a trace or returns a vector. It never changes the scene. The `daps.live-bones.1` schema takes positive `up` (Y or Z), `metres_per_unit`, an inclusive observation `range`, and independent ID lists for the full source manifest (`expected`), keyed bones (`primary`) and bones without visible weights (`unweighted`). Each entry in `samples` contains the observation ordinal `frame`, advancing `solver_step`, world `gravity` and three measured ID lists for participation (`solving`), evaluated feedback (`written`) and downstream overrides (`overridden`). Retain duplicate IDs for diagnosis. Never infer feedback from the input manifest. Use observation intervals spanning at least one solver step, even when the body holds.

One rig had 106 dynamic bones and 104 visible influences. Another had 592 moving bodies yet none of 509 matched candidate bones moved. Verify the connection before tuning. Coverage alone cannot prove live response or visual quality. Observe local lag after a turn or stop and let simulation advance during the hold. Report simulation rate, display rate, contacts and untested targets separately.

Run the commands above from the Skill folder. Inspect only by default. Use `--set` in a new directory only for a parameter change explicitly authorized by the user. Select a bone constrained to one dynamic rigid body, a pinned cloth modifier, a simulated accessory or an active Generic Spring joint. Use the target application for its own bone solver. Check for animated overrides and use an unbaked memory cache on a working copy.

Reopen with the full original configuration. Match every chain, joint, collider and dependency to its actual runtime participation. Report missing, extra, duplicated, overridden and unverified entries. Neither a count nor a toggle proves that the solver runs. Inspect the same warm-up, motion, anchor drift, contacts, swing and recovery. Parameter readback cannot establish visual acceptance.

```sh
python -I -B -X utf8 ../daps/scripts/bus.py handback trial-01/report.json --source scene.blend --candidate trial-01/candidate.blend
```
