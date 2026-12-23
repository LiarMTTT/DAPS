# 跟随层制作与检查

## 缓存输入

从关闭附加层的同版动作采样。角度先展开，位置按统一尺度换算。头部转向驱动发束，前臂和手腕驱动袖摆，骨盆位置与躯干转向驱动裙摆。按各骨局部坐标转换附加旋转。独立旋转轴需要分别设限。

[spring.py](../scripts/spring.py) 的 `offsets` 以时间连续的标量样本为输入。`fps` 为采样率，`hz` 为固有频率，`damping` 为阻尼比，`gain` 包含方向和单位转换，`limit` 限制输出幅度。`segments` 为从 0 开始、共享边界的连续闭区间，`settle` 为各段尾部显式缓收帧数。只有应当停稳的时刻才重设初始状态。需要连贯惯性时用一个连续区间。保存驱动曲线和参数，清楚标明主动缓收。

[follow_layers.py](../scripts/follow_layers.py) 的 `install(controller, tracks, first, last)` 接收“层名 → 骨名 → 每帧局部 XYZ 弧度三元组”。层名使用可作标识符的英文，避开 `body` 和 `full`。每根骨只归一层。已被其他约束使用时先核对叠加顺序，不覆盖旧约束。控制器对象属性 `follow_层名` 调节 0–1，实际播放无需脚本。主动作、帧率或锚点变化后要重新采样。控制器、缓存骨架与可导出的变形骨架分开。

## 复测

[检查器](../scripts/follow_check.py) 针对原点与骨名一致的 DAPS 动画工作副本。输入原始绑定和全开保存的动作候选。基线取候选全关时的同一动作。先隔离 Blender 配置、缓存和临时目录。输出到新目录。

```text
blender -b --factory-startup --offline-mode --disable-autoexec --python-exit-code 1 --python skills/daps-secondary-motion/scripts/follow_check.py -- 原始绑定.blend 动画副本.blend layers.json 新目录
python -B skills/daps/scripts/bus.py handback 新目录/report.json --source 原始绑定.blend --candidate 动画副本.blend
```

- `layers.json` 采用 `daps.follow.profile.1`，填入 `input_sha256`、`candidate_sha256`、`object`、`controller`、`armature`、`action`、`frames`、`fps` 和空的 `signoff`。`layers` 将层名对应到该层全部受影响的输出骨名数组。`boundaries` 按升序列出应回零的帧，含第 1 帧和末帧。`tolerance` 约束其他骨矩阵、叠加差和回零偏移，按当前工程尺度设置。没有接触观测时显式设置 `contact_regions` 为空数组。
- 每层比较单开与全关的骨尾位移，核对单开时其他骨是否误动、该层与全开的矩阵是否一致。层间有真实耦合时另建联合层或适配检查。实际测量慢放回弹，避免过冲、翻转、无法停稳或截断。
- 另有相交测试时，`contact_regions` 填实际检测部件，命令行增加 `--contacts 对照.json`。文件以 `body`、每个单独层名和 `full` 为键。各项内 `blend` 填候选摘要，`part` 与部件表一致，`layers` 重复本项名称，`rows` 按帧列出 `f` 和 `rest`。后者为相对静置去重的新增面号对计数，按部件名排序组成 `A/B`，计数为零时省略该键。只交回实际观察，不用空记录伪造零碰撞。
- [判定模块](../scripts/follow_contract.py) 重算首个异常帧、峰值、接触与复位。报告 `daps.follow.1` 只验证录入的接触计数，未提供时标为 `not_measured`。相交计数不等于实际可见穿插。保留实际面号、截图与人工判断。总线会核对输入、候选、报告以及同目录的 `profile.json` 和 `samples.json`。
