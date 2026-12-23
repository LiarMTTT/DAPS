# 形态键与绑定安全复核

`key_compare.py` 只读取两份保存过的 `.blend`，在新目录中输出 `report.json` 和 `comparison.json`。它不会生成新形态键、转移权重、修改或保存输入工程。原件、优化候选和报告必须分开保存。任意部位、任意名称的形态键都按实际名称核对；脸部、眼周、嘴部、身体等区域都不能预设为安全。

```powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --python-exit-code 1 --python 'scripts/key_compare.py' -- 'source.blend' 'candidate.blend' 'report-dir' --object 'Body' --anchors 'anchors.json'
```

候选对象改名时加 `--candidate-object NAME`。容差可通过 `--position-tolerance`、`--delta-tolerance`、`--angle-tolerance-deg`、`--weight-tolerance` 设置；默认分别为 0.001 Blender 单位、0.001 Blender 单位、5 度、0.01 权重。命令必须在新的 Blender 后台进程运行，禁用脚本自动执行。

锚点映射由作者核对实际解剖位置后手工提供，顶点编号按各自文件的网格数据读取。不同点序或点数**不能**用相同编号、最近点或空间投射自动继承。示例：

```json
{
  "anchors": [
    {"name": "left-mouth-corner", "source_vertex": 12, "candidate_vertex": 39},
    {"name": "jaw-center", "source_vertex": 18, "candidate_vertex": 44}
  ],
  "combinations": [
    {"name": "smile-and-open-half", "values": {"Smile": 0.5, "JawOpen": 0.5}},
    {"name": "smile-and-open-full", "values": {"Smile": 1.0, "JawOpen": 1.0}},
    {"name": "return-to-zero", "values": {"Smile": 0.0, "JawOpen": 0.0}}
  ]
}
```

单键自动采 0、0.5、1 和作者设置的滑杆最小/最大值；组合只采文件中明确列出的配方。关键动作、表情互斥与极值组合需由作者挑选，不能凭键名猜测。比较原始位移向量、方向、幅度、顶点组遮罩后的采样位置、锚点权重、相对键、滑杆范围、静音、当前值、骨架修改器的遮罩、体积保持、视口和渲染开关，以及骨名、静置起止点和父子关系。`issues` 是已观察到的不一致，`evidence_gaps` 是不能从本次资料证明的范围。`fail` 表示存在不一致；`insufficient_evidence` 表示未发现不一致但证据不足；`pass` 只代表本脚本已覆盖的检查全部通过，仍不等于作者验收。`signoff` 始终为 `null`。

锚点没覆盖的运动点会逐键报告。不同点数、驱动器参与的实际求值、绝对形态键和未指定的关键组合都需要单独复核。仅靠少量锚点无法证明整块乱堆面的区域正确；外观、细节与真实骨架动作仍需在独立候选工程中目视和播放核对。报告记录输入 SHA-256，可追溯比对版本。
