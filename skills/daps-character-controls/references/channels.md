# 同帧多通道试动

[English](channels.en.md) · [控件入口](../SKILL.md) · [probe_channels.py](../scripts/probe_channels.py)

从专项根目录运行。用[盘点](workflow.md)查出精确名称并在独立测试目录准备 JSON。示例名称是占位，所有角度和值都是试动量，按原架限位改写。用纯数据传参，避免执行模型自带脚本。

~~~sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 source.blend --python scripts/probe_channels.py -- --spec input.json --out response.json
~~~

~~~json
{
  "rig": "Controls",
  "watch": [
    {"id":"left", "object":"Deform", "bone":"Forearm.L"},
    {"id":"right", "object":"Deform", "bone":"Forearm.R"},
    {"id":"blink", "object":"Face", "key":"Blink.L"},
    {"id":"grip", "object":"Prop"}
  ],
  "trials": [
    {"name":"roll", "setup":[{"owner":"Arm.L", "key":"IK_FK", "value":0}],
     "move":[{"bone":"Wrist.L", "channel":"rotation_deg", "axis":"Y", "value":15}]},
    {"name":"blink", "move":[{"bone":"Lid.L", "channel":"location_add", "axis":"Z", "value":-0.002}]},
    {"name":"curl", "move":[{"bone":"Finger.L", "channel":"scale_set", "axis":"Y", "value":0.95}]},
    {"name":"mix", "move":[{"owner":"@object", "key":"Blink", "value":0.5},
                          {"bone":"Lid.L", "channel":"location_add", "axis":"Z", "value":-0.001}]}
  ]
}
~~~

## 如何设输入

- 删去工程中没有的整条试验和观察项。使用当前视图层的精确名称。每项 `watch` 给唯一 ID，省略对象默认当前控制架。带 `bone` 读该骨，带 `key` 读取指定对象的求值形态键值，都不填则读对象变换。跨架时要标输出架。对侧、头或脚至少选一个应当不动的点。
- 每个 `trial` 从本帧初值开始。可先用 `setup` 设置已存在的数值属性，求值后作为本次基准。属性写绝对值，`owner` 可用明确骨名、`@object`、单架独占的 `@data`。属性值必须满足原类型和已声明的硬范围。禁用脚本导致的无响应要单列。
- `move` 可以单输入或联合输入。位移加到原位置通道，单位为原局部数值。选择欧拉模式时加到指定通道，四元数时右乘局部轴转角。比例是目标值。组合前先分测每路，再核叠加。拒绝连接骨平移、锁定轴、轴角旋转、歧义四元数锁及非正缩放。不能仅凭请求值判断实际变动。
- 默认要求输入在当前上下文可选。仅为查隐藏输入明确加 `--include-hidden`，仍不越过锁轴。属性如由隐藏骨保管、由面板代为显示，实际可用性另验。跨架只允许观测其他骨架，`@data` 共享时停止。工具只在隔离进程临时改通道，无插帧和保存。

## 怎么读结果

1. 对照 `settings` 实际属性值与请求，比较 `setup_change` 和 `response`。前者揭示仅切开关的变化，后者从该模式基准量试动。每次更新依赖图三遍，再多求值一轮查稳定性。`@input/` 给实际手柄响应，`inputs.exposed` 只是可见和选控规则。
2. `mm` 为骨头或对象原点的世界位移量，`delta_mm` 是带符号向量，`degrees` 为最短旋转角差。另查 `tail_mm`、`length_delta_mm` 及 B-Bone 内段的 `inner_mm`、`inner_deg`。形态键读前后值和增量。无单位工程先核比例，记录全局缩放和非均匀缩放影响。
3. `repeated` 与 `restored` 是全部观察项和变换输入的最大偏差，并非全场景回滚证明。发现漂移时保留记录，独立重开分测。协同开关、关键帧、驱动覆盖和多次求值延迟需要另外排查。对于腕肘、极向和世界偏移量，用 [probe_limb.py](../scripts/probe_limb.py) 补测，模式内的 `exposed` 单列可选性。它可以测隐藏通道的求值。
4. 键值或矩阵变化仍需检查实际表面。区分几何节点实例、可见变体和隐藏替身。按同一网格、同序拓扑或可靠对应点核形变。缺少对应关系时不要直接用顶点序号相减。
每条试验的 `readback` 保留输入通道的目标值（`requested`）、写后值（`stored`）与求值值（`evaluated`）。位移和缩放读整组局部通道，欧拉角用弧度，四元数按 WXYZ。一次写多个轴以该阶段最后一次组值为准。`reset_channels` 保留试前、复位后两组读数。先看输入有没有被覆盖，再看传递到哪里。合成架上曾请求 0.63，两路输入都被驱动写回 0.27。不要误判输出失灵。
