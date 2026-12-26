# 分区布线与焊接检查

**简体中文** · [English](flow-check.en.md) · [实作方法](body-flow.md) · [关节复测](joint-check.md)

用 [flow_check.py](../scripts/flow_check.py) 比较重铺前后的控制网。高模若为雕刻或密三角网，另用[重建对照](rebuild-check.md)验保形。布线基准选上一份可编辑控制网。只有雕刻时先评本版布线，缺少可比控制网就不报改善比例。

## 先定区域和目标

同姿态、尺度、世界位置、帧与镜像展开范围。把每个批注、相邻过渡带及原来均匀的区域分开登记。检查胸部时分开中心、外圈、胸骨与腋前，检查臀部时分开沟底、臀峰、臀下和大腿。外层和功能层分开。以下 JSON 中的世界坐标、阈值和候选点号仅作示范。

```json
{
  "regions": [
    {"name":"dense_strip", "min":[-0.1,-0.2,0.8], "max":[0.1,0,0.9], "improve":["density"], "guard":["jump_p95"]},
    {"name":"neighbor", "min":[-0.1,-0.2,0.9], "max":[0.1,0,1.0], "guard":["angle_rate","jump_rate"]}
  ],
  "joins": [
    {"name":"kept_to_new", "chain":[120,121,122,123], "closed":false}
  ]
}
```

```powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P scripts/flow_check.py -- Before.blend After.blend --object Body --inner-material "Inner" --saved-shape --spec regions.json --report flow.json
```

- 从专项目录运行，报告需为新路径。对象不同可给 `--base-object`。默认读未求值基形，`--saved-shape` 读保存帧的实际形态，要求点数与有向面环未被修改器改变。高模和底模原件只读。
- 省略 `--spec` 只统计整层。区域按世界坐标的 Blender 单位填写，最小界含、最大界不含。面取中心，点取自身，相邻对需两面都在区内。区域可重叠，不可求和。每个 `--inner-material` 单列一层，区域的 `layer` 默认 `exterior`，内层写 `inner/材质全名`。框边的跨区面会影响密度，核实选区和分母。
- 连续皮面的留片接口按最终候选**从零开始的有序点号**填写。闭环末端省略重复首点。查共边两侧各一面、相反绕向、顶点周围面扇连通性、重合候选、相邻面面积比和价数。规则四价点给出跨缝边长比和方向偏转，直穿为 0°。曲面本身也会转向，须沿主环确认两边的边确实对应。近点容差 `--near-vertex` 默认 1e-7。重合候选需辨别独立层。未列接口未经检查。设计开口、可拆部件和独立内层不当作连续皮面焊缝。

## 读数与处置

- `faces` 是面数，`density` 是面数除以框内所选整面的面积之和。四边面面积取两种对角划分的均值，其他面用中心扇估算。高密度须结合轮廓、开合、褶皱及形态键判断。
- `jump_p95` 与 `jump_rate` 是共边两侧大面除以小面的第 95 百分位和达到筛查值的占比，默认 `--area-ratio 2`。仅统计恰有两个邻面的边。`edge_p95` 为四边面最长边除以最短边的第 95 百分位。`angle_rate` 为四边面存在夹角偏离直角超过 `--angle-deviation 45` 度的比例。`pole_rate` 是层内非四价内点比例，使用整网邻接。混合面拓扑和有意转线要人工解读。另查坏面、自交和凹折。
- `locations` 给出两版各自的定位样本。`same_skew_corner_sets` 为仍有偏斜且世界坐标角点集合完全相同的数量。挪点也会失配，不能据此认定修复或推算重铺比例。
- 默认只列升高项。可选 `improve` 指定哪些读数须下降，`guard` 指定哪些不可升高，相对数值误差 1e-6。仅给有明确目标的分区设置，关节补支撑时可增加面数。声明目标未达、比较区为空、目标不可测或指定接缝拓扑有问题记为 `blocked`。其余为 `needs_review`。按同机位线框、细分高光和动作复核原位及邻区。不得以单一阈值、整身均值或减面率签收。
