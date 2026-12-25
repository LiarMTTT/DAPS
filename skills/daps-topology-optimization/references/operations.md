# 拓扑候选命令行操作

编辑中先用[只读检查](edit-check.md)确认问题。非游戏引擎用途非必要不用三角面。下列候选只提供几何选择，已有三角换对角线需说明保留三角的必要性。不为降低三角预算将合适的四边面改成多边面。

本工具是 DAPS 自带的受限静态局部候选，不是整件造网格、批量改点拟合或给临时自写脚本套壳的入口。只在全新、禁用自动脚本的后台 Blender 中运行。`plan` 读取已保存的 `.blend` 并列出供人审查的局部动作；`trial` 仅把明确选中的动作写入独立的 `candidate.blend`。两个输出目录都必须是新目录。运行前后均核对原件的 SHA-256。

```powershell
$skillDir = (Resolve-Path .).Path  # 当前目录为本技能目录
$tool = Join-Path $skillDir 'scripts/optimize.py'
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --python-exit-code 1 --python $tool -- plan SOURCE.blend PLAN_DIR --object Mesh --faces 12,13,14,15 --lock-vertices 27,28
```

`--faces` 必填，填原件中精确的面号；`--lock-vertices` 可选，锁点碰到选区就阻断。`--flat-tolerance` 默认是局部直径的 `0.00001`，`--min-gain-deg` 默认要求对角线调整至少改善最差角度 5 度。面号不能沿用另一个文件版本。

**还没制作形态键的区域**　有评估工单且计划变形区要保护时，规划和试做两次都带 `--protect-brief review/brief.json`。静态工具和带键试片均支持。两次读取同一版工单中的当前对象，展开所有 `regions` 顶点号与顶点组，并入手动锁点。指定了工单却缺少该对象的锁区、版本不符、试做时遗漏或更换工单都会被拦下。未传工单时工具看不到尚未制作的动作，不会从部位名猜选区。禁止把评估报告中的几个面号和顶点样本当成完整保护区。确需重铺计划区时，按动作手工排布与复测。

在 Blender 中核对选中的面、`PLAN_DIR/plan.json` 里的 `actions[].replacement` 顶点环及前后实际三角预算。把计划另存为 `reviewed.json`，加入 `"reviewed": true` 和 `"approved_action_ids": ["center-4"]`；ID 必须是这次同意试作的动作。之后执行：

```powershell
& $env:BLENDER_BIN --background --factory-startup --disable-autoexec --python-exit-code 1 --python $tool -- trial SOURCE.blend TRIAL_DIR --plan reviewed.json
```

试作会从原件重新生成完整计划，再与审核文件逐项比较。原件过期、选区或动作被篡改、ID 未知、未写审核标记，都失败。新目录内产生 `candidate.blend`、`changes.json`、`report.json`。报告顶层包含 `schema: daps.topology.1`、操作、对象、原件 SHA-256、相对产物路径及哈希、状态和 `signoff: null`；验收签名只能由人给出。

当前支持的局部候选：

- 四个完整选中的平面三角面围绕一个四价中心点，可变成一个四边面；实际三角预算从 4 降到 2。
- 四个完整选中的平面四边面围绕一个四价中心点，可变成一个八边面；实际三角预算从 8 降到 6。八边面**不得用于关节或需要弯曲形变的区域**；平坦静态区域也要检查最终三角划分和明暗。
- 两个平面三角面可合为四边面，去掉内部边与一个面，实际三角预算仍是 2。
- 两个平面三角面可调整共用对角线，前提是最差三角角度达到改善阈值；实际三角预算仍是 2。

候选要求整块区域共面、边界凸、绕向一致、选区完整且动作不重叠。凸起中心点、重复或非流形边、已有的新对角线都不能进入候选。重开后会核对实际 `loop_triangles`、全部面环与绕向、全网格边界、未选中面连接和保留顶点位置。报告列出变动面、删去的顶点、实际三角预算以及需重验的下游数据。

对象只要带形态键、UV、顶点色或额外属性、权重、修改器、绑定依赖、动画、共享或链接网格、材质、游离边、平滑标记、缝边、锐边、隐藏元素或自定义法线，就拒绝改拓扑。锁点与选区相交也拒绝。工具不会删除绑定来换取通过。已绑定模型应走单独的人工拓扑与数据迁移流程，并在实际宿主中检查形变和外观。

`blocked` 表示有硬保护边界，报告给出原因；`no_safe_candidate` 表示选区内没有满足几何条件的操作，可人工缩小或改选区域。`candidate_ready` 只表示得到可审查的副本，仍需目视检查形状、明暗、形变、宿主表现及人工验收。

需要验证编辑前后的面型差异时，按[编辑检查与合成试片](edit-check.md)的复测步骤运行。验证候选操作时，另用独立网格按上文的 `plan` 和 `trial` 操作。每次使用新的输出目录，分别检查原件摘要、候选几何与锁区。
